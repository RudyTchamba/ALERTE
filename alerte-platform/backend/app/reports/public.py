"""Projection PUBLIQUE d'un rapport (liste blanche, idempotente). Source unique de ce qu'un rapport `public` peut contenir.

Décision du propriétaire : un rapport public ne publie que les CONSTATS CONFIRMÉS (code, catégorie, titre, description, sévérité,
statut, références). Il ne contient jamais : hypothèses, extraits de preuves, références COORD, relecteurs et commentaires de revue,
titres de lacunes rejetées, liens vers des analyses antérieures, texte libre du plan d'amélioration, empreintes de lacunes
(clé T3), mode de panne/surprise des injects, motifs libres d'états, noms de personnes.

Règles :
- s'applique si `Report.confidentiality == "public"` OU `cover.confidentiality == "public"` (le plus restrictif l'emporte) ;
- appliquée À L'ASSEMBLAGE et à la LECTURE/au RENDU de toute version (anciennes versions publiées comprises : la ligne en base est
  immuable, la projection se fait à la sortie) ;
- tout champ inconnu est supprimé (liste blanche, jamais liste noire) ; `project(project(x)) == project(x)`.
"""
from __future__ import annotations

import copy
from collections import Counter
from typing import Any

PROJECTION = "v1"

_TOP = ("schema", "generator_version", "language", "banner", "title")
_COVER = ("report_id", "version_no", "parent_version_no", "generated_at", "ai_mode", "ai_label", "snapshot_sha256",
          "commitment_sha256")
_FINDING = ("id", "code", "category", "title", "description", "domain", "institutions", "institution_ids", "severity", "confidence",
            "evidence_basis", "validation_status", "cause", "absence_statement", "caveats", "references_status",
            "references_jurisdictions")
_REF_ROW = ("jurisdiction", "instrument", "article", "binding", "url", "status")
# Les moteurs de rendu lisent ces clés par indexation : un champ retiré est NEUTRALISÉ (None / liste vide), jamais supprimé,
# pour que la FORME du contenu reste celle du schéma `alerte.report/2`.
_FINDING_NEUTRAL: dict[str, Any] = {"fingerprint": None, "action_code": None, "origin": None, "registry_state": None, "consequence": None,
                                    "corpus_coverage": None, "sources": [], "context_evidence": [], "trace": [], "counter_evidence": []}
_REF_NEUTRAL: dict[str, Any] = {"summary": None, "fit_note": None}
_SCORE = ("status", "overall_score", "scale", "dimensions_assessed", "dimensions_total", "note", "dimensions")
_TL_DROP_FIELDS = ("reason", "fault_mode", "surprise")
# --- listes blanches de NIVEAU 2 (le contenu d'un brouillon est éditable, un ancien contenu peut être plus riche : jamais de copie en bloc)
_SCENARIO = ("code", "title", "language", "injects")
_INSTITUTION = ("code", "name", "kind")
_SEAT = ("code", "institution", "controller")
_KB = ("code", "name", "documents")
_METRIC = ("status", "reason", "value", "passed", "numerator", "denominator", "threshold", "llm_calls", "wall_seconds", "kappa",
           "confidence_interval", "recall_at_5", "recall_at_10", "mrr", "ndcg_at_10", "n_questions", "note", "text")
_DIMENSION = ("number", "name", "score", "status", "assessed", "total")
_VERIFY = ("ok", "checked", "first_bad_seq", "reason", "anchor_mismatch", "truncated_after_anchor")
_ANNEX_VERIFY = _VERIFY + ("head_seq", "head_hash")
_KB_DOC = ("code", "title", "jurisdiction", "license", "redistribution")
_REF_BLOCK = ("gap_id", "gap_title", "status", "message")


def is_public(report_confidentiality: str | None, content: Any) -> bool:
    cover = content.get("cover") if isinstance(content, dict) else None
    norm = lambda v: v.strip().lower() if isinstance(v, str) else v  # noqa: E731  (« Public », « public » : même chose)
    return norm(report_confidentiality) == "public" or (isinstance(cover, dict) and norm(cover.get("confidentiality")) == "public")


def _clean(v: Any) -> Any:
    """Valeur « plate » : texte, nombre, booléen, None, ou liste de ces valeurs (jamais un objet imbriqué inattendu)."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, list):
        return [x for x in v if x is None or isinstance(x, (str, int, float, bool))]
    return None


def _flat(src: Any, keys: tuple[str, ...]) -> dict[str, Any]:
    return {k: _clean(src[k]) for k in keys if isinstance(src, dict) and k in src}


def _rows(items: Any, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    return [_flat(i, keys) for i in items or [] if isinstance(i, dict)]


def _context(c: Any) -> dict[str, Any]:
    c = c if isinstance(c, dict) else {}
    return {"exercise": _flat(c.get("exercise"), ("id", "code", "title")), "scenario": _flat(c.get("scenario"), _SCENARIO),
            "institutions": _rows(c.get("institutions"), _INSTITUTION), "seats": _rows(c.get("seats"), _SEAT),
            "knowledge_bases": _rows(c.get("knowledge_bases"), _KB),
            "models": [m for m in c.get("models") or [] if isinstance(m, str)], "ai_mode": _clean(c.get("ai_mode"))}


def _methodology(m: Any) -> dict[str, Any]:
    """Méthodologie : les niveaux de preuve sont la CONSTANTE du moteur (jamais le contenu stocké) ; le reste est réduit à des scalaires."""
    from .assemble import EVIDENCE_LEVELS  # import tardif (assemble importe ce module)
    m = m if isinstance(m, dict) else {}
    dd = m.get("demand_derivation")
    return {"evidence_levels": copy.deepcopy(EVIDENCE_LEVELS), "rules": [x for x in m.get("rules") or [] if isinstance(x, str)],
            "negative_search": _clean(m.get("negative_search")), "findings_vs_hypotheses": _clean(m.get("findings_vs_hypotheses")),
            "demand_derivation": {str(k): _clean(v) for k, v in dd.items()} if isinstance(dd, dict) else {},
            "demand_derivation_note": _clean(m.get("demand_derivation_note")), "ai_notice": _clean(m.get("ai_notice"))}


def _metrics(m: Any) -> Any:
    if not isinstance(m, dict):
        return {}
    return {k: _flat(v, _METRIC) for k, v in m.items() if isinstance(v, dict)}


def _scorecard(sc: Any) -> Any:
    if not isinstance(sc, dict):
        return {"dimensions": []}
    return {**_flat(sc, tuple(k for k in _SCORE if k != "dimensions")), "dimensions": _rows(sc.get("dimensions"), _DIMENSION)}


def _kb_inventory(inv: Any) -> list[dict[str, Any]]:
    return [{**_flat(k, ("code", "name")), "documents": _rows(k.get("documents"), _KB_DOC)} for k in inv or [] if isinstance(k, dict)]


def _citations_text(summary: dict[str, Any]) -> str:
    n, ok = summary.get("citations_checked"), summary.get("citations_verified")
    return f"{ok} / {n} citations verified" if n else "not computed (no citation verified)"


def _is_confirmed_finding(f: Any) -> bool:
    return isinstance(f, dict) and f.get("validation_status") == "confirmed" and f.get("evidence_basis") != "hypothesis"


def _timeline(tl: Any) -> Any:
    if not isinstance(tl, dict):
        return {"entries": [], "free_text_withheld": True}
    out = copy.deepcopy(tl)
    for e in out.get("entries") or []:
        if not isinstance(e, dict):
            continue
        e["untrusted_text"] = {}
        fields = e.get("fields")
        if isinstance(fields, dict):
            for k in _TL_DROP_FIELDS:
                if k in fields:
                    fields[k] = None
            for b in fields.get("legal_basis") or []:
                if isinstance(b, dict):
                    b["article"] = None
    out["free_text_withheld"] = True
    return out


def project(content: dict[str, Any]) -> dict[str, Any]:
    """Contenu PUBLIC dérivé de `content` (jamais modifié en place)."""
    c = content if isinstance(content, dict) else {}
    findings_in = [f for f in c.get("findings") or [] if _is_confirmed_finding(f)]
    findings = [{**_flat(f, _FINDING), **copy.deepcopy(_FINDING_NEUTRAL)} for f in findings_in]
    ids = {f.get("id") for f in findings}
    old_sum = c.get("executive_summary") if isinstance(c.get("executive_summary"), dict) else {}
    n_hyp = len(c.get("hypotheses") or []) or (old_sum.get("hypotheses_count") or 0)
    summary = {
        "gaps_available": bool(old_sum.get("gaps_available", True)),
        "findings_count": len(findings) if old_sum.get("gaps_available", True) else None,
        "hypotheses_count": n_hyp if old_sum.get("gaps_available", True) else None,
        "rejected_count": _clean(old_sum.get("rejected_count")),
        "findings_by_severity": {str(s): sum(1 for f in findings if f.get("severity") == s) for s in (3, 2, 1)},
        "findings_by_status": dict(Counter(f.get("validation_status") for f in findings)),
        "decisions_count": _clean(old_sum.get("decisions_count")), "citations_checked": _clean(old_sum.get("citations_checked")),
        "citations_verified": _clean(old_sum.get("citations_verified")),
        "citations_text": _citations_text({"citations_checked": old_sum.get("citations_checked"), "citations_verified": old_sum.get("citations_verified")}),
        "highlights": [f"{f.get('code')} · {f.get('title')} (severity {f.get('severity')}, {f.get('validation_status')})" for f in findings[:5]],
    }
    refs = []
    for blk in c.get("references") or []:
        if isinstance(blk, dict) and blk.get("gap_id") in ids:
            refs.append({**_flat(blk, _REF_BLOCK),
                         "references": [{**_flat(r, _REF_ROW), **_REF_NEUTRAL} for r in blk.get("references") or [] if isinstance(r, dict)]})
    old_rev = c.get("reviews") if isinstance(c.get("reviews"), dict) else {}
    reviews = {"history": [], "by_status": dict(Counter(f.get("validation_status") for f in findings)),
               "by_reality_label": {str(k): v for k, v in (old_rev.get("by_reality_label") if isinstance(old_rev.get("by_reality_label"), dict) else {}).items() if isinstance(v, int)},
               "disputed": []}
    sc = c.get("scorecard")
    cover_src = c.get("cover") if isinstance(c.get("cover"), dict) else {}
    cover = {**_flat(cover_src, _COVER), "confidentiality": "public", "public_projection": PROJECTION,
             "exercise": _flat(cover_src.get("exercise"), ("id", "code", "title")),
             "ledger": {**_flat(cover_src.get("ledger"), ("head_seq", "head_hash", "events")),
                        "verify": _flat((cover_src.get("ledger") if isinstance(cover_src.get("ledger"), dict) else {}).get("verify"), _VERIFY)}}
    annexes = c.get("annexes") if isinstance(c.get("annexes"), dict) else {}
    return {
        **_flat(c, _TOP), "cover": cover, "executive_summary": summary,
        "context": _context(c.get("context")), "methodology": _methodology(c.get("methodology")),
        "findings": findings, "hypotheses": [], "references": refs, "improvement_plan": [], "reviews": reviews,
        "scorecard": _scorecard(sc),
        "metrics": _metrics(c.get("metrics")),
        "prior_analyses": {"origin": _clean((c.get("prior_analyses") if isinstance(c.get("prior_analyses"), dict) else {}).get("origin")), "links": []},
        "decision_timeline": _timeline(c.get("decision_timeline")), "limits": [x for x in c.get("limits") or [] if isinstance(x, str)],
        "annexes": {"kb_inventory": _kb_inventory(annexes.get("kb_inventory")),
                    "kb_coverage": {k: _clean(v) for k, v in (annexes.get("kb_coverage") or {}).items() if not isinstance(v, (dict, list))}
                    if isinstance(annexes.get("kb_coverage"), dict) else {},
                    "ledger_verification": _flat(annexes.get("ledger_verification"), _ANNEX_VERIFY), "evidence_index": [], "rejected_gaps": []},
    }
