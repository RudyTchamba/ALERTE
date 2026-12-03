"""Revue post-D1/D2 : un résultat HISTORIQUE non calibré (moteur d'avant D2) n'est jamais présenté comme un constat actuel.

Principe : aucune donnée stockée n'est réécrite ; seule la LECTURE (API, rapports, prompt de reformulation) neutralise la phrase
« Non trouvé dans le corpus (…) » et le rôle `supports` des pièces de recherche négative sans version de moteur."""
from __future__ import annotations

import pytest
from sqlalchemy import select, update

from app.audit.events import EventType
from app.evaluation import gaps_port
from app.gaps import constants as C
from app.gaps.models import Gap, GapEvidence, NegativeSearch
from app.gaps.negative_search import legacy_safe_description, neutralize_legacy_statement
from app.reports import assemble as asm
from tests.gaps import helpers as H
from tests.gaps.conftest import API
from tests.gaps.test_engine import ACT, _artifact_events, only

OLD_FR = ("Non trouvé dans le corpus (1 base(s), 17 documents ; langues FR, ENG ; 2 requêtes) ; "
          "couverture documentaire attendue : n/d.")
OLD_EN = ("Not found in the corpus (1 KB, 17 documents; languages FR, ENG; 2 queries); "
          "expected-document coverage: 67%.")
BANNED = ("Non trouvé dans le corpus", "Not found in the corpus")


def snap(**kw):  # noqa: ANN003, ANN201
    return H.snapshot([H.inject("inj-001", 1, ["a1"], None)], ACT, **kw)


# --------------------------------------------------------------------------- helper pur
def test_helper_replaces_only_the_exact_historical_sentence_at_the_end():
    fr = neutralize_legacy_statement(f"Aucun mandat validé pour l'action X. {OLD_FR}")
    assert fr.startswith("Aucun mandat validé pour l'action X. ") and not any(b in fr for b in BANNED)
    assert "version antérieure" in fr and "17 documents" in fr and "FR, ENG" in fr and "n/d" in fr
    en = neutralize_legacy_statement(f"No validated mandate. {OLD_EN}")
    assert "earlier engine version" in en and "67%" in en and "absence is not established" in en and not any(b in en for b in BANNED)
    assert neutralize_legacy_statement(neutralize_legacy_statement(f"x. {OLD_FR}")) == neutralize_legacy_statement(f"x. {OLD_FR}")  # idempotent


@pytest.mark.parametrize("text", [None, "", "Aucun mandat validé. Recherche non concluante (1 base(s)) : l'absence n'est ni confirmée ni exclue.",
                                  f"{OLD_FR} et la suite du texte", "Non trouvé dans le corpus (texte libre)"])
def test_helper_leaves_every_other_text_untouched(text):
    assert neutralize_legacy_statement(text) == text


def test_human_edited_description_is_never_touched():
    assert legacy_safe_description(f"texte humain {OLD_FR}", ["description"]) == f"texte humain {OLD_FR}"
    assert "version antérieure" in legacy_safe_description(f"texte machine {OLD_FR}", [])


# --------------------------------------------------------------------------- API + rapports sur une lacune historique
def _make_legacy(env, exercise_id: str, *, edited: bool = False) -> str:
    """Produit une lacune puis la ramène à l'état d'une base d'avant D2 (phrase historique, ligne sans version, pièce `supports`)."""
    env.uncalibrated()
    env.put_exercise(exercise_id, snap())
    env.detect(exercise_id)
    gid = only(env, exercise_id)["id"]
    with env.ctx.session_factory() as s:
        g = s.get(Gap, gid)
        g.description = f"{g.description.split(' Recherche')[0].strip()} {OLD_FR}"
        if edited:
            g.edited_fields = ["description"]
        s.execute(update(NegativeSearch).values(verdict="no_hit", neg_version=None, measures=None))
        for e in s.scalars(select(GapEvidence).where(GapEvidence.gap_id == gid, GapEvidence.kind == "negative_search")):
            e.ref = {k: v for k, v in e.ref.items() if k != "neg_version"}
            e.role, e.excerpt = "supports", OLD_FR
        s.commit()
    return gid


def _stored(env, gid: str) -> tuple:
    with env.ctx.session_factory() as s:
        g = s.get(Gap, gid)
        ev = s.scalars(select(GapEvidence).where(GapEvidence.gap_id == gid, GapEvidence.kind == "negative_search")).all()
        return g.description, [(e.role, e.excerpt, dict(e.ref)) for e in ev], s.scalar(select(NegativeSearch.verdict))


def test_api_neutralises_the_historical_sentence_and_role_without_rewriting_storage(env):
    gid = _make_legacy(env, "EX1")
    before = _stored(env, gid)
    assert OLD_FR in before[0] and before[1][0][0] == "supports" and before[2] == "no_hit"
    listed = next(g for g in env.client.get(f"{API}/gaps", headers=env.owner).json() if g["id"] == gid)
    d = env.client.get(f"{API}/gaps/{gid}", headers=env.owner).json()
    for desc in (listed["description"], d["description"]):
        assert not any(b in desc for b in BANNED) and "version antérieure" in desc
    neg_ev = next(e for e in d["evidence"] if e["kind"] == "negative_search")
    assert neg_ev["role"] == "context" and not any(b in (neg_ev["excerpt"] or "") for b in BANNED)
    assert d["negative_searches"][0]["legacy"] is True and d["negative_searches"][0]["effective_verdict"] == "inconclusive"
    assert _stored(env, gid) == before  # lecture seule : l'historique n'est pas modifié (relu dans une session neuve)


def test_human_edited_description_is_returned_as_is_by_the_api(env):
    gid = _make_legacy(env, "EX1", edited=True)
    d = env.client.get(f"{API}/gaps/{gid}", headers=env.owner).json()
    assert OLD_FR in d["description"]  # texte humain : jamais réécrit par le système


def test_new_reports_never_reuse_the_historical_wording(env):
    gid = _make_legacy(env, "EX1")
    with env.ctx.session_factory() as s:
        gaps = gaps_port.read_gaps(env.ctx, s, env.ws, "EX1")
    g = next(x for x in gaps if x["id"] == gid)
    view = asm.finding_view(g, {}, "ai")
    assert not any(b in (view["description"] or "") for b in BANNED)
    assert "earlier engine version" in (view["absence_statement"] or "")
    assert all(not (e.get("kind") == "negative_search" and e.get("role") == "supports") for e in g["evidence"])
    assert all(e.get("kind") != "chunk" or e.get("role") == "supports" for e in view["sources"])  # le contexte n'est pas une source


def test_context_chunks_from_negative_search_are_not_listed_as_report_sources():
    ev = [{"kind": "mandate", "role": "supports"}, {"kind": "chunk", "role": "context"}, {"kind": "chunk", "role": "counter"},
          {"kind": "chunk", "role": "supports"}]
    out = asm.finding_view({"id": "g", "evidence": ev, "negative_searches": []}, {}, "ai")
    assert [(e["kind"], e["role"]) for e in out["sources"]] == [("mandate", "supports"), ("chunk", "supports")]
    assert [e["role"] for e in out["counter_evidence"]] == ["counter"]
    # le passage de contexte (ex. `weak_hit` à examiner) reste VISIBLE dans le rapport, étiqueté comme non-source
    assert [(e["kind"], e["role"]) for e in out["context_evidence"]] == [("chunk", "context")]


# --------------------------------------------------------------------------- artefact : conseiller juridique et présentation vide
def _presented(ids):  # noqa: ANN001, ANN202
    return (EventType.CITATION_CHECK, {"decision_id": "D1", "citations": [], "prompt_version": "agent-prompt-v5", "presented": [
        {"chunk_id": c, "search": 1, "rank": i + 1, "shown_chars": 10, "total_chars": 10} for i, c in enumerate(ids)]},
        {"seat_id": "S1"})


def test_nothing_presented_in_d1_mode_means_nothing_seen_even_if_chunks_were_retrieved(env):
    env.search.add("CH-X", "DV1", ["action a1"])
    env.put_exercise("EX1", snap(), _artifact_events(["CH-X"]) + [_presented([])])  # récupéré, mais RIEN présenté au prompt de la décision
    env.detect("EX1")
    assert only(env, "EX1")["cause"] == "artifact"


def test_legal_adviser_retrieval_is_not_counted_as_seen_by_the_institutional_agent(env):
    env.search.add("CH-X", "DV1", ["action a1"])
    ev = _artifact_events(["CH-OTHER"])
    ev.append((EventType.RETRIEVAL, {"query": "q?", "source": "legal_adviser", "scope_hash": "h",
                                     "results": [{"chunk_id": "CH-X", "score": 0.5, "rank": 1}], "signals": {}},
               {"seat_id": "S1", "visibility": "seat"}))
    env.put_exercise("EX1", snap(), ev)  # ledger sans CITATION_CHECK : repli sur RETRIEVAL, hors conseiller
    env.detect("EX1")
    assert only(env, "EX1")["cause"] == "artifact"
    assert C.CALIBRATION is None


def test_context_passage_is_rendered_in_markdown_as_non_source():
    from app.reports.render.markdown import _finding

    f = asm.finding_view({"id": "g", "title": "t", "evidence": [{"kind": "chunk", "role": "context", "ref": {"chunk_id": "C1"},
                                                                 "excerpt": "passage à examiner"}], "negative_searches": []}, {}, "ai")
    out: list[str] = []
    _finding(f, out, "1")
    text = "\n".join(out)
    assert "Passages returned by the negative search (context, to review; not sources)" in text and "passage à examiner" in text
    assert "**Sources**" not in text
