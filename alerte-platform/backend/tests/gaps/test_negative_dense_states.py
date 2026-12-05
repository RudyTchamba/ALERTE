"""D2 : états de l'index dense et de la langue — AUCUN ne doit produire un `no_hit` injustifié.

Banc réel : `HybridSearchService` + FTS5 + SQLite réels ; seul l'index vectoriel / l'embedder est remplacé par un double qui reproduit
la panne étudiée (le `FixtureEmbedder` est un outil de test, pas une IA). Ces tests prouvent la MÉCANIQUE de non-conclusion ; ils ne
calibrent rien (profil de test synthétique, voir `tests/gaps/helpers.TEST_CALIBRATION`).

Constat sur `search.py` (non modifié) : avec un filtre de langue actif, la garde de rappel est désactivée ; un index vectoriel perdu ou
vide renvoie alors une liste dense VIDE sans `degraded`. Le module `gaps` ne peut pas distinguer cela d'un dense opérationnel sans
voisin ; il traite donc l'absence de TOUT rang dense comme `dense_available = False` (jamais de `no_hit`)."""
from __future__ import annotations

import pytest

from app.knowledge.indexes import Fts5Index
from app.knowledge.search import HybridSearchService
from tests.gaps.test_negative_real_search import CAL, DOC_ALERT, DOC_OTHER, build, run, scope
from tests.knowledge.conftest import Env as KEnv


@pytest.fixture
def kenv(tmp_path):
    return KEnv(tmp_path)


class _EmptyVector:
    """Index vectoriel opérationnel mais VIDE / perdu : `query` répond sans erreur et sans résultat."""

    name = "empty"

    def query(self, qvec, scope, k):  # noqa: ANN001, ANN201
        return []


class _BrokenEmbedder:
    """Serveur d'embeddings injoignable."""

    @property
    def fingerprint(self):  # noqa: ANN201
        raise ConnectionError("embedding server unreachable")


def _service(kenv, *, vector, embedder):  # noqa: ANN001, ANN202
    return HybridSearchService(kenv.factory, Fts5Index(kenv.factory), vector, False, embedder)


def _never_unjustified_no_hit(r):  # noqa: ANN001, ANN202
    assert r.verdict != "no_hit", (r.verdict, r.reasons, r.measures)
    assert r.verdict != "strong_hit" or r.measures["dense_available"] is True  # le « fort » exige les DEUX signaux


def test_1_dense_operational_without_any_result_is_never_a_no_hit(kenv):
    """Dense qui répond sans résultat alors que du texte pertinent existe : au mieux « faible », jamais une absence."""
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    svc = _service(kenv, vector=_EmptyVector(), embedder=kenv.embedder)
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL, search=svc)
    _never_unjustified_no_hit(r)
    assert r.measures["dense_available"] is False and "dense_unavailable" in r.reasons
    assert r.verdict == "weak_hit"  # le lexical retrouve le passage ; sans dense il ne peut être que faible


def test_2_empty_dense_index_and_nothing_lexical_is_inconclusive(kenv):
    """Index dense vide ET aucune correspondance lexicale : zéro passage ne prouve rien."""
    ws, kb, dvs = build(kenv, texts={"other": DOC_OTHER})
    svc = _service(kenv, vector=_EmptyVector(), embedder=kenv.embedder)
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL, search=svc, docs=1)
    _never_unjustified_no_hit(r)
    assert r.verdict == "inconclusive" and "no_passages" in r.reasons and r.measures["dense_available"] is False


def test_2b_nothing_embedded_at_all_is_flagged_degraded_by_the_search_itself(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER}, embed=False)
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL)  # service réel du runtime
    _never_unjustified_no_hit(r)
    assert r.measures["dense_available"] is False and r.verdict in ("inconclusive", "weak_hit")


def test_3_language_filter_matching_no_chunk_is_inconclusive_and_counts_the_excluded_passages(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})  # tous les passages sont en français
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL, languages=("en",))
    _never_unjustified_no_hit(r)
    assert r.verdict == "inconclusive" and "no_passages" in r.reasons
    assert sum(r.measures["excluded_by_language"].values()) > 0  # les passages écartés par la langue sont comptés, pas ignorés
    assert r.measures["language_check_complete"] is True


def test_4_dense_unavailable_embedder_down_is_never_a_no_hit(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    svc = _service(kenv, vector=_EmptyVector(), embedder=_BrokenEmbedder())
    for docs in ({"alert", "other"}, {"other"}):
        sel = [dvs[d] for d in docs]
        r = run(kenv, scope(ws, kb, sel), cal=CAL, search=svc, docs=len(sel))
        _never_unjustified_no_hit(r)
        assert r.measures["dense_available"] is False and {"dense_unavailable", "no_passages"} & set(r.reasons)
        assert r.verdict in ("weak_hit", "inconclusive")


def test_5_partially_degraded_engine_one_kb_with_foreign_vectors(kenv):
    """Deux bases, l'une vectorisée avec une AUTRE empreinte : la recherche est dégradée (jamais de vecteurs mélangés)."""
    ws, kb, dvs = build(kenv, texts={"other": DOC_OTHER})
    kb2 = kenv.kb(ws, code="KB2", languages=["fr"], embedder_key="foreign-embedder")
    _d, dv2 = kenv.add_doc(ws, kb2, "alert.txt", DOC_ALERT.encode(), embed=False, title="alert")
    from app.contracts import SearchScope
    sc = SearchScope(ws, frozenset([kb, kb2]), frozenset([dvs["other"], dv2]), purpose="analyst")
    r = run(kenv, sc, cal=CAL)
    _never_unjustified_no_hit(r)
    assert r.measures["dense_available"] is False and "dense_unavailable" in r.reasons


@pytest.mark.parametrize("bad", [None, ""])
def test_missing_calibration_or_language_never_gives_a_no_hit(kenv, bad):
    ws, kb, dvs = build(kenv, texts={"other": DOC_OTHER})
    r = run(kenv, scope(ws, kb, dvs.values()), cal=None, docs=1, languages=() if bad is None else ("",))
    _never_unjustified_no_hit(r)


# --------------------------------------------------------------------------- langues (revue 5.5)
@pytest.mark.parametrize("raw,canon", [("FR", "fr"), ("FRA", "fr"), ("fr", "fr"), ("fr-CA", "fr"), ("fr_FR", "fr"), ("EN", "en"),
                                       ("ENG", "en"), ("en", "en"), ("en_US", "en"), ("und", "und"), (None, "und"), ("", "und"),
                                       ("  ", "und"), ("xx", "xx")])
def test_language_codes_are_canonical_and_unknown_codes_stay_distinct_from_und(raw, canon):
    from app.contracts import normalize_language

    assert normalize_language(raw) == canon


def test_canonical_language_filter_only_narrows_and_never_leaks_outside_the_scope(kenv):
    """`FR`/`fra` matchent désormais `fr`, mais le filtre s'applique APRÈS la portée : un document hors périmètre n'apparaît jamais."""
    from app.contracts import SearchFilters

    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    only_other = scope(ws, kb, [dvs["other"]])
    for code in ("fr", "FR", "fra", "fr-FR"):
        hits = kenv.rt.search.search(only_other, "diffuser l'alerte aux populations", 10, filters=SearchFilters(languages=frozenset({code})))
        assert hits and {h.document_version_id for h in hits} == {dvs["other"]}, code
    assert kenv.rt.search.search(only_other, "diffuser l'alerte", 10, filters=SearchFilters(languages=frozenset({"en"}))) == []


# --------------------------------------------------------------------------- fenêtre du comptage des passages écartés (revue C2 / D-1)
def _probe(kept_ids: list[str], langs: dict[str, str], *, window: int = 30):  # noqa: ANN202
    """Banc du comptage : le service renvoie `kept_ids` avec filtre de langue et `window` passages C0.. sans filtre."""
    from app.contracts import Hit, SearchScope
    from app.gaps.negative_search import run_negative_search

    def hit(cid: str) -> Hit:
        return Hit(chunk_id=cid, document_version_id="DV", kb_id="KB", doc_code="D", doc_title="t", article=None, page=1, text="texte",
                   score=0.01, signals={"lexical": 1, "dense": 1, "degraded": False}, snippet="texte")

    class Search:
        def __init__(self) -> None:
            self.calls: list[int] = []

        def search(self, scope, query, k=5, *, filters=None):  # noqa: ANN001, ANN201
            self.calls.append(k)
            if filters and filters.languages:
                return [hit(c) for c in kept_ids][:k]
            return [hit(f"C{i}") for i in range(window)][:k]

    s = Search()
    sc = SearchScope("ws", frozenset(["KB"]), frozenset(["DV"]), purpose="analyst")
    r = run_negative_search(s, sc, action_code="a", label="diffuser l'alerte", languages=["fr"], corpus_documents=1, coverage=1.0,
                            coverage_missing=[], calibration=CAL, roots_of=lambda t: {"diffus", "alert"},
                            language_of=lambda cid: langs.get(cid, "fr"))
    return r, s


def test_probe_counts_excluded_passages_ranked_before_the_last_kept_one_when_the_k_slots_are_full():
    """k=5 places pleines : un passage `und` classé 6e du classement SANS filtre (hors des 5 premiers) aurait pu entrer dans les résultats
    -> compté, donc `no_hit` bloqué. Un écarté classé APRÈS le dernier conservé n'aurait pas pu entrer -> non compté."""
    langs = {"C5": "und", "C6": "und", "C20": "und"}
    r, s = _probe(["C0", "C1", "C2", "C3", "C7"], langs)  # 5 conservés = k
    assert max(s.calls) >= 50, s.calls  # fenêtre d'observation = réservoir de candidats, plus seulement les k premiers
    assert r.measures["excluded_by_language"] == {"und": 2 * r.measures["queries_run"]}  # C5, C6 (avant C7) ; C20 (après) ignoré
    assert r.verdict != "no_hit" and "und_excluded" in r.reasons


def test_probe_counts_every_excluded_passage_when_the_k_slots_are_not_full():
    """Moins de k résultats après filtrage : tout passage écarté, quel que soit son rang, aurait pu occuper une place libre."""
    langs = {f"C{i}": "und" for i in range(2, 12)}
    r, _ = _probe(["C0", "C1"], langs, window=12)  # 2 conservés < k=5
    assert r.measures["excluded_und"] == 10 * r.measures["queries_run"] and r.verdict != "no_hit"  # régression D-1 : ne pas s'arrêter à C1


def test_probe_counts_every_excluded_passage_when_a_kept_passage_is_outside_the_window():
    """Le filtre agit AVANT la fusion : un passage conservé peut ne pas figurer dans la fenêtre sans filtre. Horizon inconnu -> tout compté."""
    langs = {f"C{i}": "und" for i in range(5, 15)}
    r, _ = _probe(["C0", "C1", "C2", "C3", "KEPT-OUTSIDE"], langs, window=15)  # 5 conservés dont 1 absent de la fenêtre
    assert r.measures["excluded_und"] == 10 * r.measures["queries_run"] and r.verdict != "no_hit"


def test_exercise_settings_cannot_change_the_negative_search_k():
    """Phase D : `settings.gap_detection.negative_search.k` (réglage libre, hors `query_key`) est ignoré ; `k` vient de la constante du moteur."""
    from app.contracts import SearchScope
    from app.gaps import constants as C
    from app.gaps.negative_search import run_negative_search
    seen: list[int] = []

    class Search:
        def search(self, scope, query, k=5, *, filters=None):  # noqa: ANN001, ANN201
            seen.append(k)
            return []

    sc = SearchScope("ws", frozenset(["KB"]), frozenset(["DV"]), purpose="analyst")
    kw = dict(action_code="a", label="diffuser l'alerte", languages=["fr"], corpus_documents=1, coverage=1.0, coverage_missing=[])
    base = run_negative_search(Search(), sc, **kw)
    tuned = run_negative_search(Search(), sc, cfg={"k": 1}, **kw)
    assert seen and set(seen) == {C.DEFAULT_NEG_CONFIG["k"]} and tuned.query_key == base.query_key
