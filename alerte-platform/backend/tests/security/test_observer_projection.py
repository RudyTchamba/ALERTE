"""Volet C — un jeton OBSERVATEUR est public (son QR est partagé) : il ne lit que des champs en liste blanche.

Chaque champ texte libre porte une SENTINELLE ; elle ne doit apparaître dans AUCUNE sortie publique (liste, détail, registre, SSE,
décisions, routes de scénarios) et doit rester visible pour facilitateur/auditeur (pas de sur-masquage).
"""
from __future__ import annotations

import json

import pytest

from app.audit.events import EventType, Visibility
from app.core.auth import Principal
from app.core.db import session_scope
from app.gaps.models import Gap, GapEvidence, GapReference, GapReview, ImprovementAction, InternationalReference
from app.simulation import sse
from app.simulation.models import Decision, DecisionCitation, Exercise, Seat
from tests.conftest import auth
from tests.security.test_isolation import _exercise, _gap

API = "/api/v1"
S = "SENTINEL-"            # préfixe commun : toute fuite de texte libre le contient


class W:
    pass


@pytest.fixture
def w(client, app, owner) -> W:
    ctx = app.state.ctx
    w = W()
    w.client, w.ctx, w.owner = client, ctx, owner
    w.ws = client.get(f"{API}/workspaces/current", headers=owner).json()["id"]
    with session_scope(ctx.session_factory) as s:
        w.ex = _exercise(s, w.ws, "E1")
        gid = _gap(s, w.ws, w.ex, "pub")
        g = s.get(Gap, gid)
        g.detail = {"notes": S + "notes", "signals": [S + "signal"]}
        g.consequence = S + "consequence"
        g.inject_refs = ["INJ-SECRET"]
        g.description = "Description publique"
        s.add(GapEvidence(gap_id=gid, kind="message", role="supports", ref={"msg_id": S + "msgid"}, excerpt=S + "excerpt", is_agent=True))
        s.add(GapReview(gap_id=gid, reviewer=S + "reviewer", action="comment", from_status="confirmed", to_status="confirmed",
                        comment=S + "comment"))
        s.add(ImprovementAction(workspace_id=w.ws, gap_id=gid, description=S + "improvement"))
        ref = InternationalReference(workspace_id=w.ws, jurisdiction="EU", instrument="Instrument public", summary=S + "libsummary")
        s.add(ref)
        s.flush()
        s.add(GapReference(gap_id=gid, reference_id=ref.id, fit_note=S + "fitnote", fit_score=0.9))
        rej = InternationalReference(workspace_id=w.ws, jurisdiction="US", instrument="Instrument REJETE", summary=S + "rejsummary")
        s.add(rej)
        s.flush()
        s.add(GapReference(gap_id=gid, reference_id=rej.id, status="rejected", fit_note=S + "rejnote", fit_score=0.1))
        w.gid = gid
        s.get(Exercise, w.ex).settings = {"human_deadline_s": 60, "reform_mandates": [{"description": S + "reform-desc"}]}
        w.hyp = _gap(s, w.ws, w.ex, "hyp", status="proposed", basis="hypothesis")
        seat = Seat(exercise_id=w.ex, code="MET", institution_id="i1", controller="human", human_name=S + "humanname")
        s.add(seat)
        s.flush()
        d = Decision(exercise_id=w.ex, seat_id=seat.id, inject_ref="I1", round=1, action=S + "reason", action_code="ACT1",
                     outcome="accepted", confidence="high", options_considered=[S + "option"], gap_flags=[S + "flag"],
                     rationale=S + "rationale", evidence_tag="DOC", author="human", status="recorded", ledger_seq=3)
        s.add(d)
        s.flush()
        s.add(DecisionCitation(decision_id=d.id, chunk_id="c1", article="Art. 4", quote=S + "quote", check_status="pass",
                               check_reason=S + "legalreason"))
        led = ctx.service("ledger")
        led.append(s, w.ex, EventType.INJECT, "coord", {"inject_ref": "I1", "seq": 1, "title": "Crue", "body": "Pluie", "recipients": ["MET"],
                                                         "tags": [], "fault_mode": S + "fault", "surprise": True}, visibility=Visibility.PUBLIC)
        led.append(s, w.ex, EventType.DECISION, "human:" + S + "humanname", {
            "decision_id": d.id, "seat_code": "MET", "inject_ref": "I1", "round": 1, "action": S + "reason", "action_code": "ACT1",
            "outcome": "accepted", "confidence": "high", "options_considered": [S + "option"], "gap_flags": [S + "flag"],
            "rationale": S + "rationale", "evidence_tag": "DOC", "author": S + "author", "status": "recorded",
            "legal_basis": [{"chunk_id": "c1", "article": "Art. 4", "quote": S + "quote", "check": "pass", "reason": S + "legalreason"}]},
            visibility=Visibility.PUBLIC)
        led.append(s, w.ex, EventType.BOARD, "seat:MET", {"body": S + "reason"}, visibility=Visibility.PUBLIC)  # type inconnu du public : masqué
        led.append(s, w.ex, EventType.STATE, "system", {"from": "running", "to": "completed", "reason": S + "reason"}, visibility=Visibility.PUBLIC)

    def tok(role, **kw):  # noqa: ANN001, ANN202
        r = client.post(f"{API}/tokens", json={"role": role, **kw}, headers=owner)
        assert r.status_code == 201, r.text
        return auth(r.json()["token"])
    w.tok = tok
    w.obs, w.fac, w.aud = tok("observer", exercise_id=w.ex), tok("facilitator"), tok("auditor")
    w.bare_player = tok("player", exercise_id=w.ex)      # joueur lié à l'exercice mais SANS siège : public seulement
    return w


def _assert_clean(text: str) -> None:
    assert S not in text, text


def test_observer_gap_list_and_detail_are_allow_listed(w):
    lst = w.client.get(f"{API}/gaps", headers=w.obs)
    det = w.client.get(f"{API}/gaps/{w.gid}", headers=w.obs)
    assert lst.status_code == 200 and det.status_code == 200
    _assert_clean(lst.text)
    _assert_clean(det.text)
    g = det.json()
    assert g["redacted"] is True and g["fingerprint"] == "" and g["detail"] == {} and g["consequence"] is None and g["inject_refs"] == []
    assert g["evidence"] == [] and g["reviews"] == [] and g["negative_searches"] == [] and g["improvement_actions"] == []
    assert g["title"] == "pub" and g["description"] == "Description publique" and g["severity"] == 2 and g["code"] == "G1"
    assert g["references"][0]["fit_note"] is None and g["references"][0]["reference"]["instrument"] == "Instrument public"
    assert [r["reference"]["instrument"] for r in g["references"]] == ["Instrument public"] and "REJETE" not in det.text  # référence rejetée : masquée
    assert "INJ-SECRET" not in det.text and "summary" not in g["references"][0]["reference"]
    assert w.client.get(f"{API}/gaps/{w.hyp}", headers=w.obs).status_code == 404  # hypothèse : jamais publique


def test_internal_roles_keep_the_full_detail(w):
    for h in (w.fac, w.aud, w.owner):
        g = w.client.get(f"{API}/gaps/{w.gid}", headers=h).json()
        assert g["redacted"] is False and g["fingerprint"] and g["detail"]["notes"] == S + "notes" and g["consequence"] == S + "consequence"
        assert g["evidence"][0]["excerpt"] == S + "excerpt" and g["reviews"][0]["reviewer"] == S + "reviewer"
        assert g["improvement_actions"][0]["description"] == S + "improvement" and g["references"][0]["fit_note"] == S + "fitnote"


def test_observer_cannot_use_internal_gap_routes_or_scenarios(w):
    for path in (f"/gaps/{w.gid}/improvement-actions", f"/gaps/{w.gid}/reference-suggestions", f"/gaps/{w.gid}/reform-drafts",
                 "/scenarios", "/scenarios/x", "/scenarios/x/injects", "/scenarios/x/lint", "/scenarios/x/export.yaml", "/injects/x",
                 "/scenarios/fault-modes", "/fault-modes"):
        assert w.client.get(f"{API}{path}", headers=w.obs).status_code in (403, 404), path
    for path in (f"/gaps/{w.gid}/improvement-actions", "/scenarios"):
        assert w.client.get(f"{API}{path}", headers=w.obs).status_code == 403, path
        assert w.client.get(f"{API}{path}", headers=w.fac).status_code == 200, path


def test_observer_compare_hides_fingerprints(w):
    r = w.client.get(f"{API}/gaps/compare", params={"a": w.ex, "b": w.ex}, headers=w.obs)
    assert r.status_code == 200
    assert all(x["fingerprint"] == "" for x in r.json()["persistent"][0].values() if isinstance(x, dict))


def _ledger(w, h):  # noqa: ANN001, ANN202
    r = w.client.get(f"{API}/exercises/{w.ex}/ledger", headers=h)
    assert r.status_code == 200, r.text
    return r


def test_public_ledger_is_projected_for_observer_and_unbound_player(w):
    for h in (w.obs, w.bare_player):
        r = _ledger(w, h)
        _assert_clean(r.text)
        by = {e["type"]: e for e in r.json()}
        d = by["DECISION"]["payload"]
        assert d["redacted"] is True and d["outcome"] == "accepted" and d["action_code"] == "ACT1" and d["seat_code"] == "MET"
        assert d["legal_basis"] == [{"chunk_id": "c1", "article": "Art. 4", "check": "pass"}]
        assert not ({"rationale", "options_considered", "gap_flags", "author", "action"} & set(d))
        assert by["DECISION"]["actor"] == "human"
        inj = by["INJECT"]["payload"]   # ni titre, ni corps, ni destinataires, ni étiquettes, ni mode de panne : un événement existe, c'est tout
        assert inj == {"inject_ref": "I1", "seq": 1, "redacted": True}
        assert "Crue" not in r.text and "Pluie" not in r.text
        assert by["STATE"]["payload"] == {"from": "running", "to": "completed", "redacted": True}
        assert by["BOARD"]["payload"] == {"redacted": True}  # type absent de la liste blanche : fail-closed


def test_internal_ledger_is_untouched(w):
    for h in (w.fac, w.aud, w.owner):
        by = {e["type"]: e for e in _ledger(w, h).json()}
        assert by["DECISION"]["payload"]["rationale"] == S + "rationale" and by["DECISION"]["actor"].startswith("human:")
        assert by["INJECT"]["payload"]["fault_mode"] == S + "fault" and by["STATE"]["payload"]["reason"] == S + "reason"
        assert by["INJECT"]["payload"]["title"] == "Crue" and by["INJECT"]["payload"]["body"] == "Pluie"   # rôles internes : accès normal


def test_sse_is_projected_for_public_views_only(w):
    def frames(p):  # noqa: ANN001, ANN202
        return "".join(sse.event_stream(w.ctx, p, w.ex, 0))
    obs = Principal(workspace_id=w.ws, role="observer", token_id="-", exercise_id=w.ex)
    bare = Principal(workspace_id=w.ws, role="player", token_id="-", exercise_id=w.ex)
    fac = Principal(workspace_id=w.ws, role="facilitator", token_id="-", exercise_id=w.ex)
    for p in (obs, bare):
        txt = frames(p)
        _assert_clean(txt)
        assert '"redacted":true' in txt and "ACT1" in txt
        assert "Crue" not in txt and "Pluie" not in txt   # SSE : ni titre ni corps d'inject
    assert "Pluie" in frames(fac)
    assert S + "rationale" in frames(fac)


def test_decisions_endpoint_is_projected_for_public_views(w):
    for h in (w.obs, w.bare_player):
        r = w.client.get(f"{API}/exercises/{w.ex}/decisions", headers=h)
        assert r.status_code == 200, r.text
        _assert_clean(r.text)
        row = r.json()[0]
        assert row["redacted"] is True and row["outcome"] == "accepted" and row["legal_basis"] == [{"chunk_id": "c1", "article": "Art. 4", "check": "pass"}]
        assert row["seq"] == 3 and not ({"rationale", "options_considered", "gap_flags", "author", "action"} & set(row))
    for h in (w.fac, w.aud):
        row = w.client.get(f"{API}/exercises/{w.ex}/decisions", headers=h).json()[0]
        assert row["rationale"] == S + "rationale" and row["legal_basis"][0]["quote"] == S + "quote"


def test_other_public_surfaces_carry_no_sentinel(w):
    for h in (w.obs, w.bare_player):
        for path in (f"/exercises/{w.ex}", "/exercises", f"/exercises/{w.ex}/public-alerts"):
            r = w.client.get(f"{API}{path}", headers=h)
            assert r.status_code == 200, (path, r.status_code)
            for needle in ("notes", "rationale", "consequence", "reform-desc", "improvement", "comment", "excerpt"):
                assert S + needle not in r.text, (path, needle)
        assert json.loads(w.client.get(f"{API}/exercises/{w.ex}", headers=h).text)["id"] == w.ex
    assert w.client.get(f"{API}/exercises/{w.ex}/board", headers=w.obs).status_code == 403
    assert w.client.get(f"{API}/exercises/{w.ex}/inbox", params={"seat": "MET"}, headers=w.obs).status_code == 403
    for h in (w.fac, w.aud):  # pas de sur-masquage : les rôles internes gardent le réglage
        assert S + "reform-desc" in w.client.get(f"{API}/exercises/{w.ex}", headers=h).text


def test_mandates_and_international_references_are_internal(w):
    for path in ("/mandates", "/actions", "/registry-reviews", "/international-references"):
        assert w.client.get(f"{API}{path}", headers=w.obs).status_code == 403, path
        assert w.client.get(f"{API}{path}", headers=w.fac).status_code == 200, path
    assert S + "libsummary" in w.client.get(f"{API}/international-references", headers=w.aud).text


def test_countries_and_institutions_free_text_is_hidden_from_public_roles(w):
    c = w.client.post(f"{API}/countries", json={"name": "Testland", "iso2": "TL", "notes": S + "country-notes"}, headers=w.owner).json()
    i = w.client.post(f"{API}/institutions", json={"code": "MET", "name": "Météo", "country_id": c["id"], "description": S + "inst-desc"},
                      headers=w.owner).json()
    for h in (w.obs, w.bare_player):
        for path in ("/countries", f"/countries/{c['id']}", "/institutions", f"/institutions/{i['id']}"):
            r = w.client.get(f"{API}{path}", headers=h)
            assert r.status_code == 200 and S not in r.text, path
    for h in (w.fac, w.aud):
        assert S + "country-notes" in w.client.get(f"{API}/countries/{c['id']}", headers=h).text
        assert S + "inst-desc" in w.client.get(f"{API}/institutions/{i['id']}", headers=h).text


def test_sweep_every_route_reachable_by_an_observer_or_unseated_player_carries_no_free_text(w):
    """Phase B — balayage de TOUTES les routes GET atteignables par un jeton public (liste tirée de l'application, pas recopiée) : aucune
    sentinelle de texte libre, ni titre/corps d'inject (« Crue », « Pluie »), ni nom de personne, ni empreinte de lacune."""
    from tests.security.route_inventory import inventory
    country = w.client.post(f"{API}/countries", json={"name": "Pays", "notes": S + "country-notes"}, headers=w.owner).json()["id"]
    inst = w.client.post(f"{API}/institutions", json={"code": "INS", "name": "Inst", "description": S + "inst-desc"}, headers=w.owner).json()["id"]
    ids = {"exercise_id": w.ex, "gap_id": w.gid, "country_id": country, "institution_id": inst}
    swept = 0
    for (method, path), roles in sorted(inventory(w.client.app).items()):
        if method != "GET" or not roles or not ({"observer"} & set(roles)):
            continue
        url = path
        for k, v in ids.items():
            url = url.replace("{" + k + "}", v)
        assert "{" not in url, path
        params = {"seat": "MET"} if path.endswith("/inbox") else ({"a": w.gid, "b": w.gid} if path == "/gaps/compare" else {})
        for h in (w.obs, w.bare_player):
            r = w.client.get(f"{API}{url}", headers=h, params=params)
            assert r.status_code in (200, 403, 404, 409, 422), (path, r.status_code)
            for needle in (S, "Crue", "Pluie", "INJ-SECRET", "0" * 16):
                assert needle not in r.text, (path, needle, r.text[:200])
            swept += r.status_code == 200
    assert swept >= 6
