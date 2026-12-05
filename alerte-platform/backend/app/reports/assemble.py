"""Assemblage du contenu JSON structuré d'un rapport (doc 09 §9.10) : fonction PURE (aucun accès base/service).

Principes : constats ≠ hypothèses ; « non évalué »/« non calculé » ≠ 0 ; tout résultat de recherche négative est formulé selon son état
(« aucun passage pertinent retrouvé dans le corpus K », « non concluant », « indisponible »…), jamais comme une preuve d'inexistence ; recommandations (plan) ≠ observations ; étiquette SANS IA / REJEU quand `ai_mode != ai`."""
from __future__ import annotations

import datetime as dt
from collections import Counter
from typing import Any

from ..audit import timeline as tlm
from . import public

SCHEMA = "alerte.report/2"            # /2 : ajoute `decision_timeline` (P1) ; /1 reste lisible et rendu à l'identique
SCHEMAS_READABLE = ("alerte.report/1", "alerte.report/2")
GENERATOR_VERSION = "reports-1.2"
REPORT_TIMELINE_MAX_ENTRIES = 500     # volume borné dans le rapport (la projection admet plus) ; la troncature est visible
ABSENCE_CODES = {"G1", "G3", "G6", "G7", "G8", "G9", "G10"}
MIN_JURISDICTIONS = 2
AI_LABELS = {"scripted": "NO AI", "cassette": "REPLAY"}
SEVERITY_LABEL = {3: "risk to life or rights", 2: "delay, extra cost or poor coordination", 1: "inconvenience"}
METRIC_ORDER = ("T1", "T2", "T3", "T4", "T5", "T6")
EVIDENCE_LEVELS = {
    "documented": "documented: rule + reviewed registry + negative search with no counter-evidence",
    "observed": "observed: coordinator signal during the simulation",
    "inferred": "inferred: rule on an incomplete/proposed registry, or signal alone",
    "hypothesis": "hypothesis: proposed by an agent alone, unconfirmed",
}


def jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (dt.datetime, dt.date)):
        return obj.isoformat()
    if isinstance(obj, float) and obj != obj:  # NaN
        return None
    return obj


def ai_label(ai_mode: str | None) -> str | None:
    if ai_mode == "ai":
        return None
    return AI_LABELS.get(ai_mode or "", "AI MODE UNDETERMINED")


def pct(v: float | None) -> str:
    return "not provided" if v is None else f"{round(v * 100)}%"


_NEG_ORDER = ("strong_hit", "weak_hit", "inconclusive", "unavailable", "no_hit")  # lecture la plus prudente d'abord
_NEG_WORDING = {
    "strong_hit": "relevant passage found in corpus K{scope}: counter-evidence to review",
    "weak_hit": "possibly relevant passage found in corpus K{scope}: absence not established, human review required",
    "inconclusive": "search in corpus K inconclusive{scope}: absence neither confirmed nor excluded",
    "unavailable": "negative search unavailable: absence was not tested",
    "no_hit": "no relevant passage retrieved in corpus K{scope}: a search result, not proof of non-existence",
}


def _effective_verdict(n: dict[str, Any]) -> str:
    """Un résultat SANS version de recherche négative (ligne historique, moteur d'avant D2) n'est jamais lu comme une absence établie."""
    legacy = n.get("legacy") if "legacy" in n else n.get("neg_version") is None
    return n.get("effective_verdict") or ("inconclusive" if legacy else (n.get("verdict") or "inconclusive"))


def absence_statement(g: dict[str, Any]) -> str | None:
    """Formulation PRUDENTE du résultat de la recherche négative, selon son état (jamais « n'existe pas »). Aucune recherche négative
    enregistrée (et aucun échec consigné) → aucune formulation : on n'affirme pas qu'une recherche a eu lieu."""
    negs = g.get("negative_searches") or []
    unavailable = (g.get("detail") or {}).get("neg_status") == "unavailable"
    if not negs and not unavailable:
        return None
    verdicts = [_effective_verdict(n) for n in negs] or ["unavailable"]
    verdict = next(v for v in _NEG_ORDER if v in verdicts)
    docs = next((n.get("corpus_documents") for n in negs if n.get("corpus_documents") is not None), None)
    cov = next((n.get("corpus_coverage") for n in negs if n.get("corpus_coverage") is not None), g.get("corpus_coverage"))
    scope = f" ({docs} documents; coverage {pct(cov)})" if docs is not None else (f" (coverage {pct(cov)})" if negs else "")
    text = _NEG_WORDING[verdict].format(scope=scope)
    if any(n.get("legacy") or ("neg_version" in n and n["neg_version"] is None) for n in negs):
        text += " — recorded by an earlier engine version (not calibrated)"
    reg = g.get("registry_state")
    if reg and reg != "reviewed_complete":
        text += f" — mandate registry not fully reviewed (state: {reg}): not to be read as \"no mandate\""
    return text


def _names(ids: list[str], inst: dict[str, str]) -> list[str]:
    return [inst.get(i, i) for i in ids or []]


def finding_view(g: dict[str, Any], inst: dict[str, str], ai_mode: str | None) -> dict[str, Any]:
    ev = g.get("evidence") or []
    refs = [r for r in g.get("references") or [] if r.get("status") != "rejected"]
    jur = sorted({(r.get("reference") or {}).get("jurisdiction", "").strip().lower() for r in refs} - {""})
    caveats = []
    if ai_mode == "scripted" and g.get("evidence_basis") == "observed":
        caveats.append("signal from a no-AI mode: not independent of an agent, not to be read as a model observation")
    reg = g.get("registry_state")
    if g.get("code") in ABSENCE_CODES and reg and reg != "reviewed_complete":
        caveats.append(f"mandate registry not fully reviewed (state: {reg}): not to be read as \"no mandate\"")
    if g.get("cause") in ("documentary", "artifact"):
        caveats.append("cause: " + ("documentary (insufficient coverage)" if g["cause"] == "documentary"
                                   else "search artifact (in-scope document not retrieved): not an institutional gap"))
    return {
        "id": g.get("id"), "fingerprint": g.get("fingerprint"), "code": g.get("code"), "category": g.get("category"),
        "title": g.get("title"), "description": g.get("description"), "domain": g.get("domain"),
        "institutions": _names(g.get("institution_ids"), inst), "institution_ids": g.get("institution_ids") or [],
        "action_code": g.get("action_code"), "severity": g.get("severity"), "confidence": g.get("confidence"),
        "evidence_basis": g.get("evidence_basis"), "validation_status": g.get("validation_status"),
        "origin": g.get("origin"), "registry_state": g.get("registry_state"), "cause": g.get("cause"),
        "consequence": g.get("consequence"), "corpus_coverage": g.get("corpus_coverage"),
        # un passage ramené par la recherche négative (rôle `context`) n'est PAS une source de la lacune : il est listé à part, « à examiner »
        "sources": [e for e in ev if (e.get("kind") == "mandate" and e.get("role") != "counter")
                    or (e.get("kind") == "chunk" and e.get("role") == "supports")],
        "context_evidence": [e for e in ev if e.get("kind") == "chunk" and e.get("role") == "context"],
        "trace": [e for e in ev if e.get("kind") in ("event", "message", "decision", "coordinator_signal")],
        "counter_evidence": [e for e in ev if e.get("role") == "counter"],
        "absence_statement": absence_statement(g), "caveats": caveats,
        "references_status": "sufficient" if len(jur) >= MIN_JURISDICTIONS else "insufficient_sources",
        "references_jurisdictions": jur,
    }


def _metric_view(m: dict[str, Any] | None) -> dict[str, Any]:
    if not m or m.get("status") != "computed":
        return {"status": "not_computed", "value": None, "passed": None,
                "reason": (m or {}).get("reason") or "not run", "text": "not computed"}
    out = {k: m.get(k) for k in ("value", "passed", "numerator", "denominator", "threshold", "llm_calls", "wall_seconds",
                                 "kappa", "confidence_interval", "recall_at_5", "recall_at_10", "mrr", "ndcg_at_10",
                                 "n_questions", "note")}
    return {"status": "computed", "reason": None, **out,
            "text": "computed value" if m.get("value") is not None else "not computed"}


def assemble(inp: dict[str, Any]) -> dict[str, Any]:
    """`inp` : report{title,version_no,id,confidentiality,generated_at,parent_version_no}, exercise{id,code,title,ai_mode,
    snapshot_sha256,commitment_sha256}, snapshot, ledger{head_seq,head_hash,verify,events}, events, gaps (None = service
    indisponible), kb{inventory,coverage}, scorecard, metrics, prior_links."""
    rp, ex, led = inp["report"], inp["exercise"], inp["ledger"]
    snap = inp.get("snapshot") or {}
    ai_mode = ex.get("ai_mode")
    label = ai_label(ai_mode)
    inst = {i["id"]: f"{i.get('code', '')} — {i.get('name', '')}".strip(" —") for i in snap.get("institutions", [])}
    events = inp.get("events") or []
    gaps = inp.get("gaps")
    verify = led.get("verify") or {}

    all_f: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for g in gaps or []:
        if g.get("validation_status") == "rejected":
            rejected.append({"id": g.get("id"), "title": g.get("title"), "fingerprint": g.get("fingerprint")})
            continue
        all_f.append(g)
    is_hyp = lambda g: g.get("evidence_basis") == "hypothesis" or g.get("origin") == "agent_hypothesis"  # noqa: E731
    key = lambda v: (-(v.get("severity") or 0), v.get("code") or "", v.get("id") or "")  # noqa: E731
    findings = sorted((finding_view(g, inst, ai_mode) for g in all_f if not is_hyp(g)), key=key)
    hyps = sorted((finding_view(g, inst, ai_mode) for g in all_f if is_hyp(g)), key=key)

    # --- métriques d'exécution tirées du ledger
    decisions = [e for e in events if e["type"] == "DECISION"]
    cites = [c for e in events if e["type"] == "CITATION_CHECK" for c in (e.get("payload") or {}).get("citations") or []]
    llm = [e["payload"] for e in events if e["type"] == "LLM_CALL"]
    models = sorted({f"{p.get('provider')}/{p.get('model')}" for p in llm if p.get("model")})
    cover_unavail = gaps is None

    summary = {
        "gaps_available": not cover_unavail,
        "findings_count": None if cover_unavail else len(findings),
        "hypotheses_count": None if cover_unavail else len(hyps),
        "rejected_count": None if cover_unavail else len(rejected),
        "findings_by_severity": {str(s): sum(1 for f in findings if f["severity"] == s) for s in (3, 2, 1)},
        "findings_by_status": dict(Counter(f["validation_status"] for f in findings)),
        "decisions_count": len(decisions),
        "citations_checked": len(cites),
        "citations_verified": sum(1 for c in cites if c.get("pass") is True) if cites else None,
        "citations_text": (f"{sum(1 for c in cites if c.get('pass') is True)} / {len(cites)} citations verified" if cites
                           else "not computed (no citation verified)"),
        "highlights": [f"{f['code']} · {f['title']} (severity {f['severity']}, {f['validation_status']})" for f in findings[:5]],
    }

    injects = (snap.get("scenario") or {}).get("injects", [])
    derivations = Counter(d.get("derivation") for i in injects for d in i.get("demands") or [])
    kb = inp.get("kb") or {}
    cov = kb.get("coverage") or {}
    context = {
        "exercise": {"id": ex.get("id"), "code": ex.get("code"), "title": ex.get("title")},
        "scenario": {k: (snap.get("scenario") or {}).get(k) for k in ("code", "title", "language")} | {"injects": len(injects)},
        "institutions": [{"code": i.get("code"), "name": i.get("name"), "kind": i.get("kind")} for i in snap.get("institutions", [])],
        "seats": [{"code": s.get("code"), "institution": inst.get(s.get("institution_id"), s.get("institution_id")),
                   "controller": s.get("controller")} for s in snap.get("seats", [])],
        "knowledge_bases": [{"code": k.get("code"), "name": k.get("name"), "documents": len(k.get("document_version_ids") or [])}
                            for k in snap.get("kb", [])],
        "models": models, "ai_mode": ai_mode,
    }
    methodology = {
        "evidence_levels": EVIDENCE_LEVELS,
        "rules": ["G1 orphaned responsibility", "G2 overlapping mandates", "G3 missing procedure", "G4 missing dependency",
                  "G5 conflicting objectives", "G6 liability", "G7 inclusion", "G8 AI oversight",
                  "G9 channel security", "G10 cross-border"],
        "negative_search": "An absence is tested by searching the exercise corpus. The result is one of: relevant passage found "
                           "(counter-evidence), possibly relevant passage found, no relevant passage retrieved, inconclusive, or unavailable. "
                           "A search never proves non-existence: with an incomplete corpus, a degraded search or uncalibrated thresholds "
                           "the result stays inconclusive.",
        "findings_vs_hypotheses": "A finding requires at least one non-agent piece of evidence; an agent proposal alone remains a hypothesis (separate section).",
        "demand_derivation": {str(k): v for k, v in derivations.items()},
        "demand_derivation_note": "`scenario_author` demands are expectations set by the scenario designer, never official obligations.",
        "ai_notice": (f"Exercise labelled {label}: the agents are not live AI models." if label else None),
    }
    plan = []
    for g in all_f:
        for a in g.get("improvement_actions") or []:
            plan.append({"gap_id": g.get("id"), "gap_title": g.get("title"), "action_id": a.get("id"),
                         "recommendation": a.get("description"), "owner": inst.get(a.get("owner_institution_id"), a.get("owner_institution_id")),
                         "due_date": a.get("due_date"), "status": a.get("status"), "kpi": a.get("kpi")})
    plan.sort(key=lambda a: (a["due_date"] or "9999", a["gap_id"] or ""))
    history = [{"gap_id": g.get("id"), "gap_title": g.get("title"), **{k: r.get(k) for k in (
        "reviewer", "action", "from_status", "to_status", "reality_label", "comment", "created_at")}}
        for g in gaps or [] for r in g.get("reviews") or []]
    history.sort(key=lambda r: (r.get("created_at") or "", r["gap_id"] or ""))
    reviews = {"history": history, "by_status": dict(Counter(f["validation_status"] for f in findings + hyps)),
               "by_reality_label": dict(Counter(r["reality_label"] for r in history if r.get("reality_label"))),
               "disputed": [f["id"] for f in findings if f["validation_status"] == "disputed"]}

    sc = inp.get("scorecard")
    scorecard = ({"status": "not_available", "note": "scorecard not available", "dimensions": []} if sc is None else {
        "status": sc.get("overall_status"), "overall_score": sc.get("overall_score"), "scale": sc.get("scale"),
        "dimensions_assessed": sc.get("dimensions_assessed"), "dimensions_total": sc.get("dimensions_total"),
        "note": sc.get("note"),
        "dimensions": [{"number": d["number"], "name": d["name"], "score": d["score"],
                        "status": "not assessed" if d["score"] is None else "assessed", "assessed": d["assessed"], "total": d["total"]}
                       for d in sc.get("dimensions", [])]})
    mets = inp.get("metrics") or {}
    metrics = {m: _metric_view(mets.get(m)) for m in METRIC_ORDER}

    limits = [
        "FICTITIOUS exercise: the scenario's events, figures and decisions are simulated; this is not a real alert.",
        f"Corpus: expected/present document coverage {pct(cov.get('ratio'))}; an absence is never proof of non-existence.",
        "Negative search is lexical/hybrid: a synonym or a document outside the corpus may be missed; human review required.",
        "Scanned documents: OCR quality may degrade extraction; the languages handled are those of the exercise knowledge bases.",
        "Improvement plan recommendations are proposals, distinct from observed findings.",
        "Integrity: any modification or tail deletion of the ledger is detectable from the last exported or published head; "
        "an administrator controlling the database, anchors and signing key could rewrite the log (not \"tamper-proof\").",
    ]
    if label:
        limits.insert(0, f"Label {label}: exercise without a live AI model (mode {ai_mode}); "
                         "signals from a no-AI mode never count as agent observations.")
    if cover_unavail:
        limits.append("The gaps service was unavailable: findings, hypotheses and improvement plan not assessed (never 0).")
    if verify and not verify.get("ok", True):
        limits.append(f"INTEGRITY ALERT: ledger verification failed ({verify.get('reason')}, first bad entry no. {verify.get('first_bad_seq')}).")
    if any(f["registry_state"] not in (None, "reviewed_complete") for f in findings + hyps):
        limits.append("Mandate registry not fully reviewed for some institutions: their absences remain candidates.")
    decision_timeline = tlm.build_timeline(
        inp.get("timeline_events"), snap, led.get("head_seq"), head_hash=led.get("head_hash"), snapshot_sha256=ex.get("snapshot_sha256"),
        ai_mode=ai_mode, verification=verify or None, max_entries=REPORT_TIMELINE_MAX_ENTRIES,
        source_error=inp.get("timeline_source_error"))
    if rp.get("confidentiality") == "public":
        # un rapport « public » n'embarque pas les textes libres du ledger (titres d'injects, actions : peuvent citer des personnes)
        for e in decision_timeline["entries"]:
            e["untrusted_text"] = {}
            for b in (e.get("fields") or {}).get("legal_basis") or []:
                b["article"] = None
        decision_timeline["free_text_withheld"] = True
    if decision_timeline["status"] != "available" or decision_timeline["truncated"]:
        limits.append(f"Decision timeline (annex A5): {decision_timeline['status']}"
                      + (f" ({decision_timeline['reason']})" if decision_timeline["reason"] else "")
                      + ("; truncated: not the complete timeline" if decision_timeline["truncated"] else "")
                      + ": never to be read as complete.")
    if sc is None or sc.get("overall_status") != "assessed":
        limits.append("Scorecard: \"not assessed\" dimensions (≠ 0).")
    for m in METRIC_ORDER:
        if metrics[m]["status"] != "computed":
            limits.append(f"Metric {m}: not computed ({metrics[m]['reason']}) — never counted as 0.")

    def _ref_block(f: dict[str, Any], g: dict[str, Any]) -> dict[str, Any]:
        rows = [{"jurisdiction": (r.get("reference") or {}).get("jurisdiction"), "instrument": (r.get("reference") or {}).get("instrument"),
                 "article": (r.get("reference") or {}).get("article"), "summary": (r.get("reference") or {}).get("summary"),
                 "binding": (r.get("reference") or {}).get("binding"), "url": (r.get("reference") or {}).get("url"),
                 "status": r.get("status"), "fit_note": r.get("fit_note")}
                for r in g.get("references") or [] if r.get("status") != "rejected"]
        n = len(f["references_jurisdictions"])
        return {"gap_id": f["id"], "gap_title": f["title"], "status": f["references_status"], "references": rows,
                "message": None if n >= MIN_JURISDICTIONS else f"insufficient international sources: {n} jurisdiction(s) found (minimum {MIN_JURISDICTIONS})"}

    by_id = {g.get("id"): g for g in all_f}
    refs = [_ref_block(f, by_id[f["id"]]) for f in findings]
    annex_ev = [{"gap_id": f["id"], "kind": e.get("kind"), "role": e.get("role"), "ref": e.get("ref"), "excerpt": e.get("excerpt")}
                for f in findings + hyps for e in (f["sources"] + f["trace"] + f["counter_evidence"] + f["context_evidence"])]
    content = jsonable({
        "schema": SCHEMA, "generator_version": GENERATOR_VERSION, "language": "en",
        "banner": label, "title": rp["title"],
        "cover": {
            "report_id": rp.get("id"), "version_no": rp["version_no"], "parent_version_no": rp.get("parent_version_no"),
            "generated_at": rp["generated_at"], "confidentiality": rp.get("confidentiality"),
            "exercise": {"id": ex.get("id"), "code": ex.get("code"), "title": ex.get("title")},
            "ai_mode": ai_mode, "ai_label": label, "snapshot_sha256": ex.get("snapshot_sha256"),
            "commitment_sha256": ex.get("commitment_sha256"),
            "ledger": {"head_seq": led.get("head_seq"), "head_hash": led.get("head_hash"), "events": led.get("events"),
                       "verify": {k: verify.get(k) for k in ("ok", "checked", "first_bad_seq", "reason", "anchor_mismatch",
                                                             "truncated_after_anchor")}},
        },
        "executive_summary": summary, "context": context, "methodology": methodology,
        "findings": findings, "hypotheses": hyps, "references": refs, "improvement_plan": plan,
        "reviews": reviews, "scorecard": scorecard, "metrics": metrics,
        "prior_analyses": {"origin": "analyse antérieure", "links": inp.get("prior_links") or []},
        "decision_timeline": decision_timeline, "limits": limits,
        "annexes": {"evidence_index": annex_ev, "kb_inventory": kb.get("inventory") or [], "kb_coverage": cov,
                    "rejected_gaps": rejected, "ledger_verification": verify},
    })
    # rapport public : liste blanche (constats confirmés seulement), source unique `public.project` ; appliquée aussi à la lecture/au rendu
    return public.project(content) if rp.get("confidentiality") == "public" else content
