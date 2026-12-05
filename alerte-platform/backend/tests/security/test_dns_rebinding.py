"""A6 — anti DNS rebinding : le contrôle des adresses a lieu AU MOMENT de la connexion TCP, sur l'adresse même qui sera utilisée
(transport épinglé, `app/agents/pinned.py`). Résolveur et socket sont simulés ou locaux : AUCUN accès réseau externe, aucun vrai modèle."""
from __future__ import annotations

import datetime as dt
import http.server
import ssl
import threading
from pathlib import Path

import httpcore
import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from app.agents import endpoints
from app.agents.pinned import EndpointRefused, PinnedBackend, PinnedTransport
from app.agents.providers import OpenAICompatProvider, ProviderUnavailable
from app.contracts import LLMMessage

MSG = [LLMMessage("user", "ping")]
GOOD, META = "93.184.216.34", "169.254.169.254"


class FakeInner(httpcore.NetworkBackend):
    """Socket simulé : enregistre vers QUELLE adresse on se connecte."""

    def __init__(self, fail: set[str] | None = None) -> None:
        self.calls: list[tuple[str, int]] = []
        self.fail = fail or set()

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):  # noqa: ANN001, ANN201
        self.calls.append((host, port))
        if host in self.fail:
            raise httpcore.ConnectError("down")
        return object()  # flux factice : jamais utilisé par ces tests

    def connect_unix_socket(self, path, timeout=None, socket_options=None):  # noqa: ANN001, ANN201
        raise AssertionError("never called")

    def sleep(self, seconds):  # noqa: ANN001, ANN201
        pass


def backend(resolver, inner=None):  # noqa: ANN001, ANN201
    inner = inner or FakeInner()
    return PinnedBackend(resolver, inner), inner


# --------------------------------------------------------------------------- l'adresse validée EST l'adresse utilisée
def test_connection_goes_to_the_validated_address_never_to_the_name():
    b, inner = backend(lambda h, p: [GOOD])
    b.connect_tcp("llm.example.org", 443)
    assert inner.calls == [(GOOD, 443)]


def test_rebinding_between_two_connections_is_caught_because_every_connection_resolves_and_vets_again():
    answers = iter([[GOOD], [META]])
    b, inner = backend(lambda h, p: next(answers))
    b.connect_tcp("rebind.example", 80)                                   # 1re réponse : publique → connexion
    with pytest.raises(EndpointRefused, match="metadata"):                  # 2e réponse : métadonnées → refus AVANT toute connexion
        b.connect_tcp("rebind.example", 80)
    assert inner.calls == [(GOOD, 80)]


def test_a_single_bad_address_among_several_refuses_the_whole_answer():
    b, inner = backend(lambda h, p: [GOOD, META])
    with pytest.raises(EndpointRefused):
        b.connect_tcp("mixed.example", 80)
    assert inner.calls == []


def test_next_validated_address_is_tried_when_the_first_is_down():
    b, inner = backend(lambda h, p: [GOOD, "93.184.216.35"], FakeInner(fail={GOOD}))
    b.connect_tcp("two.example", 80)
    assert [c[0] for c in inner.calls] == [GOOD, "93.184.216.35"]


@pytest.mark.parametrize("addr", ["169.254.169.254", "::ffff:169.254.169.254", "2002:a9fe:a9fe::1", "64:ff9b::a9fe:a9fe", "::a9fe:a9fe",
                                  "fe80::1", "fd00:ec2::254", "100.100.100.200", "168.63.129.16", "64:ff9b:1::a9fe:a9fe"])
def test_every_encoding_of_a_metadata_address_is_refused_at_connection_time(addr):
    b, inner = backend(lambda h, p: [addr])
    with pytest.raises(EndpointRefused):
        b.connect_tcp("any.example", 80)
    assert inner.calls == []


@pytest.mark.parametrize("host", ["2852039166", "0xa9fea9fe", "0251.0376.0251.0376", "169.254.43518", "[::ffff:a9fe:a9fe]"])
def test_alternative_ipv4_notations_are_refused_whatever_the_resolver_returns(host):
    """Décimal, hexadécimal, octal, forme abrégée, IPv6 mappée : le RÉSOLVEUR SYSTÈME les convertit, et l'adresse obtenue est celle qui est contrôlée."""
    b, inner = backend(endpoints.resolve_host)
    with pytest.raises((EndpointRefused, OSError)):
        b.connect_tcp(host.strip("[]"), 80)
    assert inner.calls == []


def test_metadata_host_names_are_refused_before_any_resolution():
    called: list[str] = []
    b, inner = backend(lambda h, p: called.append(h) or [GOOD])
    for name in ("metadata.google.internal", "metadata", "instance-data", "METADATA.GOOGLE.INTERNAL."):
        with pytest.raises(EndpointRefused):
            b.connect_tcp(name, 80)
    assert called == [] and inner.calls == []


def test_a_dns_name_cannot_be_rebound_to_loopback_but_localhost_and_literals_still_work():
    b, inner = backend(lambda h, p: ["127.0.0.1"])
    with pytest.raises(EndpointRefused, match="loopback"):
        b.connect_tcp("public.example.org", 80)
    for host, ip in (("localhost", "127.0.0.1"), ("127.0.0.1", "127.0.0.1"), ("::1", "::1"), ("sub.localhost", "127.0.0.1")):
        b2, i2 = backend(lambda h, p, ip=ip: [ip])
        b2.connect_tcp(host, 8000)
        assert i2.calls == [(ip, 8000)], host
    b3, i3 = backend(lambda h, p: ["::ffff:127.0.0.1"])
    with pytest.raises(EndpointRefused):
        b3.connect_tcp("public.example.org", 80)


@pytest.mark.parametrize("addr", ["::7f00:1", "64:ff9b::7f00:1", "2002:7f00:1::", "::ffff:127.0.0.1", "0.0.0.0"])
def test_a_dns_name_cannot_reach_loopback_through_an_encapsulated_address(addr):
    """Revue Opus : le contrôle de bouclage déroule les mêmes formes encapsulées que le contrôle de métadonnées."""
    b, inner = backend(lambda h, p: [addr])
    with pytest.raises(EndpointRefused):
        b.connect_tcp("public.example.org", 80)
    assert inner.calls == []


def test_private_network_servers_stay_allowed():
    b, inner = backend(lambda h, p: ["10.0.0.5"])
    b.connect_tcp("gpu.internal", 8000)
    assert inner.calls == [("10.0.0.5", 8000)]


def test_resolution_failure_and_unix_sockets_fail_closed():
    def boom(h, p):  # noqa: ANN001, ANN202
        raise OSError("nxdomain")
    b, inner = backend(boom)
    with pytest.raises(EndpointRefused):
        b.connect_tcp("nope.example", 80)
    with pytest.raises(EndpointRefused):
        b.connect_unix_socket("/var/run/docker.sock")
    b2, i2 = backend(lambda h, p: [])
    with pytest.raises(EndpointRefused):
        b2.connect_tcp("empty.example", 80)
    assert inner.calls == [] and i2.calls == []


# --------------------------------------------------------------------------- bout en bout : fournisseur + transport épinglé
def test_provider_refuses_when_the_name_rebinds_between_the_check_and_the_connection(monkeypatch):
    """Le contrôle préalable voit une adresse publique ; la connexion, elle, obtient les métadonnées : aucune requête ne part."""
    monkeypatch.setattr(endpoints, "resolve_host", lambda h, p: [GOOD])      # contrôle préalable (check_url)
    inner = FakeInner()
    tr = PinnedTransport(backend=PinnedBackend(lambda h, p: [META], inner))   # …mais à la connexion, le nom pointe vers les métadonnées
    with pytest.raises(ProviderUnavailable, match="metadata"):
        OpenAICompatProvider("http://rebind.example/v1", "m", transport=tr).complete(MSG)
    assert inner.calls == []


def test_provider_error_when_resolution_fails_at_connection_time(monkeypatch):
    monkeypatch.setattr(endpoints, "resolve_host", lambda h, p: [GOOD])

    def boom(h, p):  # noqa: ANN001, ANN202
        raise OSError("down")
    tr = PinnedTransport(backend=PinnedBackend(boom, FakeInner()))
    with pytest.raises(ProviderUnavailable, match="resolution failed"):
        OpenAICompatProvider("http://x.example/v1", "m", transport=tr).complete(MSG)


class _Handler(http.server.BaseHTTPRequestHandler):
    hits: list[tuple[str, str]] = []
    redirect_to: str | None = None

    def do_POST(self):  # noqa: N802, ANN201
        _Handler.hits.append((self.path, self.headers.get("Host", "")))
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if _Handler.redirect_to:
            self.send_response(302)
            self.send_header("Location", _Handler.redirect_to)
            self.end_headers()
            return
        body = b'{"choices":[{"message":{"content":"{\\"ok\\": true}"}}],"model":"m","usage":{}}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # noqa: ANN002, ANN201
        pass


@pytest.fixture
def local_server():  # noqa: ANN201
    _Handler.hits = []
    _Handler.redirect_to = None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def test_real_local_server_works_through_the_pinned_transport_and_environment_proxies_are_ignored(local_server, monkeypatch):
    for var in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(var, "http://127.0.0.1:1")                 # proxy injoignable : s'il était utilisé, l'appel échouerait
    monkeypatch.setenv("NO_PROXY", "")
    port = local_server.server_address[1]
    out = OpenAICompatProvider(f"http://localhost:{port}/v1", "m", timeout_s=5).complete(MSG)       # `localhost` : permis ; transport PAR DÉFAUT
    assert out.text and _Handler.hits and _Handler.hits[0][1] == f"localhost:{port}"                  # l'en-tête Host garde le nom d'origine


def test_real_redirect_is_not_followed(local_server):
    other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        _Handler.redirect_to = f"http://127.0.0.1:{other.server_address[1]}/v1/chat/completions"
        with pytest.raises(ProviderUnavailable, match="redirect refused"):
            OpenAICompatProvider(f"http://127.0.0.1:{local_server.server_address[1]}/v1", "m", timeout_s=5).complete(MSG)
        assert len(_Handler.hits) == 1                                    # la cible de la redirection n'a JAMAIS été contactée
    finally:
        other.shutdown()
        other.server_close()


# --------------------------------------------------------------------------- TLS : SNI et vérification du certificat portent le NOM d'origine
def _self_signed(tmp: Path, name: str) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.UTC)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True).sign(key, hashes.SHA256()))
    c, k = tmp / "c.pem", tmp / "k.pem"
    c.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    k.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
    return c, k


def test_tls_sni_and_certificate_verification_use_the_original_host_name_while_the_socket_goes_to_the_pinned_address(tmp_path, monkeypatch):
    cert, key = _self_signed(tmp_path, "llm.example.test")
    sni: list[str | None] = []
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(cert, key)
    sctx.sni_callback = lambda sock, name, ctx: sni.append(name)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.socket = sctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Handler.hits, _Handler.redirect_to = [], None
    try:
        cctx = ssl.create_default_context(cafile=str(cert))
        pinned_to: list[str] = []
        real = httpcore.SyncBackend()

        class Spy(httpcore.NetworkBackend):
            def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):  # noqa: ANN001, ANN201
                pinned_to.append(host)
                return real.connect_tcp(host, port, timeout, local_address, socket_options)

            def connect_unix_socket(self, *a, **k):  # noqa: ANN002, ANN003, ANN201
                raise AssertionError

            def sleep(self, s):  # noqa: ANN001, ANN201
                pass

        # « llm.example.test » est résolu vers 127.0.0.1 par un résolveur simulé ; la règle « un NOM ne peut pas viser le bouclage » est neutralisée
        # ICI seulement (elle a ses propres tests) pour n'observer que SNI / certificat / Host.
        real_vet = endpoints.vet_resolved
        monkeypatch.setattr(endpoints, "vet_resolved", lambda host, addrs: real_vet("127.0.0.1", addrs))
        tr = PinnedTransport(backend=PinnedBackend(lambda h, p: ["127.0.0.1"], Spy()), verify=cctx)
        with httpx.Client(transport=tr, timeout=5) as c:
            r = c.post(f"https://llm.example.test:{srv.server_address[1]}/v1/chat/completions", json={})
        assert r.status_code == 200
        assert pinned_to == ["127.0.0.1"]                                  # le socket va à l'adresse validée…
        assert sni == ["llm.example.test"]                                 # …mais SNI et certificat sont ceux du NOM d'origine
        assert _Handler.hits[0][1].startswith("llm.example.test")          # et l'en-tête Host aussi
    finally:
        srv.shutdown()
        srv.server_close()


def test_tls_certificate_for_another_name_is_rejected(tmp_path):
    cert, key = _self_signed(tmp_path, "other.example.test")
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(cert, key)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.socket = sctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        tr = PinnedTransport(backend=PinnedBackend(lambda h, p: ["127.0.0.1"], httpcore.SyncBackend()), verify=ssl.create_default_context(cafile=str(cert)))
        with pytest.raises(httpx.ConnectError), httpx.Client(transport=tr, timeout=5) as c:
            c.post(f"https://localhost:{srv.server_address[1]}/v1", json={})      # certificat valable pour un AUTRE nom : refusé
    finally:
        srv.shutdown()
        srv.server_close()

