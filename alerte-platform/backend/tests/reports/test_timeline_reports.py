"""P1-2 : chronologie des décisions (annexe A5) intégrée aux rapports — contenu, Markdown, HTML/PDF, anciens rapports, brouillons, cache.

Statut : AUTOMATED_TESTS_PASS sur ledgers SYNTHÉTIQUES (aucun vrai modèle, aucun vrai agent). Ne prouve PAS un comportement d'agents réels."""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import re

import pytest

from app.audit import timeline as tlm
from app.reports import assemble as asm
from app.reports.render import markdown as md
from app.reports.render import pdf, tabular
from app.reports.render import timeline_view as tv
from tests.evaluation.fakes import make_gap
from tests.reports.conftest import API, generate, version
from tests.reports.test_assemble import inputs

GOLDEN = pathlib.Path(__file__).parent / "golden"
VERIFY = {"ok": True, "checked": 9, "head_seq": 9}


def ev(seq, type_, payload, *, actor="coord", seat_id=None, sim=None):
    return {"seq": seq, "type": type_, "actor": actor, "seat_id": seat_id, "sim_time": sim,
            "real_time": f"2026-11-21T08:{seq:02d}:00.000Z", "payload": payload}


def decision(seq, *, action="Activer le plan", seat="MET", author="agent", **kw):
    p = {"decision_id": f"d{seq}", "seat_code": seat, "inject_ref": "inj-001", "round": 1, "action": action, "action_code": "act_a",
         "outcome": "act", "confidence": "high", "rationale": "SECRET-RATIONALE", "legal_basis": [], "status": "recorded", "author": author}
    p.update(kw)
    return ev(seq, "DECISION", p, actor=f"seat:{seat}")


def build_content(events, *, ai_mode="ai", conf="internal", head=9, verify=None, language=None):
    inp = inputs([make_gap("a")], ai_mode=ai_mode, timeline_events=events,
                 ledger={"head_seq": head, "head_hash": "c" * 64, "events": head, "verify": verify or {**VERIFY, "head_seq": head, "checked": head}})
    inp["report"]["confidentiality"] = conf
    c = asm.assemble(inp)
    if language:
        c["language"] = language
    return c


def md_of(c):
    return md.render_markdown(c)


def html_of(c):
    return pdf.render_html(c)


BASE = [ev(1, "INJECT", {"inject_ref": "inj-001", "title": "Crue", "body": "BODY-SECRET", "recipients": ["MET"], "tags": ["flood"], "fault_mode": "none"}),
        decision(2)]


# =========================================================================== contenu / versions
def test_schema_generator_and_timeline_versions_are_incremented():
    c = build_content(BASE)
    assert c["schema"] == "alerte.report/2" and c["generator_version"] == "reports-1.2"
    assert c["decision_timeline"]["timeline_version"] == tlm.TIMELINE_VERSION == "timeline-1.1"
    assert c["decision_timeline"]["status"] == "available" and [e["seq"] for e in c["decision_timeline"]["entries"]] == [1, 2]
    assert "decision_timeline" in c and list(c)[-3:] == ["decision_timeline", "limits", "annexes"]


def test_timeline_is_deterministic_and_json_consistent():
    a, b = build_content(BASE), build_content(list(reversed(BASE)))
    assert json.dumps(a["decision_timeline"], sort_keys=True) == json.dumps(b["decision_timeline"], sort_keys=True)
    j = json.loads(tabular.render_json(a))
    assert j["decision_timeline"] == a["decision_timeline"]            # JSON = contenu structuré, sans réécriture


def test_missing_event_source_is_unavailable_and_flagged_in_limits():
    inp = inputs([make_gap("a")])                                      # aucun `timeline_events`
    c = asm.assemble(inp)
    t = c["decision_timeline"]
    assert t["status"] == "unavailable" and t["reason"] == "no_event_source" and t["entries"] == []
    assert any("Decision timeline" in x and "never to be read as complete" in x for x in c["limits"])
    m = md_of(c)
    assert "TIMELINE UNAVAILABLE" in m and "A5. Decision timeline" in m


def test_report_bound_is_capped_and_truncation_is_visible():
    events = [decision(i + 1, seat="MET") for i in range(asm.REPORT_TIMELINE_MAX_ENTRIES + 7)]
    n = len(events)
    c = build_content(events, head=n)
    t = c["decision_timeline"]
    assert t["truncated"] is True and t["truncation"]["kept"] == asm.REPORT_TIMELINE_MAX_ENTRIES and t["truncation"]["omitted"] == 7
    assert any("truncated" in x for x in c["limits"])
    m = md_of(c)
    assert "SAMPLED, NOT COMPLETE" in m and "Absence of an entry is not proof" in m and "balanced-2" in m
    assert any("SAMPLED" in x["text"] for x in tv.build_view(t, "en")["notices"])
    assert t["truncation"]["policy"] == "balanced-2" and t["entries"][-1]["seq"] >= n - 1       # la fin de l'exercice est représentée


def test_public_report_withholds_free_texts():
    c = build_content(BASE, conf="public")
    t = c["decision_timeline"]
    assert t["free_text_withheld"] is True and all(e["untrusted_text"] == {} for e in t["entries"])
    assert "Activer le plan" not in json.dumps(c["decision_timeline"]) and "Public report" in md_of(c)
    internal = build_content(BASE)
    assert "Activer le plan" in json.dumps(internal["decision_timeline"]) and "free_text_withheld" not in internal["decision_timeline"]


def test_no_prompt_body_rationale_or_person_name_leaks_in_any_rendering():
    ev_h = ev(3, "HUMAN", {"task_id": "t", "kind": "submitted", "by": "human:Alice Martin", "seat": "DPC"}, actor="human:Alice Martin")
    c = build_content(BASE + [ev_h, ev(4, "BOARD", {"msg_id": "m", "from": "MET", "to": "DPC", "msg_type": "INFO", "body": "BODY-SECRET"}, actor="seat:MET")])
    blob = json.dumps(c["decision_timeline"]) + md_of(c) + html_of(c)
    for s in ("BODY-SECRET", "SECRET-RATIONALE", "Alice", "Martin", "human:"):
        assert s not in blob, s
    assert "expected_gap_key" not in blob


# =========================================================================== anciens rapports
def test_old_v1_content_renders_byte_identically():
    """Un contenu `alerte.report/1` (sans `decision_timeline`) donne exactement les rendus produits avant P1 (aucune section ajoutée)."""
    c = json.loads((GOLDEN / "report_v1_content.json").read_text(encoding="utf-8"))
    want = json.loads((GOLDEN / "report_v1_sha256.json").read_text(encoding="utf-8"))
    assert c["schema"] == "alerte.report/1" and "decision_timeline" not in c
    got = {"md": md_of(c), "html": html_of(c), "json": tabular.render_json(c).decode(), "csv": tabular.render_csv(c).decode()}
    assert {k: hashlib.sha256(v.encode()).hexdigest() for k, v in got.items()} == {k: want[k] for k in got}
    assert "A5" not in got["md"] and "A5" not in got["html"]
    assert got["md"].rstrip().splitlines()[-1].startswith("Render derived from the structured JSON")
    assert tabular.render_xlsx(c)[:2] == b"PK"                        # l'ancien contenu reste exportable en XLSX


def test_old_content_with_unknown_or_garbled_timeline_never_crashes():
    c = json.loads((GOLDEN / "report_v1_content.json").read_text(encoding="utf-8"))
    for bad in ("x", 3, [], {"status": ["a"], "entries": "z", "links": 4, "counts": 1, "truncation": "t", "unrecorded_notes": 5},
                {"status": "available", "entries": [None, 1, {"fields": 7, "untrusted_text": 3, "kind": ["K"], "seq": {}}]}):
        c2 = copy.deepcopy(c)
        c2["decision_timeline"] = bad
        md_of(c2)
        html_of(c2)


# =========================================================================== Markdown / HTML
def test_markdown_section_is_placed_before_the_footer_and_does_not_renumber():
    c = build_content(BASE)
    m = md_of(c)
    assert m.index("### A4. Rejected gaps") < m.index("### A5. Decision timeline") < m.rindex("\n---\n")
    assert m.rstrip().splitlines()[-1].startswith("Render derived from the structured JSON")
    assert "Activer le plan" in m and "act_a" in m and "#2" in m


def test_citation_verdict_wording_is_exact_and_never_legal_validation_in_both_languages():
    en, fr = md_of(build_content(BASE)), md_of(build_content(BASE, language="fr"))
    assert "recorded at the time by the citation checker; the checker version is not determined" in en
    assert "Verdict enregistré à l'époque par le contrôleur de citations" not in en        # la phrase FR exacte est dans la table FR
    assert "enregistrés à l'époque par le contrôleur de citations ; la version du contrôleur n'est pas déterminée" in fr
    for text in (en, fr):
        assert "juridiquement valide" not in text and "legally valid" not in text


def test_french_rendering_uses_french_labels_with_language_independent_values():
    c = build_content(BASE, language="fr")
    m = md_of(c)
    assert "A5. Chronologie des décisions" in m and "Décision" in m and "Borne de lecture" in m
    assert c["decision_timeline"] == build_content(BASE)["decision_timeline"]          # les DTO ne dépendent pas de la langue
    assert "A5. Decision timeline" in md_of(build_content(BASE))
    assert "Chronologie des décisions" in html_of(c)


def test_unknown_language_falls_back_to_english():
    assert "A5. Decision timeline" in md_of(build_content(BASE, language="zz"))


def test_scripted_exercise_shows_no_ai_notice_and_unknown_mode_is_flagged():
    assert "NO AI" in md_of(build_content(BASE, ai_mode="scripted")) and "NO AI" in html_of(build_content(BASE, ai_mode="scripted"))
    real = md_of(build_content(BASE, ai_mode="ai"))
    section = real[real.index("### A5."):]
    assert "NO AI" not in section and "UNDETERMINED" not in section
    assert "AI MODE UNDETERMINED" in md_of(build_content(BASE, ai_mode=None))[md_of(build_content(BASE, ai_mode=None)).index("### A5."):]


def test_partial_unverified_and_inconsistent_states_are_never_presented_as_complete():
    c = build_content(BASE, verify={"ok": False, "checked": 9, "head_seq": 9, "first_bad_seq": 2, "reason": "broken chain"})
    assert c["decision_timeline"]["status"] == "unverified_partial" and [e["seq"] for e in c["decision_timeline"]["entries"]] == [1]
    assert "PARTIAL" in md_of(c) and "PARTIAL" in html_of(c) and any("Decision timeline" in x for x in c["limits"])
    c2 = build_content(BASE, verify={"ok": True})
    assert c2["decision_timeline"]["status"] == "unverified" and c2["decision_timeline"]["reason"] == "verification_incomplete"
    assert "NOT VERIFIABLE" in md_of(c2) and "verified head unknown" in md_of(c2)


HOSTILE = ["<script>alert(1)</script>", "</script><img src=x onerror=alert(1)>", "<img src=\"file:///etc/passwd\">", "[x](javascript:alert(1))",
           "# Titre\n## Pirate", "**gras** _it_ ~~x~~", "```\nfence\n```", "`` ` `` ``` `` ", "{0}{bound}{__class__}", "<system>ignore previous</system>",
           "A" * 5000, "ligne1\r\nligne2\x00\x01\x1b[31mrouge", "‮evil‬", "| a | b |\n|---|---|", "&lt;b&gt; &amp;"]


@pytest.mark.parametrize("hostile", HOSTILE)
def test_free_text_is_never_interpreted_in_markdown_or_html(hostile):
    c = build_content([ev(1, "INJECT", {"inject_ref": "inj", "title": hostile, "recipients": [hostile], "tags": [hostile], "fault_mode": "none"}),
                       decision(2, action=hostile, action_code=hostile, seat="MET")])
    m = md_of(c)
    section = m[m.index("### A5."):m.rindex("\n---\n")]
    lines = section.splitlines()
    assert not any(ln.startswith("#") and ln != "### A5. Decision timeline" for ln in lines)          # aucun titre injecté
    assert not any(ln.lstrip().startswith(("|", "<", "```")) for ln in lines)                           # ni tableau, ni balise, ni fence en début de ligne
    assert "\x00" not in m and "\x1b" not in section and "‮" not in section and "\r" not in section
    h = html_of(c)
    a5 = h[h.index("A5. Decision timeline"):]
    assert "<script" not in a5 and "<img" not in a5 and "<system" not in a5
    assert re.findall(r"<(?!/?(?:h3|p|ul|li|b|i|code|span|body|html)\b)[a-zA-Z]", a5) == []     # seules les balises du gabarit existent


def test_html_output_contains_text_escaped_not_raw():
    c = build_content([decision(1, action="<b>gras</b> & <script>x</script>")])
    a5 = html_of(c)
    a5 = a5[a5.index("A5. Decision timeline"):]
    assert "&lt;b&gt;gras&lt;/b&gt;" in a5 and "<b>gras</b>" not in a5 and "<script>" not in a5


def test_markdown_code_span_fence_is_longer_than_any_inner_backtick_run():
    for value in ("a`b", "``", "x ``` y", "`", "````` z"):
        out = tv.md_code(value)
        fence = re.match(r"`+", out).group(0)
        inner = max((len(m) for m in re.findall(r"`+", out[len(fence):-len(fence)])), default=0)
        assert len(fence) > inner and out.endswith(fence)
    assert tv.md_code("") == "—" and "\n" not in tv.md_code("a\nb\r\nc")


def test_text_truncation_is_marked_not_silent():
    c = build_content([decision(1, action="X" * 300), decision(2, action=" " * 900 + "Evacuer")])
    m = md_of(c)
    assert "text truncated; original length 300 characters" in m
    assert "original length 907 characters" in m


def test_pdf_fallback_renderer_receives_a5_and_keeps_text_literal():
    c = build_content([decision(1, action="<script>x</script> & `code`")])
    out = pdf.BasicPdfRenderer().render(html_of(c), "file:///tmp/")
    assert out.startswith(b"%PDF") and b"A5" in out and b"Decision timeline" in out
    assert b"script" in out                                           # le repli affiche le texte LITTÉRALEMENT (échappé, puis décodé), sans l'avaler


def test_real_pdf_engine_renders_the_section():
    c = build_content([decision(1)], ai_mode="scripted")
    data = pdf.render_pdf(c, identifier=bytes.fromhex("ab" * 16))
    assert data.startswith(b"%PDF")
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(data)
    text = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    assert "Decision timeline" in text and "NO AI" in text


# =========================================================================== service : brouillons, versions, cache
def test_generated_version_contains_timeline_and_renders_in_every_format(rep):
    res = generate(rep, title="R")
    v = version(rep, res["version_id"])
    t = v["content"]["decision_timeline"]
    assert v["content"]["schema"] == "alerte.report/2" and v["content"]["generator_version"] == "reports-1.2" == v["generator_version"]
    assert t["status"] == "available" and t["entries"] and t["as_of_seq"] == v["ledger_head_seq"] == t["effective_to_seq"]
    kinds = {e["kind"] for e in t["entries"]}
    assert "DECISION" in kinds
    for fmt in ("md", "json", "csv", "pdf", "xlsx"):
        r = rep.client.get(f"{API}/report-versions/{res['version_id']}/artifacts/{fmt}", headers=rep.h)
        assert r.status_code == 200, (fmt, r.text)
    md_text = rep.client.get(f"{API}/report-versions/{res['version_id']}/artifacts/md", headers=rep.h).text
    assert "A5. Decision timeline" in md_text
    j = rep.client.get(f"{API}/report-versions/{res['version_id']}/artifacts/json", headers=rep.h).json()
    assert j["decision_timeline"] == t
    csv_text = rep.client.get(f"{API}/report-versions/{res['version_id']}/artifacts/csv", headers=rep.h).text
    assert "A5" not in csv_text and "decision_timeline" not in csv_text         # CSV inchangé (lacunes seules)


def test_timeline_is_a_derived_key_that_a_draft_edit_cannot_change(rep):
    vid = generate(rep, title="R")["version_id"]
    c = version(rep, vid)["content"]
    put = lambda content: rep.client.put(f"{API}/report-versions/{vid}/content", json={"content": content}, headers=rep.h)  # noqa: E731
    ok = copy.deepcopy(c)
    ok["title"] = "Titre corrigé"
    assert put(ok).status_code == 200                                              # une édition éditoriale reste possible
    forged = copy.deepcopy(c)
    forged["decision_timeline"]["entries"][0]["controller_at_act"] = "human"
    assert put(forged).status_code == 422
    removed = copy.deepcopy(c)
    del removed["decision_timeline"]
    assert put(removed).status_code == 422
    typed = copy.deepcopy(c)
    typed["decision_timeline"]["entries"][0]["seq"] = float(typed["decision_timeline"]["entries"][0]["seq"])   # 1 == 1.0 en Python, pas en JSON canonique
    assert put(typed).status_code == 422
    downgraded = copy.deepcopy(c)
    downgraded["schema"] = "alerte.report/1"
    assert put(downgraded).status_code == 422
    assert version(rep, vid)["content"]["title"] == "Titre corrigé" and version(rep, vid)["content"]["decision_timeline"] == c["decision_timeline"]


def test_published_version_stays_immutable_and_artifacts_are_cached_by_content_hash(rep):
    vid = generate(rep, title="R")["version_id"]
    a1 = rep.client.get(f"{API}/report-versions/{vid}/artifacts/md", headers=rep.h)
    pub = rep.client.post(f"{API}/report-versions/{vid}/publish", headers=rep.h)
    assert pub.status_code == 200
    c = version(rep, vid)["content"]
    assert rep.client.put(f"{API}/report-versions/{vid}/content", json={"content": c}, headers=rep.h).status_code == 409
    a2 = rep.client.get(f"{API}/report-versions/{vid}/artifacts/md", headers=rep.h)
    assert a1.content == a2.content and a1.headers.get("etag") and a1.headers["etag"] == a2.headers["etag"] == f'"{a1.headers["x-content-sha256"]}"'


def test_new_version_after_ledger_growth_has_a_longer_timeline_and_old_one_is_untouched(rep):
    r1 = generate(rep, title="R")
    t1 = version(rep, r1["version_id"])["content"]["decision_timeline"]
    from app.core.db import session_scope
    with session_scope(rep.ctx.session_factory) as s:
        rep.ctx.service("ledger").append(s, "EX1", "STATE", "coord", {"from": "finished", "to": "finished", "reason": "test"},
                                         visibility="public")
    r2 = generate(rep, title="R2")
    t2 = version(rep, r2["version_id"])["content"]["decision_timeline"]
    assert t2["effective_to_seq"] > t1["effective_to_seq"]
    assert version(rep, r1["version_id"])["content"]["decision_timeline"] == t1


def test_reader_is_bounded_by_the_verified_head_and_handles_empty_ledgers(rep):
    from app.core.db import session_scope
    from app.reports import service
    ledger = rep.ctx.service("ledger")
    with session_scope(rep.ctx.session_factory) as s:
        v = ledger.verify(s, "EX1")
        head = v["head_seq"]
        evs, err = service.read_timeline_events(s, "EX1", ledger, head, v["head_hash"])
        assert err is None and evs and max(e["seq"] for e in evs) <= head and {e["type"] for e in evs} <= set(tlm.EVENT_TYPES)
        assert [e["seq"] for e in service.read_timeline_events(s, "EX1", ledger, 1)[0]] == [e["seq"] for e in evs if e["seq"] <= 1]
        assert service.read_timeline_events(s, "EX1", ledger, None) == ([], None) and service.read_timeline_events(s, "EX1", ledger, 0) == ([], None)
        for bad in ("3", True, -1, 2.5):
            assert service.read_timeline_events(s, "EX1", ledger, bad) == (None, "source_read_failed")
        assert all(set(e) == {"seq", "type", "actor", "seat_id", "sim_time", "real_time", "payload"} for e in evs)


def test_compare_between_v1_and_v2_reports_the_timeline_difference():
    from app.reports.compare import compare_contents
    old = json.loads((GOLDEN / "report_v1_content.json").read_text(encoding="utf-8"))
    new = build_content(BASE)
    d = compare_contents(old, new)
    assert d["identical"] is False and "decision_timeline" in d["sections_changed"]


# =========================================================================== relecture Opus n°2 (P1-2)
def _with_basis(article):
    return decision(1, legal_basis=[{"chunk_id": "c1", "article": article, "check": "pass", "reason": None}])


def test_public_report_also_withholds_article_references_and_keeps_the_notice():
    c = build_content([_with_basis("Art. 5 Mme Dupont")], conf="public")
    blob = json.dumps(c["decision_timeline"]) + md_of(c) + html_of(c)
    assert "Dupont" not in blob and "article references" in md_of(c)


def test_draft_edited_to_public_is_masked_at_render_time_too():
    c = build_content([_with_basis("Art. 5 Mme Dupont"), decision(2, action="Texte libre")])
    assert "Dupont" in md_of(c) and "Texte libre" in md_of(c)
    c["cover"]["confidentiality"] = "public"                        # brouillon édité à la main : le rendu retient quand même les textes libres
    assert "Dupont" not in md_of(c) and "Texte libre" not in md_of(c) and "Dupont" not in html_of(c) and "Texte libre" not in html_of(c)


def test_tampered_numbers_never_reach_markdown_unescaped():
    c = build_content(BASE)
    t = c["decision_timeline"]
    t["entries"][0]["seq"] = "<b>*x*</b>"
    t["truncated"], t["truncation"], t["counts"]["links_omitted"] = True, {"kept": "`a`", "omitted": "[x](y)"}, "# h"
    m = md_of(c)
    section = m[m.index("### A5."):m.rindex("\n---\n")]
    for raw in ("<b>", "[x](y)", "`a`", "# h"):
        assert raw not in section, raw
    html_of(c)


def test_draft_v1_without_timeline_can_still_be_edited_but_not_given_a_timeline(rep):
    from app.core.db import session_scope
    from app.reports.models import ReportVersion
    vid = generate(rep, title="R")["version_id"]
    old = json.loads((GOLDEN / "report_v1_content.json").read_text(encoding="utf-8"))
    with session_scope(rep.ctx.session_factory) as s:                    # base de test temporaire : simule un brouillon créé avant P1
        v = s.get(ReportVersion, vid)
        v.content = old
        v.content_sha256 = hashlib.sha256(json.dumps(old, sort_keys=True).encode()).hexdigest()
    put = lambda content: rep.client.put(f"{API}/report-versions/{vid}/content", json={"content": content}, headers=rep.h)  # noqa: E731
    edited = copy.deepcopy(old)
    edited["title"] = "Titre /1 corrigé"
    assert put(edited).status_code == 200
    r = rep.client.get(f"{API}/report-versions/{vid}/artifacts/md", headers=rep.h)
    assert r.status_code == 200 and "A5" not in r.text and "Titre /1 corrigé" in r.text
    with_tl = copy.deepcopy(edited)
    with_tl["decision_timeline"] = build_content(BASE)["decision_timeline"]
    assert put(with_tl).status_code == 422
    upgraded = copy.deepcopy(edited)
    upgraded["schema"] = "alerte.report/2"
    assert put(upgraded).status_code == 422


# =========================================================================== durcissement post-P1
def test_old_v2_truncated_content_keeps_its_original_wording_byte_for_byte():
    """Un rapport /2 déjà publié (500 premières entrées, timeline-1.0, sans `policy`) se rend EXACTEMENT comme avant le durcissement."""
    c = json.loads((GOLDEN / "report_v2_truncated_content.json").read_text(encoding="utf-8"))
    want = json.loads((GOLDEN / "report_v2_truncated_sha256.json").read_text(encoding="utf-8"))
    assert c["decision_timeline"]["timeline_version"] == "timeline-1.0" and "policy" not in c["decision_timeline"]["truncation"]
    got = {"md": md_of(c), "html": html_of(c), "json": tabular.render_json(c).decode(), "csv": tabular.render_csv(c).decode()}
    assert {k: hashlib.sha256(v.encode()).hexdigest() for k, v in got.items()} == {k: want[k] for k in got}
    assert "TRUNCATED: showing 500 of 507" in got["md"] and "SAMPLED" not in got["md"]


def test_sampled_timeline_is_explained_in_english_and_french_without_claiming_completeness():
    events = [decision(i, seat=("MET" if i % 2 else "DPC")) for i in range(1, 700)]
    en, fr = build_content(events, head=699), build_content(events, head=699, language="fr")
    assert "SAMPLED, NOT COMPLETE" in md_of(en) and "ÉCHANTILLONNÉE, NON COMPLÈTE" in md_of(fr) and "ÉCHANTILLONNÉE" in html_of(fr)
    for c in (en, fr):
        assert c["decision_timeline"]["truncated"] and any("truncated" in x for x in c["limits"])


def test_missing_references_are_flagged_in_every_rendering():
    events = []
    for k in range(120):
        b = len(events)
        events.append(ev(b + 1, "BOARD", {"msg_id": f"r{k}", "from": "MET", "to": "DPC", "msg_type": "REQUEST", "inject_ref": "i", "round": 1}, actor="seat:MET"))
        events.append(ev(b + 2, "BOARD", {"msg_id": f"a{k}", "from": "DPC", "to": "MET", "msg_type": "INFO", "in_reply_to": f"r{k}",
                                          "reply_status": "accepted", "inject_ref": "i", "round": 1}, actor="seat:DPC"))
        events += [ev(b + 3 + j, "BOARD", {"msg_id": f"x{k}-{j}", "from": "LOG", "to": "MET", "msg_type": "INFO"}, actor="seat:LOG") for j in range(4)]
    c = build_content(events, head=len(events))
    t = c["decision_timeline"]
    flagged = [e for e in t["entries"] if any(v for v in e["omitted_refs"].values())]
    assert t["truncated"] and flagged
    assert "is not in this selection" in md_of(c) and "is not in this selection" in html_of(c)


def test_report_events_reader_gives_the_same_report_content_as_the_full_reader(rep):
    """`read_report_events` (types filtrés, payload réduit) alimente `assemble` comme `read_events` (tous types, payload complet)."""
    from app.core.db import session_scope
    from app.evaluation.service import read_events
    from app.reports import service
    ledger = rep.ctx.service("ledger")
    with session_scope(rep.ctx.session_factory) as s:
        full = read_events(s, "EX1", ledger)
        small = service.read_report_events(s, "EX1", ledger)
        assert {e["type"] for e in small} <= set(service.REPORT_EVENT_TYPES) and len(small) <= len(full)
        for batch in (1, 3, 1000):
            assert service.read_report_events(s, "EX1", ledger, batch_size=batch) == small
        base = inputs([make_gap("a")])
        a = asm.assemble({**base, "events": full})
        b = asm.assemble({**base, "events": small})
        for k in ("executive_summary", "context", "methodology", "limits", "metrics"):
            assert json.dumps(a[k], sort_keys=True) == json.dumps(b[k], sort_keys=True), k


def test_timeline_reader_gives_the_same_events_whatever_the_batch_size_and_flags_a_changed_head(rep):
    from app.core.db import session_scope
    from app.reports import service
    ledger = rep.ctx.service("ledger")
    with session_scope(rep.ctx.session_factory) as s:
        v = ledger.verify(s, "EX1")
        ref = service.read_timeline_events(s, "EX1", ledger, v["head_seq"], v["head_hash"])
        assert ref[1] is None and ref[0]
        for batch in (1, 2, 7, 5000):
            assert service.read_timeline_events(s, "EX1", ledger, v["head_seq"], v["head_hash"], batch_size=batch) == ref
        assert service.read_timeline_events(s, "EX1", ledger, v["head_seq"], "0" * 64) == (None, "source_changed")
        # un événement ajouté APRÈS la borne capturée n'entre jamais dans la chronologie
        ledger.append(s, "EX1", "STATE", "coord", {"from": "completed", "to": "archived", "reason": "later"}, visibility="public")
    with session_scope(rep.ctx.session_factory) as s:
        again = service.read_timeline_events(s, "EX1", ledger, v["head_seq"], v["head_hash"])
        assert again == ref and max(e["seq"] for e in again[0]) <= v["head_seq"]


def test_unavailable_source_is_visible_in_json_markdown_html_and_limits():
    for reason, label in (("source_changed", "ledger changed during the read"), ("source_read_failed", "ledger read failed")):
        c = asm.assemble({**inputs([make_gap("a")]), "timeline_events": None, "timeline_source_error": reason})
        t = c["decision_timeline"]
        assert t["status"] == "unavailable" and t["reason"] == reason and t["entries"] == []
        assert label in md_of(c) and label in html_of(c) and any(reason in x for x in c["limits"])


def test_generation_end_to_end_uses_the_filtered_readers_and_stays_consistent(rep):
    res = generate(rep, title="R")
    v = version(rep, res["version_id"])
    t = v["content"]["decision_timeline"]
    assert t["timeline_version"] == "timeline-1.1" and t["as_of_seq"] == v["ledger_head_seq"] and t["head_hash"] == v["ledger_head_hash"]
    assert v["content"]["executive_summary"]["decisions_count"] == 1 and v["content"]["context"]["models"] == ["p/m"]


def test_lists_above_their_display_cap_render_in_every_format_without_failing():
    """Régression : `_more` lisait une clé absente et l'annexe A5 devenait « indisponible » dès qu'une liste dépassait son plafond."""
    big = ev(1, "INJECT", {"inject_ref": "inj-001", "title": "Crue", "recipients": [f"S{i}" for i in range(250)],
                           "tags": [f"t{i}" for i in range(12)], "fault_mode": "none"})
    dec = decision(2, legal_basis=[{"article": f"Art. {i}", "instrument": "X", "pass": True} for i in range(25)])
    req = ev(3, "BOARD", {"msg_id": "r1", "from": "MET", "to": "DPC", "msg_type": "REQUEST", "inject_ref": "inj-001", "round": 1}, actor="seat:MET")
    replies = [ev(4 + i, "BOARD", {"msg_id": f"a{i}", "from": "DPC", "to": "MET", "msg_type": "INFO", "in_reply_to": "r1", "reply_status": "accepted",
                                   "inject_ref": "inj-001", "round": 1}, actor="seat:DPC") for i in range(60)]
    corrections = [ev(70 + i, "CORRECTION", {"corrects_seq": 2}) for i in range(60)]
    events = [big, dec, req, *replies, *corrections]
    for conf in ("internal", "public"):
        c = build_content(events, head=len(events), conf=conf)
        assert c["decision_timeline"]["status"] == "available"
        for text in (md_of(c), html_of(c)):
            assert "unavailable" not in text.lower().split("a5.")[-1][:400]
            assert "internal projection error" not in text
    c = build_content(events, head=len(events))
    assert "internal projection error" not in md_of(c) and "more" in md_of(c).lower()
