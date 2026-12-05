"""Volet E — profils de modèle : destinations, clés, `extra`, PATCH null, journaux. AUCUN appel réseau réel (httpx est simulé)."""
from __future__ import annotations

import json
import logging
import socket

import httpx
import pytest

from app.agents import endpoints
from app.agents.providers import OpenAICompatProvider, ProviderUnavailable, provider_for
from app.contracts import LLMMessage
from app.core.config import Settings
from app.core.logging_setup import JsonFormatter, RedactingFormatter, redact

API = "/api/v1"
MSG = [LLMMessage("user", "ping")]


def post(client, owner, **body):  # noqa: ANN001, ANN201
    return client.post(f"{API}/model-profiles", json={"name": body.pop("name", "p"), "provider": "openai_compat", "model": "m", **body}, headers=owner)


# --------------------------------------------------------------------------- endpoint_ref
@pytest.mark.parametrize("ref", ["HOME", "AWS_SECRET_ACCESS_KEY", "DATABASE_URL", "ALERTE_DATA_DIR", "ALERTE_LLM_API_KEY", "ALERTE_LLM_BASE_URL_X", "alerte_llm_base_url"])
def test_arbitrary_endpoint_refs_are_refused_at_write(client, owner, ref):
    r = post(client, owner, endpoint_ref=ref)
    assert r.status_code == 422 and r.json()["error"]["code"] == "model_profile.endpoint_not_allowed", r.text


@pytest.mark.parametrize("ref", ["ALERTE_LLM_BASE_URL", "ALERTE_LLM_AWS_BASE_URL", "ALERTE_LLM_TEAM_2_BASE_URL"])
def test_allowed_endpoint_refs_are_accepted(client, owner, ref):
    assert post(client, owner, endpoint_ref=ref).status_code == 201


def test_operator_list_extends_the_policy_and_patch_is_checked(client, owner, monkeypatch):
    assert post(client, owner, name="a", endpoint_ref="MY_TEAM_LLM").status_code == 422
    monkeypatch.setenv("ALERTE_LLM_ENDPOINT_REFS", "MY_TEAM_LLM, OTHER_LLM")
    assert post(client, owner, name="b", endpoint_ref="MY_TEAM_LLM").status_code == 201
    pid = post(client, owner, name="c").json()["id"]
    assert client.patch(f"{API}/model-profiles/{pid}", json={"endpoint_ref": "HOME"}, headers=owner).status_code == 422
    assert client.patch(f"{API}/model-profiles/{pid}", json={"endpoint_ref": "OTHER_LLM"}, headers=owner).status_code == 200


def test_runtime_refuses_a_legacy_profile_pointing_at_an_arbitrary_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", "http://127.0.0.1:9/v1")  # une variable quelconque dont la valeur ressemble à une URL
    with pytest.raises(ProviderUnavailable, match="not allowed"):
        provider_for({"provider": "openai_compat", "endpoint_ref": "HOME", "model": "m"}, Settings(_env_file=None, data_dir=tmp_path))


# --------------------------------------------------------------------------- extra / api_key_ref
def test_extra_is_a_strict_allow_list(client, owner):
    for extra, code in (({"foo": 1}, "model_profile.extra_not_allowed"), ({"headers": {"X": "y"}}, "model_profile.extra_not_allowed"),
                        ({"api_key_ref": "AWS_SECRET_ACCESS_KEY"}, "model_profile.api_key_ref_invalid"),
                        ({"api_key_ref": "ALERTE_API_KEY"}, "model_profile.api_key_ref_invalid"), ({"api_key_ref": 3}, "model_profile.api_key_ref_invalid")):
        r = post(client, owner, extra=extra)
        assert r.status_code == 422 and r.json()["error"]["code"] == code, (extra, r.text)
    ok = post(client, owner, name="ok", endpoint_ref="ALERTE_LLM_AWS_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_AWS_API_KEY", "request_body": {"reasoning_effort": "low"}})
    assert ok.status_code == 201
    assert post(client, owner, name="cas", provider="cassette", extra={"cassette": "../x"}).status_code == 422
    assert post(client, owner, name="cas2", provider="cassette", extra={"cassette": "demo_run"}).status_code == 201
    pid = ok.json()["id"]
    assert client.patch(f"{API}/model-profiles/{pid}", json={"extra": {"api_key_ref": "HOME"}}, headers=owner).status_code == 422


def test_default_api_key_is_sent_to_the_default_endpoint_only(monkeypatch, tmp_path):
    s = Settings(_env_file=None, data_dir=tmp_path, llm_api_key="DEFAULT-KEY", llm_base_url="http://127.0.0.1:1/v1", llm_model="m")
    monkeypatch.setenv("ALERTE_LLM_AWS_BASE_URL", "http://127.0.0.1:2/v1")
    monkeypatch.setenv("ALERTE_LLM_AWS_API_KEY", "AWS-KEY")
    assert provider_for({"provider": "openai_compat", "model": "m"}, s).api_key == "DEFAULT-KEY"
    assert provider_for({"provider": "openai_compat", "model": "m", "endpoint_ref": "ALERTE_LLM_BASE_URL"}, s).api_key == "DEFAULT-KEY"
    other = provider_for({"provider": "openai_compat", "model": "m", "endpoint_ref": "ALERTE_LLM_AWS_BASE_URL"}, s)
    assert other.api_key is None                                                       # jamais la clé par défaut vers un autre serveur
    keyed = provider_for({"provider": "openai_compat", "model": "m", "endpoint_ref": "ALERTE_LLM_AWS_BASE_URL",
                          "extra": {"api_key_ref": "ALERTE_LLM_AWS_API_KEY"}}, s)
    assert keyed.api_key == "AWS-KEY"
    with pytest.raises(ProviderUnavailable, match="not allowed"):
        provider_for({"provider": "openai_compat", "model": "m", "extra": {"headers": {"X": "y"}}}, s)


# --------------------------------------------------------------------------- destinations
@pytest.mark.parametrize("url", ["http://169.254.169.254/latest/meta-data", "http://169.254.1.1/v1", "http://[fe80::1]/v1", "http://[fd00:ec2::254]/v1",
                                 "http://100.100.100.200/v1", "http://metadata.google.internal/v1", "http://[::ffff:169.254.169.254]/v1",
                                 "http://user:pw@127.0.0.1:9/v1", "ftp://127.0.0.1/v1", "http:///v1", "file:///etc/passwd"])
def test_forbidden_destinations_are_refused(url):
    with pytest.raises(ProviderUnavailable):
        OpenAICompatProvider(url, "m")


@pytest.mark.parametrize("url", ["http://127.0.0.1:9/v1", "http://localhost:8000/v1", "http://10.0.0.5:8000/v1", "http://192.168.1.20/v1", "https://llm.example.org/v1"])
def test_local_and_private_destinations_stay_allowed(url, monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, port, **kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))])
    assert OpenAICompatProvider(url, "m").base_url == url


def test_dns_resolution_to_a_metadata_address_is_refused_at_construction_and_at_each_call(monkeypatch):
    answer = {"ip": "93.184.216.34"}
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, port, **kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (answer["ip"], port))])
    with pytest.raises(ProviderUnavailable, match="metadata"):
        monkeypatch.setitem(answer, "ip", "169.254.169.254")
        OpenAICompatProvider("http://evil.example/v1", "m")
    answer["ip"] = "93.184.216.34"
    called: list[int] = []
    p = OpenAICompatProvider("http://rebind.example/v1", "m", transport=httpx.MockTransport(lambda r: (called.append(1), httpx.Response(200))[1]))
    answer["ip"] = "169.254.169.254"                                 # accepté à la construction, puis le nom pointe vers les métadonnées
    with pytest.raises(ProviderUnavailable, match="metadata"):
        p.complete(MSG)
    assert called == []                                              # aucune requête n'est partie


_OK_BODY = {"choices": [{"message": {"content": "{\"ok\": true}"}}], "model": "m", "usage": {}}


def _mock_client(handler):  # noqa: ANN001, ANN202
    """Remplace la fabrique de client des fournisseurs par un client à transport simulé (aucun réseau)."""
    return lambda timeout, transport=None: httpx.Client(transport=httpx.MockTransport(handler), timeout=timeout, follow_redirects=False, trust_env=False)


def test_requests_never_follow_redirects_and_local_servers_still_work():
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_OK_BODY) if len(seen) == 1 else httpx.Response(302, headers={"location": "http://169.254.169.254/x"})

    prov = OpenAICompatProvider("http://127.0.0.1:9/v1", "m", api_key="K", transport=httpx.MockTransport(handler))
    out = prov.complete(MSG)
    assert out.text and str(seen[0].url).startswith("http://127.0.0.1:9/") and out.endpoint == "http://127.0.0.1:9/v1/chat/completions"
    with pytest.raises(ProviderUnavailable, match="redirect refused"):    # la redirection n'est JAMAIS suivie
        prov.complete(MSG)
    assert len(seen) == 2


def test_profile_test_result_has_no_url_credentials_or_key(client, owner, monkeypatch):
    monkeypatch.setenv("ALERTE_LLM_LEAKY_BASE_URL", "http://127.0.0.1:9/v1?api_key=URLKEY")
    monkeypatch.setenv("ALERTE_LLM_LEAKY_API_KEY", "SECRET-KEY-VALUE")
    pid = post(client, owner, endpoint_ref="ALERTE_LLM_LEAKY_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_LEAKY_API_KEY"}).json()["id"]
    def boom(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom http://u:p@127.0.0.1:9/v1 SECRET-KEY-VALUE")

    monkeypatch.setattr("app.agents.providers.pinned_client", _mock_client(boom))
    t = client.post(f"{API}/model-profiles/{pid}/test", headers=owner)
    assert t.status_code == 200 and t.json()["ok"] is False
    assert "SECRET-KEY-VALUE" not in t.text and "URLKEY" not in t.text and "u:p" not in t.text
    monkeypatch.setattr("app.agents.providers.pinned_client", _mock_client(lambda req: httpx.Response(200, json=_OK_BODY)))
    ok = client.post(f"{API}/model-profiles/{pid}/test", headers=owner).json()
    assert ok["ok"] is True and "URLKEY" not in json.dumps(ok) and "SECRET-KEY-VALUE" not in json.dumps(ok)


def test_profile_reads_and_agent_snapshots_never_contain_secret_values(client, owner, monkeypatch):
    monkeypatch.setenv("ALERTE_LLM_LEAKY_API_KEY", "SECRET-KEY-VALUE")
    monkeypatch.setenv("ALERTE_LLM_LEAKY_BASE_URL", "http://secret-host.internal:1234/v1")
    pid = post(client, owner, endpoint_ref="ALERTE_LLM_LEAKY_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_LEAKY_API_KEY"}).json()["id"]
    for path in (f"/model-profiles/{pid}", "/model-profiles"):
        txt = client.get(f"{API}{path}", headers=owner).text
        assert "SECRET-KEY-VALUE" not in txt and "secret-host" not in txt and "ALERTE_LLM_LEAKY_API_KEY" in txt  # le NOM seulement


# --------------------------------------------------------------------------- PATCH null
@pytest.mark.parametrize("field", ["name", "provider", "temperature", "max_tokens", "timeout_s"])
def test_patch_null_on_a_required_field_is_a_clear_422(client, owner, field):
    pid = post(client, owner).json()["id"]
    r = client.patch(f"{API}/model-profiles/{pid}", json={field: None}, headers=owner)
    assert r.status_code == 422 and r.json()["error"]["code"] == "model_profile.null_not_allowed", r.text
    assert client.get(f"{API}/model-profiles/{pid}", headers=owner).json()[field] is not None  # inchangé


def test_patch_null_on_optional_fields_is_allowed(client, owner):
    pid = post(client, owner, endpoint_ref="ALERTE_LLM_BASE_URL", extra={"request_body": {"reasoning_effort": "low"}}).json()["id"]
    r = client.patch(f"{API}/model-profiles/{pid}", json={"model": None, "endpoint_ref": None, "extra": None}, headers=owner)
    assert r.status_code == 200 and r.json()["model"] is None and r.json()["endpoint_ref"] is None and r.json()["extra"] is None
    post(client, owner, name="dup")
    assert client.patch(f"{API}/model-profiles/{pid}", json={"name": "dup"}, headers=owner).status_code == 409  # un vrai doublon reste un 409


# --------------------------------------------------------------------------- journaux
@pytest.mark.parametrize("raw,secret", [
    ("Authorization: Bearer abc.DEF-123", "abc.DEF"), ("Authorization: Basic dXNlcjpwdw==", "dXNlcjpwdw"), ("x-api-key: sk-live-999", "sk-live-999"),
    ("calling http://user:hunter2@host:8080/v1", "hunter2"), ("GET /v1?api_key=ZZZ999&x=1", "ZZZ999"), ('{"api_key": "sk-json-1", "m": 1}', "sk-json-1"),
    ("{'token': 'tok-dict-1'}", "tok-dict-1"), ('{"Authorization": "Bearer q1w2e3"}', "q1w2e3")])
def test_redaction_covers_headers_urls_and_json(raw, secret):
    assert secret not in redact(raw)
    assert redact("model qwen answered in 12 ms") == "model qwen answered in 12 ms"


def test_json_formatter_redacts_messages_and_tracebacks():
    try:
        raise RuntimeError("failed with Authorization: Bearer TRACE-SECRET at http://u:TRACE-PW@h/x")
    except RuntimeError:
        import sys
        rec = logging.LogRecord("t", logging.ERROR, __file__, 1, "request x-api-key: MSG-SECRET failed", None, sys.exc_info())
    line = JsonFormatter().format(rec)
    assert "MSG-SECRET" not in line and "TRACE-SECRET" not in line and "TRACE-PW" not in line


def test_endpoint_policy_unit():
    assert endpoints.check_profile_fields("openai_compat", "ALERTE_LLM_BASE_URL", {"api_key_ref": "ALERTE_LLM_API_KEY"}) is None
    assert endpoints.check_profile_fields("openai_compat", None, None) is None
    assert endpoints.check_profile_fields("scripted", "PATH", None)[0] == "model_profile.endpoint_not_allowed"


# --------------------------------------------------------------------------- liaison clé ↔ serveur, adresses encapsulées, journaux (compléments)
def test_default_key_never_goes_to_a_non_default_endpoint(client, owner, monkeypatch, tmp_path):
    bad = post(client, owner, name="k1", endpoint_ref="ALERTE_LLM_AWS_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_API_KEY"})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "model_profile.api_key_endpoint_mismatch", bad.text
    other = post(client, owner, name="k2", endpoint_ref="ALERTE_LLM_AWS_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_OTHER_API_KEY"})
    assert other.status_code == 422 and other.json()["error"]["code"] == "model_profile.api_key_endpoint_mismatch"
    # la clé par défaut ne va qu'au serveur par défaut, y compris quand `endpoint_ref` est ABSENT du profil… et inversement le serveur
    # par défaut (celui de l'opérateur) peut recevoir une clé nommée
    assert endpoints.key_matches_endpoint(None, "ALERTE_LLM_API_KEY") and not endpoints.key_matches_endpoint("ALERTE_LLM_AWS_BASE_URL", "ALERTE_LLM_API_KEY")
    assert endpoints.key_matches_endpoint(None, "ALERTE_LLM_AWS_API_KEY") and not endpoints.key_matches_endpoint("ALERTE_LLM_X_BASE_URL", "ALERTE_LLM_AWS_API_KEY")
    assert post(client, owner, name="k3", endpoint_ref="ALERTE_LLM_AWS_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_AWS_API_KEY"}).status_code == 201
    assert post(client, owner, name="k4", endpoint_ref="ALERTE_LLM_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_API_KEY"}).status_code == 201
    # PATCH : changer seulement le serveur d'un profil qui porte la clé par défaut est refusé
    pid = post(client, owner, name="k5", endpoint_ref="ALERTE_LLM_BASE_URL", extra={"api_key_ref": "ALERTE_LLM_API_KEY"}).json()["id"]
    r = client.patch(f"{API}/model-profiles/{pid}", json={"endpoint_ref": "ALERTE_LLM_AWS_BASE_URL"}, headers=owner)
    assert r.status_code == 422 and r.json()["error"]["code"] == "model_profile.api_key_endpoint_mismatch"
    # exécution : un profil ancien (déjà en base) qui violerait la liaison est refusé AVANT tout appel réseau
    monkeypatch.setenv("ALERTE_LLM_AWS_BASE_URL", "http://127.0.0.1:9/v1")
    with pytest.raises(ProviderUnavailable):
        provider_for({"provider": "openai_compat", "endpoint_ref": "ALERTE_LLM_AWS_BASE_URL", "model": "m",
                      "extra": {"api_key_ref": "ALERTE_LLM_API_KEY"}}, Settings(_env_file=None, data_dir=tmp_path))


@pytest.mark.parametrize("host", ["169.254.169.254", "[::ffff:169.254.169.254]", "[64:ff9b::a9fe:a9fe]", "[2002:a9fe:a9fe::]", "[::169.254.169.254]",
                                  "[fe80::1]", "[fd00:ec2::254]", "[64:ff9b:1::a9fe:a9fe]", "[64:ff9b:1:a9fe:a9:fe00::]", "100.100.100.200", "168.63.129.16", "metadata.google.internal"])
# (« 64:ff9b:1:a9fe:a9:fe00:: » : format RFC 6052 /48, IPv4 coupée en deux)
def test_metadata_addresses_are_refused_in_every_encoding(host):
    with pytest.raises(ValueError):
        endpoints.check_url(f"http://{host}/v1", resolve=False)


@pytest.mark.parametrize("host", ["127.0.0.1", "[::1]", "localhost", "10.0.0.5", "[::ffff:127.0.0.1]", "api.example.org"])
def test_local_and_ordinary_hosts_stay_allowed(host):
    endpoints.check_url(f"http://{host}:8000/v1", resolve=False)


@pytest.mark.parametrize("raw,secret", [
    ("login password=hunter2 ok", "hunter2"), ("client_secret=CS-123&x=1", "CS-123"), ("secret=SEC-1", "SEC-1"), ("GET /v1/models?key=K-777&x=1", "K-777"),
    ("api_key: AK-colon", "AK-colon"), ("api-key AK-space", "AK-space"), ("x-api-key AK-xspace", "AK-xspace"), ("access_token=AT-1 refresh_token=RT-1", "AT-1"),
    ("passwd=PW-9", "PW-9")])
def test_redaction_covers_more_secret_shapes(raw, secret):
    assert secret not in redact(raw)


@pytest.mark.parametrize("raw,secret", [("Authorization: Token TK-1", "TK-1"), ("password: PW-colon", "PW-colon"), ("token: TOK-colon", "TOK-colon"),
                                        ('"{\\"api_key\\": \\"DBL-1\\"}"', "DBL-1"), ("Cookie: session=CK-1", "CK-1")])
def test_redaction_covers_colon_digest_cookie_and_escaped_json(raw, secret):
    assert secret not in redact(raw)


@pytest.mark.parametrize("text", ["a." * 20000, "/" + "a-" * 8000, '"' + "token" * 8000, "http://" + "a:" * 8000, "api-key " * 8000, "x" * 50000])
def test_redaction_is_linear_on_hostile_input(text):
    """Un chemin de requête HOSTILE (non authentifié) passe par le filtre d'accès : pas de backtracking quadratique."""
    import time
    t0 = time.perf_counter()
    redact(text)
    assert time.perf_counter() - t0 < 0.5


def test_log_extra_fields_and_plain_format_are_redacted():
    rec = logging.LogRecord("t", logging.INFO, __file__, 1, "ok", None, None)
    rec.request_id = "rid password=EXTRA-PW"
    assert "EXTRA-PW" not in JsonFormatter().format(rec)
    plain = logging.LogRecord("t", logging.ERROR, __file__, 1, "call failed: x-api-key: PLAIN-SECRET", None, None)
    assert "PLAIN-SECRET" not in RedactingFormatter("%(levelname)s %(message)s").format(plain)
    assert redact("the api-key is missing") == "the api-key is missing"  # pas de sur-masquage du texte courant
