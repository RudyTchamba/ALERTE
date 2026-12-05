"""P1-D : le cache des artefacts est invalidé quand un moteur de rendu change, même à contenu identique (`content_sha256` inchangé).

Statut : AUTOMATED_TESTS_PASS sur ledger/lacunes SYNTHÉTIQUES. Aucune migration, aucune nouvelle table : le tampon `moteur@version`
est stocké dans la colonne existante `report_artifact.renderer`."""
from __future__ import annotations

import json
import pathlib

import pytest
from sqlalchemy import func, select

from app.core.db import session_scope
from app.reports import service
from app.reports.models import ReportArtifact
from app.reports.render import markdown as md
from app.reports.render import pdf as pdfr
from app.reports.render import versions as rv
from tests.reports.conftest import API, generate, version

GOLDEN = pathlib.Path(__file__).parent / "golden"


def row(env, vid, fmt):
    with session_scope(env.ctx.session_factory) as s:
        a = s.scalar(select(ReportArtifact).where(ReportArtifact.report_version_id == vid, ReportArtifact.format == fmt))
        return None if a is None else {"renderer": a.renderer, "blob": a.blob_sha256, "content": a.content_sha256, "created": a.created_at, "bytes": a.bytes}


def rows(env, vid):
    with session_scope(env.ctx.session_factory) as s:
        return s.scalar(select(func.count()).select_from(ReportArtifact).where(ReportArtifact.report_version_id == vid, ReportArtifact.format == "md"))


def get(env, vid, fmt):
    r = env.client.get(f"{API}/report-versions/{vid}/artifacts/{fmt}", headers=env.h)
    assert r.status_code == 200, r.text
    return r


def set_renderer(env, vid, fmt, value):
    with session_scope(env.ctx.session_factory) as s:
        a = s.scalar(select(ReportArtifact).where(ReportArtifact.report_version_id == vid, ReportArtifact.format == fmt))
        a.renderer = value


@pytest.fixture
def draft(rep):
    return rep, generate(rep, title="Cache")["version_id"]


def test_same_content_and_same_renderer_is_a_cache_hit(draft):
    rep, vid = draft
    a, b = get(rep, vid, "md"), get(rep, vid, "md")
    r1 = row(rep, vid, "md")
    assert a.content == b.content and r1["renderer"] == rv.stamp("md") and a.headers["etag"] == b.headers["etag"] == f'"{r1["blob"]}"'
    assert row(rep, vid, "md")["created"] == r1["created"]                                    # ligne non réécrite


def test_renderer_change_regenerates_even_when_content_sha_is_unchanged_and_keeps_the_old_blob(draft, monkeypatch):
    rep, vid = draft
    before = get(rep, vid, "md")
    old = row(rep, vid, "md")
    content_sha = version(rep, vid)["content_sha256"]
    real = md.render_markdown
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "md", "md-4")
    monkeypatch.setattr(md, "render_markdown", lambda c: real(c) + "\n<!-- renderer 2 -->\n")
    after = get(rep, vid, "md")
    new = row(rep, vid, "md")
    assert after.content != before.content and after.content.endswith(b"<!-- renderer 2 -->\n")
    assert new["renderer"] == rv.stamp("md") and new["content"] == old["content"] == content_sha and version(rep, vid)["content_sha256"] == content_sha
    assert new["blob"] != old["blob"] and after.headers["etag"] != before.headers["etag"]
    assert rep.ctx.blobs.exists(old["blob"]) and rep.ctx.blobs.read_bytes(old["blob"]) == before.content      # ancien blob conservé, jamais supprimé
    assert rows(rep, vid) == 1                                                                 # toujours une seule ligne (UNIQUE version, format)


def test_formats_are_invalidated_independently(draft, monkeypatch):
    rep, vid = draft
    for fm in ("md", "csv", "json"):
        get(rep, vid, fm)
    md_before, json_before, csv_before = row(rep, vid, "md"), row(rep, vid, "json"), row(rep, vid, "csv")
    real = service.tabular.render_csv
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "csv", "csv-2")
    monkeypatch.setattr(service.tabular, "render_csv", lambda c: real(c) + b"# v2\n")
    for fm in ("md", "csv", "json"):
        get(rep, vid, fm)
    assert row(rep, vid, "md") == md_before and row(rep, vid, "json") == json_before                          # inchangés
    assert row(rep, vid, "csv")["renderer"] == rv.stamp("csv") and row(rep, vid, "csv")["blob"] != csv_before["blob"]


def test_a_changed_draft_is_still_regenerated(draft):
    rep, vid = draft
    first = get(rep, vid, "md")
    c = version(rep, vid)["content"]
    c["title"] = "Titre modifié"
    assert rep.client.put(f"{API}/report-versions/{vid}/content", json={"content": c}, headers=rep.h).status_code == 200
    second = get(rep, vid, "md")
    assert second.content != first.content and b"Titre modifi" in second.content
    assert row(rep, vid, "md")["content"] == version(rep, vid)["content_sha256"]


def test_legacy_artifacts_without_stamp_are_regenerated_and_stamped(draft):
    rep, vid = draft
    for fm, legacy in (("md", None), ("json", None), ("xlsx", "openpyxl")):
        get(rep, vid, fm)
        old = row(rep, vid, fm)
        set_renderer(rep, vid, fm, legacy)                                                    # état d'avant P1-D
        get(rep, vid, fm)
        new = row(rep, vid, fm)
        assert new["renderer"] == rv.stamp(fm) and "@" in new["renderer"]
        assert rep.ctx.blobs.exists(old["blob"])
    art = {a["format"]: a["renderer_stamp"] for a in version(rep, vid)["artifacts"]}
    assert art["md"] == "markdown@md-3" and art["xlsx"] == rv.stamp("xlsx") and art["xlsx"].startswith("openpyxl@xlsx-1+")


def test_published_version_keeps_the_bytes_of_its_first_rendering(draft, monkeypatch):
    """FREEZE_PUBLISHED=True : un changement de moteur ne réécrit pas rétroactivement un artefact publié ; son JSON et l'ancien blob sont intacts."""
    rep, vid = draft
    first = get(rep, vid, "md")
    assert rep.client.post(f"{API}/report-versions/{vid}/publish", headers=rep.h).status_code == 200
    before = version(rep, vid)
    real = md.render_markdown
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "md", "md-4")
    monkeypatch.setattr(md, "render_markdown", lambda c: real(c) + "\nNOUVEAU RENDU\n")
    second = get(rep, vid, "md")
    assert second.content == first.content and second.headers["etag"] == first.headers["etag"]
    assert row(rep, vid, "md")["renderer"] == "markdown@md-3"
    assert version(rep, vid)["content"] == before["content"]
    # un format jamais rendu l'est à la première demande, avec le moteur COURANT
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "csv", "csv-9")
    get(rep, vid, "csv")
    assert row(rep, vid, "csv")["renderer"] == "csv@csv-9"
    # un brouillon, lui, reste régénérable
    other = generate(rep, title="Autre")["version_id"]
    get(rep, other, "md")
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "md", "md-5")
    assert b"NOUVEAU RENDU" in get(rep, other, "md").content


def test_published_legacy_artifact_is_also_frozen_and_the_option_can_be_turned_off(draft, monkeypatch):
    rep, vid = draft
    first = get(rep, vid, "md")
    assert rep.client.post(f"{API}/report-versions/{vid}/publish", headers=rep.h).status_code == 200
    set_renderer(rep, vid, "md", None)                                                         # artefact publié avant P1-D
    assert get(rep, vid, "md").content == first.content and row(rep, vid, "md")["renderer"] is None
    monkeypatch.setattr(service, "FREEZE_PUBLISHED", False)                                  # option de politique, réversible
    get(rep, vid, "md")
    assert row(rep, vid, "md")["renderer"] == "markdown@md-3" and rep.ctx.blobs.exists(row(rep, vid, "md")["blob"])


def test_api_renderer_field_stays_stable_and_the_stamp_is_exposed_separately(draft):
    rep, vid = draft
    for fm in ("pdf", "xlsx", "md", "json", "csv"):
        get(rep, vid, fm)
    arts = {a["format"]: a for a in version(rep, vid)["artifacts"]}
    assert arts["pdf"]["renderer"] in ("weasyprint", "basic") and arts["pdf"]["renderer_stamp"].startswith(arts["pdf"]["renderer"] + "@pdf-")
    assert arts["xlsx"]["renderer"] == "openpyxl" and arts["xlsx"]["renderer_stamp"].startswith("openpyxl@xlsx-")
    for fm in ("md", "json", "csv"):
        assert arts[fm]["renderer"] is None and "@" in arts[fm]["renderer_stamp"]                 # contrat antérieur : null pour les formats texte


def test_absent_package_is_recorded_as_absent_not_ignored(monkeypatch):
    real = rv.metadata.version

    def fake(pkg):
        if pkg == "jinja2":
            raise rv.metadata.PackageNotFoundError(pkg)
        return real(pkg)
    rv.dependency_versions.cache_clear()
    monkeypatch.setattr(rv.metadata, "version", fake)
    try:
        assert dict(rv.dependency_versions("basic"))["jinja2"] is None and dict(rv.dependency_versions("basic"))["markupsafe"]
    finally:
        monkeypatch.undo()
        rv.dependency_versions.cache_clear()


def test_runtime_facts_are_part_of_the_fingerprint():
    x = dict(rv.dependency_versions("openpyxl"))
    assert "lxml" in x and x["openpyxl.LXML"] in ("True", "False")
    w = dict(rv.dependency_versions("weasyprint"))
    assert w.get("pango") or "runtime:weasyprint" in w


def test_dependency_fingerprint_is_reproducible_explainable_and_honest_about_absent_packages(monkeypatch):
    deps = dict(rv.dependency_versions("weasyprint"))
    assert {"weasyprint", "pydyf", "jinja2", "markupsafe"} <= set(deps) and deps["weasyprint"]
    assert dict(rv.dependency_versions("basic")).keys() == {"jinja2", "markupsafe"} and rv.dependency_versions("markdown") == ()
    assert rv.stamp("pdf", "weasyprint") == rv.stamp("pdf", "weasyprint") and rv.stamp("md") == "markdown@md-3"
    base = rv._lib_version("basic")
    monkeypatch.setattr(rv, "dependency_versions", lambda e: (("jinja2", "9.9"), ("markupsafe", None)))      # paquet absent : consigné, pas ignoré
    assert rv._lib_version("basic") != base
    for engine, fmts in (("weasyprint", "pdf"), ("basic", "pdf"), ("openpyxl", "xlsx")):
        assert len(rv.stamp(fmts, engine)) < 64


def test_public_engine_mapping():
    pe = rv.public_engine
    assert pe("pdf", "weasyprint@pdf-3+abcd1234") == "weasyprint" and pe("pdf", "basic@pdf-3") == "basic" and pe("xlsx", "openpyxl@xlsx-1+x") == "openpyxl"
    assert pe("md", "markdown@md-3") is None and pe("pdf", None) is None and pe("pdf", "weird@x") is None and pe("xlsx", "openpyxl") == "openpyxl"


def test_published_version_without_artifact_is_rendered_with_the_current_renderer(draft, monkeypatch):
    rep, vid = draft
    assert rep.client.post(f"{API}/report-versions/{vid}/publish", headers=rep.h).status_code == 200
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "md", "md-7")
    get(rep, vid, "md")
    assert row(rep, vid, "md")["renderer"] == "markdown@md-7"


def test_missing_blob_is_regenerated(draft):
    rep, vid = draft
    get(rep, vid, "md")
    blob = row(rep, vid, "md")["blob"]
    assert rep.ctx.blobs.exists(blob)
    # un blob absent (disque nettoyé) : le rendu est refait vers le MÊME blob adressé par contenu
    rep.ctx.blobs.path_for(blob).unlink()
    assert not rep.ctx.blobs.exists(blob)
    get(rep, vid, "md")
    assert rep.ctx.blobs.exists(blob)


def test_pdf_never_downgrades_its_engine_but_upgrades_a_basic_artifact(draft, monkeypatch):
    rep, vid = draft
    get(rep, vid, "pdf")
    assert row(rep, vid, "pdf")["renderer"].startswith("weasyprint@pdf-3+")
    keep = row(rep, vid, "pdf")
    monkeypatch.setattr(pdfr, "get_pdf_renderer", lambda preferred=None: pdfr.BasicPdfRenderer())          # WeasyPrint indisponible ici
    get(rep, vid, "pdf")
    assert row(rep, vid, "pdf") == keep                                                       # le PDF WeasyPrint est conservé
    set_renderer(rep, vid, "pdf", "basic@pdf-3")
    monkeypatch.undo()
    get(rep, vid, "pdf")
    assert row(rep, vid, "pdf")["renderer"].startswith("weasyprint@pdf-3+")                             # un repli est amélioré quand le vrai moteur revient


def test_pdf_version_bump_regenerates(draft, monkeypatch):
    rep, vid = draft
    get(rep, vid, "pdf")
    old = row(rep, vid, "pdf")
    monkeypatch.setitem(rv.RENDERER_VERSIONS, "pdf", "pdf-4")
    get(rep, vid, "pdf")
    assert row(rep, vid, "pdf")["renderer"].startswith("weasyprint@pdf-4+") and rep.ctx.blobs.exists(old["blob"])


@pytest.mark.parametrize("name", ["report_v1_content", "report_v2_truncated_content"])
def test_old_schema_contents_render_in_every_format_with_the_current_stamps(name):
    content = json.loads((GOLDEN / f"{name}.json").read_text(encoding="utf-8"))
    sha = "ab" * 32
    for fm in service.FORMATS:
        data, stamp = service._render(fm, content, sha)
        assert data and stamp == (rv.stamp("pdf", pdfr.get_pdf_renderer().name) if fm == "pdf" else rv.stamp(fm))


def test_stamp_policy_unit():
    px, pb = rv.stamp("pdf", "weasyprint"), rv.stamp("pdf", "basic")
    assert rv.stamp("md") == "markdown@md-3" and px.startswith("weasyprint@pdf-3+") and pb.startswith("basic@pdf-3+") and len(px) < 64
    assert not rv.is_current("md", None, "markdown@md-3") and not rv.is_current("md", "markdown@md-1", "markdown@md-3")
    assert rv.is_current("pdf", px, pb) and not rv.is_current("pdf", pb, px)                    # jamais de régression de moteur
    assert rv.is_current("pdf", "weasyprint@pdf-3+00000000", pb)                               # quelle que soit la version de bibliothèque
    assert not rv.is_current("pdf", "weasyprint@pdf-1+00000000", pb) and not rv.is_current("md", "weasyprint@pdf-3", "basic@pdf-3")


def test_a_dependency_change_invalidates_the_stamp(monkeypatch):
    before = rv.stamp("xlsx")
    monkeypatch.setattr(rv, "dependency_versions", lambda e: (("openpyxl", "9.9.9"), ("et-xmlfile", "2.0.0")))
    after = rv.stamp("xlsx")
    assert after != before and after.startswith("openpyxl@xlsx-1+") and not rv.is_current("xlsx", before, after)
