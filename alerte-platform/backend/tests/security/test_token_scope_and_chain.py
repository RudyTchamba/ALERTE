# ruff: noqa: F811
"""A1 — jetons observateur/joueur toujours LIÉS à un exercice ; A2 — filiation et révocation parent → enfants.

Application COMPLÈTE, garde d'exercice RÉEL, bases temporaires, jetons synthétiques. Les anciens jetons non liés sont simulés en
insérant directement une ligne `access_token` (comme le ferait une base antérieure) : ils restent en base mais sont inertes.
"""
from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import update

from app.core.db import session_scope, utcnow
from app.core.ids import new_id
from app.simulation import sse
from app.workspaces import service as ws_service
from app.workspaces.models import AccessToken
from tests.conftest import auth
from tests.security.test_isolation import w  # noqa: F401 (fixture)

API = "/api/v1"


def mint(w, role, headers=None, **kw):  # noqa: ANN001, ANN201
    r = w.client.post(f"{API}/tokens", json={"role": role, **kw}, headers=headers or w.owner)
    return r


def legacy_unbound(w, role):  # noqa: ANN001, ANN201
    """Un jeton SANS exercice tel qu'en créaient les versions antérieures (inséré directement en base)."""
    plain, h = ws_service.generate_token(role[:3])
    with session_scope(w.ctx.session_factory) as s:
        s.add(AccessToken(workspace_id=w.ws, role=role, label="legacy", token_hash=h))
    return auth(plain)


# --------------------------------------------------------------------------- A1
@pytest.mark.parametrize("role", ["observer", "player"])
def test_observer_and_player_tokens_cannot_be_created_without_an_exercise(w, role):
    r = mint(w, role)
    assert r.status_code == 422 and r.json()["error"]["code"] == "token.exercise_required"
    assert mint(w, role, exercise_id=w.a1).status_code == 201


@pytest.mark.parametrize("role", ["observer", "player"])
def test_legacy_unbound_token_is_inert_everywhere_but_not_deleted(w, role):
    h = legacy_unbound(w, role)
    probes = [("get", "/auth/me"), ("get", "/workspaces/current"), ("get", "/countries"), ("get", "/exercises"), ("get", f"/exercises/{w.a1}"),
              ("get", f"/exercises/{w.a1}/ledger"), ("get", f"/exercises/{w.a1}/public-alerts"), ("get", f"/exercises/{w.a1}/decisions"),
              ("post", f"/exercises/{w.a1}/stream-token"), ("get", "/gaps"), ("get", f"/gaps/{w.g1}"), ("get", f"/gaps/compare?a={w.a1}&b={w.a2}")]
    for method, path in probes:
        r = getattr(w.client, method)(f"{API}{path}", headers=h)
        assert r.status_code == 403 and r.json()["error"]["code"] == "token.exercise_required", (path, r.status_code, r.text[:200])
    with session_scope(w.ctx.session_factory) as s:   # la ligne existe toujours (aucune suppression)
        assert s.query(AccessToken).filter(AccessToken.label == "legacy", AccessToken.role == role).count() == 1


def test_bound_observer_reads_only_its_exercise_and_unbound_staff_roles_are_unchanged(w):
    obs = auth(mint(w, "observer", exercise_id=w.a1).json()["token"])
    assert w.client.get(f"{API}/gaps/{w.g1}", headers=obs).status_code == 200
    assert w.client.get(f"{API}/gaps/{w.g2}", headers=obs).status_code == 403
    assert [e["id"] for e in w.client.get(f"{API}/exercises", headers=obs).json()] == [w.a1]
    assert w.client.get(f"{API}/exercises/{w.a2}", headers=obs).status_code == 403
    assert w.client.get(f"{API}/gaps", headers=w.fac).status_code == 200          # facilitateur d'espace : inchangé
    assert w.client.get(f"{API}/exercises", headers=w.owner).status_code == 200


def test_cross_exercise_and_resource_without_exercise_stay_forbidden(w):
    obs = auth(mint(w, "observer", exercise_id=w.a1).json()["token"])
    assert w.client.get(f"{API}/exercises/{w.a2}/ledger", headers=obs).status_code == 403
    assert w.client.get(f"{API}/exercises/{w.b1}/ledger", headers=obs).status_code == 404 or \
        w.client.get(f"{API}/exercises/{w.b1}/ledger", headers=obs).status_code == 403
    assert w.client.get(f"{API}/report-versions/{w.vimp}", headers=obs).status_code == 403


def test_qr_flow_creates_a_bound_short_lived_observer_that_works(w):
    """Parcours du QR (PublicAlertPanel) : jeton observateur lié, 12 h, qui lit les alertes publiques de SON exercice seulement."""
    r = mint(w, "observer", label="QR public", exercise_id=w.a1, expires_in_hours=12)
    assert r.status_code == 201
    info = r.json()["info"]
    assert info["exercise_id"] == w.a1 and info["role"] == "observer"
    exp = dt.datetime.fromisoformat(info["expires_at"].replace("Z", "+00:00"))
    exp = exp if exp.tzinfo else exp.replace(tzinfo=dt.UTC)
    assert exp - utcnow() <= dt.timedelta(hours=12, seconds=5)
    qr = auth(r.json()["token"])
    assert w.client.get(f"{API}/exercises/{w.a1}/public-alerts", headers=qr).status_code == 200
    assert w.client.get(f"{API}/exercises/{w.a2}/public-alerts", headers=qr).status_code == 403
    assert w.client.get(f"{API}/scenarios", headers=qr).status_code == 403
    assert w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.a1}, headers=qr).status_code == 403


# --------------------------------------------------------------------------- A2
def test_revoking_a_parent_kills_every_descendant_immediately(w):
    f1 = mint(w, "facilitator", exercise_id=w.a1).json()
    h1 = auth(f1["token"])
    f2 = mint(w, "facilitator", headers=h1).json()                      # petit-enfant (hérite de l'exercice)
    h2 = auth(f2["token"])
    obs = mint(w, "observer", headers=h2).json()                        # arrière-petit-enfant
    ho = auth(obs["token"])
    assert all(w.client.get(f"{API}/gaps", headers=h).status_code == 200 for h in (h1, h2, ho))
    assert w.client.delete(f"{API}/tokens/{f1['info']['id']}", headers=w.owner).status_code == 204
    for h in (h1, h2, ho):
        assert w.client.get(f"{API}/gaps", headers=h).status_code == 401
    assert w.client.delete(f"{API}/tokens/{f1['info']['id']}", headers=w.owner).status_code == 204   # révocation répétée : sans effet


def test_expired_parent_blocks_its_children_even_if_the_child_row_is_not_expired(w):
    f1 = mint(w, "facilitator", exercise_id=w.a1).json()
    child = mint(w, "observer", headers=auth(f1["token"])).json()
    assert w.client.get(f"{API}/gaps", headers=auth(child["token"])).status_code == 200
    with session_scope(w.ctx.session_factory) as s:
        s.execute(update(AccessToken).where(AccessToken.id == f1["info"]["id"]).values(expires_at=utcnow() - dt.timedelta(minutes=1)))
    assert w.client.get(f"{API}/gaps", headers=auth(child["token"])).status_code == 401


def test_child_own_expiry_and_cap_by_parent(w):
    f1 = mint(w, "facilitator", exercise_id=w.a1, expires_in_hours=2).json()
    kid = mint(w, "observer", headers=auth(f1["token"]), expires_in_hours=500).json()
    a = dt.datetime.fromisoformat(kid["info"]["expires_at"].replace("Z", "+00:00"))
    b = dt.datetime.fromisoformat(f1["info"]["expires_at"].replace("Z", "+00:00"))
    assert abs((a - b).total_seconds()) < 2     # plafonné par le parent
    with session_scope(w.ctx.session_factory) as s:
        s.execute(update(AccessToken).where(AccessToken.id == kid["info"]["id"]).values(expires_at=utcnow() - dt.timedelta(minutes=1)))
    assert w.client.get(f"{API}/gaps", headers=auth(kid["token"])).status_code == 401
    assert w.client.get(f"{API}/gaps", headers=auth(f1["token"])).status_code == 200    # le parent n'est pas touché


def test_legacy_token_without_a_known_parent_is_unchanged(w):
    plain, h = ws_service.generate_token("fac")
    with session_scope(w.ctx.session_factory) as s:
        s.add(AccessToken(workspace_id=w.ws, role="facilitator", label="legacy", token_hash=h))   # parent_token_id NULL
    assert w.client.get(f"{API}/gaps", headers=auth(plain)).status_code == 200


def test_orphan_or_cyclic_chain_is_dead_fail_closed(w):
    plain, h = ws_service.generate_token("fac")
    with session_scope(w.ctx.session_factory) as s:
        s.add(AccessToken(workspace_id=w.ws, role="facilitator", label="orphan", token_hash=h, parent_token_id=new_id()))
    assert w.client.get(f"{API}/gaps", headers=auth(plain)).status_code == 401
    a, b = new_id(), new_id()
    pa, ha = ws_service.generate_token("fac")
    pb, hb = ws_service.generate_token("fac")
    with session_scope(w.ctx.session_factory) as s:
        s.add(AccessToken(id=a, workspace_id=w.ws, role="facilitator", token_hash=ha, parent_token_id=b))
        s.add(AccessToken(id=b, workspace_id=w.ws, role="facilitator", token_hash=hb, parent_token_id=a))
    assert w.client.get(f"{API}/gaps", headers=auth(pa)).status_code == 401


def test_child_can_never_widen_the_parent_permissions(w):
    f1 = auth(mint(w, "facilitator", exercise_id=w.a1).json()["token"])
    for role in ("owner", "auditor"):
        r = mint(w, role, headers=f1)
        assert r.status_code == 403, role
    assert mint(w, "player", headers=f1).status_code == 201
    kid = auth(mint(w, "observer", headers=f1).json()["token"])
    assert mint(w, "observer", headers=kid).status_code == 403                  # un observateur ne délègue rien
    assert w.client.get(f"{API}/exercises/{w.a2}/ledger", headers=f1).status_code == 403   # et reste lié à SON exercice


def test_owner_tokens_are_roots_and_an_ancestor_cannot_be_revoked_by_its_branch(w):
    o2 = mint(w, "owner").json()
    ho2 = auth(o2["token"])
    first_owner = next(t["id"] for t in w.client.get(f"{API}/tokens", headers=w.owner).json() if t["role"] == "owner" and t["id"] != o2["info"]["id"])
    assert w.client.delete(f"{API}/tokens/{first_owner}", headers=ho2).status_code == 204    # rotation : le nouvel owner survit
    assert w.client.get(f"{API}/workspaces/current", headers=ho2).status_code == 200
    fac = mint(w, "facilitator", headers=ho2, exercise_id=w.a1).json()
    hf = auth(fac["token"])
    kid = mint(w, "player", headers=hf).json()
    r = w.client.delete(f"{API}/tokens/{fac['info']['id']}", headers=auth(kid["token"]))
    assert r.status_code in (403, 409)      # un descendant ne révoque jamais son ascendant
    # un facilitateur ne peut pas révoquer son propre parent
    f_parent = mint(w, "facilitator", headers=ho2, exercise_id=w.a1).json()
    f_child = mint(w, "facilitator", headers=auth(f_parent["token"])).json()
    r2 = w.client.delete(f"{API}/tokens/{f_parent['info']['id']}", headers=auth(f_child["token"]))
    assert r2.status_code == 409 and r2.json()["error"]["code"] == "token.revokes_own_ancestor"


def test_chain_depth_is_bounded_at_creation(w):
    h, last = w.owner, None
    made = 0
    for _ in range(ws_service.MAX_TOKEN_DEPTH + 2):
        r = mint(w, "facilitator", headers=h, exercise_id=w.a1) if last is None else mint(w, "facilitator", headers=h)
        if r.status_code != 201:
            assert r.status_code == 422 and r.json()["error"]["code"] == "token.chain_too_deep"
            break
        made += 1
        last = r.json()
        h = auth(last["token"])
    else:
        pytest.fail("la profondeur n'est pas bornée")
    assert 1 < made <= ws_service.MAX_TOKEN_DEPTH


def test_unknown_token_id_is_not_live_but_cli_dash_is(w):
    with session_scope(w.ctx.session_factory) as s:
        assert ws_service.token_is_live(s, "-") is True
        assert ws_service.token_is_live(s, new_id()) is False


def test_open_stream_closes_when_the_parent_is_revoked(w, monkeypatch):
    from app.core.auth import Principal
    monkeypatch.setattr(sse, "POLL_INTERVAL", 0.01)
    monkeypatch.setattr(sse, "HEARTBEAT_INTERVAL", 0.02)
    f1 = mint(w, "facilitator", exercise_id=w.a1).json()
    kid = mint(w, "observer", headers=auth(f1["token"])).json()
    p = Principal(workspace_id=w.ws, role="observer", token_id=kid["info"]["id"], exercise_id=w.a1)
    gen = sse.event_stream(w.ctx, p, w.a1, 0)
    assert next(gen) == "retry: 3000\n\n"
    assert w.client.delete(f"{API}/tokens/{f1['info']['id']}", headers=w.owner).status_code == 204
    with pytest.raises(StopIteration):
        next(gen)
