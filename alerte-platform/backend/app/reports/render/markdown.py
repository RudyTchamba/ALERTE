"""Markdown canonique : dérivé du JSON structuré (déterministe, jamais édité à la main)."""
from __future__ import annotations

from typing import Any

from . import timeline_view as tlv

SEV = {3: "3 (life/rights)", 2: "2 (delay/coordination)", 1: "1 (inconvenience)"}


def _c(v: Any) -> str:
    """Cellule de tableau : une ligne, `|` échappé."""
    return ("" if v is None else str(v)).replace("|", "\\|").replace("\n", " ").strip()


def _pct(v: Any) -> str:
    return "not computed" if v is None else f"{v:.3f}" if isinstance(v, float) else str(v)


def _finding(f: dict[str, Any], out: list[str], n: str) -> None:
    out += [f"### {n} {f['title']}", "",
            f"- **Identifier**: `{f['id']}` · **fingerprint**: `{(f.get('fingerprint') or '')[:16]}` · **code**: {f.get('code')} · "
            f"**category**: {f.get('category')} · **domain**: {f.get('domain') or '—'}",
            f"- **Severity**: {SEV.get(f.get('severity'), f.get('severity'))} · **confidence**: {f.get('confidence')} · "
            f"**evidence basis**: {f.get('evidence_basis')} · **status**: {f.get('validation_status')} · **origin**: {f.get('origin')}",
            f"- **Institutions**: {', '.join(f.get('institutions') or []) or '—'}", "", f.get("description") or ""]
    if f.get("consequence"):
        out += ["", f"**Consequence**: {f['consequence']}"]
    if f.get("absence_statement"):
        out += ["", f"**Absence**: {f['absence_statement']}"]
    for cav in f.get("caveats") or []:
        out += [f"> Caveat: {cav}"]
    for label, key in (("Sources", "sources"), ("Events, messages, decisions", "trace"), ("Counter-evidence", "counter_evidence"),
                       ("Passages returned by the negative search (context, to review; not sources)", "context_evidence")):
        if f.get(key):
            out += ["", f"**{label}**", ""]
            out += [f"- [{e.get('kind')}] {_c(e.get('ref'))} — “{_c(e.get('excerpt'))}”" for e in f[key]]
    out.append("")


def render_markdown(c: dict[str, Any]) -> str:
    cv, led = c["cover"], c["cover"]["ledger"]
    ver = led.get("verify") or {}
    pub = cv.get("confidentiality") == "public"   # rapport public : les agrégats écartés sont ANNONCÉS « non publiés », jamais 0 ni vide
    out: list[str] = []
    if c.get("banner"):
        out += [f"> **{c['banner']}** — exercise without a live AI model; read accordingly (see §3 and §11).", ""]
    out += [f"# {c['title']}", "",
            "## 0. Cover page and integrity", "",
            f"- **Exercise**: {cv['exercise'].get('code')} — {cv['exercise'].get('title')} (`{cv['exercise'].get('id')}`)",
            f"- **Report**: `{cv.get('report_id')}` · **version**: {cv['version_no']}"
            + (f" (previous: {cv['parent_version_no']})" if cv.get("parent_version_no") else ""),
            f"- **Generated on**: {cv['generated_at']} · **confidentiality**: {cv.get('confidentiality')} · **generator**: {c['generator_version']}",
            f"- **AI mode**: {cv.get('ai_mode')}" + (f" — **{cv['ai_label']}**" if cv.get("ai_label") else ""),
            f"- **Snapshot fingerprint**: `{cv.get('snapshot_sha256')}`",
            f"- **Ledger head**: seq {led.get('head_seq')} · hash `{led.get('head_hash')}` ({led.get('events')} events)",
            f"- **Ledger verification**: {'intact' if ver.get('ok') else 'FAILED'} ({ver.get('checked')} entries verified)"
            + ("" if ver.get("ok") else f" — first tampered entry no. {ver.get('first_bad_seq')}: {ver.get('reason')}"), ""]
    s = c["executive_summary"]
    out += ["## 1. Executive summary", ""]
    if not s["gaps_available"]:
        out += ["Gaps service unavailable: findings not assessed.", ""]
    else:
        out += [f"- Findings: **{s['findings_count']}** (severity 3: {s['findings_by_severity']['3']}, 2: {s['findings_by_severity']['2']}, 1: {s['findings_by_severity']['1']})",
                f"- Statuses: {', '.join(f'{k} {v}' for k, v in sorted(s['findings_by_status'].items())) or '—'}",
                "- Unconfirmed hypotheses and rejected gaps: withheld in a public report" if pub else
                f"- Unconfirmed hypotheses: {s['hypotheses_count']} · rejected gaps (excluded from summary): {s['rejected_count']}"]
    out += ["- Decisions recorded and citation checks: withheld in a public report", ""] if pub else \
           [f"- Decisions recorded: {s['decisions_count']} · {s['citations_text']}", ""]
    out += [f"  - {h}" for h in s["highlights"]] + [""]
    x = c["context"]
    out += ["## 2. Exercise context", "",
            f"- Scenario: {x['scenario'].get('code')} — {x['scenario'].get('title')} ({x['scenario'].get('injects')} injects, language {x['scenario'].get('language')})",
            f"- Models: {', '.join(x['models']) or '—'}", "",
            "| Seat | Institution | Controller |", "|---|---|---|"]
    out += [f"| {_c(s_['code'])} | {_c(s_['institution'])} | {_c(s_['controller'])} |" for s_ in x["seats"]]
    out += ["", "Knowledge bases: " + (", ".join(f"{k['code']} ({k['documents']} docs)" for k in x["knowledge_bases"]) or "—"), ""]
    m = c["methodology"]
    out += ["## 3. Methodology", "", "Rules: " + "; ".join(m["rules"]) + ".", "", "Evidence levels:", ""]
    out += [f"- `{k}` : {v}" for k, v in m["evidence_levels"].items()]
    out += ["", m["negative_search"], "", m["findings_vs_hypotheses"], "", m["demand_derivation_note"]]
    if m["demand_derivation"]:
        out += ["Demand derivation: " + ", ".join(f"{k} = {v}" for k, v in m["demand_derivation"].items()) + "."]
    if m.get("ai_notice"):
        out += ["", f"**{m['ai_notice']}**"]
    out += ["", "## 4. Findings (observations)", ""]
    out += [""] if c["findings"] else ["No findings.", ""]
    for i, f in enumerate(c["findings"], 1):
        _finding(f, out, f"4.{i}")
    out += ["## 5. Unconfirmed hypotheses (agents)", "", "These items are NOT findings: no evidence independent of an agent.", ""]
    out += [] if c["hypotheses"] else (["Withheld in a public report.", ""] if pub else ["No hypotheses.", ""])
    for i, f in enumerate(c["hypotheses"], 1):
        _finding(f, out, f"5.{i}")
    out += ["## 6. International references and precedents", ""]
    for r in c["references"]:
        out += [f"### {r['gap_title']}", ""]
        if r["message"]:
            out += [f"**{r['message']}**", ""]
        out += [f"- {_c(x_['jurisdiction'])} — {_c(x_['instrument'])} {_c(x_['article'])} : {_c(x_['summary'])} {_c(x_['url'])}" for x_ in r["references"]] + [""]
    out += ["## 7. Improvement plan (recommendations, distinct from findings)", "",
            "| Gap | Recommendation | Owner | Due date | Status | KPI |", "|---|---|---|---|---|---|"]
    out += [f"| {_c(a['gap_title'])} | {_c(a['recommendation'])} | {_c(a['owner'])} | {_c(a['due_date'])} | {_c(a['status'])} | {_c(a['kpi'])} |"
            for a in c["improvement_plan"]]
    r_ = c["reviews"]
    out += ["", "## 8. Human validations and disputes", "",
            "Summary: " + (", ".join(f"{k} {v}" for k, v in sorted(r_["by_status"].items())) or "no gaps") + ".",
            "Reality labels: " + ("withheld in a public report" if pub else (", ".join(f"{k} {v}" for k, v in sorted(r_["by_reality_label"].items())) or "none")) + ".", "",
            "| Gap | Reviewer | Action | From → To | Reality | Comment |", "|---|---|---|---|---|---|"]
    out += [f"| {_c(h['gap_title'])} | {_c(h['reviewer'])} | {_c(h['action'])} | {_c(h['from_status'])} → {_c(h['to_status'])} | {_c(h['reality_label'])} | {_c(h['comment'])} |"
            for h in r_["history"]]
    sc = c["scorecard"]
    out += ["", "## 9. Scorecard (13 ITU AI Readiness dimensions)", ""]
    if sc["status"] == "withheld":
        out += ["Scorecard withheld in a public report.", ""]
    elif sc["status"] == "not_available":
        out += ["Scorecard not available.", ""]
    else:
        out += [f"Overall score: {'not assessed' if sc['overall_score'] is None else round(sc['overall_score'], 2)} "
                f"({sc['dimensions_assessed']}/{sc['dimensions_total']} dimensions assessed). \"not assessed\" is not 0.", "",
                "| No. | Dimension | Score (0–5) | State |", "|---|---|---|---|"]
        out += [f"| {d['number']} | {_c(d['name'])} | {'not assessed' if d['score'] is None else round(d['score'], 2)} | {d['status']} |" for d in sc["dimensions"]]
    out += ["", "## 10. Evaluation metrics T1–T6", "", "| Metric | State | Value | Passed | Detail |", "|---|---|---|---|---|"]
    for k, v in c["metrics"].items():
        out += [f"| {k} | {'computed' if v['status'] == 'computed' else 'not computed'} | {_pct(v['value'])} | "
                f"{'—' if v['passed'] is None else ('yes' if v['passed'] else 'no')} | {_c(v.get('reason') or v.get('note') or '')} |"]
    pa = c["prior_analyses"]
    if pa["links"]:
        out += ["", "### Link to prior analyses (origin: prior analysis)", ""]
        out += [f"- {_c(x_['relation'])}: gap `{x_['gap_id']}` ↔ “{_c(x_['finding_title'])}” ({_c(x_.get('report_title'))}, p. {x_.get('source_page')})" for x_ in pa["links"]]
    out += ["", "## 11. Limits of the analysis", ""] + [f"- {x_}" for x_ in c["limits"]]
    a = c["annexes"]
    out += ["", "## Annexes", "", "### A1. Evidence index", ""]
    out += [f"- `{e['gap_id']}` [{e['kind']}/{e['role']}] {_c(e['ref'])}" for e in a["evidence_index"]]
    out += ["", "### A2. Knowledge base inventory", ""]
    for kb in a["kb_inventory"]:
        out += [f"- **{kb.get('code')}** {kb.get('name')}"] + [f"  - {d.get('code')} — {d.get('title')} ({d.get('jurisdiction')}, licence {d.get('license')})" for d in kb.get("documents", [])]
    cov = a["kb_coverage"] or {}
    out += ["", f"Document coverage: {cov.get('present')}/{cov.get('expected')}" + (f" (missing: {', '.join(cov.get('missing') or [])})" if cov.get("missing") else ""), "",
            "### A3. Ledger verification", "", f"- Result: {'intact' if ver.get('ok') else 'failed'}; head seq {led.get('head_seq')} `{led.get('head_hash')}`",
            "", "### A4. Rejected gaps (excluded from summary)", ""] + (
        ["Withheld in a public report."] if pub else [f"- `{g['id']}` {g['title']}" for g in a["rejected_gaps"]])
    tl_view = tlv.build_view(c.get("decision_timeline"), c.get("language"), (c.get("cover") or {}).get("confidentiality") == "public")
    if tl_view is not None:           # contenu /1 : aucune section ajoutée, sortie identique
        out += tlv.render_markdown_section(tl_view)
    out += ["", "---", f"Render derived from the structured JSON (version {cv['version_no']}). Ledger head: seq {led.get('head_seq')} `{led.get('head_hash')}`.", ""]
    return "\n".join(out)
