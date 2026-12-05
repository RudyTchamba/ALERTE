"""Volet A — isolation par exercice et par rôle, via l'application COMPLÈTE et le garde RÉEL (`simulation.exercise_guard`).

Les tests de `tests/gaps` et `tests/evaluation` remplacent le garde par un stub : ils ne peuvent pas prouver l'isolation.
Ici rien n'est remplacé : un jeton lié à l'exercice A1 ne doit rien lire ni écrire sur A2, ni sur un objet sans exercice.
"""
from __future__ import annotations

import pytest
from sqlalchemy import select

from app.audit.events import EventType, Visibility
from app.audit.router import allowed_visibilities
from app.core.auth import Principal
from app.core.db import session_scope
from app.core.errors import Forbidden
from app.core.ids import new_id
from app.gaps.models import Gap, ImprovementAction
from app.reports.models import Report, ReportVersion
from app.simulation.models import Exercise
from tests.conftest import auth, raw_token

API = "/api/v1"


def _exercise(s, ws: str, code: str) -> str:
    ex = Exercise(workspace_id=ws, scenario_id=new_id(), code=code, title=code)
    s.add(ex)
    s.flush()
    return ex.id


def _gap(s, ws: str, ex: str, key: str, *, status: str = "confirmed", basis: str = "documented") -> str:
    g = Gap(workspace_id=ws, exercise_id=ex, group_key=key, fingerprint=key.ljust(64, "0"), code="G1", category="c", title=key,
            evidence_basis=basis, confidence="high", severity=2, auto_severity=2, validation_status=status, origin="rule")
    s.add(g)
    s.flush()
    return g.id


def _report(s, ws: str, ex: str | None, kind: str = "generated", conf: str = "internal") -> tuple[str, str]:
    r = Report(workspace_id=ws, exercise_id=ex, kind=kind, title="R", confidentiality=conf)
    s.add(r)
    s.flush()
    v = ReportVersion(workspace_id=ws, report_id=r.id, version_no=1, status="draft", content={"cover": {}}, content_sha256="0" * 64,
                      generator_version="x")
    s.add(v)
    s.flush()
    return r.id, v.id


class World:
    pass


def _routes_with(app, *keys: str) -> set[tuple[str, str]]:  # noqa: ANN001
    """Routes (méthode, chemin) dont le chemin contient l'un des paramètres, d'après le schéma OpenAPI de l'application."""
    out = set()
    for path, ops in app.openapi()["paths"].items():
        if any(k in path for k in keys):
            out |= {(m.upper(), path.removeprefix("/api/v1")) for m in ops}
    return out


@pytest.fixture
def w(client, app, owner) -> World:
    ctx = app.state.ctx
    w = World()
    w.client, w.ctx, w.owner = client, ctx, owner
    w.ws = client.get(f"{API}/workspaces/current", headers=owner).json()["id"]
    other_owner = auth(client.post(f"{API}/workspaces", json={"name": "B"}, headers=owner).json()["owner_token"])
    w.other_owner = other_owner
    w.other_ws = client.get(f"{API}/workspaces/current", headers=other_owner).json()["id"]
    with session_scope(ctx.session_factory) as s:
        w.a1, w.a2 = _exercise(s, w.ws, "A1"), _exercise(s, w.ws, "A2")
        w.b1 = _exercise(s, w.other_ws, "B1")
        w.g1 = _gap(s, w.ws, w.a1, "g1")
        w.g1_hyp = _gap(s, w.ws, w.a1, "g1h", status="proposed", basis="hypothesis")
        w.g2 = _gap(s, w.ws, w.a2, "g2")
        w.gb = _gap(s, w.other_ws, w.b1, "gb")
        s.add(ImprovementAction(workspace_id=w.ws, gap_id=w.g2, description="act2"))
        s.add(ImprovementAction(workspace_id=w.ws, gap_id=w.g1, description="act1"))
        s.flush()
        w.act1 = s.scalar(select(ImprovementAction.id).where(ImprovementAction.gap_id == w.g1))
        w.act2 = s.scalar(select(ImprovementAction.id).where(ImprovementAction.gap_id == w.g2))
        w.r1, w.v1 = _report(s, w.ws, w.a1)
        w.r2, w.v2 = _report(s, w.ws, w.a2)
        w.rimp, w.vimp = _report(s, w.ws, None, kind="imported")

    def tok(role: str, **kw) -> dict:
        r = client.post(f"{API}/tokens", json={"role": role, **kw}, headers=owner)
        assert r.status_code == 201, r.text
        return auth(r.json()["token"])

    w.tok = tok
    w.fac1 = tok("facilitator", exercise_id=w.a1)       # facilitateur lié à A1
    w.aud1 = tok("auditor", exercise_id=w.a1)
    w.obs1 = tok("observer", exercise_id=w.a1)
    w.fac = tok("facilitator")                            # facilitateur d'espace (non lié)
    return w


# --------------------------------------------------------------------------- gaps : par id
def _by_id_calls(w: World) -> list[tuple[str, str, dict | None]]:
    """(méthode, chemin, corps) de CHAQUE route de lacune par id, visant des objets de l'exercice A2."""
    return [
        ("GET", f"/gaps/{w.g2}", None),
        ("POST", f"/gaps/{w.g2}/reviews", {"action": "comment", "comment": "x"}),
        ("PATCH", f"/gaps/{w.g2}", {"severity": 3, "reason": "x"}),
        ("POST", f"/gaps/{w.g2}/references", {"reference_id": new_id()}),
        ("GET", f"/gaps/{w.g2}/reference-suggestions", None),
        ("GET", f"/gaps/{w.g2}/improvement-actions", None),
        ("POST", f"/gaps/{w.g2}/improvement-actions", {"description": "x"}),
        ("PATCH", f"/improvement-actions/{w.act2}", {"description": "pirate"}),
        ("POST", f"/gaps/{w.g2}/reform-drafts", None),
        ("GET", f"/gaps/{w.g2}/reform-drafts", None),
    ]


def test_every_by_id_gap_route_is_covered_by_the_matrix(app, w):  # `w` : démarre l'application (routes montées)
    """Garde-fou : une NOUVELLE route de lacune par id doit être ajoutée à la matrice, sinon ce test échoue."""
    expected = {("GET", "/gaps/{gap_id}"), ("POST", "/gaps/{gap_id}/reviews"), ("PATCH", "/gaps/{gap_id}"),
                ("POST", "/gaps/{gap_id}/references"), ("GET", "/gaps/{gap_id}/reference-suggestions"),
                ("GET", "/gaps/{gap_id}/improvement-actions"), ("POST", "/gaps/{gap_id}/improvement-actions"),
                ("PATCH", "/improvement-actions/{action_id}"), ("POST", "/gaps/{gap_id}/reform-drafts"),
                ("GET", "/gaps/{gap_id}/reform-drafts"), ("PATCH", "/gap-references/{ref_id}")}
    found = {r for r in _routes_with(app, "{gap_id}", "{action_id}", "{ref_id}") if not r[1].startswith("/actions/")}  # /actions : mandats
    assert found == expected


def test_bound_facilitator_cannot_touch_another_exercise_gap_on_any_by_id_route(w):
    for method, path, body in _by_id_calls(w):
        r = w.client.request(method, f"{API}{path}", json=body, headers=w.fac1)
        assert r.status_code == 403, (method, path, r.status_code, r.text)
        assert r.json()["error"]["code"] == "workspace.forbidden"


def test_bound_facilitator_link_patch_is_refused_across_exercises(w):
    """`PATCH /gap-references/{id}` : le lien appartient à une lacune de A2."""
    from app.gaps.models import GapReference, InternationalReference
    with session_scope(w.ctx.session_factory) as s:
        ref = InternationalReference(workspace_id=w.ws, jurisdiction="EU", instrument="i")
        s.add(ref)
        s.flush()
        link = GapReference(gap_id=w.g2, reference_id=ref.id)
        s.add(link)
        s.flush()
        lid = link.id
    r = w.client.patch(f"{API}/gap-references/{lid}", json={"fit_note": "pirate"}, headers=w.fac1)
    assert r.status_code == 403
    assert w.client.patch(f"{API}/gap-references/{lid}", json={"fit_note": "ok"}, headers=w.fac).status_code == 200


def test_bound_tokens_read_their_own_exercise(w):
    assert w.client.get(f"{API}/gaps/{w.g1}", headers=w.fac1).status_code == 200
    assert w.client.get(f"{API}/gaps/{w.g1}", headers=w.aud1).status_code == 200
    assert w.client.get(f"{API}/gaps/{w.g1}/improvement-actions", headers=w.fac1).status_code == 200
    assert w.client.get(f"{API}/gaps/{w.g2}", headers=w.fac).status_code == 200  # non lié : l'espace est la frontière


def test_read_roles_are_also_isolated_on_get_by_id(w):
    for h in (w.aud1, w.obs1):
        assert w.client.get(f"{API}/gaps/{w.g2}", headers=h).status_code == 403
        assert w.client.get(f"{API}/gaps/{w.g2}/improvement-actions", headers=h).status_code == 403
        assert w.client.get(f"{API}/gaps/{w.g2}/reference-suggestions", headers=h).status_code == 403


def test_other_workspace_gap_is_not_found_for_everybody(w):
    for h in (w.fac, w.fac1, w.owner):
        assert w.client.get(f"{API}/gaps/{w.gb}", headers=h).status_code == 404
        assert w.client.patch(f"{API}/gaps/{w.gb}", json={"severity": 1, "reason": "x"}, headers=h).status_code == 404
    assert w.client.get(f"{API}/gaps/{new_id()}", headers=w.fac1).status_code == 404


def test_observer_role_is_applied_on_improvements_and_suggestions(w):
    """Ces deux routes lisaient la lacune avec le rôle `owner` par défaut : une hypothèse (non publique) fuyait."""
    assert w.client.get(f"{API}/gaps/{w.g1_hyp}", headers=w.obs1).status_code == 404          # hypothèse : jamais publique
    for path in (f"/gaps/{w.g1_hyp}/improvement-actions", f"/gaps/{w.g1_hyp}/reference-suggestions"):
        assert w.client.get(f"{API}{path}", headers=w.obs1).status_code == 403, path          # route interne : refusée à l'observateur
    for path in (f"/gaps/{w.g1_hyp}/improvement-actions", f"/gaps/{w.g1_hyp}/reference-suggestions", f"/gaps/{w.g1_hyp}"):
        assert w.client.get(f"{API}{path}", headers=w.aud1).status_code == 200, path


def test_list_is_forced_to_the_bound_exercise(w):
    ids = {g["id"] for g in w.client.get(f"{API}/gaps", headers=w.fac1).json()}
    assert w.g1 in ids and w.g2 not in ids
    assert w.client.get(f"{API}/gaps", params={"exercise": w.a1}, headers=w.fac1).status_code == 200
    assert w.client.get(f"{API}/gaps", params={"exercise": w.a2}, headers=w.fac1).status_code == 403
    assert w.client.get(f"{API}/gaps", params={"exercise": w.a2}, headers=w.obs1).status_code == 403
    both = {g["id"] for g in w.client.get(f"{API}/gaps", headers=w.fac).json()}
    assert {w.g1, w.g2} <= both and w.gb not in both
    # observateur lié : jamais l'hypothèse, jamais A2
    assert {g["id"] for g in w.client.get(f"{API}/gaps", headers=w.obs1).json()} == {w.g1}


def test_compare_and_detect_are_guarded(w):
    assert w.client.get(f"{API}/gaps/compare", params={"a": w.a1, "b": w.a2}, headers=w.fac1).status_code == 403
    assert w.client.get(f"{API}/gaps/compare", params={"a": w.a1, "b": w.a2}, headers=w.fac).status_code == 200
    assert w.client.post(f"{API}/exercises/{w.a2}/detect-gaps", headers=w.fac1).status_code == 403
    assert w.client.post(f"{API}/exercises/{w.b1}/detect-gaps", headers=w.fac).status_code == 404


def test_gap_guard_is_fail_closed_when_the_guard_service_is_missing(w):
    w.ctx.services.pop("exercise_guard")
    # un jeton lié à A1 est refusé par le contrôle de principal, SANS service de garde
    assert w.client.get(f"{API}/gaps/compare", params={"a": w.a1, "b": w.a2}, headers=w.fac1).status_code == 403
    # un jeton non lié : erreur de configuration (jamais un accès ouvert silencieux)
    with pytest.raises(RuntimeError, match="exercise_guard"):
        w.client.get(f"{API}/gaps/compare", params={"a": w.a1, "b": w.a2}, headers=w.fac)
    # les routes par id d'un jeton lié restent isolées sans service
    assert w.client.get(f"{API}/gaps/{w.g2}", headers=w.fac1).status_code == 403


# --------------------------------------------------------------------------- rapports
def test_reports_list_and_by_id_routes_are_isolated(w):
    assert [r["id"] for r in w.client.get(f"{API}/reports", headers=w.fac1).json()] == [w.r1]
    assert {r["id"] for r in w.client.get(f"{API}/reports", headers=w.fac).json()} == {w.r1, w.r2, w.rimp}
    for rid, vid in ((w.r2, w.v2), (w.rimp, w.vimp)):
        for method, path, body in (
            ("GET", f"/reports/{rid}", None), ("GET", f"/reports/{rid}/document", None),
            ("GET", f"/reports/{rid}/compare?a=1&b=1", None), ("GET", f"/reports/{rid}/findings", None),
            ("POST", f"/reports/{rid}/findings", {"title": "x"}), ("GET", f"/reports/{rid}/links", None),
            ("GET", f"/report-versions/{vid}", None), ("PUT", f"/report-versions/{vid}/content", {"content": {"a": 1}}),
            ("POST", f"/report-versions/{vid}/publish", None), ("GET", f"/report-versions/{vid}/artifacts/json", None),
        ):
            for h in (w.fac1, w.aud1):
                if h is w.aud1 and method in ("POST", "PUT"):
                    continue  # rôle insuffisant (403 aussi) : couvert par la matrice de rôles
                r = w.client.request(method, f"{API}{path}", json=body, headers=h)
                assert r.status_code == 403, (method, path, r.status_code, r.text)
    assert w.client.get(f"{API}/reports/{w.r1}", headers=w.fac1).status_code == 200
    assert w.client.get(f"{API}/report-versions/{w.v1}", headers=w.aud1).status_code == 200


def test_every_report_route_with_an_id_is_covered(app, w):
    expected = {("GET", "/reports/{report_id}"), ("GET", "/reports/{report_id}/document"), ("GET", "/reports/{report_id}/compare"),
                ("POST", "/reports/{report_id}/findings"), ("GET", "/reports/{report_id}/findings"),
                ("GET", "/reports/{report_id}/links"), ("POST", "/imported-findings/{finding_id}/links"),
                ("GET", "/report-versions/{version_id}"), ("PUT", "/report-versions/{version_id}/content"),
                ("POST", "/report-versions/{version_id}/publish"), ("GET", "/report-versions/{version_id}/artifacts/{fmt}")}
    assert _routes_with(app, "{report_id}", "{version_id}", "{finding_id}") == expected


def test_bound_token_cannot_link_a_finding_of_another_report_or_create_exercise_less_reports(w):
    with session_scope(w.ctx.session_factory) as s:
        from app.reports.models import ImportedFinding
        f = ImportedFinding(workspace_id=w.ws, report_id=w.rimp, title="f", body="")
        s.add(f)
        s.flush()
        fid = f.id
    r = w.client.post(f"{API}/imported-findings/{fid}/links", json={"gap_id": w.g1, "exercise_id": w.a1, "relation": "newly_emerged"},
                      headers=w.fac1)
    assert r.status_code == 403
    assert w.client.post(f"{API}/reports", json={"kind": "generated", "title": "t", "exercise_id": w.a2}, headers=w.fac1).status_code == 403
    assert w.client.post(f"{API}/reports", json={"kind": "generated", "title": "t", "exercise_id": w.a1}, headers=w.fac1).status_code == 201
    assert w.client.post(f"{API}/exercises/{w.a1}/reports", json={"report_id": w.r2}, headers=w.fac1).status_code == 403


def test_exercise_scoped_routes_of_other_modules_refuse_a_bound_token(w):
    for bad in (w.a2,):
        for method, path in (("GET", f"/exercises/{bad}/ledger"), ("GET", f"/exercises/{bad}/ledger/verify"),
                             ("POST", f"/exercises/{bad}/stream-token"), ("GET", f"/exercises/{bad}/board"),
                             ("GET", f"/exercises/{bad}/decisions"), ("GET", f"/evaluation/exercises/{bad}"),
                             ("GET", f"/scorecard/exercises/{bad}"), ("GET", f"/exercises/{bad}/anchors")):
            r = w.client.request(method, f"{API}{path}", headers=w.aud1)
            assert r.status_code == 403, (method, path, r.status_code)
    assert w.client.get(f"{API}/reports/compare-exercises", params={"a": w.a1, "b": w.a2}, headers=w.fac1).status_code == 403
    assert w.client.get(f"{API}/exercises/{w.a1}/ledger", headers=w.aud1).status_code == 200
    assert w.client.get(f"{API}/exercises/{w.a2}/ledger", headers=w.fac).status_code == 200


# --------------------------------------------------------------------------- jetons
def test_bound_facilitator_can_only_mint_tokens_for_its_own_exercise(w):
    ok = w.client.post(f"{API}/tokens", json={"role": "observer"}, headers=w.fac1)
    assert ok.status_code == 201 and ok.json()["info"]["exercise_id"] == w.a1  # jamais un jeton d'espace
    same = w.client.post(f"{API}/tokens", json={"role": "player", "exercise_id": w.a1}, headers=w.fac1)
    assert same.status_code == 201
    assert w.client.post(f"{API}/tokens", json={"role": "auditor", "exercise_id": w.a1}, headers=w.fac1).status_code == 403  # jamais plus de pouvoirs
    assert w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.a2}, headers=w.fac1).status_code == 403
    assert w.client.post(f"{API}/tokens", json={"role": "owner"}, headers=w.fac1).status_code == 403
    # le jeton créé est réellement lié : il n'ouvre pas A2
    minted = auth(ok.json()["token"])
    assert w.client.get(f"{API}/gaps/{w.g2}", headers=minted).status_code == 403


def test_token_exercise_must_belong_to_the_workspace_and_seat_needs_an_exercise(w):
    assert w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.b1}, headers=w.owner).status_code == 404
    assert w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": new_id()}, headers=w.owner).status_code == 404
    assert w.client.post(f"{API}/tokens", json={"role": "player", "seat_id": new_id()}, headers=w.owner).status_code == 422
    assert w.client.post(f"{API}/tokens", json={"role": "player", "exercise_id": w.a1, "seat_id": new_id()},
                         headers=w.owner).status_code == 201


def test_token_creation_is_fail_closed_without_the_guard_service(w):
    w.ctx.services.pop("exercise_guard")
    with pytest.raises(RuntimeError):
        w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.a1}, headers=w.owner)
    assert w.client.post(f"{API}/tokens", json={"role": "observer"}, headers=w.owner).status_code == 422  # un observateur est toujours lié (A1)
    assert w.client.post(f"{API}/tokens", json={"role": "auditor"}, headers=w.owner).status_code == 201  # rôle d'espace non lié : inchangé


def test_revocation_rules(w):
    other = w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.a2}, headers=w.owner).json()["info"]["id"]
    mine = w.client.post(f"{API}/tokens", json={"role": "observer", "exercise_id": w.a1}, headers=w.owner).json()["info"]["id"]
    wide = w.client.post(f"{API}/tokens", json={"role": "auditor"}, headers=w.owner).json()["info"]["id"]
    assert w.client.delete(f"{API}/tokens/{other}", headers=w.fac1).status_code == 403   # autre exercice
    assert w.client.delete(f"{API}/tokens/{wide}", headers=w.fac1).status_code == 403    # jeton d'espace
    assert w.client.delete(f"{API}/tokens/{mine}", headers=w.fac1).status_code == 204
    owner_tok = next(t["id"] for t in w.client.get(f"{API}/tokens", headers=w.owner).json() if t["role"] == "owner")
    assert w.client.delete(f"{API}/tokens/{owner_tok}", headers=w.fac).status_code == 403  # un facilitateur ne révoque pas le propriétaire
    assert w.client.delete(f"{API}/tokens/{other}", headers=w.fac).status_code == 204       # facilitateur d'espace : inchangé


# --------------------------------------------------------------------------- visibilité du registre
def _p(role: str, **kw) -> Principal:
    return Principal(workspace_id="w", role=role, token_id="t", **kw)


def test_allowed_visibilities_matrix():
    full = {Visibility.PUBLIC, Visibility.BOARD, Visibility.SEAT, Visibility.AUDIT}
    assert allowed_visibilities(_p("owner")) == full == allowed_visibilities(_p("auditor")) == allowed_visibilities(_p("facilitator"))
    assert allowed_visibilities(_p("player", exercise_id="e", seat_id="s")) == {Visibility.PUBLIC, Visibility.BOARD, Visibility.SEAT}
    only_public = {Visibility.PUBLIC}
    assert allowed_visibilities(_p("observer")) == only_public
    # joueur non lié : sans exercice OU sans siège, rien de privé (sinon : tous les événements de siège / tout le plateau)
    assert allowed_visibilities(_p("player")) == only_public
    assert allowed_visibilities(_p("player", seat_id="s")) == only_public
    assert allowed_visibilities(_p("player", exercise_id="e")) == only_public


def test_unbound_player_reads_only_public_ledger_events_and_no_board(w):
    with session_scope(w.ctx.session_factory) as s:
        led = w.ctx.service("ledger")
        led.append(s, w.a1, EventType.INJECT, "coord", {"k": "pub"}, visibility=Visibility.PUBLIC)
        led.append(s, w.a1, EventType.LLM_CALL, "seat:A", {"k": "seat"}, visibility=Visibility.SEAT, seat_id="SEAT-A")
        led.append(s, w.a1, EventType.LLM_CALL, "seat:B", {"k": "audit"}, visibility=Visibility.AUDIT)
    bare = raw_token(w.client.app, "player", exercise_id=None)   # ANCIEN jeton sans exercice ni siège (n'est plus créable)
    seat_only = w.tok("player", exercise_id=w.a1)            # exercice sans siège
    bound = w.tok("player", exercise_id=w.a1, seat_id="SEAT-A")
    def keys(h):  # noqa: ANN001, ANN202
        r = w.client.get(f"{API}/exercises/{w.a1}/ledger", headers=h)
        assert r.status_code == 200, r.text
        return [e["type"] if e["visibility"] == "public" else e["payload"]["k"] for e in r.json()]
    assert w.client.get(f"{API}/exercises/{w.a1}/ledger", headers=bare).status_code == 403   # ancien jeton non lié : inerte (A1)
    assert keys(seat_only) == ["INJECT"]                                 # public seulement (charge utile projetée)
    assert keys(bound) == ["INJECT", "seat"]
    assert w.client.get(f"{API}/exercises/{w.a1}/board", headers=bare).status_code == 403
    assert w.client.get(f"{API}/exercises/{w.a1}/board", headers=seat_only).status_code == 403


# --------------------------------------------------------------------------- SSE : révocation en cours de flux
def test_open_stream_closes_when_its_token_is_revoked(w, monkeypatch):
    from app.simulation import sse
    monkeypatch.setattr(sse, "POLL_INTERVAL", 0.01)       # sans le contrôle, le flux émettrait un heartbeat (échec) au lieu de boucler
    monkeypatch.setattr(sse, "HEARTBEAT_INTERVAL", 0.02)  # (jamais de blocage du test)
    made = w.client.post(f"{API}/tokens", json={"role": "auditor", "exercise_id": w.a1}, headers=w.owner).json()
    tid = made["info"]["id"]
    p = Principal(workspace_id=w.ws, role="auditor", token_id=tid, exercise_id=w.a1)
    gen = sse.event_stream(w.ctx, p, w.a1, 0)
    assert next(gen) == "retry: 3000\n\n"
    assert w.client.delete(f"{API}/tokens/{tid}", headers=w.owner).status_code == 204
    with pytest.raises(StopIteration):
        next(gen)


def test_stream_token_of_an_unbound_player_carries_no_seat(w):
    from app.simulation import sse
    real = w.client.post(f"{API}/tokens", json={"role": "auditor"}, headers=w.owner).json()["info"]["id"]  # jeton d'origine VIVANT (contrôlé à l'ouverture)
    p = Principal(workspace_id=w.ws, role="player", token_id=real, seat_id="SEAT-A")  # (ancien) jeton non lié à un exercice
    with session_scope(w.ctx.session_factory) as s:
        plain = sse.issue_token(s, p, w.a1)["stream_token"]
    with session_scope(w.ctx.session_factory) as s:
        q = sse.consume_token(s, plain, w.a1)
    assert q.seat_id is None and allowed_visibilities(q) == {Visibility.PUBLIC}


# --------------------------------------------------------------------------- tâches (jobs)
def test_workspace_level_jobs_stay_visible_and_job_stream_closes_on_revocation(w):
    from app.knowledge.router import sse_events
    kb_job = w.ctx.jobs.submit("kb.build", lambda jc: {"ok": 1}, workspace_id=w.ws, payload=None)  # tâche d'espace (sans exercice)
    assert w.client.get(f"{API}/jobs/{kb_job}", headers=w.fac1).status_code == 200
    gen = sse_events(w.ctx, w.ws, kb_job, 0, poll_s=0.01, alive=lambda: False)
    assert next(gen) == "retry: 3000\n\n"
    assert "failed" in next(gen)  # jeton révoqué : le flux de tâche se ferme au lieu de poursuivre


def test_child_token_never_outlives_its_parent_and_bound_tokens_cannot_create_exercises(w):
    short = w.client.post(f"{API}/tokens", json={"role": "facilitator", "exercise_id": w.a1, "expires_in_hours": 1}, headers=w.owner).json()
    parent = auth(short["token"])
    child = w.client.post(f"{API}/tokens", json={"role": "observer"}, headers=parent)  # sans expiration demandée
    assert child.status_code == 201 and child.json()["info"]["expires_at"] == short["info"]["expires_at"]
    longer = w.client.post(f"{API}/tokens", json={"role": "observer", "expires_in_hours": 500}, headers=parent).json()
    assert longer["info"]["expires_at"] == short["info"]["expires_at"]
    assert w.client.post(f"{API}/exercises", json={"scenario_id": new_id()}, headers=w.fac1).status_code == 403


def test_links_to_other_exercises_stay_invisible_and_bound_reports_default_to_their_exercise(w):
    from app.reports.models import GapPriorLink, ImportedFinding
    with session_scope(w.ctx.session_factory) as s:
        f = ImportedFinding(workspace_id=w.ws, report_id=w.r1, title="f", body="")
        s.add(f)
        s.flush()
        s.add(GapPriorLink(workspace_id=w.ws, gap_id=w.g2, exercise_id=w.a2, imported_finding_id=f.id,
                           relation="newly_emerged", note="secret A2"))
    assert w.client.get(f"{API}/reports/{w.r1}/links", headers=w.fac1).json() == []
    assert len(w.client.get(f"{API}/reports/{w.r1}/links", headers=w.fac).json()) == 1
    r = w.client.post(f"{API}/reports", json={"kind": "generated", "title": "t"}, headers=w.fac1)
    assert r.status_code == 201 and r.json()["exercise_id"] == w.a1


def test_jobs_of_another_exercise_are_invisible_to_a_bound_token(w):
    jid = w.ctx.jobs.submit("report.generate", lambda jc: {"ok": 1}, workspace_id=w.ws, payload={"exercise_id": w.a2})
    mine = w.ctx.jobs.submit("report.generate", lambda jc: {"ok": 1}, workspace_id=w.ws, payload={"exercise_id": w.a1})
    assert w.client.get(f"{API}/jobs/{jid}", headers=w.fac1).status_code == 404
    assert w.client.get(f"{API}/jobs/{jid}/stream", headers=w.fac1).status_code == 404
    assert w.client.get(f"{API}/jobs/{mine}", headers=w.fac1).status_code == 200
    assert w.client.get(f"{API}/jobs/{jid}", headers=w.fac).status_code == 200
    assert w.client.get(f"{API}/jobs/{jid}", headers=w.other_owner).status_code == 404


# --------------------------------------------------------------------------- unités
def test_principal_helpers():
    bound, free = _p("facilitator", exercise_id="A"), _p("facilitator")
    bound.ensure_exercise("A")
    with pytest.raises(Forbidden):
        bound.ensure_exercise("B")
    with pytest.raises(Forbidden):
        bound.ensure_exercise(None)  # objet sans exercice (rapport importé) refusé à un jeton lié
    free.ensure_exercise("B")
    free.ensure_exercise(None)
    assert bound.exercise_filter(None) == "A" and bound.exercise_filter("A") == "A" and free.exercise_filter("Z") == "Z"
    assert free.exercise_filter(None) is None
    with pytest.raises(Forbidden):
        bound.exercise_filter("B")
