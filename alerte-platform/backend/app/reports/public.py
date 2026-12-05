"""Projection PUBLIQUE d'un rapport (liste blanche, idempotente). Source unique de ce qu'un rapport `public` peut contenir.

Décision du propriétaire : un rapport public ne publie que les CONSTATS CONFIRMÉS (code, catégorie, titre, description, sévérité,
statut, références). Il ne contient jamais : hypothèses, extraits de preuves, références COORD, relecteurs et commentaires de revue,
titres de lacunes rejetées, liens vers des analyses antérieures, texte libre du plan d'amélioration, empreintes de lacunes
(clé T3), mode de panne/surprise des injects, motifs libres d'états, noms de personnes.

Projection v2 : au-delà des constats, un rapport public ne révèle AUCUN agrégat qui trahirait ce qui a été écarté : ni nombre
d'hypothèses ni de lacunes rejetées, ni répartition des étiquettes de réalité, ni compteurs de décisions/citations du registre,
ni modèles utilisés, ni note chiffrée de la grille, ni métrique T3 ; les textes de méthodologie et de limites sont RECONSTRUITS à
partir des constantes du moteur (`canonical.py`), jamais recopiés du contenu stocké ; la chronologie est reconstruite par liste blanche.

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

from . import canonical as cn

PROJECTION = "v2"
WITHHELD = "withheld in a public report"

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
# --- listes blanches de NIVEAU 2 (le contenu d'un brouillon est éditable, un ancien contenu peut être plus riche : jamais de copie en bloc)
_SCENARIO = ("code", "title", "language", "injects")
_INSTITUTION = ("code", "name", "kind")
_SEAT = ("code", "institution", "controller")
_KB = ("code", "name", "documents")
# aucun décompte (numérateur/dénominateur/intervalle/kappa/appels) : ils recoupent les totaux que le résumé public retient
_METRIC = ("status", "reason", "value", "passed", "threshold", "recall_at_5", "recall_at_10", "mrr", "ndcg_at_10", "n_questions", "text")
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
            "models": [], "ai_mode": _clean(c.get("ai_mode"))}


def _methodology(m: Any, ai_mode: Any) -> dict[str, Any]:
    """Méthodologie 100 % CANONIQUE (constantes du moteur) ; seul le décompte des dérivations de demandes (propre au scénario) est lu."""
    m = m if isinstance(m, dict) else {}
    dd = m.get("demand_derivation")
    return {"evidence_levels": copy.deepcopy(cn.EVIDENCE_LEVELS), "rules": list(cn.RULES), "negative_search": cn.NEGATIVE_SEARCH,
            "findings_vs_hypotheses": cn.FINDINGS_VS_HYPOTHESES,
            "demand_derivation": {str(k): v for k, v in dd.items() if isinstance(v, int) and not isinstance(v, bool)} if isinstance(dd, dict) else {},
            "demand_derivation_note": cn.DEMAND_DERIVATION_NOTE,
            "ai_notice": cn.ai_notice(cn.ai_label(ai_mode if isinstance(ai_mode, str) else None))}


# T2 (citations vérifiées), T3 (empreintes de lacunes), T4 (lacunes réelles, dénominateur = TOUTES les lacunes jugées), T5 : calculées sur
# l'ensemble analysé, hypothèses et lacunes rejetées comprises → leur valeur recoupe les totaux retenus. Jamais publiées.
_WITHHELD_METRICS = ("T2", "T3", "T4", "T5")


def _metrics(m: Any) -> Any:
    if not isinstance(m, dict):
        return {}
    out = {k: _flat(v, _METRIC) for k, v in m.items() if isinstance(v, dict) and k not in _WITHHELD_METRICS}
    for k in _WITHHELD_METRICS:
        if isinstance(m.get(k), dict):
            out[k] = {"status": "not_computed", "value": None, "passed": None, "reason": WITHHELD, "text": "not computed"}
    return dict(sorted(out.items()))


def _scorecard(sc: Any) -> Any:
    """Les notes chiffrées de la grille agrègent TOUT ce qui a été analysé (hypothèses et lacunes rejetées comprises) : non publiées."""
    return {"status": "withheld", "overall_score": None, "scale": None, "dimensions_assessed": None, "dimensions_total": None,
            "note": WITHHELD, "dimensions": []}


def _kb_inventory(inv: Any) -> list[dict[str, Any]]:
    return [{**_flat(k, ("code", "name")), "documents": _rows(k.get("documents"), _KB_DOC)} for k in inv or [] if isinstance(k, dict)]


def _is_confirmed_finding(f: Any) -> bool:
    return isinstance(f, dict) and f.get("validation_status") == "confirmed" and f.get("evidence_basis") != "hypothesis"


_TL_SCALARS = ("timeline_version", "status", "reason", "as_of_seq", "effective_to_seq", "head_hash", "snapshot_sha256", "ai_mode", "truncated")
_TL_ENTRY = ("seq", "kind", "real_time", "sim_time", "inject_ref", "round", "seat", "institution", "controller_at_act", "controller_basis",
             "seat_controller", "controller_conflict", "corrected_by", "corrected_by_total")
# champs par type d'entrée : alignés sur la vue publique du registre (`audit/public_view.py`) ; tout le reste est NEUTRALISÉ (None / vide)
_TL_FIELDS: dict[str, tuple[str, ...]] = {
    "DECISION": ("status", "outcome", "action_code", "confidence", "legal_basis_total", "citation_checks_total"),
    "STATE": ("from", "to"),
}
_TL_COUNTS = ("candidates", "kept", "omitted", "links", "links_omitted", "corrections_target_not_projected", "beyond_bound",
              "invalid_events", "unlinked_citation_checks")
_TL_TRUNC = ("truncated", "kept", "omitted", "first_kept_seq", "last_kept_seq", "omitted_from_seq", "policy", "cap", "anchors_omitted",
             "omitted_ranges_total")


def _timeline_entry(e: dict[str, Any]) -> dict[str, Any]:
    f = e.get("fields") if isinstance(e.get("fields"), dict) else {}
    kind = e.get("kind")
    fields = {k: _clean(f[k]) for k in _TL_FIELDS.get(kind, ()) if k in f}
    if kind == "DECISION":
        fields["legal_basis"] = [{"chunk_id": _clean(b.get("chunk_id")), "article": None, "check": _clean(b.get("check")), "reason": None}
                                 for b in f.get("legal_basis") or [] if isinstance(b, dict)]
        fields["citation_checks"] = [{k: _clean(c.get(k)) for k in ("seq", "passed", "total")} for c in f.get("citation_checks") or []
                                     if isinstance(c, dict)]
    out = {k: _clean(e[k]) for k in _TL_ENTRY if k in e}
    # ni auteur, ni fournisseur de modèle, ni référence interne, ni texte libre : jamais dans un rapport public
    return {**out, "provider": None, "refs": {}, "fields": fields, "untrusted_text": {}}


def _timeline(tl: Any) -> Any:
    """Chronologie publique reconstruite par LISTE BLANCHE (jamais copiée en bloc) : forme du schéma conservée, contenu réduit."""
    tl = tl if isinstance(tl, dict) else {}        # contenu illisible : même forme (stable par ré-projection), statut « indisponible »
    ver = tl.get("verification") if isinstance(tl.get("verification"), dict) else {}
    cnt = tl.get("counts") if isinstance(tl.get("counts"), dict) else {}
    tr = tl.get("truncation") if isinstance(tl.get("truncation"), dict) else {}
    seats = [{**_flat(x, ("code", "institution", "controller")), "provider": None} for x in tl.get("seats") or [] if isinstance(x, dict)]
    return {**_flat(tl, _TL_SCALARS), "verification": _flat(ver, ("ok", "first_bad_seq", "reason")),
            "truncation": {**_flat(tr, _TL_TRUNC), "omitted_by_kind": {str(k): v for k, v in (tr.get("omitted_by_kind") or {}).items()
                                                                       if isinstance(v, int)} if isinstance(tr.get("omitted_by_kind"), dict) else {}},
            "seats": seats, "unrecorded_notes": [x for x in tl.get("unrecorded_notes") or [] if isinstance(x, str)],
            "entries": [_timeline_entry(e) for e in tl.get("entries") or [] if isinstance(e, dict)],
            "links": [_flat(ln, ("kind", "from_seq", "to_seq")) for ln in tl.get("links") or [] if isinstance(ln, dict)],
            "counts": {**_flat(cnt, _TL_COUNTS), "entries_by_kind": {str(k): v for k, v in (cnt.get("entries_by_kind") or {}).items()
                                                                    if isinstance(v, int)} if isinstance(cnt.get("entries_by_kind"), dict) else {}},
            "free_text_withheld": True}


def _limits(items: Any) -> list[str]:
    """Limites : ne subsistent que les lignes IDENTIQUES à une ligne canonique du moteur (texte fixe ou gabarit à paramètre borné)."""
    return [x for x in items or [] if isinstance(x, str) and (x in cn.LIMIT_PUBLIC_FIXED or any(p.fullmatch(x) for p in cn.LIMIT_PUBLIC_PATTERNS))]


def project(content: dict[str, Any]) -> dict[str, Any]:
    """Contenu PUBLIC dérivé de `content` (jamais modifié en place)."""
    c = content if isinstance(content, dict) else {}
    findings_in = [f for f in c.get("findings") or [] if _is_confirmed_finding(f)]
    findings = [{**_flat(f, _FINDING), **copy.deepcopy(_FINDING_NEUTRAL)} for f in findings_in]
    ids = {f.get("id") for f in findings}
    old_sum = c.get("executive_summary") if isinstance(c.get("executive_summary"), dict) else {}
    avail = bool(old_sum.get("gaps_available", True))
    summary = {
        "gaps_available": avail,
        "findings_count": len(findings) if avail else None,
        # agrégats qui trahiraient ce qui a été écarté (hypothèses, lacunes rejetées) ou l'activité du registre : jamais publiés
        "hypotheses_count": None, "rejected_count": None,
        "findings_by_severity": {str(s): sum(1 for f in findings if f.get("severity") == s) for s in (3, 2, 1)},
        "findings_by_status": dict(Counter(f.get("validation_status") for f in findings)),
        "decisions_count": None, "citations_checked": None, "citations_verified": None, "citations_text": WITHHELD,
        "highlights": [f"{f.get('code')} · {f.get('title')} (severity {f.get('severity')}, {f.get('validation_status')})" for f in findings[:5]],
    }
    refs = []
    for blk in c.get("references") or []:
        if isinstance(blk, dict) and blk.get("gap_id") in ids:
            refs.append({**_flat(blk, _REF_BLOCK),
                         "references": [{**_flat(r, _REF_ROW), **_REF_NEUTRAL} for r in blk.get("references") or [] if isinstance(r, dict)]})
    reviews = {"history": [], "by_status": dict(Counter(f.get("validation_status") for f in findings)), "by_reality_label": {}, "disputed": []}
    sc = c.get("scorecard")
    cover_src = c.get("cover") if isinstance(c.get("cover"), dict) else {}
    ai_mode = cover_src.get("ai_mode") if isinstance(cover_src.get("ai_mode"), str) else None
    label = cn.ai_label(ai_mode)          # étiquette CANONIQUE (jamais le texte stocké)
    cover = {**_flat(cover_src, _COVER), "ai_label": label, "confidentiality": "public", "public_projection": PROJECTION,
             "exercise": _flat(cover_src.get("exercise"), ("id", "code", "title")),
             "ledger": {**_flat(cover_src.get("ledger"), ("head_seq", "head_hash", "events")),
                        "verify": _flat((cover_src.get("ledger") if isinstance(cover_src.get("ledger"), dict) else {}).get("verify"), _VERIFY)}}
    annexes = c.get("annexes") if isinstance(c.get("annexes"), dict) else {}
    return {
        **_flat(c, _TOP), "banner": label, "cover": cover, "executive_summary": summary,
        "context": _context(c.get("context")), "methodology": _methodology(c.get("methodology"), ai_mode),
        "findings": findings, "hypotheses": [], "references": refs, "improvement_plan": [], "reviews": reviews,
        "scorecard": _scorecard(sc),
        "metrics": _metrics(c.get("metrics")),
        "prior_analyses": {"origin": cn.PRIOR_ORIGIN, "links": []},
        "decision_timeline": _timeline(c.get("decision_timeline")), "limits": _limits(c.get("limits")),
        "annexes": {"kb_inventory": _kb_inventory(annexes.get("kb_inventory")),
                    "kb_coverage": {k: _clean(v) for k, v in (annexes.get("kb_coverage") or {}).items() if not isinstance(v, (dict, list))}
                    if isinstance(annexes.get("kb_coverage"), dict) else {},
                    "ledger_verification": _flat(annexes.get("ledger_verification"), _ANNEX_VERIFY), "evidence_index": [], "rejected_gaps": []},
    }
