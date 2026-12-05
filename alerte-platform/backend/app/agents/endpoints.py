"""Politique des destinations et des clés des profils de modèle (sécurité des accès).

Un profil désigne son serveur par le NOM d'une variable de configuration (jamais une URL) ; sans garde-fou, n'importe quel nom
(`HOME`, `AWS_*`, `DATABASE_URL`…) serait lu et sa valeur utilisée comme URL, et la clé d'API par défaut y serait envoyée.
Règles (décision du propriétaire, 2026-12-04) :

* `endpoint_ref` ∈ `ALERTE_LLM_BASE_URL` | `ALERTE_LLM_<NOM>_BASE_URL` | noms listés par l'opérateur dans `ALERTE_LLM_ENDPOINT_REFS`
  (liste séparée par des virgules, variable d'environnement ou `.env` ; seul un opérateur y a accès) ;
* `extra.api_key_ref` ∈ `ALERTE_LLM_*API_KEY` ; la clé PAR DÉFAUT (`ALERTE_LLM_API_KEY`) n'est envoyée qu'au serveur PAR DÉFAUT ;
* adresses de lien local / métadonnées de cloud TOUJOURS refusées (169.254.0.0/16, fe80::/10, fd00:ec2::254, 100.100.100.200,
  `metadata.google.internal`…), y compris après résolution DNS ; l'adresse locale (127.0.0.1, localhost) et les réseaux privés
  RESTENT permis (serveurs d'inférence locaux) ; aucune information d'identification dans l'URL ;
* `extra` : seules les clés `cassette`, `request_body`, `api_key_ref` sont acceptées.

Limite connue (réserve) : la résolution DNS est contrôlée avant chaque appel, pas épinglée sur la connexion TCP ; l'URL provient
de la configuration de l'opérateur, non d'un utilisateur, ce qui borne le risque de « DNS rebinding ».
"""
from __future__ import annotations

import ipaddress
import os
import re
import socket
from urllib.parse import urlsplit

DEFAULT_ENDPOINT_REF = "ALERTE_LLM_BASE_URL"
OPERATOR_REFS_VAR = "ALERTE_LLM_ENDPOINT_REFS"
ENDPOINT_REF_RE = re.compile(r"^ALERTE_LLM_(?:[A-Z0-9_]+_)?BASE_URL$")
API_KEY_REF_RE = re.compile(r"^ALERTE_LLM_[A-Z0-9_]*API_KEY$")
CASSETTE_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
ALLOWED_EXTRA = ("cassette", "request_body", "api_key_ref")

_BLOCKED_NETS = tuple(ipaddress.ip_network(n) for n in ("169.254.0.0/16", "fe80::/10", "fd00:ec2::254/128", "100.100.100.200/32",
                                                        "168.63.129.16/32"))  # (dernier : « WireServer » Azure)
# préfixes IPv6 qui ENCAPSULENT une adresse IPv4 dans leurs 32 derniers bits (compatible IPv4, NAT64, SIIT) : on contrôle l'IPv4 incluse
_EMBEDDED_V4 = tuple(ipaddress.ip_network(n) for n in ("::/96", "64:ff9b::/96", "64:ff9b:1::/48", "::ffff:0:0:0/96"))
_NAT64_LOCAL = ipaddress.ip_network("64:ff9b:1::/48")
DEFAULT_KEY_REF = "ALERTE_LLM_API_KEY"
_BLOCKED_NAMES = {"metadata.google.internal", "metadata", "instance-data", "instance-data.ec2.internal"}


def operator_refs() -> set[str]:
    """Noms de variables autorisés explicitement par l'opérateur (environnement, puis `.env`)."""
    from .providers import _env_file_value
    raw = os.environ.get(OPERATOR_REFS_VAR) or _env_file_value(OPERATOR_REFS_VAR) or ""
    return {x.strip() for x in raw.split(",") if x.strip()}


def endpoint_ref_allowed(name: str) -> bool:
    return bool(ENDPOINT_REF_RE.match(name)) or name in operator_refs()


def is_default_endpoint(name: str | None) -> bool:
    return not name or name == DEFAULT_ENDPOINT_REF


def _blocked(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr.split("%", 1)[0])
    except ValueError:
        return False
    candidates = [ip]
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            candidates.append(ip.ipv4_mapped)
        if ip.sixtofour is not None:
            candidates.append(ip.sixtofour)
        if any(ip in net for net in _EMBEDDED_V4):
            candidates.append(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
        if ip in _NAT64_LOCAL:  # RFC 6052 §2.2, préfixe /48 : l'IPv4 est coupée (octets 6-7 puis 9-10 ; l'octet 8 est réservé)
            b = ip.packed
            candidates.append(ipaddress.IPv4Address(bytes([b[6], b[7], b[9], b[10]])))
    return any(c in net for c in candidates for net in _BLOCKED_NETS if c.version == net.version)


def check_url(url: str, *, resolve: bool = True) -> None:
    """Lève ValueError si l'URL n'est pas une destination acceptable (message sans URL ni secret)."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("invalid endpoint (http/https URL with a host expected)")
    if parts.username is not None or parts.password is not None:
        raise ValueError("endpoint must not embed credentials")
    host = parts.hostname.lower().rstrip(".")
    if host in _BLOCKED_NAMES or _blocked(host):
        raise ValueError("endpoint refused: link-local / cloud metadata address")
    if resolve:
        try:
            infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        except OSError:
            return  # non résoluble : l'appel réseau échouera lui-même ; rien à refuser ici
        if any(_blocked(str(i[4][0])) for i in infos):
            raise ValueError("endpoint refused: resolves to a link-local / cloud metadata address")


def key_matches_endpoint(endpoint_ref: str | None, key_ref: str) -> bool:
    """Liaison clé ↔ serveur : la clé PAR DÉFAUT (`ALERTE_LLM_API_KEY`) n'est envoyée qu'au serveur par défaut ; une clé nommée
    `ALERTE_LLM_<X>_API_KEY` ne part que vers `ALERTE_LLM_<X>_BASE_URL` ou vers le serveur par défaut de l'opérateur (un serveur de la liste
    opérateur accepte toute clé ALERTE_LLM_*)."""
    if key_ref == DEFAULT_KEY_REF:
        return is_default_endpoint(endpoint_ref)   # (y compris `endpoint_ref` absent = serveur par défaut)
    if is_default_endpoint(endpoint_ref):
        return True   # une clé NOMMÉE vers le serveur par défaut (celui de l'opérateur) : sans fuite possible vers une destination choisie
    m = re.match(r"^ALERTE_LLM_(.+)_BASE_URL$", endpoint_ref or "")
    if m:
        return key_ref == f"ALERTE_LLM_{m.group(1)}_API_KEY"
    return True


def check_profile_fields(provider: str, endpoint_ref: str | None, extra: dict | None) -> tuple[str, str] | None:
    """Contrôle d'un profil à l'ÉCRITURE : renvoie (code, message) de la première violation, sinon None."""
    if endpoint_ref and not endpoint_ref_allowed(endpoint_ref):
        return ("model_profile.endpoint_not_allowed",
                f"endpoint_ref must be {DEFAULT_ENDPOINT_REF}, ALERTE_LLM_<NAME>_BASE_URL or a name listed in {OPERATOR_REFS_VAR}")
    for key, value in (extra or {}).items():
        if key not in ALLOWED_EXTRA:
            return ("model_profile.extra_not_allowed", f"extra.{key} is not allowed (allowed: {', '.join(ALLOWED_EXTRA)})")
        if key == "api_key_ref" and not (isinstance(value, str) and API_KEY_REF_RE.match(value)):
            return ("model_profile.api_key_ref_invalid", "extra.api_key_ref must match ALERTE_LLM_*API_KEY")
        if key == "api_key_ref" and not key_matches_endpoint(endpoint_ref, value):
            return ("model_profile.api_key_endpoint_mismatch",
                    "this API key may only be sent to its own server (ALERTE_LLM_API_KEY: default server; ALERTE_LLM_<X>_API_KEY: ALERTE_LLM_<X>_BASE_URL)")
        if key == "cassette" and not (isinstance(value, str) and CASSETTE_NAME_RE.match(value)):
            return ("model_profile.cassette_invalid", "extra.cassette must be a plain cassette name")
    return None
