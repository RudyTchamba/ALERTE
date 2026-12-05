"""Volet D — un rapport PUBLIC est une projection en liste blanche (constats confirmés seulement), partout : assemblage, lecture de
toute version (même ancienne), comparaison, JSON/CSV/XLSX/MD/PDF, cache et gel des artefacts.

Chaque source de texte libre porte une SENTINELLE (préfixe `SENT-`) : elle ne doit apparaître dans AUCUN contenu ni artefact public,
et DOIT rester présente dans un rapport interne (pas de sur-masquage). Données SYNTHÉTIQUES : aucun vrai modèle."""
from __future__ import annotations

import io
import json
import zipfile
from typing import Any

import pytest
from sqlalchemy import select

from app.core.db import session_scope
from app.reports import public
from app.reports.models import GapPriorLink, ImportedFinding, Report, ReportArtifact
from app.reports.render import pdf as pdfr
from app.reports.render import versions as rv
from tests.evaluation.fakes import fp, make_gap, review
from tests.reports.conftest import API, generate, version
from tests.reports.conftest import rep as rep  # noqa: F401 (fixture)

S = "SENT-"


def sentinel_gaps() -> list[dict[str, Any]]:
    ev = [{"id": "ev-1", "kind": "coordinator_signal", "role": "supports", "ref": {"msg_id": S + "msgid", "page": 4},
           "excerpt": S + "excerpt", "is_agent": True},
          {"id": "ev-2", "kind": "mandate", "role": "supports", "ref": {"article": "Art. 3"}, "excerpt": S + "mandate-excerpt", "is_agent": False}]
    imp = [{"id": "imp-1", "description": S + "improvement", "owner_institution_id": "inst-1", "due_date": "2027-01-31",
            "status": "planned", "kpi": S + "kpi"}]
    refs = [{"status": "accepted", "fit_note": S + "fitnote", "reference": {"jurisdiction": j, "instrument": f"Instrument {j}", "article": "Art. 1",
                                                                          "summary": S + "libsummary", "binding": True, "url": f"https://example.org/{j}"}}
            for j in ("EU", "US")]
    return [
        make_gap("a", severity=3, status="confirmed", consequence=S + "consequence", evidence=ev, improvement_actions=imp, references=refs,
                 reviews=[{**review(S + "reviewer", "real"), "comment": S + "comment"}]),
        make_gap("b", code="G3", severity=2, title=S + "proposed-title"),
        make_gap("h", basis="hypothesis", origin="agent_hypothesis", severity=1, title=S + "hypothesis-title"),
        make_gap("rej", status="rejected", title=S + "rejected-title", reviews=[{**review("r2", "not_real", "reject", "rejected"), "comment": S + "rej-comment"}]),
    ]


@pytest.fixture
def pub(rep):  # noqa: ANN001, ANN201, F811
    rep.gaps.put(rep.ws, "EX1", sentinel_gaps())
    return rep


def text_of(content: Any) -> str:
    return json.dumps(content, ensure_ascii=False)


def assert_public_clean(txt: str) -> None:
    assert S not in txt, [txt[max(0, i - 40): i + 60] for i in [txt.find(S)]]
    for label in ("a", "b", "h", "rej"):
        assert fp(label) not in txt, f"empreinte de lacune {label} (clé T3) publiée"


def art(env, vid, fmt):  # noqa: ANN001, ANN201
    r = env.client.get(f"{API}/report-versions/{vid}/artifacts/{fmt}", headers=env.h)
    assert r.status_code == 200, (fmt, r.text)
    return r


def artifact_text(fmt: str, data: bytes) -> str:
    if fmt == "xlsx":
        z = zipfile.ZipFile(io.BytesIO(data))
        return "\n".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist())
    return data.decode("utf-8", "ignore")


def set_report(env, rid, **kw):  # noqa: ANN001, ANN201
    with session_scope(env.ctx.session_factory) as s:
        r = s.get(Report, rid)
        for k, v in kw.items():
            setattr(r, k, v)


# --------------------------------------------------------------------------- assemblage
def test_public_report_is_assembled_as_an_allow_listed_projection(pub):
    res = generate(pub, title="Public", confidentiality="public")
    v = version(pub, res["version_id"])
    c = v["content"]
    assert_public_clean(text_of(c))
    assert [f["code"] for f in c["findings"]] == ["G1"] and c["findings"][0]["validation_status"] == "confirmed"
    assert c["hypotheses"] == [] and c["improvement_plan"] == [] and c["reviews"]["history"] == []
    assert c["annexes"]["evidence_index"] == [] and c["annexes"]["rejected_gaps"] == [] and c["prior_analyses"]["links"] == []
    assert c["cover"]["confidentiality"] == "public" and c["cover"]["public_projection"] == "v2"
    s = c["executive_summary"]
    # A5 : aucun agrégat qui trahirait ce qui a été écarté (hypothèses, lacunes rejetées, étiquettes de réalité, registre, modèles, T3, notes)
    assert s["findings_count"] == 1 and s["findings_by_status"] == {"confirmed": 1}
    assert s["hypotheses_count"] is None and s["rejected_count"] is None and s["decisions_count"] is None
    assert s["citations_checked"] is None and s["citations_verified"] is None
    assert c["reviews"]["by_reality_label"] == {} and c["reviews"]["by_status"] == {"confirmed": 1}
    assert c["context"]["models"] == [] and c["scorecard"]["status"] == "withheld" and c["scorecard"]["overall_score"] is None
    assert c["metrics"]["T3"]["status"] == "not_computed" and c["metrics"]["T3"]["reason"] == public.WITHHELD
    assert all(r["fit_note"] is None and r["summary"] is None for blk in c["references"] for r in blk["references"])
    assert all(f["fingerprint"] is None and f["sources"] == [] and f["trace"] == [] for f in c["findings"])
    assert not v.get("content_projected")  # le contenu stocké EST déjà la projection


def test_internal_report_keeps_everything_no_over_masking(pub):
    c = version(pub, generate(pub, title="Interne", confidentiality="internal")["version_id"])["content"]
    txt = text_of(c)
    for needle in ("consequence", "excerpt", "improvement", "kpi", "fitnote", "reviewer", "comment", "proposed-title", "hypothesis-title", "rejected-title"):
        assert S + needle in txt, needle
    assert fp("a") in txt and "public_projection" not in c["cover"]


def test_projection_is_idempotent_and_never_mutates_its_input(pub):
    raw = version(pub, generate(pub, confidentiality="internal")["version_id"])["content"]
    before = text_of(raw)
    once = public.project(raw)
    assert text_of(raw) == before and public.project(once) == once
    assert public.is_public("public", raw) and public.is_public("internal", {"cover": {"confidentiality": "public"}})
    assert not public.is_public("restricted", raw) and not public.is_public(None, {})


# --------------------------------------------------------------------------- formats
@pytest.mark.parametrize("fmt", ["json", "csv", "xlsx", "md"])
def test_every_text_format_of_a_public_report_is_clean(pub, fmt):
    vid = generate(pub, title="Public", confidentiality="public")["version_id"]
    r = art(pub, vid, fmt)
    assert_public_clean(artifact_text(fmt, r.content))
    assert rv.is_public_stamp(art_row(pub, vid, fmt))


def art_row(env, vid, fmt):  # noqa: ANN001, ANN201
    with session_scope(env.ctx.session_factory) as s:
        return s.scalar(select(ReportArtifact.renderer).where(ReportArtifact.report_version_id == vid, ReportArtifact.format == fmt))


def test_pdf_of_a_public_report_receives_the_projection_only(pub, monkeypatch):
    seen: list[Any] = []
    real = pdfr.render_pdf
    monkeypatch.setattr(pdfr, "render_pdf", lambda content, r, identifier=None: (seen.append(text_of(content)), real(content, r, identifier=identifier))[1])
    vid = generate(pub, title="Public", confidentiality="public")["version_id"]
    art(pub, vid, "pdf")
    assert seen and all(S not in t for t in seen) and rv.is_public_stamp(art_row(pub, vid, "pdf"))


# --------------------------------------------------------------------------- anciennes versions, comparaison, cache, gel
def make_legacy_public(env):  # noqa: ANN001, ANN201
    """Version PUBLIÉE non projetée (contenu brut) d'un rapport devenu public : l'état d'une base créée avant ce correctif."""
    res = generate(env, title="Ancien", confidentiality="internal")
    rid, vid = res["report_id"], res["version_id"]
    assert env.client.post(f"{API}/report-versions/{vid}/publish", headers=env.h).status_code == 200
    return rid, vid


def test_old_published_version_of_a_public_report_is_projected_at_read_time_without_touching_the_row(pub):
    rid, vid = make_legacy_public(pub)
    raw_sha = version(pub, vid)["content_sha256"]
    set_report(pub, rid, confidentiality="public")
    v = version(pub, vid)
    assert_public_clean(text_of(v["content"]))
    assert v["content_projected"] is True and v["content_sha256"] == raw_sha          # empreinte STOCKÉE inchangée ; contenu servi = projection
    with session_scope(pub.ctx.session_factory) as s:                                 # la ligne immuable n'est jamais réécrite
        from app.reports.models import ReportVersion
        assert S + "consequence" in text_of(s.get(ReportVersion, vid).content)


def test_frozen_unsafe_public_artifact_is_regenerated_from_the_projection_and_the_old_blob_is_kept(pub):
    rid, vid = make_legacy_public(pub)
    old = art(pub, vid, "json")                                                         # rendu AVANT le correctif : non projeté, gelé
    assert S in old.content.decode() and not rv.is_public_stamp(art_row(pub, vid, "json"))
    old_blob = old.headers["x-content-sha256"]
    set_report(pub, rid, confidentiality="public")
    new = art(pub, vid, "json")
    assert_public_clean(new.content.decode())
    assert rv.is_public_stamp(art_row(pub, vid, "json")) and new.headers["etag"] != old.headers["etag"]
    assert pub.ctx.blobs.exists(old_blob)                                               # ancien blob conservé (adressage par contenu)
    again = art(pub, vid, "json")
    assert again.headers["etag"] == new.headers["etag"]                                 # gel rétabli : plus de régénération
    assert pub.client.get(f"{API}/report-versions/{vid}/artifacts/json", headers={**pub.h, "If-None-Match": new.headers["etag"]}).status_code == 304
    # un rapport INTERNE publié garde son artefact gelé, intact
    rid2, vid2 = make_legacy_public(pub)
    first = art(pub, vid2, "json")
    assert art(pub, vid2, "json").headers["etag"] == first.headers["etag"] and S in first.content.decode()


def test_compare_versions_of_a_public_report_leaks_nothing(pub):
    res1 = generate(pub, title="P", confidentiality="internal")
    pub.gaps.put(pub.ws, "EX1", sentinel_gaps() + [make_gap("h2", basis="hypothesis", origin="agent_hypothesis", title=S + "new-hypothesis")])
    res2 = generate(pub, report_id=res1["report_id"])
    raw = pub.client.get(f"{API}/reports/{res1['report_id']}/compare", params={"a": res1["version_id"], "b": res2["version_id"]}, headers=pub.h)
    assert S + "new-hypothesis" in raw.text  # avant publication : le diff interne montre l'hypothèse ajoutée (pas de sur-masquage)
    set_report(pub, res1["report_id"], confidentiality="public")
    r = pub.client.get(f"{API}/reports/{res1['report_id']}/compare", params={"a": res1["version_id"], "b": res2["version_id"]}, headers=pub.h)
    assert r.status_code == 200 and r.json()["diff"]["hypotheses"]["added"] == []
    assert_public_clean(r.text)


def test_flipping_the_cover_to_public_on_a_draft_projects_everything(pub):
    res = generate(pub, title="Brouillon", confidentiality="internal")
    vid = res["version_id"]
    content = version(pub, vid)["content"]
    content["cover"]["confidentiality"] = "public"
    assert pub.client.put(f"{API}/report-versions/{vid}/content", json={"content": content}, headers=pub.h).status_code == 200
    v = version(pub, vid)
    assert_public_clean(text_of(v["content"]))
    for fmt in ("json", "csv", "md"):
        assert_public_clean(artifact_text(fmt, art(pub, vid, fmt).content))


def test_lowering_the_cover_of_a_public_report_does_not_unpublish_it(pub):
    res = generate(pub, title="P", confidentiality="public")
    vid = res["version_id"]
    content = version(pub, vid)["content"]
    content["cover"]["confidentiality"] = "internal"
    content["findings"][0]["consequence"] = S + "injected-by-edit"
    content["hypotheses"] = [{"title": S + "injected-hypothesis"}]
    assert pub.client.put(f"{API}/report-versions/{vid}/content", json={"content": content}, headers=pub.h).status_code == 200
    assert_public_clean(text_of(version(pub, vid)["content"]))
    assert_public_clean(artifact_text("json", art(pub, vid, "json").content))


# --------------------------------------------------------------------------- confidentialité fixée, import, liens
def test_generate_refuses_a_conflicting_explicit_confidentiality(pub):
    res = generate(pub, title="P", confidentiality="public")
    r = pub.client.post(f"{API}/exercises/EX1/reports", json={"report_id": res["report_id"], "confidentiality": "internal"}, headers=pub.h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "report.confidentiality_fixed"
    generate(pub, report_id=res["report_id"], confidentiality="public")   # identique : accepté (on attend la fin du job : jamais deux générations concurrentes)
    nxt = generate(pub, report_id=res["report_id"])                       # omis : accepté
    assert version(pub, nxt["version_id"])["content"]["cover"]["confidentiality"] == "public"                                      # la confidentialité du rapport est conservée


def test_import_rejects_an_unknown_confidentiality(pub):
    f = {"file": ("r.md", b"# titre\n", "text/markdown")}
    bad = pub.client.post(f"{API}/reports/import", data={"title": "t", "confidentiality": "top-secret"}, files=f, headers=pub.h)
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "report.confidentiality_invalid"
    ok = pub.client.post(f"{API}/reports/import", data={"title": "t", "confidentiality": "restricted"}, files=f, headers=pub.h)
    assert ok.status_code == 201 and ok.json()["confidentiality"] == "restricted"


def _link(env, conf: str, label: str) -> None:  # noqa: ANN001
    with session_scope(env.ctx.session_factory) as s:
        r = Report(workspace_id=env.ws, exercise_id=None, kind="imported", title=S + "report-" + label, confidentiality=conf)
        s.add(r)
        s.flush()
        f = ImportedFinding(workspace_id=env.ws, report_id=r.id, title=S + "finding-" + label, body="")
        s.add(f)
        s.flush()
        s.add(GapPriorLink(workspace_id=env.ws, gap_id="gap-a", exercise_id="EX1", imported_finding_id=f.id, relation="newly_emerged",
                           note=S + "note-" + label))


def test_prior_analyses_never_flow_from_a_more_confidential_report_into_a_less_confidential_one(pub):
    _link(pub, "restricted", "restr")
    _link(pub, "internal", "intern")
    internal = version(pub, generate(pub, title="I", confidentiality="internal")["version_id"])["content"]["prior_analyses"]["links"]
    assert [x["finding_title"] for x in internal] == [S + "finding-intern"]
    restricted = version(pub, generate(pub, title="R", confidentiality="restricted")["version_id"])["content"]["prior_analyses"]["links"]
    assert {x["finding_title"] for x in restricted} == {S + "finding-intern", S + "finding-restr"}
    public_c = version(pub, generate(pub, title="P", confidentiality="public")["version_id"])["content"]
    assert public_c["prior_analyses"]["links"] == []
    assert_public_clean(text_of(public_c))


# --------------------------------------------------------------------------- liste blanche PROFONDE, casse de la confidentialité
@pytest.mark.parametrize("cover_value", ["Public", " public ", "PUBLIC"])
def test_cover_confidentiality_is_normalised(cover_value):
    assert public.is_public(None, {"cover": {"confidentiality": cover_value}})
    assert public.is_public(cover_value, {})
    assert not public.is_public("restricted", {"cover": {"confidentiality": "internal"}})


def test_projection_is_a_deep_allow_list_for_every_section():
    """Un contenu ancien/édité peut porter des clés imprévues à n'importe quel niveau : aucune ne survit à la projection."""
    s = S + "planted"
    c = {"cover": {"confidentiality": "public", "title": "T", "secret_cover": s, "exercise": {"id": "e", "code": "EX", "title": "x", "notes": s},
                   "ledger": {"head_seq": 3, "head_hash": "h", "events": 3, "verify": {"ok": True, "checked": 3, "internal": s}}},
         "context": {"exercise": {"id": "e", "code": "EX", "title": "x", "facilitator_notes": s},
                     "scenario": {"code": "SC", "title": "t", "language": "fr", "injects": 3, "answer_key": s},
                     "institutions": [{"code": "I", "name": "n", "kind": "k", "contact": s}], "seats": [{"code": "S", "institution": "I", "controller": "human", "token": s}],
                     "knowledge_bases": [{"code": "K", "name": "n", "documents": 2, "path": s}], "models": ["qwen", {"x": s}], "ai_mode": "real", "debug": s},
         "methodology": {"evidence_levels": {"x": s}, "rules": ["G1", {"x": s}], "ai_notice": {"x": s}, "demand_derivation": {"a": {"x": s}}},
         "metrics": {"T1": {"status": "computed", "value": 0.9, "raw_rows": [s], "note": "ok", "extra": {"k": s}}},
         "scorecard": {"dimensions": [{"number": 1, "name": "n", "score": 0.5, "status": "ok", "assessed": 1, "total": 2, "private": s}], "private_total": s},
         "limits": ["limite", {"leak": s}],
         "annexes": {"kb_inventory": [{"code": "K", "name": "n", "documents": [{"code": "D", "title": "t", "license": "l", "local_path": s}], "root": s}],
                     "kb_coverage": {"covered": 3, "nested": {"x": s}}, "ledger_verification": {"ok": True, "checked": 3, "trace": s},
                     "evidence_index": [{"x": s}], "rejected_gaps": [{"x": s}], "other": s},
         "findings": [{"id": "f", "code": "G1", "title": "t", "validation_status": "confirmed", "evidence_basis": "documentary", "severity": 3,
                       "description": ["a", {"nested": s}], "unexpected": s}],
         "executive_summary": {"citations_checked": 4, "citations_verified": 3, "citations_text": s, "rejected_count": {"x": s}},
         "reviews": {"by_reality_label": [s]}, "prior_analyses": {"origin": {"x": s}, "links": [{"x": s}]}, "top_level_unexpected": s}
    out = public.project(c)
    assert s not in text_of(out), text_of(out)[max(0, text_of(out).find(s) - 60): text_of(out).find(s) + 60]
    assert out["executive_summary"]["citations_text"] == public.WITHHELD and out["executive_summary"]["citations_checked"] is None  # v2 : ni copié ni recalculé
    assert out["context"]["scenario"]["code"] == "SC" and out["scorecard"]["dimensions"] == [] and out["scorecard"]["overall_score"] is None and out["metrics"]["T1"]["value"] == 0.9
    assert public.project(out) == out   # idempotente


@pytest.mark.parametrize("bad", [{"metrics": ["x"]}, {"scorecard": "x"}, {"prior_analyses": ["x"]}, {"reviews": {"by_reality_label": ["x"]}},
                                 {"cover": {"confidentiality": "public", "ledger": "x"}}, {"decision_timeline": "x"}, {"methodology": "x"}, {"context": "x"}, {"annexes": ["x"]}])
def test_projection_never_crashes_nor_leaks_on_malformed_sections(bad):
    out = public.project({"cover": {"confidentiality": "public"}, **bad})
    assert public.project(out) == out                                                    # ni plantage, ni forme instable
    assert out["metrics"] == {} and out["scorecard"]["dimensions"] == [] and out["prior_analyses"]["links"] == []


def test_public_draft_can_be_saved_back_as_served(pub):
    """Un brouillon PUBLIC est servi projeté : renvoyer ce contenu (GET → PUT) reste possible."""
    res = generate(pub, title="Pub", confidentiality="public")
    got = version(pub, res["version_id"])["content"]
    r = pub.client.put(f"{API}/report-versions/{res['version_id']}/content", json={"content": got}, headers=pub.h)
    assert r.status_code == 200, r.text


def test_internal_draft_cannot_be_overwritten_with_the_projected_timeline(pub):
    """La chronologie projetée n'est acceptée que pour un brouillon PUBLIC : un brouillon interne ne perd jamais ses données stockées."""
    res = generate(pub, title="Int", confidentiality="internal")
    stored = version(pub, res["version_id"])["content"]
    forged = {**stored, "decision_timeline": public.project({**stored, "cover": {**stored["cover"], "confidentiality": "public"}})["decision_timeline"]}
    assert forged["decision_timeline"] != stored["decision_timeline"]   # garde-fou de non-vacuité (la projection retire bien quelque chose)
    r = pub.client.put(f"{API}/report-versions/{res['version_id']}/content", json={"content": forged}, headers=pub.h)
    assert r.status_code == 422, r.text


# --------------------------------------------------------------------------- A5 : projection v2
def planted_content(env) -> dict[str, Any]:  # noqa: ANN001
    """Contenu INTERNE complet dans lequel on plante une sentinelle dans chaque texte que la projection pourrait recopier."""
    c = json.loads(text_of(version(env, generate(env, confidentiality="internal")["version_id"])["content"]))
    c["methodology"].update(rules=[S + "rule"], negative_search=S + "neg", findings_vs_hypotheses=S + "fvh", demand_derivation_note=S + "note",
                            ai_notice=S + "notice")
    c["limits"] += [S + "limit", "Mandate registry not fully reviewed for some institutions: their absences remain candidates.",
                    "Metric T3: not computed (" + S + "reason) — never counted as 0."]
    c["banner"] = S + "banner"
    c["cover"]["ai_label"] = S + "label"
    c["context"]["models"] = [S + "provider/model"]
    c["prior_analyses"]["origin"] = S + "origin"
    c["reviews"]["by_reality_label"] = {S + "label": 3}
    c["executive_summary"].update(hypotheses_count=7, rejected_count=5, decisions_count=11, citations_checked=9, citations_verified=8)
    c["metrics"]["T3"] = {"status": "computed", "value": 0.5, "passed": True, "reason": None, "text": S + "t3"}
    tl = c["decision_timeline"]
    tl["seats"] = [{"code": "S1", "institution": "I", "controller": "agent", "provider": S + "prov", "extra": S + "extra"}]
    tl["entries"] = [{"seq": 1, "kind": "INJECT", "inject_ref": "INJ-1", "provider": S + "prov", "refs": {"x": S + "ref"}, "unknown_key": S + "unk",
                      "untrusted_text": {"title": {"text": S + "title"}}, "fields": {"recipients": [S + "rcpt"], "tags": [S + "tag"], "fault_mode": S + "fault"}},
                     {"seq": 2, "kind": "DECISION", "fields": {"author": S + "author", "status": "recorded", "action_code": "AC", "rationale_present": True,
                                                              "legal_basis": [{"chunk_id": "c1", "article": S + "art", "check": "pass", "reason": S + "why"}]}},
                     {"seq": 3, "kind": "HUMAN", "fields": {"task_kind": S + "task", "fallback": S + "fb"}}]
    return c


def test_projection_v2_rebuilds_every_text_from_canonical_constants_and_whitelists_the_timeline(pub):
    out = public.project(planted_content(pub))
    assert_public_clean(text_of(out))
    assert out["methodology"]["rules"] == public.cn.RULES and out["methodology"]["negative_search"] == public.cn.NEGATIVE_SEARCH
    assert out["methodology"]["ai_notice"] == public.cn.ai_notice(public.cn.ai_label(out["cover"]["ai_mode"]))
    assert out["banner"] == out["cover"]["ai_label"] == public.cn.ai_label(out["cover"]["ai_mode"])
    assert out["prior_analyses"]["origin"] == public.cn.PRIOR_ORIGIN
    assert all("registry" not in x and "T3" not in x for x in out["limits"]) and S not in text_of(out["limits"])
    assert out["limits"] and all(x in public.cn.LIMIT_PUBLIC_FIXED or any(p.fullmatch(x) for p in public.cn.LIMIT_PUBLIC_PATTERNS) for x in out["limits"])
    assert out["metrics"]["T3"] == {"status": "not_computed", "value": None, "passed": None, "reason": public.WITHHELD, "text": "not computed"}
    ents = {e["seq"]: e for e in out["decision_timeline"]["entries"]}
    assert ents[1]["fields"] == {} and ents[1]["untrusted_text"] == {} and ents[1]["provider"] is None and "unknown_key" not in ents[1]
    assert ents[2]["fields"]["legal_basis"] == [{"chunk_id": "c1", "article": None, "check": "pass", "reason": None}] and "author" not in ents[2]["fields"]
    assert ents[3]["fields"] == {} and out["decision_timeline"]["seats"] == [{"code": "S1", "institution": "I", "controller": "agent", "provider": None}]
    assert public.project(out) == out                                                     # idempotente


@pytest.mark.parametrize("old", ["~public-1", "~public-2"])
def test_old_public_artifact_is_not_a_safe_stamp_and_is_regenerated(pub, old):
    """Un artefact `~public-1` (agrégats publiés) ou `~public-2` (décomptes de métriques encore publiés) n'est plus gelé : il est régénéré."""
    vid = generate(pub, title="Public", confidentiality="public")["version_id"]
    first = art(pub, vid, "json")
    assert rv.is_public_stamp(art_row(pub, vid, "json"))
    with session_scope(pub.ctx.session_factory) as s:
        row = s.scalar(select(ReportArtifact).where(ReportArtifact.report_version_id == vid, ReportArtifact.format == "json"))
        row.renderer = row.renderer.removesuffix("~public-3") + old
    assert not rv.is_public_stamp(art_row(pub, vid, "json"))
    again = art(pub, vid, "json")
    assert again.content == first.content and rv.is_public_stamp(art_row(pub, vid, "json"))


@pytest.mark.parametrize("fmt", ["md", "pdf"])
def test_public_renderers_announce_withheld_aggregates_instead_of_zero(pub, fmt):
    vid = generate(pub, title="Public", confidentiality="public")["version_id"]
    txt = artifact_text(fmt, art(pub, vid, fmt).content) if fmt == "md" else None
    if txt is None:
        from app.reports.render import markdown as mdr
        txt = mdr.render_markdown(version(pub, vid)["content"])
    assert "None" not in txt.split("## 2.")[0] and "withheld in a public report" in txt
    assert "Unconfirmed hypotheses: " not in txt and "Decisions recorded: " not in txt and "Overall score" not in txt


def test_internal_report_still_shows_aggregates_and_scores(pub):
    vid = generate(pub, title="Interne", confidentiality="internal")["version_id"]
    c = version(pub, vid)["content"]
    s = c["executive_summary"]
    assert s["hypotheses_count"] == 1 and s["rejected_count"] == 1 and c["scorecard"]["status"] != "withheld"
    assert "Unconfirmed hypotheses: 1" in artifact_text("md", art(pub, vid, "md").content)


def test_public_metrics_carry_no_counts_and_withhold_gap_population_metrics():
    """Revue Opus : T4 (dénominateur = toutes les lacunes jugées), T2 (citations), T5 et T3 recoupent les totaux retenus ; aucun décompte
    (numérateur/dénominateur/intervalle/kappa/appels LLM) n'est publié, même pour les métriques conservées."""
    full = {"status": "computed", "value": 0.5, "passed": True, "threshold": 0.4, "numerator": 3, "denominator": 6,
            "confidence_interval": [0.2, 0.8], "llm_calls": 12, "kappa": 0.7, "wall_seconds": 3.0, "text": "computed value", "reason": None}
    out = public._metrics({k: dict(full) for k in ("T1", "T2", "T3", "T4", "T5", "T6")})
    for k in ("T2", "T3", "T4", "T5"):
        assert out[k] == {"status": "not_computed", "value": None, "passed": None, "reason": public.WITHHELD, "text": "not computed"}
    for k in ("T1", "T6"):
        assert out[k]["value"] == 0.5 and not {"numerator", "denominator", "confidence_interval", "llm_calls", "kappa", "wall_seconds"} & set(out[k])
    assert public._metrics({"T4": dict(full)}) == public._metrics(public._metrics({"T4": dict(full)}))   # idempotent
