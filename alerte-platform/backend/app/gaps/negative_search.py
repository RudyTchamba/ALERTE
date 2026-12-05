"""Recherche négative (doc 09 §9.5) : requêtes standardisées dans chaque langue de la KB, portée ANALYSTE, contre-preuve si hit fort.

Une recherche négative ne PROUVE jamais une absence. Cinq états, aucun ne dit « n'existe pas » :
* `strong_hit`   : un passage de la portée couvre les termes du libellé ET se classe haut dans les DEUX listes (lexicale, dense) ;
* `weak_hit`     : un passage couvre une partie des termes et se classe dans l'une des listes ;
* `no_hit`       : aucun passage pertinent, recherche COMPLÈTE et FIABLE (couverture documentaire entière, signal dense disponible,
                   aucun passage de langue indéterminée écarté, aucune requête en échec) ET seuils CALIBRÉS ;
* `inconclusive` : la recherche a tourné mais ne permet pas de conclure (seuils non calibrés, recherche dégradée/incomplète) ;
* `unavailable`  : aucune recherche n'a pu s'exécuter (portée vide, service absent, échec).
Tant qu'aucune calibration n'est fournie (`constants.CALIBRATION is None`), le verdict reste `inconclusive` : les seuils ne sont pas gelés
avant mesure (cf. docs/architecture/09, « Calibration »)."""
from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..contracts import SearchFilters, SearchScope, normalize_language
from . import constants as C

log = logging.getLogger("alerte.gaps.negative")

TOP_N = 5


@dataclass(frozen=True)
class Calibration:
    """Seuils de verdict, établis PAR MESURE (D2-cal) : jamais des valeurs choisies a priori. `source` = rapport de calibration."""

    strong_coverage: float
    strong_rank: int
    weak_coverage: float
    weak_rank: int
    source: str = ""

    @classmethod
    def from_config(cls, raw: dict[str, Any] | None) -> Calibration | None:
        if not raw:
            return None
        try:
            c = cls(float(raw["strong_coverage"]), int(raw["strong_rank"]), float(raw["weak_coverage"]), int(raw["weak_rank"]),
                    str(raw.get("source") or ""))
        except (KeyError, TypeError, ValueError):
            log.warning("calibration de recherche négative invalide : ignorée (verdict `inconclusive`)")
            return None
        if not c.source.strip():
            log.warning("calibration sans `source` (rapport de mesure) : ignorée")
            return None
        ok = 0.0 < c.weak_coverage <= c.strong_coverage <= 1.0 and 1 <= c.strong_rank <= c.weak_rank
        return c if ok else None


@dataclass
class NegativeResult:
    action_code: str | None
    queries: list[dict[str, str]]
    languages: list[str]
    kb_ids: list[str]
    corpus_documents: int
    coverage: float | None
    coverage_missing: list[str]
    top_hits: list[dict[str, Any]]
    verdict: str                              # strong_hit | weak_hit | no_hit | inconclusive | unavailable
    counter_hits: list[dict[str, Any]] = field(default_factory=list)
    query_key: str = ""
    neg_version: str | None = C.NEG_VERSION    # None = ligne historique (moteur d'avant D2), lue comme NON CALIBRÉE
    measures: dict[str, Any] = field(default_factory=dict)  # mesures brutes + raisons : alimentent le rapport de calibration

    @property
    def legacy(self) -> bool:
        return self.neg_version is None

    @property
    def effective_verdict(self) -> str:
        """Une ligne historique n'est JAMAIS réinterprétée en `no_hit` : sa conclusion d'absence n'a pas de base calibrée."""
        return "inconclusive" if self.legacy else self.verdict

    @property
    def reasons(self) -> list[str]:
        return list((self.measures or {}).get("reasons") or [])

    def statement(self, lang: str = "fr") -> str:
        return verdict_statement(self.effective_verdict, lang, kb=len(self.kb_ids), docs=self.corpus_documents,
                                 languages=self.languages, queries=len(self.queries), coverage=self.coverage,
                                 reasons=self.reasons, legacy=self.legacy)


# --------------------------------------------------------------------------- formulation (jamais « absent », « n'existe pas »)
_REASONS = {
    "fr": {"uncalibrated": "seuils de décision non calibrés", "dense_unavailable": "signal sémantique indisponible (recherche lexicale seule)",
           "coverage_incomplete": "couverture documentaire incomplète ou inconnue", "partial_failure": "une partie des requêtes a échoué",
           "und_excluded": "passages de langue indéterminée écartés", "term_coverage_unavailable": "couverture par terme non calculable",
           "scope_empty": "périmètre documentaire vide", "search_unavailable": "service de recherche indisponible",
           "all_queries_failed": "toutes les requêtes ont échoué", "no_language": "aucune langue de recherche déterminée",
           "no_passages": "aucun passage renvoyé par la recherche (langue ou périmètre à vérifier)",
           "language_exclusion_unknown": "passages écartés par la langue non comptés"},
    "en": {"uncalibrated": "decision thresholds not calibrated", "dense_unavailable": "semantic signal unavailable (lexical search only)",
           "coverage_incomplete": "document coverage incomplete or unknown", "partial_failure": "some queries failed",
           "und_excluded": "passages of undetermined language were excluded", "term_coverage_unavailable": "term coverage could not be computed",
           "scope_empty": "empty document scope", "search_unavailable": "search service unavailable",
           "all_queries_failed": "all queries failed", "no_language": "no search language could be determined",
           "no_passages": "the search returned no passage at all (check language or scope)",
           "language_exclusion_unknown": "passages excluded by language were not counted"},
}


def _why(reasons: list[str], lang: str) -> str:
    table = _REASONS["fr" if lang == "fr" else "en"]
    return "; ".join(table.get(r, r) for r in reasons)


def verdict_statement(verdict: str, lang: str = "fr", *, kb: int = 0, docs: int = 0, languages: list[str] | None = None,
                      queries: int = 0, coverage: float | None = None, reasons: list[str] | None = None, legacy: bool = False) -> str:
    """Phrase d'un résultat de recherche négative. Décrit CE QUI A ÉTÉ CHERCHÉ et le résultat ; n'affirme jamais l'inexistence."""
    fr = lang == "fr"
    cov = ("n/d" if fr else "n/a") if coverage is None else f"{coverage:.0%}"
    langs = ", ".join(languages or []) or ("n/d" if fr else "n/a")
    where = (f"{kb} base(s), {docs} documents ; langues {langs} ; {queries} requêtes ; couverture documentaire attendue : {cov}" if fr
             else f"{kb} KB, {docs} documents; languages {langs}; {queries} queries; expected-document coverage: {cov}")
    why = _why(reasons or [], lang)
    if legacy:
        return (f"Recherche négative enregistrée par une version antérieure du moteur, non calibrée ({where}) : l'absence n'est pas établie."
                if fr else f"Negative search recorded by an earlier engine version, not calibrated ({where}): absence is not established.")
    if verdict == "strong_hit":
        return (f"Passage pertinent trouvé dans le corpus ({where}) : contre-preuve à examiner." if fr
                else f"Relevant passage found in the corpus ({where}): counter-evidence to review.")
    if verdict == "weak_hit":
        return (f"Passage possiblement pertinent trouvé dans le corpus ({where}) : l'absence n'est pas établie, vérification humaine requise."
                if fr else f"Possibly relevant passage found in the corpus ({where}): absence is not established, human review required.")
    if verdict == "no_hit":
        return (f"Aucun passage pertinent retrouvé par la recherche ({where}). Résultat de recherche, pas preuve d'inexistence." if fr
                else f"No relevant passage retrieved by the search ({where}). A search result, not proof of non-existence.")
    if verdict == "unavailable":
        return (f"Recherche négative indisponible{' : ' + why if why else ''} : l'absence n'a pas été testée." if fr
                else f"Negative search unavailable{': ' + why if why else ''}: absence was not tested.")
    return (f"Recherche non concluante ({where}){' : ' + why if why else ''} : l'absence n'est ni confirmée ni exclue." if fr
            else f"Inconclusive search ({where}){': ' + why if why else ''}: absence is neither confirmed nor excluded.")


# --------------------------------------------------------------------------- lecture des libellés HISTORIQUES (jamais de réécriture)
# Le moteur d'avant D2 ajoutait à la description d'une lacune la phrase « Non trouvé dans le corpus (…) » quel que soit son verdict, avec des
# seuils jamais calibrés. Ces phrases restent en base (données historiques) mais ne doivent plus être lues comme un constat actuel : à la
# LECTURE, cette phrase exacte est remplacée par la formulation « enregistrée par une version antérieure, non calibrée ».
_LEGACY_FR = re.compile(r"Non trouvé dans le corpus \((\d+) base\(s\), (\d+) documents ; langues (.*?) ; (\d+) requêtes\) ; "
                        r"couverture documentaire attendue : (n/d|\d+%)\.\s*$")
_LEGACY_EN = re.compile(r"Not found in the corpus \((\d+) KB, (\d+) documents; languages (.*?); (\d+) queries\); "
                        r"expected-document coverage: (n/a|\d+%)\.\s*$")


def neutralize_legacy_statement(text: str | None) -> str | None:
    """Remplace, en FIN de texte, la phrase historique « Non trouvé dans le corpus (…) » par la formulation prudente d'une ligne non
    calibrée. Pur, idempotent, sans effet sur tout autre texte (dont les phrases du moteur actuel). Ne modifie JAMAIS la donnée stockée."""
    if not text:
        return text
    for rx, lang in ((_LEGACY_FR, "fr"), (_LEGACY_EN, "en")):
        m = rx.search(text)
        if m:
            kb, docs, langs, queries, cov = m.groups()
            languages = [x for x in langs.split(", ") if x and x not in ("n/d", "n/a")]
            coverage = None if cov in ("n/d", "n/a") else int(cov.rstrip("%")) / 100
            new = verdict_statement("inconclusive", lang, kb=int(kb), docs=int(docs), languages=languages, queries=int(queries),
                                    coverage=coverage, legacy=True)
            return text[:m.start()] + new
    return text


def legacy_safe_description(description: str | None, edited_fields: list[str] | None = None) -> str:
    """Description lue par l'interface, les rapports et les prompts. Un texte ÉDITÉ par un humain n'est jamais touché."""
    if "description" in (edited_fields or []):
        return description or ""
    return neutralize_legacy_statement(description) or ""


def combine_verdicts(verdicts: list[str]) -> str:
    """Plusieurs recherches pour une même lacune : la lecture la PLUS PRUDENTE vis-à-vis d'une affirmation d'absence l'emporte."""
    order = ("strong_hit", "weak_hit", "inconclusive", "unavailable", "no_hit")
    return next((v for v in order if v in verdicts), "unavailable")


# --------------------------------------------------------------------------- requêtes
def search_languages(raw: list[str] | None, fallback: str = "fr") -> list[str]:
    """Langues de recherche : codes normalisés, dédupliqués, sans `und` (une requête ne se rédige pas en « langue indéterminée »)."""
    out: list[str] = []
    for code in raw or []:
        n = normalize_language(code)
        if n != "und" and n not in out:
            out.append(n)
    return out or [normalize_language(fallback)]


def build_queries(label: str, languages: list[str], synonyms: dict[str, list[str]] | None = None) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for lang in languages:
        for tpl in C.NEG_QUERY_TEMPLATES.get(lang, ["{label}"]):
            out.append({"lang": lang, "q": tpl.format(label=label)})
        for syn in (synonyms or {}).get(lang, []):
            out.append({"lang": lang, "q": syn})
    seen, uniq = set(), []
    for q in out:
        if (q["lang"], q["q"]) not in seen:
            seen.add((q["lang"], q["q"]))
            uniq.append(q)
    return uniq


def query_key(action_code: str | None, scope: SearchScope, queries: list[dict[str, str]]) -> str:
    """Identité d'une recherche : action, portée, requêtes ET version de la recherche (un changement de règle change la clé)."""
    return hashlib.sha256(
        f"{C.NEG_VERSION}|{action_code}|{scope.scope_hash()}|{sorted((q['lang'], q['q']) for q in queries)}".encode()).hexdigest()


# --------------------------------------------------------------------------- exécution
def _term_coverage(roots: frozenset[str] | None, text: str, roots_of: Callable[[str], frozenset[str]] | None) -> float | None:
    """Part des termes de contenu du libellé retrouvés dans le passage. `None` (non calculable) ≠ `0.0` (aucun terme en commun)."""
    if not roots or roots_of is None:
        return None
    try:
        return round(len(roots & roots_of(text)) / len(roots), 4)
    except Exception:  # noqa: BLE001 - mesure facultative : jamais bloquante
        return None


def _hit_record(h: Any, q: dict[str, str], roots: frozenset[str] | None, roots_of: Callable[[str], frozenset[str]] | None,
                language_of: Callable[[str], str | None] | None) -> dict[str, Any]:
    sig = getattr(h, "signals", None) or {}
    return {"chunk_id": h.chunk_id, "document_version_id": h.document_version_id, "kb_id": h.kb_id, "doc_code": h.doc_code,
            "article": h.article, "score": round(float(h.score), 4), "query": q["q"], "lang": q["lang"],
            "snippet": (h.snippet or h.text or "")[:300], "lexical_rank": sig.get("lexical"), "dense_rank": sig.get("dense"),
            "degraded": bool(sig.get("degraded", True)),
            "language": normalize_language(language_of(h.chunk_id)) if language_of else None,
            "term_coverage": _term_coverage(roots, h.text or h.snippet or "", roots_of)}


def classify_hit(rec: dict[str, Any], cal: Calibration) -> str | None:
    """`strong` / `weak` / None pour UN passage, selon une calibration EXPLICITE. Les trois mesures portent sur le MÊME passage."""
    cov, lex, dense = rec.get("term_coverage"), rec.get("lexical_rank"), rec.get("dense_rank")
    if cov is None:
        return None
    if cov >= cal.strong_coverage and lex is not None and dense is not None and lex <= cal.strong_rank and dense <= cal.strong_rank:
        return "strong"
    if cov >= cal.weak_coverage and ((lex is not None and lex <= cal.weak_rank) or (dense is not None and dense <= cal.weak_rank)):
        return "weak"
    return None


def decide(hits: list[dict[str, Any]], m: dict[str, Any], cal: Calibration | None) -> tuple[str, list[dict[str, Any]], list[str]]:
    """Règle de verdict. Renvoie (verdict, passages « forts », raisons de non-conclusion). Pure : testable sans moteur de recherche."""
    reasons: list[str] = []
    if m["queries_run"] == 0 or m["queries_failed"] == m["queries_run"]:
        return "unavailable", [], ["all_queries_failed"] if m["queries_run"] else ["no_language"]
    if cal is None:
        reasons.append("uncalibrated")
    if m["queries_failed"]:
        reasons.append("partial_failure")
    if not hits:
        reasons.append("no_passages")  # une recherche dense renvoie toujours des voisins : zéro passage = langue/portée à vérifier, pas une absence
    elif not m["dense_available"]:
        reasons.append("dense_unavailable")
    if m["coverage"] is None or m["coverage"] < 1.0:
        reasons.append("coverage_incomplete")
    if m["excluded_und"]:
        reasons.append("und_excluded")
    if not m["language_check_complete"]:
        reasons.append("language_exclusion_unknown")  # on ne sait pas si des passages (dont `und`) ont été écartés par le filtre de langue
    if hits and m["max_term_coverage"] is None:
        reasons.append("term_coverage_unavailable")
    if cal is None:
        return "inconclusive", [], reasons
    kinds = {h["chunk_id"]: classify_hit(h, cal) for h in hits}
    strong = [h for h in hits if kinds[h["chunk_id"]] == "strong"]
    if strong:
        return "strong_hit", strong, reasons
    if any(k == "weak" for k in kinds.values()):
        return "weak_hit", [], reasons
    return ("no_hit" if not [r for r in reasons if r != "uncalibrated"] else "inconclusive"), [], reasons


def run_negative_search(search: Any, scope: SearchScope, *, action_code: str | None, label: str, languages: list[str],
                        corpus_documents: int, coverage: float | None, coverage_missing: list[str],
                        synonyms: dict[str, list[str]] | None = None, cfg: dict[str, Any] | None = None,
                        calibration: Calibration | None = None,
                        roots_of: Callable[[str], frozenset[str]] | None = None,
                        language_of: Callable[[str], str | None] | None = None) -> NegativeResult:
    """Lecture seule : n'écrit ni index, ni document, ni embedding. `roots_of` (racines des termes) et `language_of` (langue d'un chunk)
    sont facultatifs : sans eux la couverture par terme vaut `None` et aucun passage de langue écartée n'est compté."""
    # `k` vient UNIQUEMENT de la constante du moteur : `cfg` (réglages libres de l'exercice) n'en fait pas partie — un `k` libre changerait les
    # résultats sans entrer dans `query_key` (même clé, résultats différents) et pourrait être réglé a posteriori pour obtenir un verdict.
    k = int(C.DEFAULT_NEG_CONFIG["k"])
    languages = search_languages(languages)
    queries = build_queries(label, languages, synonyms)
    key = query_key(action_code, scope, queries)
    base = dict(action_code=action_code, queries=queries, languages=languages, kb_ids=sorted(scope.kb_ids),
                corpus_documents=corpus_documents, coverage=coverage, coverage_missing=coverage_missing, query_key=key)
    if scope.is_empty:
        return NegativeResult(**base, top_hits=[], verdict="unavailable",
                              measures={"reasons": ["scope_empty"], "calibrated": calibration is not None})
    lookup_failed = False

    def safe_language_of(chunk_id: str) -> str | None:  # un échec de lecture de la langue ne doit pas faire échouer la recherche
        nonlocal lookup_failed
        try:
            return language_of(chunk_id) if language_of is not None else None
        except Exception:  # noqa: BLE001
            lookup_failed = True
            return None

    lang_fn = safe_language_of if language_of is not None else None
    roots = frozenset(roots_of(label)) if roots_of is not None and label else None
    best: dict[str, dict[str, Any]] = {}
    run = failed = with_hits = 0
    excluded: dict[str, int] = {}
    language_check = language_of is not None
    for q in queries:
        run += 1
        try:
            found = list(search.search(scope, q["q"], k=k, filters=SearchFilters(languages=frozenset({q["lang"]}))))
        except Exception:  # noqa: BLE001 - une requête en échec ne fait pas tomber les autres
            log.exception("requête de recherche négative en échec")
            failed += 1
            continue
        with_hits += bool(found)
        for h in found:
            rec = _hit_record(h, q, roots, roots_of, lang_fn)
            if h.chunk_id not in best or rec["score"] > best[h.chunk_id]["score"]:
                best[h.chunk_id] = rec
        if language_of is not None:  # passages que le filtre de langue a écartés (dont `und`) : comptés, jamais ignorés en silence
            try:
                kept = {h.chunk_id for h in found}
                window = list(search.search(scope, q["q"], k=max(k, C.NEG_PROBE_K)))
                # seuls comptent les passages écartés classés AVANT le dernier passage conservé (ils auraient pu entrer dans les `k`
                # résultats) ; aucun passage conservé repéré dans la fenêtre → tous les écartés sont comptés (lecture prudente)
                kept_pos = [i for i, h in enumerate(window) if h.chunk_id in kept]
                # l'horizon n'est borné par le dernier passage conservé que si les `k` places étaient PLEINES (sinon tout passage écarté
                # aurait pu occuper une place libre) et si tous les passages conservés figurent dans la fenêtre (le filtre agit avant la
                # fusion des listes) ; dans les autres cas l'horizon est inconnu : TOUS les passages écartés sont comptés (lecture prudente)
                bounded = bool(kept_pos) and len(kept_pos) == len(kept) and len(kept) >= k
                horizon = max(kept_pos) if bounded else len(window)
                for i, h in enumerate(window):
                    if h.chunk_id in kept or i > horizon:
                        continue
                    lg = normalize_language(lang_fn(h.chunk_id))
                    if lg != q["lang"]:
                        excluded[lg] = excluded.get(lg, 0) + 1
            except Exception:  # noqa: BLE001 - mesure facultative, mais son échec est TRACÉ (raison), jamais ignoré
                log.warning("comptage des passages écartés par la langue indisponible")
                language_check = False
    all_hits = sorted(best.values(), key=lambda r: (-r["score"], r["chunk_id"]))
    covs = [h["term_coverage"] for h in all_hits if h["term_coverage"] is not None]
    lex = [h["lexical_rank"] for h in all_hits if h["lexical_rank"] is not None]
    dense = [h["dense_rank"] for h in all_hits if h["dense_rank"] is not None]
    m: dict[str, Any] = {
        "queries_run": run, "queries_failed": failed, "queries_with_hits": with_hits, "languages_queried": languages,
        "hits_total": len(all_hits), "max_term_coverage": max(covs) if covs else None,
        "best_lexical_rank": min(lex) if lex else None, "best_dense_rank": min(dense) if dense else None,
        # signal dense disponible = aucun passage marqué dégradé ET au moins un passage classé dans la liste dense : un index vectoriel vide ou
        # perdu renvoie une liste vide SANS se déclarer dégradé (filtre de langue actif) ; ce cas ne doit pas passer pour « dense disponible »
        "dense_available": bool(all_hits) and not any(h["degraded"] for h in all_hits) and bool(dense),
        "excluded_by_language": dict(sorted(excluded.items())), "excluded_und": excluded.get("und", 0), "language_check_complete": language_check and not lookup_failed,
        "coverage": coverage, "label_roots": len(roots) if roots else 0, "calibrated": calibration is not None,
        "calibration_source": calibration.source if calibration else None}
    verdict, strong, reasons = decide(all_hits, m, calibration)
    m["reasons"] = reasons
    return NegativeResult(**base, top_hits=all_hits[:TOP_N], verdict=verdict, counter_hits=strong[:TOP_N], measures=m)
