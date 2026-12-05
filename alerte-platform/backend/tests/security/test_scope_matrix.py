"""A9 — matrice d'accès et de périmètre (rôle × ressource × espace/exercice), vérifiée sur l'application COMPLÈTE.

1. L'inventaire des routes est tiré de l'application en marche (rôles = dépendances réelles) ; il est comparé à des listes EXPLICITES : toute
   nouvelle route non authentifiée, ou atteignable par un observateur/joueur, ou absente du document `docs/architecture/14-access-scope-matrix.md`,
   fait échouer ces tests jusqu'à décision consciente.
2. Le comportement est vérifié avec de vrais jetons (propriétaire, facilitateur libre/lié, auditeur lié, observateur lié, joueur lié, autre espace).
"""
from __future__ import annotations

import pathlib

import pytest

from tests.conftest import raw_token
from tests.security import test_isolation as _iso
from tests.security.route_inventory import inventory

w = _iso.w  # fixture : monde à deux espaces et trois exercices (réexportée pour pytest)

API = "/api/v1"
DOC = pathlib.Path(__file__).resolve().parents[3] / "docs" / "architecture" / "14-access-scope-matrix.md"

UNAUTHENTICATED = {
    ("GET", "/health"), ("GET", "/ready"), ("POST", "/workspaces"), ("GET", "/ledger/public-key"),
    ("GET", "/exercises/{exercise_id}/stream"), ("GET", "/verify/reform/{sha256}"), ("GET", "/{full_path:path}"),
}
# routes atteignables par un observateur ou un joueur (jeton lié à UN exercice) : liste fermée
OBSERVER_OR_PLAYER = {
    ("GET", "/auth/me"), ("GET", "/countries"), ("GET", "/countries/{country_id}"), ("GET", "/institutions"),
    ("GET", "/institutions/{institution_id}"), ("GET", "/workspaces/current"), ("GET", "/exercises"), ("GET", "/exercises/{exercise_id}"),
    ("GET", "/exercises/{exercise_id}/board"), ("GET", "/exercises/{exercise_id}/decisions"), ("GET", "/exercises/{exercise_id}/inbox"),
    ("GET", "/exercises/{exercise_id}/ledger"), ("GET", "/exercises/{exercise_id}/public-alerts"), ("POST", "/exercises/{exercise_id}/stream-token"),
    ("GET", "/gaps"), ("GET", "/gaps/compare"), ("GET", "/gaps/{gap_id}"),
    ("GET", "/seats/me"), ("GET", "/seats/me/task"), ("POST", "/seats/me/ask-legal"), ("POST", "/seats/me/decision"),
    ("POST", "/seats/me/post"), ("POST", "/seats/me/search"),
}
# POST qui LISENT seulement (le corps porte une requête) : ouverts à l'auditeur ou à tous les rôles liés
READ_ONLY_POSTS = {("POST", "/exercises/{exercise_id}/stream-token"), ("POST", "/knowledge-bases/{kb_id}/search")}
OWNER_ONLY = {("PATCH", "/workspaces/current"), ("GET", "/tokens")}


@pytest.fixture
def inv(app, w):  # noqa: ANN001, ANN201  (`w` démarre l'application : routes montées)
    return inventory(app)


def test_the_inventory_is_complete(inv):
    assert len(inv) > 150 and ("GET", "/exercises/{exercise_id}/stream") in inv and ("POST", "/knowledge-bases/{kb_id}/search") in inv


def test_openapi_and_inventory_agree(app, inv):
    """Chaque route documentée par OpenAPI figure dans l'inventaire (aucune route cachée à l'introspection)."""
    spec = {(m.upper(), p.removeprefix("/api/v1")) for p, ops in app.openapi()["paths"].items() for m in ops}
    assert spec <= set(inv), sorted(spec - set(inv))


def test_unauthenticated_routes_are_exactly_the_documented_ones(inv):
    assert {k for k, v in inv.items() if v is None} == UNAUTHENTICATED


def test_routes_reachable_by_observer_or_player_are_exactly_the_documented_ones(inv):
    assert {k for k, v in inv.items() if v and ({"observer", "player"} & set(v))} == OBSERVER_OR_PLAYER


def test_owner_only_routes_and_staff_floor(inv):
    assert {k for k, v in inv.items() if v == ("owner",)} == OWNER_ONLY
    for (m, p), roles in inv.items():
        if roles and m in ("POST", "PUT", "PATCH", "DELETE") and not p.startswith("/seats/me") and (m, p) not in READ_ONLY_POSTS:
            assert not ({"observer", "player", "auditor"} & set(roles)), (m, p, roles)     # une écriture n'est jamais ouverte à ces rôles


def test_every_route_is_documented_in_the_scope_matrix(inv):
    text = DOC.read_text(encoding="utf-8")
    missing = [f"{m} {p}" for (m, p) in inv if p != "/{full_path:path}" and f"`{m} {p}`" not in text]
    assert not missing, f"add these routes to {DOC.name}: {missing}"


# --------------------------------------------------------------------------- comportement avec de vrais jetons
@pytest.fixture
def res(w):  # noqa: ANN001, ANN201
    c, o = w.client, w.owner
    ids = {}
    ids["scenario"] = c.post(f"{API}/scenarios", json={"code": "S1", "title": "T"}, headers=o).json()["id"]
    ids["kb"] = c.post(f"{API}/knowledge-bases", json={"name": "Kbase", "code": "CM-99"}, headers=o).json()["id"]
    ids["country"] = c.post(f"{API}/countries", json={"name": "C", "notes": "NOTE-SECRET"}, headers=o).json()["id"]
    ids["institution"] = c.post(f"{API}/institutions", json={"code": "I1", "name": "N", "description": "DESC-SECRET"}, headers=o).json()["id"]
    w.ids = ids
    w.player1 = raw_token(c.app, "player", exercise_id=w.a1)
    return w


def _status(world, token, method: str, path: str) -> int:  # noqa: ANN001
    return world.client.request(method, API + path, headers=token, json={} if method == "PATCH" else None).status_code


def test_role_by_resource_matrix(res):
    w = res
    roles = {"owner": w.owner, "fac": w.fac, "fac1": w.fac1, "aud1": w.aud1, "obs1": w.obs1, "player1": w.player1}
    i = w.ids
    expected = {  # (méthode, chemin) -> statut par jeton ; l'ordre : owner, fac, fac1, aud1, obs1, player1
        ("GET", "/scenarios"): (200, 200, 200, 200, 403, 403), ("GET", f"/scenarios/{i['scenario']}"): (200, 200, 200, 200, 403, 403),
        ("GET", "/knowledge-bases"): (200, 200, 200, 200, 403, 403), ("GET", f"/knowledge-bases/{i['kb']}"): (200, 200, 200, 200, 403, 403),
        ("GET", "/mandates"): (200, 200, 200, 200, 403, 403), ("GET", "/international-references"): (200, 200, 200, 200, 403, 403),
        ("GET", "/agents"): (200, 200, 200, 200, 403, 403), ("GET", "/model-profiles"): (200, 200, 200, 200, 403, 403),
        ("GET", "/reports"): (200, 200, 200, 200, 403, 403), ("GET", "/fault-modes"): (200, 200, 200, 200, 403, 403),
        ("GET", "/countries"): (200, 200, 200, 200, 200, 200), ("GET", f"/countries/{i['country']}"): (200, 200, 200, 200, 200, 200),
        ("GET", "/institutions"): (200, 200, 200, 200, 200, 200), ("GET", f"/institutions/{i['institution']}"): (200, 200, 200, 200, 200, 200),
        ("PATCH", f"/scenarios/{i['scenario']}"): (200, 200, 200, 403, 403, 403), ("PATCH", f"/knowledge-bases/{i['kb']}"): (200, 200, 200, 403, 403, 403),
        ("PATCH", f"/countries/{i['country']}"): (200, 200, 200, 403, 403, 403), ("PATCH", f"/institutions/{i['institution']}"): (200, 200, 200, 403, 403, 403),
        ("GET", f"/exercises/{w.a1}"): (200, 200, 200, 200, 200, 200), ("GET", f"/exercises/{w.a2}"): (200, 200, 403, 403, 403, 403),
        ("GET", f"/exercises/{w.a2}/ledger"): (200, 200, 403, 403, 403, 403), ("GET", f"/exercises/{w.a2}/board"): (200, 200, 403, 403, 403, 403),
        ("GET", f"/exercises/{w.a2}/decisions"): (200, 200, 403, 403, 403, 403),
        ("GET", "/tokens"): (200, 403, 403, 403, 403, 403),
    }
    bad = []
    for (m, p), want in expected.items():
        got = tuple(_status(w, h, m, p) for h in roles.values())
        if got != want:
            bad.append((m, p, want, got))
    assert not bad, bad


def test_other_workspace_always_sees_404_for_by_id_access_and_empty_lists(res):
    w, i = res, res.ids
    for p in (f"/scenarios/{i['scenario']}", f"/knowledge-bases/{i['kb']}", f"/countries/{i['country']}", f"/institutions/{i['institution']}",
              f"/exercises/{w.a1}", f"/gaps/{w.g1}"):
        assert _status(w, w.other_owner, "GET", p) == 404, p
    for p in ("/scenarios", "/knowledge-bases", "/countries", "/institutions"):
        assert w.client.get(API + p, headers=w.other_owner).json() in ([], {"items": []}) or not any(
            i[k] in w.client.get(API + p, headers=w.other_owner).text for k in i), p


def test_observer_and_player_never_see_withheld_free_text_of_countries_and_institutions(res):
    w, i = res, res.ids
    for h in (w.obs1, w.player1):
        for p in (f"/countries/{i['country']}", f"/institutions/{i['institution']}", "/countries", "/institutions"):
            t = w.client.get(API + p, headers=h).text
            assert "NOTE-SECRET" not in t and "DESC-SECRET" not in t, p
    assert "NOTE-SECRET" in w.client.get(f"{API}/countries/{i['country']}", headers=w.owner).text          # le personnel voit tout


def test_unbound_observer_and_player_tokens_are_inert_everywhere(res):
    w = res
    for role in ("observer", "player"):
        t = raw_token(w.client.app, role, exercise_id=None)
        for p in ("/auth/me", "/countries", "/institutions", "/exercises", "/workspaces/current", "/gaps"):
            assert _status(w, t, "GET", p) == 403, (role, p)
