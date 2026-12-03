"""D1 : une citation ne vaut que pour un passage PRÉSENTÉ au modèle dans le prompt du pas qui produit la décision.

Trois ensembles, jamais confondus : récupéré (renvoyé par le moteur), présenté (visible dans CE prompt), citable (récupéré ET présenté ET
quote visible). Le prompt est reconstruit à chaque pas : un passage vu au pas précédent n'est pas présenté au pas courant."""
from __future__ import annotations

import pytest

from app.agents.citations import check_citations
from app.agents.providers import ScriptedProvider
from app.agents.runtime import AgentRuntime
from app.audit.events import Visibility
from app.audit.ledger import Ledger
from app.audit.models import LedgerAnchor, LedgerEvent
from app.contracts import Hit, SearchScope
from app.core.blobs import BlobStore
from app.core.config import Settings
from app.core.db import Base, make_engine, make_sessionmaker, session_scope
from app.core.ids import new_id
from tests.agents.conftest import DV, KB, WS, FakeKnowledge, FakeMandates, QueueProvider, decide, make_ctx

SCOPE = SearchScope(WS, frozenset({KB}), frozenset({DV}))


def body(i: int) -> str:
    return f"Article {i}. " + " ".join(f"Phrase {k} du texte {i} précise que le service {k} intervient immédiatement." for k in range(1, 40))


class RankedKnowledge(FakeKnowledge):
    """Chunks R01…R18 (texte long, ~3 000 caractères) en plus des chunks C1, C2, OLD et SECRET du jeu de base."""

    def __init__(self) -> None:
        super().__init__()
        for i in range(1, 19):
            self.chunks[f"R{i:02d}"] = {"chunk_id": f"R{i:02d}", "text": body(i), "article": f"Article {i}", "document_version_id": DV,
                                        "kb_id": KB, "validity": "in_force"}


class RankedSearch:
    """Moteur factice qui renvoie, par requête, une liste ORDONNÉE de chunks (le rang est la position)."""

    def __init__(self, knowledge: RankedKnowledge, plans: dict[str, list[str]]) -> None:
        self.k, self.plans, self.calls = knowledge, plans, []

    def search(self, scope, query, k=5, *, filters=None):  # noqa: ANN001, ANN201
        self.calls.append(query)
        ids = self.plans.get(query) or [f"R{i:02d}" for i in range(1, 9)]
        return [Hit(c["chunk_id"], c["document_version_id"], c["kb_id"], "LAW-1", "Loi 1", c["article"], 1, c["text"],
                    1.0 / (n + 1), {"lexical": n + 1, "dense": n + 1, "degraded": False})
                for n, cid in enumerate(ids[:k]) for c in [self.k.chunks[cid]]]


def make_rt(tmp_path, provider, plans=None, factory=None):  # noqa: ANN001, ANN201
    know = RankedKnowledge()
    services = {"knowledge": know, "search": RankedSearch(know, plans or {}), "mandates": FakeMandates()}
    settings = Settings(data_dir=tmp_path / "d", log_json=False)
    return AgentRuntime(settings, BlobStore(tmp_path / "blobs"), services,
                        provider_factory=factory or (lambda p, s: provider)), know


def search(q: str) -> dict:
    return {"action": "search_kb", "rationale": "need the text", "query": q}


def cite(chunk_id: str, quote: str, article: str | None = None) -> list[dict]:
    return [{"chunk_id": chunk_id, "article": article if article is not None else f"Article {int(chunk_id[1:])}", "quote": quote}]


def checks(res):  # noqa: ANN001, ANN201
    """CITATION_CHECK des DÉCISIONS (ceux du conseiller portent `answer_id`, pas `decision_id`)."""
    return [e.payload for e in res.events if e.type == "CITATION_CHECK" and "decision_id" in e.payload]


def reasons(res, n=0):  # noqa: ANN001, ANN201
    return [c["reason"] for c in checks(res)[n]["citations"]]


def system_of(call):  # noqa: ANN001, ANN201
    return next(m.content for m in call if m.role == "system")


Q = "Phrase 1 du texte 3 précise que le service 1 intervient"  # texte visible de R03


# ------------------------------------------------------------------------------------------------ cas nominal
def test_citation_of_a_presented_best_result_passes_and_the_ledger_payload_says_what_was_shown(tmp_path):
    prov = QueueProvider([search("q1"), decide(basis=cite("R01", "Phrase 1 du texte 1 précise que le service 1 intervient"))])
    rt, _ = make_rt(tmp_path, prov)
    res = rt.activate(make_ctx())
    assert res.decision["status"] == "recorded"
    p = checks(res)[0]
    assert p["prompt_version"] == "agent-prompt-v5" and p["prompt_level"] in (1, 2, 3, 4) and p["prompt_over_budget"] is False
    assert p["removed_guaranteed"] == []
    assert [x["chunk_id"] for x in p["presented"]][:2] == ["R01", "R02"]
    assert p["presented"][0] == {"chunk_id": "R01", "search": 1, "rank": 1, "shown_chars": p["presented"][0]["shown_chars"],
                                 "total_chars": len(body(1)), "also": [], "source": "search"}
    assert p["presented"][0]["shown_chars"] <= 900 < p["presented"][0]["total_chars"]


def test_scripted_mode_cites_rank_1_with_the_real_runtime(tmp_path):
    rt, _ = make_rt(tmp_path, ScriptedProvider())
    res = rt.activate(make_ctx())
    assert res.status == "ok" and res.decision["status"] == "recorded"
    assert res.decision["legal_basis"][0]["chunk_id"] == "R01"  # avant D1 : rang 4


# ------------------------------------------------------------------------------------------------ présenté ≠ récupéré
def test_chunk_presented_at_a_previous_step_only_is_rejected_and_the_retry_keeps_the_same_presented_set(tmp_path):
    plans = {"q1": [f"R{i:02d}" for i in range(1, 9)], "q2": [f"R{i:02d}" for i in range(11, 19)]}
    bad = decide(basis=cite("R05", "Phrase 1 du texte 5 précise que le service 1 intervient"))
    prov = QueueProvider([search("q1"), search("q2"), bad, bad])
    rt, _ = make_rt(tmp_path, prov, plans)
    res = rt.activate(make_ctx())
    assert 'chunk_id="R05"' in system_of(prov.calls[1])        # présenté au pas 2 (une seule recherche)…
    assert 'chunk_id="R05"' not in system_of(prov.calls[2])    # …absent du prompt du pas 3 (la 2e recherche a pris la place)
    assert reasons(res, 0) == ["retrieved_not_presented"] and reasons(res, 1) == ["retrieved_not_presented"]
    assert res.decision["status"] == "not_verified"
    assert system_of(prov.calls[3]) == system_of(prov.calls[2])  # la relance réutilise EXACTEMENT le même prompt
    assert checks(res)[0]["presented"] == checks(res)[1]["presented"]
    assert "Use one of" in prov.calls[3][-1].content and "R05" not in prov.calls[3][-1].content.split("Use one of")[1]


def test_retrieved_chunk_never_shown_is_rejected_even_with_a_perfect_quote(tmp_path):
    prov = QueueProvider([search("q1"), decide(basis=cite("R08", "Phrase 1 du texte 8 précise que le service 1 intervient"))],
                         repeat_last=True)
    rt, _ = make_rt(tmp_path, prov)
    res = rt.activate(make_ctx())
    assert 'chunk_id="R08"' not in system_of(prov.calls[1]) and reasons(res) == ["retrieved_not_presented"]
    assert "R08" not in "".join(system_of(c) for c in prov.calls).split("Search results")[-1].split("Tool results")[0]


def test_search_notes_and_hints_never_list_hidden_identifiers(tmp_path):
    prov = QueueProvider([search("q1"), search("q1"), decide(basis=cite("R08", "Phrase 1 du texte 8 précise que le service 1 intervient"))],
                         repeat_last=True)
    rt, _ = make_rt(tmp_path, prov)
    res = rt.activate(make_ctx())
    sys3 = system_of(prov.calls[2])
    notes = sys3.split("Tool results so far:")[1]
    assert "R08" not in notes and "R07" not in notes and 'see "Search 1"' in notes and "duplicate query" in notes
    assert reasons(res)[0] == "retrieved_not_presented"


# ------------------------------------------------------------------------------------------------ extrait affiché
def test_quote_beyond_the_displayed_excerpt_is_rejected_as_not_presented(tmp_path):
    beyond = body(3)[1000:1060]
    prov = QueueProvider([search("q1"), decide(basis=cite("R03", beyond))], repeat_last=True)
    rt, know = make_rt(tmp_path / "x", prov)
    assert beyond in know.chunks["R03"]["text"]  # vraie dans le document…
    res = rt.activate(make_ctx())
    assert reasons(res) == ["quote_not_in_presented_text"] and res.decision["status"] == "not_verified"  # …mais hors du texte vu


def test_quote_crossing_the_truncation_limit_is_rejected(tmp_path):
    probe = QueueProvider([search("q1"), decide(outcome="no_legal_basis_found", basis=[])])
    res0 = make_rt(tmp_path / "p", probe)[0].activate(make_ctx())
    shown = next(x for x in checks(res0)[0]["presented"] if x["chunk_id"] == "R03")["shown_chars"]
    crossing = body(3)[shown - 30:shown + 30]  # 30 caractères visibles + 30 au-delà de la limite
    prov = QueueProvider([search("q1"), decide(basis=cite("R03", crossing))], repeat_last=True)
    rt, _ = make_rt(tmp_path, prov)
    res = rt.activate(make_ctx())
    assert reasons(res) == ["quote_not_in_presented_text"]


def test_quote_invented_is_still_quote_not_in_chunk_not_a_truncation_error(tmp_path):
    prov = QueueProvider([search("q1"), decide(basis=cite("R03", "une phrase totalement inventée par le modèle ici"))], repeat_last=True)
    res = make_rt(tmp_path, prov)[0].activate(make_ctx())
    assert reasons(res) == ["quote_not_in_chunk"]


def test_visible_quote_after_a_failed_one_is_accepted_on_retry(tmp_path):
    beyond = body(3)[1000:1060]
    prov = QueueProvider([search("q1"), decide(basis=cite("R03", beyond)), decide(basis=cite("R03", Q))])
    res = make_rt(tmp_path, prov)[0].activate(make_ctx())
    assert reasons(res, 0) == ["quote_not_in_presented_text"] and reasons(res, 1) == ["ok"]
    assert res.decision["status"] == "recorded"
    assert system_of(prov.calls[2]) == system_of(prov.calls[1])  # même prompt à la relance
    assert checks(res)[0]["presented"] == checks(res)[1]["presented"]


# ------------------------------------------------------------------------------------------------ contrôles préservés
def test_scope_and_replaced_document_checks_are_unchanged(tmp_path):
    plans = {"q1": ["OLD", "SECRET", "R01"]}
    prov = QueueProvider([search("q1"), decide(basis=[
        {"chunk_id": "SECRET", "article": "9", "quote": "Contenu confidentiel d'une base non accordée"},
        {"chunk_id": "OLD", "article": "1", "quote": "Ancienne disposition remplacée par un texte"}])], repeat_last=True)
    rt, know = make_rt(tmp_path, prov, plans)
    know.chunk_in_scope = lambda s, cid, scope: know.chunks[cid]["kb_id"] in scope.kb_ids  # type: ignore[method-assign]
    res = rt.activate(make_ctx())
    assert reasons(res) == ["out_of_scope", "document_replaced"]  # SECRET jamais présentable : la portée est contrôlée AVANT


def test_historic_callers_without_presented_text_keep_the_old_behaviour():
    know = RankedKnowledge()
    cit = cite("R03", Q)
    assert check_citations(know, None, cit, scope=SCOPE, retrieval_set={"R03"})[0].passed          # humains / appelants historiques
    assert check_citations(know, None, cit, scope=SCOPE, retrieval_set=None)[0].passed
    r = check_citations(know, None, cit, scope=SCOPE, retrieval_set={"R03"}, presented_text={})[0]
    assert (r.passed, r.reason) == (False, "retrieved_not_presented")
    r = check_citations(know, None, cit, scope=SCOPE, retrieval_set={"R01"}, presented_text={"R03": body(3)})[0]
    assert r.reason == "not_in_retrieval_set"  # « non récupéré » reste distinct de « récupéré mais non présenté »
    r = check_citations(know, None, cit, scope=SCOPE, retrieval_set={"R03"}, presented_text={"R03": body(3)[:200]})[0]
    assert r.passed  # Q est dans les 200 premiers caractères du texte présenté


def test_presented_text_check_comes_after_the_chunk_check():
    know = RankedKnowledge()
    r = check_citations(know, None, cite("R03", "inventée par le modèle, absente du document"), scope=SCOPE, retrieval_set={"R03"},
                        presented_text={"R03": body(3)})[0]
    assert r.reason == "quote_not_in_chunk"


# ------------------------------------------------------------------------------------------------ conseiller juridique
def legal_answer(chunk_id: str, quote: str) -> dict:
    return {"what_the_texts_say": [{"claim": "The service intervenes", "cites": cite(chunk_id, quote)}],
            "what_they_do_not_say": [], "what_others_do": [], "what_to_check": ["Check decree"]}


ASK = {"action": "ask_legal", "rationale": "need law", "question": "Who intervenes?"}


def test_adviser_citation_is_checked_against_what_the_adviser_saw(tmp_path):
    beyond = body(3)[1000:1060]
    prov = QueueProvider([ASK, legal_answer("R03", beyond), decide(outcome="no_legal_basis_found", basis=[])])
    res = make_rt(tmp_path, prov)[0].activate(make_ctx())
    cc = next(e.payload for e in res.events if e.type == "CITATION_CHECK" and "answer_id" in e.payload)
    assert [c["reason"] for c in cc["citations"]] == ["quote_not_in_presented_text"]  # vraie dans le document, hors de l'extrait du conseiller
    assert [p["chunk_id"] for p in cc["presented"]] == [f"R0{i}" for i in range(1, 6)] and cc["presented"][0]["source"] == "adviser_search"
    assert "Sources checked by the legal adviser" not in system_of(prov.calls[2])  # rien de vérifié : rien n'est transmis à l'agent


def test_verified_adviser_source_reaches_the_agent_but_other_adviser_chunks_do_not(tmp_path):
    ok = decide(basis=cite("R03", Q))
    prov = QueueProvider([ASK, legal_answer("R03", Q), ok])
    res = make_rt(tmp_path, prov)[0].activate(make_ctx())
    sys_agent = system_of(prov.calls[2])
    assert "Sources checked by the legal adviser" in sys_agent and 'chunk_id="R03"' in sys_agent
    for other in ("R01", "R02", "R04", "R05"):  # vus par le conseiller, jamais présentés à l'agent
        assert f'chunk_id="{other}"' not in sys_agent
    assert res.decision["status"] == "recorded"
    assert [p["source"] for p in checks(res)[-1]["presented"]] == ["legal"]
    # même passage cité par un agent qui n'aurait reçu que ce que le conseiller a VU (R02) : refusé
    prov2 = QueueProvider([ASK, legal_answer("R03", Q), decide(basis=cite("R02", "Phrase 1 du texte 2 précise que le service 1 intervient"))],
                          repeat_last=True)
    res2 = make_rt(tmp_path / "b", prov2)[0].activate(make_ctx())
    assert reasons(res2) == ["not_in_retrieval_set"] and res2.decision["status"] == "not_verified"


# ------------------------------------------------------------------------------------------------ ledger réel, rejeu
@pytest.fixture
def ledger_db(tmp_path):  # noqa: ANN001, ANN201
    eng = make_engine(f"sqlite:///{(tmp_path / 'l.sqlite').as_posix()}")
    Base.metadata.create_all(eng, tables=[LedgerEvent.__table__, LedgerAnchor.__table__])
    return make_sessionmaker(eng), Ledger(tmp_path / "anchors")


def write(factory, ledger, ex, res):  # noqa: ANN001, ANN201
    with session_scope(factory) as s:
        for e in res.events:
            vis = e.visibility if e.visibility in Visibility.ALL else Visibility.AUDIT
            ledger.append(s, ex, e.type, "seat:DPC", e.payload, seat_id=new_id() if vis == Visibility.SEAT else None, visibility=vis)


def test_real_ledger_accepts_and_verifies_the_presentation_payload(tmp_path, ledger_db):  # noqa: ANN001
    factory, ledger = ledger_db
    rt, _ = make_rt(tmp_path, ScriptedProvider())
    res = rt.activate(make_ctx())
    ex = new_id()
    write(factory, ledger, ex, res)
    with session_scope(factory) as s:
        assert ledger.verify(s, ex)["ok"]
        stored = s.query(LedgerEvent).filter(LedgerEvent.exercise_id == ex, LedgerEvent.type == "CITATION_CHECK").one()
        assert [p["chunk_id"] for p in stored.payload["presented"]][0] == "R01" and isinstance(stored.payload["presented"], list)
        assert stored.payload["prompt_version"] == "agent-prompt-v5"


def test_replay_digest_is_reproducible_with_the_real_runtime_in_scripted_mode(tmp_path, ledger_db):  # noqa: ANN001
    factory, ledger = ledger_db
    a, b = new_id(), new_id()
    for n, ex in enumerate((a, b)):
        rt, _ = make_rt(tmp_path / f"r{n}", ScriptedProvider())
        write(factory, ledger, ex, rt.activate(make_ctx()))
    with session_scope(factory) as s:
        assert ledger.replay_digest(s, a) == ledger.replay_digest(s, b)
        assert ledger.head(s, a)[1] != ledger.head(s, b)[1]  # chaînes distinctes, projection stable identique
