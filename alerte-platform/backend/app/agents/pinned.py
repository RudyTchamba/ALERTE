"""Connexion HTTP « épinglée » : protège contre le DNS rebinding AU MOMENT DE LA CONNEXION (sécurité des destinations de modèles).

Un contrôle fait avant l'appel puis un `httpx.post` laissent une fenêtre : le nom peut changer de réponse entre la vérification et la
connexion. Ici le transport remplace UNIQUEMENT l'ouverture du socket TCP : le nom est résolu UNE fois, TOUTES les adresses obtenues sont
validées (`endpoints.vet_resolved`), puis on se connecte à l'une de ces adresses déjà validées — jamais à un nom. Le reste de la pile
(httpcore) est inchangé : SNI, vérification du certificat et en-tête `Host` portent le nom d'origine ; HTTP/1.1 seulement ; pas de proxy.
Échec fermé : résolution impossible, adresse refusée ou socket Unix ⇒ erreur de connexion, aucune requête envoyée.
"""
from __future__ import annotations

import ssl
from collections.abc import Callable, Iterable
from typing import Any

import httpcore
import httpx

from . import endpoints

Resolver = Callable[[str, int], list[str]]


class EndpointRefused(httpcore.ConnectError):
    """Destination refusée à la connexion (message sans URL ni secret)."""


class PinnedBackend(httpcore.NetworkBackend):
    def __init__(self, resolver: Resolver | None = None, inner: httpcore.NetworkBackend | None = None) -> None:
        self._resolver = resolver or endpoints.resolve_host
        self._inner = inner or httpcore.SyncBackend()

    def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None,
                    socket_options: Iterable[Any] | None = None) -> httpcore.NetworkStream:
        name = host.lower().rstrip(".")
        if name in endpoints._BLOCKED_NAMES:
            raise EndpointRefused("endpoint refused: link-local / cloud metadata address")
        try:
            addrs = endpoints.vet_resolved(name, self._resolver(host, port))
        except ValueError as exc:
            raise EndpointRefused(str(exc)) from None
        except OSError:
            raise EndpointRefused("endpoint refused: name resolution failed") from None
        last: Exception | None = None
        for addr in addrs:                       # on ne se connecte qu'à une adresse DÉJÀ validée
            try:
                return self._inner.connect_tcp(addr, port, timeout=timeout, local_address=local_address, socket_options=socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                last = exc
        raise last if last is not None else EndpointRefused("endpoint refused: no address")

    def connect_unix_socket(self, path: str, timeout: float | None = None, socket_options: Iterable[Any] | None = None) -> httpcore.NetworkStream:
        raise EndpointRefused("endpoint refused: unix sockets are not allowed")

    def sleep(self, seconds: float) -> None:
        self._inner.sleep(seconds)


class PinnedTransport(httpx.HTTPTransport):
    """`httpx.HTTPTransport` dont le pool utilise `PinnedBackend` (mêmes réglages TLS/HTTP que httpx, aucun proxy d'environnement)."""

    def __init__(self, resolver: Resolver | None = None, *, backend: httpcore.NetworkBackend | None = None,
                 verify: ssl.SSLContext | str | bool = True) -> None:
        super().__init__(verify=verify, trust_env=False, retries=0, http2=False)
        ctx = verify if isinstance(verify, ssl.SSLContext) else httpx.create_ssl_context(verify=verify, trust_env=False)
        self._pool.close()
        self._pool = httpcore.ConnectionPool(ssl_context=ctx, max_connections=20, max_keepalive_connections=0, keepalive_expiry=0.0,
                                             http1=True, http2=False, network_backend=backend or PinnedBackend(resolver))


def pinned_client(timeout: httpx.Timeout, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """Client sans redirection ni proxy d'environnement, connecté par le transport épinglé (ou celui qu'injecte un test)."""
    return httpx.Client(transport=transport or PinnedTransport(), timeout=timeout, follow_redirects=False, trust_env=False)
