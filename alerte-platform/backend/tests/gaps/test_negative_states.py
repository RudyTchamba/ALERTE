"""D2-sem : états de la recherche négative à travers le moteur de lacunes (API réelle, recherche factice déterministe).
Le profil de seuils des tests est SYNTHÉTIQUE (`helpers.TEST_CALIBRATION`) : on teste la mécanique, jamais une calibration."""
from __future__ import annotations

import re

from sqlalchemy import select, update

from app.audit.events import EventType
from app.gaps import constants as C
from app.gaps.models import GapReview, NegativeSearch
from app.gaps.negative_search import NegativeResult, verdict_statement
from app.reports import assemble as asm
from tests.gaps import helpers as H
from tests.gaps.conftest import API
from tests.gaps.test_engine import ACT, _artifact_events, only

FORBIDDEN = re.compile(r"n'existe pas(?! d)|n’existe pas|does not exist|absence (is )?confirmed|absence confirmée|"
                       r"non trouvé dans le corpus|not found in the corpus", re.I)


def snap(**kw):  # noqa: ANN003, ANN201
    return H.snapshot([H.inject("inj-001", 1, ["a1"], None)], ACT, **kw)


def detail(env, ex, code="G1"):  # noqa: ANN001, ANN201
    g = only(env, ex, code)
    return g, env.client.get(f"{API}/gaps/{g['id']}", headers=env.owner).json()


# --------------------------------------------------------------------------- défaut non calibré
def test_default_engine_is_uncalibrated_so_the_search_is_inconclusive_and_the_gap_is_not_documented(env):
    env.uncalibrated()
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g, d = detail(env, "EX1")
    neg = d["negative_searches"][0]
    assert neg["verdict"] == "inconclusive" and "uncalibrated" in neg["reasons"] and neg["neg_version"] == C.NEG_VERSION
    assert g["evidence_basis"] == "inferred" and any("inconclusive" in n for n in g["detail"]["notes"])  # jamais « documentée »
    assert g["detail"]["neg_verdict"] == "inconclusive" and g["detail"]["engine_version"] == C.ENGINE_VERSION
    ev = next(e for e in d["evidence"] if e["kind"] == "negative_search")
    assert ev["role"] == "context"  # un résultat non concluant n'étaye pas l'absence
    assert "Recherche non concluante" in neg["statement"] and "ni confirmée ni exclue" in neg["statement"]
    assert "Inconclusive search" in neg["statement_en"] and "neither confirmed nor excluded" in neg["statement_en"]
    # le moteur n'a PAS perdu la lacune : seul son niveau de preuve est prudent
    assert g["validation_status"] == "proposed" and g["section"] == "findings"


def test_calibrated_profile_gives_no_hit_and_documented_when_the_search_is_complete(env):
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g, d = detail(env, "EX1")
    assert d["negative_searches"][0]["verdict"] == "no_hit" and g["evidence_basis"] == "documented"
    assert next(e for e in d["evidence"] if e["kind"] == "negative_search")["role"] == "supports"


def test_incomplete_coverage_or_degraded_dense_prevents_no_hit(env):
    env.knowledge.cov = {"ratio": 0.5, "expected": 2, "present": 1, "missing": ["Loi X"]}
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g, d = detail(env, "EX1")
    assert d["negative_searches"][0]["verdict"] == "inconclusive" and "coverage_incomplete" in d["negative_searches"][0]["reasons"]
    env.knowledge.cov = {"ratio": 1.0, "expected": 2, "present": 2, "missing": []}
    env.search.neighbour_degraded = True  # voisins sans rapport, signal dense dégradé (recherche lexicale seule)
    env.put_exercise("EX2", snap())
    env.detect("EX2")
    _g, d2 = detail(env, "EX2")
    assert d2["negative_searches"][0]["verdict"] == "inconclusive" and "dense_unavailable" in d2["negative_searches"][0]["reasons"]


# --------------------------------------------------------------------------- unavailable
def test_empty_scope_and_missing_service_and_engine_failure_are_unavailable_never_no_hit(env):
    empty = snap()
    empty["kb"][0]["document_version_ids"] = []
    env.put_exercise("EXE", empty)
    env.detect("EXE")
    g, d = detail(env, "EXE")
    assert d["negative_searches"][0]["verdict"] == "unavailable" and d["negative_searches"][0]["reasons"] == ["scope_empty"]
    assert g["evidence_basis"] == "inferred" and g["detail"]["neg_status"] == "unavailable"

    class Boom:
        def search(self, *a, **k):  # noqa: ANN002, ANN003, ANN201
            raise RuntimeError("panne")

    env.ctx.services["search"] = Boom()
    env.put_exercise("EXF", snap())
    env.detect("EXF")
    _g, d = detail(env, "EXF")
    assert d["negative_searches"][0]["verdict"] == "unavailable" and d["negative_searches"][0]["reasons"] == ["all_queries_failed"]

    import app.gaps.engine as eng
    orig = eng.run_negative_search
    eng.run_negative_search = lambda *a, **k: (_ for _ in ()).throw(ValueError("échec du moteur"))  # échec AVANT toute requête
    try:
        env.put_exercise("EXG", snap())
        env.detect("EXG")
    finally:
        eng.run_negative_search = orig
    g = only(env, "EXG")
    assert g["detail"]["neg_status"] == "unavailable" and g["detail"]["neg_verdict"] == "unavailable" and g["evidence_basis"] == "inferred"
    assert env.client.get(f"{API}/gaps/{g['id']}", headers=env.owner).json()["negative_searches"] == []  # rien d'enregistré : rien d'inventé


# --------------------------------------------------------------------------- formulations
def test_statements_per_state_fr_en_never_claim_non_existence():
    for verdict in ("strong_hit", "weak_hit", "no_hit", "inconclusive", "unavailable"):
        for lang in ("fr", "en"):
            text = verdict_statement(verdict, lang, kb=1, docs=3, languages=["fr"], queries=3, coverage=1.0, reasons=["uncalibrated"])
            assert text and not FORBIDDEN.search(text), (verdict, lang, text)
    fr = verdict_statement("no_hit", "fr", kb=1, docs=3, languages=["fr"], queries=3, coverage=1.0)
    en = verdict_statement("no_hit", "en", kb=1, docs=3, languages=["fr"], queries=3, coverage=1.0)
    assert "pas preuve d'inexistence" in fr and "not proof of non-existence" in en and "100%" in fr and "100%" in en
    assert "indisponible" in verdict_statement("unavailable", "fr") and "unavailable" in verdict_statement("unavailable", "en")
    legacy = NegativeResult("a", [], ["fr"], ["K"], 3, 1.0, [], [], "no_hit", neg_version=None)
    assert legacy.effective_verdict == "inconclusive" and "version antérieure" in legacy.statement("fr")
    assert "earlier engine version" in legacy.statement("en") and "not established" in legacy.statement("en")


def test_report_absence_statement_per_state_legacy_and_no_search():
    def g(verdict, **neg):  # noqa: ANN003, ANN202
        n = {"corpus_documents": 12, "corpus_coverage": 0.8, "verdict": verdict, "effective_verdict": verdict, "legacy": False,
             "neg_version": "neg-2", **neg}
        return {"code": "G1", "negative_searches": [n], "registry_state": "reviewed_complete"}

    for verdict in ("strong_hit", "weak_hit", "no_hit", "inconclusive"):
        text = asm.absence_statement(g(verdict))
        assert text and "coverage 80%" in text and not FORBIDDEN.search(text), (verdict, text)
    assert "counter-evidence" in asm.absence_statement(g("strong_hit")) and "not proof of non-existence" in asm.absence_statement(g("no_hit"))
    legacy = asm.absence_statement(g("no_hit", effective_verdict=None, legacy=True, neg_version=None))
    assert "inconclusive" in legacy and "earlier engine version" in legacy and "not proof of non-existence" not in legacy
    assert "unavailable" in asm.absence_statement({"code": "G1", "negative_searches": [], "detail": {"neg_status": "unavailable"}})
    assert asm.absence_statement({"code": "G1", "negative_searches": []}) is None  # aucune recherche enregistrée : rien d'affirmé
    # plusieurs recherches : la lecture la plus prudente l'emporte
    mixed = {"code": "G1", "negative_searches": [g("no_hit")["negative_searches"][0], g("weak_hit")["negative_searches"][0]]}
    assert "possibly relevant" in asm.absence_statement(mixed)
    partial = {"code": "G1", "registry_state": "partial", "negative_searches": g("no_hit")["negative_searches"]}
    assert "mandate registry not fully reviewed" in asm.absence_statement(partial)
    assert any("mandate registry not fully reviewed" in c for c in asm.finding_view(partial | {"id": "x"}, {}, "ai")["caveats"])


# --------------------------------------------------------------------------- lignes historiques
def test_legacy_rows_are_read_as_uncalibrated_without_being_rewritten(env):
    env.uncalibrated()
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g, _ = detail(env, "EX1")
    with env.ctx.session_factory() as s:  # ligne produite par le moteur d'avant D2 : verdict `no_hit`, aucune version
        s.execute(update(NegativeSearch).values(verdict="no_hit", neg_version=None, measures=None))
        s.commit()
    d = env.client.get(f"{API}/gaps/{g['id']}", headers=env.owner).json()
    neg = d["negative_searches"][0]
    assert neg["verdict"] == "no_hit" and neg["effective_verdict"] == "inconclusive" and neg["legacy"] is True and neg["neg_version"] is None
    assert "version antérieure" in neg["statement"] and "not established" in neg["statement_en"]
    with env.ctx.session_factory() as s:  # lecture seule : la valeur stockée est intacte
        assert s.scalar(select(NegativeSearch.verdict)) == "no_hit"


# --------------------------------------------------------------------------- trois axes indépendants
def test_three_axes_are_independent_and_human_review_is_the_only_way_to_confirm(env):
    env.uncalibrated()
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g = only(env, "EX1")
    before = (g["evidence_basis"], g["confidence"])
    assert g["validation_status"] == "proposed" and before == ("inferred", "low")  # une recherche non concluante ne « confirme » rien
    r = env.client.post(f"{API}/gaps/{g['id']}/reviews", json={"action": "confirm", "comment": "vérifié"}, headers=env.owner)
    assert r.status_code == 201
    g2 = only(env, "EX1")
    assert g2["validation_status"] == "confirmed" and (g2["evidence_basis"], g2["confidence"]) == before  # la revue ne touche pas la preuve
    env.detect("EX1")  # re-détection : le statut humain n'est jamais écrasé par le moteur
    assert only(env, "EX1")["validation_status"] == "confirmed"


def test_confirmed_gap_whose_basis_changes_is_flagged_for_review_without_erasing_history(env):
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g = only(env, "EX1")
    assert g["evidence_basis"] == "documented"
    assert env.client.post(f"{API}/gaps/{g['id']}/reviews", json={"action": "confirm", "comment": "ok"}, headers=env.owner).status_code == 201
    env.search.add("CH-X", "DV1", ["action a1"])  # une contre-preuve apparaît dans le corpus
    env.detect("EX1")
    g2 = only(env, "EX1")
    assert g2["evidence_basis"] == "inferred" and g2["validation_status"] == "confirmed"  # statut humain intact
    with env.ctx.session_factory() as s:
        rows = list(s.scalars(select(GapReview).where(GapReview.gap_id == g["id"]).order_by(GapReview.created_at, GapReview.id)))
    assert [r.action for r in rows] == ["confirm", "comment"]  # l'historique est conservé, une entrée est AJOUTÉE
    flag = rows[1]
    assert flag.reviewer == "system:gap-engine" and flag.from_status == flag.to_status == "confirmed"
    assert flag.changes["evidence_basis"] == {"from": "documented", "to": "inferred"} and "review required" in flag.comment
    env.detect("EX1")  # idempotent : pas d'entrée supplémentaire tant que rien ne change
    with env.ctx.session_factory() as s:
        assert len(list(s.scalars(select(GapReview).where(GapReview.gap_id == g["id"])))) == 2


# --------------------------------------------------------------------------- contre-preuve, empreintes
def test_counter_evidence_is_kept_with_role_counter_and_no_gap_is_deleted(env):
    env.search.add("CH-X", "DV1", ["action a1"])
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    g, d = detail(env, "EX1")
    counters = [e for e in d["evidence"] if e["role"] == "counter"]
    assert {e["kind"] for e in counters} == {"negative_search", "chunk"} and d["negative_searches"][0]["verdict"] == "strong_hit"
    assert g["evidence_basis"] == "inferred" and g["is_current"] is True
    assert d["negative_searches"][0]["top_hits"][0]["term_coverage"] == 1.0  # mesure conservée pour la revue


def test_engine_hash_is_stable_and_changes_with_neg_version(env, monkeypatch):
    env.put_exercise("EX1", snap())
    r1 = env.detect("EX1").json()
    r2 = env.detect("EX1").json()
    assert (r1["created"], r2["unchanged"], r2["updated"]) == (1, 1, 0)  # mêmes entrées → même empreinte
    monkeypatch.setattr(C, "NEG_VERSION", "neg-3")
    r3 = env.detect("EX1").json()
    assert r3["updated"] == 1  # un changement de règle de recherche est un changement tracé, jamais silencieux
    with env.ctx.session_factory() as s:
        assert len(list(s.scalars(select(NegativeSearch)))) == 2  # l'ancienne ligne (clé précédente) n'est pas écrasée


# --------------------------------------------------------------------------- artefact : « présenté », pas « récupéré »
def test_artifact_uses_chunks_presented_to_the_agent_with_retrieval_as_legacy_fallback(env):
    def presented(ids):  # noqa: ANN001, ANN202
        return (EventType.CITATION_CHECK, {"decision_id": "D1", "citations": [], "presented": [
            {"chunk_id": c, "search": 1, "rank": i + 1, "shown_chars": 10, "total_chars": 10} for i, c in enumerate(ids)],
            "prompt_version": "agent-prompt-v5"}, {"seat_id": "S1"})

    env.search.add("CH-X", "DV1", ["action a1"])
    # RÉCUPÉRÉ (RETRIEVAL) mais jamais PRÉSENTÉ dans le prompt de la décision : l'agent ne l'a pas vu → artefact de retrieval
    ev = _artifact_events(["CH-X"]) + [presented(["CH-OTHER"])]
    env.put_exercise("EX1", snap(), ev)
    env.detect("EX1")
    assert only(env, "EX1")["cause"] == "artifact"
    # PRÉSENTÉ : l'agent avait le passage sous les yeux → pas un artefact (même si RETRIEVAL ne l'avait pas listé)
    ev = _artifact_events(["CH-OTHER"]) + [presented(["CH-X"])]
    env.put_exercise("EX2", snap(), ev)
    env.detect("EX2")
    assert only(env, "EX2")["cause"] != "artifact"
    # ledger antérieur à D1 (aucun `presented`) : repli sur RETRIEVAL, comme avant
    env.put_exercise("EX3", snap(), _artifact_events(["CH-OTHER"]))
    env.detect("EX3")
    assert only(env, "EX3")["cause"] == "artifact"


def test_an_exercise_cannot_supply_its_own_thresholds_and_a_calibration_needs_a_source(env):
    from app.gaps.negative_search import Calibration
    env.uncalibrated()
    s = snap()
    s["exercise"]["settings"] = {"gap_detection": {"calibration": H.TEST_CALIBRATION}}  # réglage d'exercice libre : ignoré
    env.put_exercise("EX1", s)
    env.detect("EX1")
    assert detail(env, "EX1")[1]["negative_searches"][0]["verdict"] == "inconclusive"
    assert Calibration.from_config({k: v for k, v in H.TEST_CALIBRATION.items() if k != "source"}) is None
    assert Calibration.from_config({**H.TEST_CALIBRATION, "source": "  "}) is None


def test_unverified_language_exclusion_blocks_no_hit(env):
    def broken(session, chunk_id):  # noqa: ANN001, ANN202
        raise RuntimeError("langue d'un passage indisponible")

    env.ctx.services["knowledge"].get_chunk = broken  # comptage des passages écartés impossible : jamais ignoré en silence
    env.put_exercise("EX1", snap())
    env.detect("EX1")
    neg = detail(env, "EX1")[1]["negative_searches"][0]
    assert neg["verdict"] == "inconclusive" and "language_exclusion_unknown" in neg["reasons"]
