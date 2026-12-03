"""D2-sem : recherche négative contre le VRAI `HybridSearchService` (FTS5 + Chroma réels, `FixtureEmbedder` déterministe = outil de test,
PAS une IA) et le vrai runtime knowledge. Ces tests prouvent la MÉCANIQUE des états et des règles ; ils ne prouvent PAS que des seuils
sont bien calibrés (le profil de test est synthétique : voir `tests/gaps/helpers.TEST_CALIBRATION`)."""
from __future__ import annotations

import pytest
from sqlalchemy import update

from app.contracts import SearchScope, normalize_language
from app.gaps import constants as C
from app.gaps.negative_search import (
    Calibration,
    NegativeResult,
    build_queries,
    decide,
    query_key,
    run_negative_search,
    search_languages,
)
from app.knowledge.indexes import Fts5Index
from app.knowledge.models import Chunk
from app.knowledge.search import HybridSearchService
from tests.gaps.helpers import TEST_CALIBRATION
from tests.knowledge.conftest import Env as KEnv

LABEL = "diffuser l'alerte aux populations"
DOC_ALERT = ("Article 1 - Objet\nLes opérateurs de téléphonie mobile sont tenus de diffuser l'alerte aux populations sans délai "
             "et dans les langues du pays, conformément à la présente loi et aux textes pris pour son application.\n"
             "Article 2 - Sanctions\nLe manquement à ces obligations est puni conformément à la loi.\n")
DOC_OTHER = ("Article 1 - Objet\nLa présente loi organise la gestion des déchets ménagers et la collecte des ordures dans les "
             "communes, conformément aux textes en vigueur et aux décisions des conseils municipaux.\n")
# profil de test PERMISSIF sur les rangs (le FixtureEmbedder ne classe pas sémantiquement) : mécanique, pas calibration
CAL = Calibration.from_config({**TEST_CALIBRATION, "strong_rank": 40, "weak_rank": 50})


@pytest.fixture
def kenv(tmp_path):
    return KEnv(tmp_path)


def build(kenv: KEnv, *, texts: dict[str, str], languages: list[str] | None = None, embed: bool = True):
    ws = kenv.workspace()
    kb = kenv.kb(ws, languages=languages or ["fr"])
    dvs = {}
    for name, body in texts.items():
        _doc, dv = kenv.add_doc(ws, kb, f"{name}.txt", body.encode(), embed=embed, title=name)
        dvs[name] = dv
    return ws, kb, dvs


def scope(ws: str, kb: str, dvs) -> SearchScope:
    return SearchScope(ws, frozenset([kb]), frozenset(dvs), purpose="analyst")


def run(kenv: KEnv, sc: SearchScope, *, cal: Calibration | None, search=None, coverage: float | None = 1.0, languages=("fr",),
        docs: int = 2) -> NegativeResult:
    svc = search or kenv.rt.search

    def language_of(cid: str):  # noqa: ANN202
        with kenv.session() as s:
            c = kenv.rt.get_chunk(s, cid)
        return (c or {}).get("language")

    return run_negative_search(svc, sc, action_code="issue_alert", label=LABEL, languages=list(languages), corpus_documents=docs,
                               coverage=coverage, coverage_missing=[], calibration=cal, roots_of=kenv.rt.term_roots,
                               language_of=language_of)


# --------------------------------------------------------------------------- positif / ablation
def test_positive_mandate_source_is_found_as_strong_hit_by_the_real_engine(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL)
    assert r.verdict == "strong_hit" and r.counter_hits and r.counter_hits[0]["document_version_id"] == dvs["alert"]
    top = r.counter_hits[0]
    assert top["term_coverage"] >= 0.8 and top["lexical_rank"] is not None and top["dense_rank"] is not None and not top["degraded"]
    assert r.measures["dense_available"] is True and r.measures["calibrated"] is True and r.neg_version == C.NEG_VERSION


def test_near_negative_by_ablation_is_not_a_strong_hit(kenv):
    """Ablation : on retire de la portée la version qui porte la source. Le verdict ne doit plus être `strong_hit`."""
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    full = run(kenv, scope(ws, kb, dvs.values()), cal=CAL)
    ablated = run(kenv, scope(ws, kb, [dvs["other"]]), cal=CAL, docs=1)
    assert full.verdict == "strong_hit" and ablated.verdict != "strong_hit"
    assert ablated.measures["max_term_coverage"] < 0.5  # le texte restant n'a aucun terme du libellé en commun
    assert ablated.verdict == "no_hit"  # recherche complète, fiable, calibrée, sans passage pertinent


# --------------------------------------------------------------------------- non calibré / dégradé / langues
def test_without_calibration_even_a_perfect_hit_stays_inconclusive(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT})
    r = run(kenv, scope(ws, kb, dvs.values()), cal=None, docs=1)
    assert r.verdict == "inconclusive" and "uncalibrated" in r.reasons and r.counter_hits == []
    assert r.measures["calibrated"] is False and r.top_hits  # les mesures et les passages restent enregistrés pour l'audit
    assert C.CALIBRATION is None  # AUCUNE calibration livrée par défaut


def test_lexical_only_degraded_search_never_yields_strong_or_no_hit(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    degraded = HybridSearchService(kenv.factory, Fts5Index(kenv.factory), None, False, None)  # aucun embedder : lexical seul
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL, search=degraded)
    # le signal dense manque : un passage pertinent ne peut être que « faible » (le fort exige les DEUX listes)
    assert r.measures["dense_available"] is False and "dense_unavailable" in r.reasons and r.verdict == "weak_hit"
    # texte sans aucun terme commun : le lexical seul ne renvoie RIEN, ce qui ne prouve pas l'absence → non concluant
    only_other = run(kenv, scope(ws, kb, [dvs["other"]]), cal=CAL, search=degraded, docs=1)
    assert only_other.verdict == "inconclusive" and "no_passages" in only_other.reasons


def test_partial_vector_index_is_flagged_degraded(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT}, embed=True)
    _doc, dv2 = kenv.add_doc(ws, kb, "late.txt", DOC_OTHER.encode(), embed=False, title="late")  # jamais vectorisé
    r = run(kenv, scope(ws, kb, [dvs["alert"], dv2]), cal=CAL)
    assert r.measures["dense_available"] is False and "dense_unavailable" in r.reasons and r.verdict != "no_hit"


def test_undetermined_language_chunks_are_excluded_but_counted_and_block_no_hit(kenv):
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT, "other": DOC_OTHER})
    with kenv.session() as s:  # les passages du document pertinent sont de langue INDÉTERMINÉE
        s.execute(update(Chunk).where(Chunk.document_version_id == dvs["alert"]).values(language="und"))
        s.commit()
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL)
    assert r.measures["excluded_und"] > 0 and r.measures["excluded_by_language"]["und"] == r.measures["excluded_und"]
    assert r.verdict == "inconclusive" and "und_excluded" in r.reasons  # jamais « aucun passage » alors que des passages ont été écartés


def test_language_codes_are_normalised_so_FR_and_fra_do_not_silently_return_nothing(kenv):
    assert [normalize_language(x) for x in ("FR", "fr-FR", "fra", "ENG", None, "", "und")] == ["fr", "fr", "fr", "en", "und", "und", "und"]
    assert search_languages(["FR", "fra", "ENG", "und"]) == ["fr", "en"] and search_languages(["und"], "EN") == ["en"]
    ws, kb, dvs = build(kenv, texts={"alert": DOC_ALERT}, languages=["FR"])
    with kenv.session() as s:
        s.execute(update(Chunk).values(language="FR"))  # chunks stockés avec un code non canonique
        s.commit()
    r = run(kenv, scope(ws, kb, dvs.values()), cal=CAL, docs=1, languages=("FR",))
    assert r.languages == ["fr"] and r.top_hits, "le filtre de langue exact ne doit plus renvoyer zéro résultat en silence"
    assert all(q["lang"] == "fr" for q in r.queries)


def test_empty_scope_is_unavailable_never_no_hit(kenv):
    ws, kb, _ = build(kenv, texts={"alert": DOC_ALERT})
    r = run(kenv, SearchScope(ws, frozenset([kb]), frozenset(), purpose="analyst"), cal=CAL, docs=0)
    assert r.verdict == "unavailable" and r.reasons == ["scope_empty"] and r.top_hits == []


def test_all_queries_failing_is_unavailable_and_partial_failure_is_inconclusive(kenv):
    ws, kb, dvs = build(kenv, texts={"other": DOC_OTHER})
    sc = scope(ws, kb, dvs.values())

    class Broken:
        def search(self, *a, **k):  # noqa: ANN002, ANN003, ANN201
            raise RuntimeError("index indisponible")

    assert run(kenv, sc, cal=CAL, search=Broken(), docs=1).verdict == "unavailable"

    class Flaky:
        n = 0

        def search(self_, *a, **k):  # noqa: ANN002, ANN003, ANN201, N805
            self_.n += 1
            if self_.n == 1:
                raise RuntimeError("1re requête en échec")
            return kenv.rt.search.search(*a, **k)

    r = run(kenv, sc, cal=CAL, search=Flaky(), docs=1)
    assert r.verdict == "inconclusive" and "partial_failure" in r.reasons


# --------------------------------------------------------------------------- règles pures
def test_rules_are_pure_and_calibration_config_is_validated():
    m = {"queries_run": 3, "queries_failed": 0, "dense_available": True, "coverage": 1.0, "excluded_und": 0, "max_term_coverage": 0.0,
         "language_check_complete": True}
    assert decide([], m, CAL)[0] == "inconclusive"          # zéro passage renvoyé : langue/portée à vérifier, pas une absence
    assert decide([{"chunk_id": "c", "term_coverage": 0.0, "lexical_rank": 1, "dense_rank": 1}], m, CAL)[0] == "no_hit"
    assert decide([{"chunk_id": "c", "term_coverage": None, "lexical_rank": 1, "dense_rank": 1}],
                  {**m, "max_term_coverage": None}, CAL)[0] == "inconclusive"  # couverture inconnue (None) ≠ 0
    hit = {"chunk_id": "c", "term_coverage": 0.9, "lexical_rank": 2, "dense_rank": None}
    assert decide([hit], m, CAL)[0] == "weak_hit"           # fort exige les DEUX listes
    assert decide([{**hit, "dense_rank": 2}], m, CAL)[0] == "strong_hit"
    assert decide([{"chunk_id": "c", "term_coverage": 0.0, "lexical_rank": 1, "dense_rank": 1}], {**m, "coverage": 0.5}, CAL)[0] == "inconclusive"
    assert Calibration.from_config(None) is None and Calibration.from_config({"strong_coverage": 0.2}) is None
    assert Calibration.from_config({**TEST_CALIBRATION, "weak_coverage": 0.9, "strong_coverage": 0.5}) is None  # incohérente : ignorée


def test_query_key_contains_neg_version_and_queries(monkeypatch):
    sc = SearchScope("W", frozenset(["K"]), frozenset(["D"]), purpose="analyst")
    qs = build_queries("x", ["fr"])
    k1 = query_key("a", sc, qs)
    assert k1 == query_key("a", sc, qs)
    monkeypatch.setattr(C, "NEG_VERSION", "neg-next")
    assert query_key("a", sc, qs) != k1  # un changement de règle n'écrase pas silencieusement l'ancienne identité
