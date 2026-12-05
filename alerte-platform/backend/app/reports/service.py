"""Cas d'usage du module reports : génération (assemblage depuis les services), versions immuables, rendus, rapports
importés, comparaisons. Toute requête filtre par `workspace_id` (autre espace -> 404)."""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..audit import timeline as tl
from ..audit.timeline import EVENT_TYPES as TIMELINE_EVENT_TYPES
from ..core.canonical_json import canonical_sha256
from ..core.db import utcnow
from ..core.errors import Conflict, NotFound, Unprocessable
from ..evaluation import gaps_port
from . import assemble as asm
from . import public
from .compare import compare_contents, compare_gap_lists
from .models import GapPriorLink, ImportedFinding, Report, ReportArtifact, ReportVersion
from .render import markdown as md
from .render import pdf as pdfr
from .render import tabular
from .render import versions as renderer_versions

FORMATS = {"md": ("text/markdown; charset=utf-8", "md"), "json": ("application/json", "json"),
           "csv": ("text/csv; charset=utf-8", "csv"),
           "pdf": ("application/pdf", "pdf"),
           "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")}
RELATIONS = ("previously_identified", "newly_emerged", "contradicts")
UPLOAD_TYPES = {".pdf": "application/pdf", ".md": "text/markdown",
                ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
ORIGIN_PRIOR = "analyse antérieure"


# --------------------------------------------------------------------------- accès
def get_report(session: Session, workspace_id: str, report_id: str) -> Report:
    r = session.scalar(select(Report).where(Report.id == report_id, Report.workspace_id == workspace_id))
    if r is None:
        raise NotFound("report not found")
    return r


def effective_content(session: Session, v: ReportVersion) -> tuple[dict[str, Any], bool]:
    """(contenu à servir, public ?). Un rapport public (ligne `Report` OU `cover.confidentiality`) est TOUJOURS servi en projection
    publique — à la lecture, à la comparaison et au rendu —, y compris une ancienne version publiée (la ligne stockée est immuable
    et n'est jamais réécrite). Le plus restrictif l'emporte : on ne peut pas « dépublier » un rapport en éditant sa couverture."""
    report = session.get(Report, v.report_id)
    if public.is_public(report.confidentiality if report else None, v.content):
        return public.project(v.content), True
    return v.content, False


def get_version(session: Session, workspace_id: str, version_id: str) -> ReportVersion:
    v = session.scalar(select(ReportVersion).where(ReportVersion.id == version_id, ReportVersion.workspace_id == workspace_id))
    if v is None:
        raise NotFound("report version not found")
    return v


def list_versions(session: Session, report_id: str) -> list[ReportVersion]:
    return list(session.scalars(select(ReportVersion).where(ReportVersion.report_id == report_id).order_by(ReportVersion.version_no)))


def create_report(session: Session, workspace_id: str, kind: str, title: str, exercise_id: str | None, confidentiality: str,
                  by: str | None) -> Report:
    if kind not in ("generated", "imported"):
        raise Unprocessable("kind must be generated or imported")
    r = Report(workspace_id=workspace_id, kind=kind, title=title, exercise_id=exercise_id, confidentiality=confidentiality,
               created_by=by)
    session.add(r)
    session.flush()
    return r


# --------------------------------------------------------------------------- génération
def _kb_block(ctx: Any, session: Session, workspace_id: str, snap: dict[str, Any]) -> dict[str, Any]:
    kn = ctx.services.get("knowledge")
    kbs = snap.get("kb", [])
    if kn is None or not kbs:
        return {"inventory": [{"code": k.get("code"), "name": k.get("name"), "documents": []} for k in kbs], "coverage": {}}
    inventory = []
    for k in kbs:
        docs = []
        for dv in (k.get("document_version_ids") or [])[:300]:
            meta = kn.document_meta(session, dv) or {}
            docs.append({"code": meta.get("code"), "title": meta.get("title"), "jurisdiction": meta.get("jurisdiction"),
                         "license": meta.get("license"), "redistribution": meta.get("redistribution")})
        inventory.append({"code": k.get("code"), "name": k.get("name"), "documents": docs})
    try:
        cov = kn.coverage(session, workspace_id, [k["kb_id"] for k in kbs])
    except Exception:  # noqa: BLE001 - couverture inconnue : jamais inventée
        cov = {}
    return {"inventory": inventory, "coverage": cov}


_CONF_RANK = {"public": 0, "internal": 1, "restricted": 2}


def prior_links_for(session: Session, workspace_id: str, exercise_id: str, target_confidentiality: str = "restricted") -> list[dict[str, Any]]:
    """Liens vers des analyses antérieures. Un lien issu d'un rapport importé PLUS confidentiel que le rapport généré n'y est pas
    recopié (titre, note) : jamais de remontée de confidentialité vers un rapport moins protégé."""
    rows = session.execute(select(GapPriorLink, ImportedFinding, Report).join(
        ImportedFinding, ImportedFinding.id == GapPriorLink.imported_finding_id).join(
        Report, Report.id == ImportedFinding.report_id).where(
        GapPriorLink.workspace_id == workspace_id, GapPriorLink.exercise_id == exercise_id).order_by(GapPriorLink.id)).all()
    return [{"origin": ORIGIN_PRIOR, "relation": link.relation, "gap_id": link.gap_id, "finding_id": f.id,
             "finding_title": f.title, "source_page": f.source_page, "report_id": rep.id, "report_title": rep.title,
             "note": link.note} for link, f, rep in rows
            if _CONF_RANK.get(rep.confidentiality, 2) <= _CONF_RANK.get(target_confidentiality, 0)]


FREEZE_PUBLISHED = True    # une version publiée garde les octets de son premier rendu (décision propriétaire 2026-12-04 ; voir `render_artifact`)
log = logging.getLogger("alerte.reports")
READ_BATCH = 500           # événements lus par requête (jamais tout le ledger d'un coup) ; la sortie ne dépend pas de cette valeur
REPORT_EVENT_TYPES = ("SNAPSHOT", "DECISION", "CITATION_CHECK", "LLM_CALL")   # seuls types lus par `assemble` en dehors de la chronologie


def _batches(session: Session, exercise_id: str, ledger: Any, types: list[str], *, upto: int | None, batch_size: int = READ_BATCH):
    """Parcours par lots (pagination par seq) des événements `types`, seq croissant, `seq <= upto` si fourni. Générateur : un lot à la fois."""
    after = 0
    while upto is None or after < upto:
        batch = ledger.read(session, exercise_id, after_seq=after, limit=max(int(batch_size), 1), types=types)
        if not batch:
            return
        after = batch[-1].seq
        for e in batch:
            if upto is None or e.seq <= upto:
                yield e


def read_timeline_events(session: Session, exercise_id: str, ledger: Any, head_seq: Any, head_hash: Any = None, *,
                         batch_size: int = READ_BATCH) -> tuple[list[dict[str, Any]] | None, str | None]:
    """(événements réduits, erreur). Types de la chronologie, `seq <= head_seq` (tête VÉRIFIÉE par `verify`), toutes visibilités (lecture
    d'audit), par lots, chaque événement réduit à ce que la projection lit (jamais corps de message, justification, prompt).
    Cohérence : les événements <= tête sont immuables ; on relit en plus l'événement `seq == head_seq` et on exige `hash == head_hash`,
    sinon `source_changed` (jamais un mélange de deux états). `head_seq` None/0 (ledger vide) -> ([], None) ; valeur invalide ou erreur
    de lecture -> (None, raison) : la chronologie sera « indisponible », jamais vide présentée comme complète. Limite : ce contrôle ne
    détecte que la réécriture de la ligne de tête ; l'intégrité de la chaîne est celle de `Ledger.verify` (inchangé)."""
    if head_seq is None or head_seq == 0:
        return [], None
    if type(head_seq) is not int or head_seq < 0:
        return None, "source_read_failed"
    try:
        out = [tl.reduce_event({"seq": e.seq, "type": e.type, "actor": e.actor, "seat_id": e.seat_id, "sim_time": e.sim_time,
                                "real_time": e.real_time, "payload": e.payload})
               for e in _batches(session, exercise_id, ledger, list(TIMELINE_EVENT_TYPES), upto=head_seq, batch_size=batch_size)]
        if isinstance(head_hash, str):
            head = ledger.read(session, exercise_id, after_seq=head_seq - 1, limit=1)
            if not head or head[0].seq != head_seq or head[0].hash != head_hash:
                return None, "source_changed"
        return out, None
    except Exception:  # noqa: BLE001 - lecture impossible : visible, jamais une chronologie vide « complète »
        return None, "source_read_failed"


def read_report_events(session: Session, exercise_id: str, ledger: Any, head_seq: Any = None, *,
                       batch_size: int = READ_BATCH) -> list[dict[str, Any]]:
    """Événements dont `assemble` a besoin hors chronologie (décisions, contrôles de citations, appels LLM, snapshot) : types filtrés,
    par lots, payload réduit aux champs lus. Même résultat que `evaluation.service.read_events` pour ces usages ; `head_seq` (tête vérifiée)
    borne la lecture comme celle de la chronologie : les événements lus et la chronologie décrivent le MÊME état du ledger (None = non borné) ; `scorecard`/`metrics` lisent le ledger par leurs propres fonctions.
    `read_events` lui-même reste inchangé (utilisé par les métriques et par `gaps`)."""
    if type(head_seq) is int and head_seq <= 0:
        return []
    def small(e: Any) -> dict[str, Any]:
        p = e.payload if isinstance(e.payload, dict) else {}
        if e.type == "SNAPSHOT":
            q = {k: p.get(k) for k in ("ai_mode", "snapshot_sha256", "commitment_sha256")}
        elif e.type == "CITATION_CHECK":
            q = {"citations": [{"pass": c.get("pass")} for c in p.get("citations") or [] if isinstance(c, dict)]}
        elif e.type == "LLM_CALL":
            q = {"provider": p.get("provider"), "model": p.get("model")}
        else:
            q = {}
        return {"seq": e.seq, "type": e.type, "actor": e.actor, "real_time": e.real_time, "payload": q}

    return [small(e) for e in _batches(session, exercise_id, ledger, list(REPORT_EVENT_TYPES),
                                      upto=head_seq if type(head_seq) is int else None, batch_size=batch_size)]


def collect_inputs(ctx: Any, session: Session, workspace_id: str, exercise_id: str, rp: dict[str, Any]) -> dict[str, Any]:
    ledger = ctx.services.get("ledger")
    if ledger is None:
        from ..audit.ledger import Ledger

        ledger = Ledger()
    verify = ledger.verify(session, exercise_id)
    events = read_report_events(session, exercise_id, ledger, verify.get("head_seq") or 0)
    snap = gaps_port.read_snapshot(ctx, session, exercise_id)
    snap_ev = next((e["payload"] for e in events if e["type"] == "SNAPSHOT"), {})
    ex = dict((snap or {}).get("exercise") or {})
    ex.setdefault("id", exercise_id)
    ex["ai_mode"] = snap_ev.get("ai_mode") or ex.get("ai_mode")
    ex["snapshot_sha256"] = snap_ev.get("snapshot_sha256")
    ex["commitment_sha256"] = snap_ev.get("commitment_sha256")
    gaps = gaps_port.read_gaps(ctx, session, workspace_id, exercise_id) if gaps_port.gaps_available(ctx) else None
    evaluation = ctx.services.get("evaluation")
    tl_events, tl_error = read_timeline_events(session, exercise_id, ledger, verify.get("head_seq"), verify.get("head_hash"))
    return {"report": rp, "exercise": ex, "snapshot": snap,
            "ledger": {"head_seq": verify.get("head_seq"), "head_hash": verify.get("head_hash"), "verify": verify,
                       "events": verify.get("checked")},
            "events": events, "timeline_events": tl_events, "timeline_source_error": tl_error,
            "gaps": gaps, "kb": _kb_block(ctx, session, workspace_id, snap or {}),
            "scorecard": evaluation.scorecard(session, workspace_id, exercise_id) if evaluation else None,
            "metrics": evaluation.metrics(session, workspace_id, exercise_id) if evaluation else None,
            "prior_links": prior_links_for(session, workspace_id, exercise_id, rp.get("confidentiality") or "internal")}


def generate_version(ctx: Any, session: Session, workspace_id: str, exercise_id: str, *, title: str | None = None,
                     report_id: str | None = None, confidentiality: str = "internal", by: str | None = None) -> ReportVersion:
    """Crée une NOUVELLE version brouillon (jamais de modification d'une version existante), liée à la précédente."""
    if report_id:
        report = get_report(session, workspace_id, report_id)
        if report.kind != "generated" or report.exercise_id not in (None, exercise_id):
            raise Conflict("this report is not a generated report for this exercise")
        report.exercise_id = exercise_id
    else:
        report = create_report(session, workspace_id, "generated", title or f"Gap report — exercise {exercise_id}",
                               exercise_id, confidentiality, by)
    last = session.scalar(select(ReportVersion).where(ReportVersion.report_id == report.id).order_by(ReportVersion.version_no.desc()).limit(1))
    version_no = (last.version_no if last else 0) + 1
    now = utcnow().isoformat(timespec="seconds").replace("+00:00", "Z")
    rp = {"id": report.id, "title": report.title, "version_no": version_no, "generated_at": now,
          "confidentiality": report.confidentiality, "parent_version_no": last.version_no if last else None}
    content = asm.assemble(collect_inputs(ctx, session, workspace_id, exercise_id, rp))
    led = content["cover"]["ledger"]
    v = ReportVersion(workspace_id=workspace_id, report_id=report.id, version_no=version_no, status="draft", content=content,
                      content_sha256=canonical_sha256(content), ledger_head_seq=led.get("head_seq"),
                      ledger_head_hash=led.get("head_hash"), generator_version=asm.GENERATOR_VERSION,
                      parent_version_id=last.id if last else None, created_by=by)
    session.add(v)
    session.flush()
    return v


def update_draft(session: Session, workspace_id: str, version_id: str, content: dict[str, Any]) -> ReportVersion:
    v = get_version(session, workspace_id, version_id)
    if v.status == "published":
        raise Conflict("published version: immutable; generate a new version", code="report.immutable")
    if content.get("schema") not in asm.SCHEMAS_READABLE or not isinstance(content.get("cover"), dict):
        raise Unprocessable("invalid content (schema alerte.report/1 or alerte.report/2 required)")
    stored = v.content if isinstance(v.content, dict) else {}
    if stored.get("schema") in asm.SCHEMAS_READABLE and content.get("schema") != stored.get("schema"):
        raise Unprocessable("the report schema cannot be changed; generate a new version")
    # la chronologie est DÉRIVÉE du ledger : jamais éditable à la main (comparaison sur l'empreinte canonique, pas sur ==)
    sent = canonical_sha256(asm.jsonable(content.get("decision_timeline")))
    # (un brouillon PUBLIC est SERVI projeté : le client peut renvoyer la chronologie projetée, qui reste donc acceptée)
    ok_hashes = {canonical_sha256(stored.get("decision_timeline"))}
    rep = session.get(Report, v.report_id)
    if public.is_public(rep.confidentiality if rep else None, stored):   # seulement un brouillon PUBLIC : jamais de perte de données stockées ailleurs
        ok_hashes.add(canonical_sha256(asm.jsonable(public.project(stored).get("decision_timeline"))))
    if sent not in ok_hashes:
        raise Unprocessable("decision_timeline is derived from the ledger and cannot be edited; generate a new version")
    v.content, v.content_sha256 = asm.jsonable(content), canonical_sha256(asm.jsonable(content))
    session.flush()
    return v


def publish(session: Session, workspace_id: str, version_id: str) -> ReportVersion:
    v = get_version(session, workspace_id, version_id)
    if v.status == "published":
        raise Conflict("version already published", code="report.immutable")
    v.status, v.published_at = "published", utcnow()
    session.flush()
    return v


# --------------------------------------------------------------------------- rendus
def _render(fmt: str, content: dict[str, Any], content_sha: str, pdf_renderer: Any = None, is_public: bool = False) -> tuple[bytes, str]:
    """(octets, TAMPON `moteur@version`) — le tampon est conservé dans `report_artifact.renderer` et décide de la validité du cache.
    `content` est le contenu EFFECTIF (déjà projeté si public) ; un rendu public porte la marque `~public-3` dans son tampon."""
    if fmt == "md":
        return md.render_markdown(content).encode("utf-8"), renderer_versions.stamp("md", public=is_public)
    if fmt == "json":
        return tabular.render_json(content), renderer_versions.stamp("json", public=is_public)
    if fmt == "csv":
        return tabular.render_csv(content), renderer_versions.stamp("csv", public=is_public)
    if fmt == "xlsx":
        return tabular.render_xlsx(content), renderer_versions.stamp("xlsx", public=is_public)
    r = pdf_renderer or pdfr.get_pdf_renderer()
    return pdfr.render_pdf(content, r, identifier=bytes.fromhex(content_sha[:32])), renderer_versions.stamp("pdf", r.name, public=is_public)


def render_artifact(ctx: Any, session: Session, v: ReportVersion, fmt: str) -> tuple[bytes, str, str, ReportArtifact]:
    """Rendu dérivé du JSON ; mis en cache par (version, format). Un artefact est réutilisé si le hash du contenu ET le tampon du moteur
    (`moteur@version`, voir `render/versions.py`) correspondent et si le blob existe ; sinon il est régénéré (ligne mise à jour en place,
    ancien blob CONSERVÉ : adressage par contenu, jamais supprimé ; le contenu JSON, lui, n'est jamais modifié). Politique `FREEZE_PUBLISHED`
    (active) : une version PUBLIÉE dont l'artefact existe (même contenu, blob présent) GARDE les octets de son premier rendu, quel que soit
    le moteur courant ; un format jamais rendu l'est à la première demande avec le moteur courant ; un brouillon reste régénérable.
    SHA-256 et taille enregistrés."""
    if fmt not in FORMATS:
        raise NotFound(f"unknown format: {fmt}")
    media, ext = FORMATS[fmt]
    art = _get_artifact(session, v.id, fmt)
    pdf_renderer = pdfr.get_pdf_renderer() if fmt == "pdf" else None            # moteur résolu UNE fois (tampon attendu = tampon produit)
    content, is_public = effective_content(session, v)
    expected = (renderer_versions.stamp("pdf", pdf_renderer.name, public=is_public) if pdf_renderer is not None
                else renderer_versions.stamp(fmt, public=is_public))
    # gel : un rapport PUBLIC n'est gelé que si son artefact porte la marque de projection publique (sinon : artefact antérieur,
    # possiblement non projeté → régénéré depuis la projection ; l'ancien blob est conservé, le JSON publié n'est jamais modifié)
    frozen = FREEZE_PUBLISHED and v.status == "published" and (not is_public or renderer_versions.is_public_stamp(art.renderer if art else None))
    if art is not None and art.content_sha256 == v.content_sha256 and ctx.blobs.exists(art.blob_sha256) and (
            frozen or renderer_versions.is_current(fmt, art.renderer, expected)):
        return ctx.blobs.read_bytes(art.blob_sha256), media, f"report-v{v.version_no}.{ext}", art
    data, renderer = _render(fmt, content, v.content_sha256, pdf_renderer, is_public)
    sha = ctx.blobs.put_bytes(data)
    if art is None:
        art = ReportArtifact(workspace_id=v.workspace_id, report_version_id=v.id, format=fmt, content_sha256=v.content_sha256,
                             blob_sha256=sha, bytes=len(data), renderer=renderer)
        try:
            with session.begin_nested():            # deux premières requêtes simultanées : l'une perd sur UNIQUE(version, format), sans erreur 500
                session.add(art)
                session.flush()
        except IntegrityError:
            art = _get_artifact(session, v.id, fmt)
            if art is None:
                raise
            _update_artifact(art, v, sha, len(data), renderer)
    else:  # contenu modifié (brouillon) OU moteur de rendu changé : artefact recalculé
        log.info("report artifact re-rendered: version=%s format=%s old=%s/%s new=%s/%s", v.id, fmt, art.renderer, art.blob_sha256, renderer, sha)
        _update_artifact(art, v, sha, len(data), renderer)
    session.flush()
    return data, media, f"report-v{v.version_no}.{ext}", art


def _get_artifact(session: Session, version_id: str, fmt: str) -> ReportArtifact | None:
    return session.scalar(select(ReportArtifact).where(ReportArtifact.report_version_id == version_id, ReportArtifact.format == fmt))


def _update_artifact(art: ReportArtifact, v: ReportVersion, sha: str, size: int, renderer: str) -> None:
    art.content_sha256, art.blob_sha256, art.bytes, art.renderer, art.created_at = v.content_sha256, sha, size, renderer, utcnow()


def list_artifacts(session: Session, version_id: str) -> list[ReportArtifact]:
    return list(session.scalars(select(ReportArtifact).where(ReportArtifact.report_version_id == version_id).order_by(ReportArtifact.format)))


# --------------------------------------------------------------------------- comparaison
def resolve_version(session: Session, workspace_id: str, report_id: str, ref: str) -> ReportVersion:
    q = select(ReportVersion).where(ReportVersion.workspace_id == workspace_id, ReportVersion.report_id == report_id)
    v = session.scalar(q.where(ReportVersion.version_no == int(ref))) if ref.isdigit() and len(ref) < 6 else \
        session.scalar(q.where(ReportVersion.id == ref))
    if v is None:
        raise NotFound("version not found for this report")
    return v


def compare_versions(session: Session, workspace_id: str, report_id: str, a: str, b: str) -> dict[str, Any]:
    get_report(session, workspace_id, report_id)
    va, vb = resolve_version(session, workspace_id, report_id, a), resolve_version(session, workspace_id, report_id, b)
    return {"report_id": report_id, "a": {"id": va.id, "version_no": va.version_no, "content_sha256": va.content_sha256},
            "b": {"id": vb.id, "version_no": vb.version_no, "content_sha256": vb.content_sha256},
            "diff": compare_contents(effective_content(session, va)[0], effective_content(session, vb)[0])}


def compare_exercises(ctx: Any, session: Session, workspace_id: str, ex_a: str, ex_b: str) -> dict[str, Any]:
    if not gaps_port.gaps_available(ctx):
        raise Conflict("gaps service unavailable", code="gaps.unavailable")
    ga, gb = (gaps_port.read_gaps(ctx, session, workspace_id, e) for e in (ex_a, ex_b))
    return {"a": ex_a, "b": ex_b, "basis": "fingerprint", **compare_gap_lists(ga, gb)}


# --------------------------------------------------------------------------- rapports importés
def import_report(ctx: Any, session: Session, workspace_id: str, *, title: str, filename: str, data: bytes,
                  exercise_id: str | None, confidentiality: str, original_date: str | None, source_note: str | None,
                  by: str | None) -> Report:
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    if ext not in UPLOAD_TYPES:
        raise Unprocessable("unsupported format (PDF, MD or DOCX)", details={"allowed": sorted(UPLOAD_TYPES)})
    if not data:
        raise Unprocessable("empty file")
    if (ext == ".pdf" and not data.startswith(b"%PDF")) or (ext == ".docx" and not data.startswith(b"PK")):
        raise Unprocessable("file content does not match its extension")
    if ext == ".md":
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Unprocessable("the Markdown file must be UTF-8 encoded") from exc
    sha = ctx.blobs.put_bytes(data)
    safe_name = filename.replace("\\", "/").rsplit("/", 1)[-1][:300]
    r = Report(workspace_id=workspace_id, kind="imported", title=title, exercise_id=exercise_id, confidentiality=confidentiality,
               document_sha256=sha, document_filename=safe_name, document_media_type=UPLOAD_TYPES[ext],
               document_bytes=len(data), created_by=by,
               provenance={"origin": ORIGIN_PRIOR, "sha256": sha, "uploaded_by": by,
                           "uploaded_at": utcnow().isoformat(), "original_date": original_date, "source_note": source_note})
    session.add(r)
    session.flush()
    return r


def add_findings(session: Session, workspace_id: str, report_id: str, rows: list[dict[str, Any]]) -> list[ImportedFinding]:
    r = get_report(session, workspace_id, report_id)
    if r.kind != "imported":
        raise Conflict("entered findings can only be added to an imported report")
    out = [ImportedFinding(workspace_id=workspace_id, report_id=r.id, title=x["title"], body=x.get("body") or "",
                           code_hint=x.get("code_hint"), severity_hint=x.get("severity_hint"), source_page=x.get("source_page"),
                           status=x.get("status") or "extracted") for x in rows]
    session.add_all(out)
    session.flush()
    return out


def list_findings(session: Session, workspace_id: str, report_id: str) -> list[ImportedFinding]:
    get_report(session, workspace_id, report_id)
    return list(session.scalars(select(ImportedFinding).where(ImportedFinding.report_id == report_id).order_by(ImportedFinding.id)))


def get_finding(session: Session, workspace_id: str, finding_id: str) -> ImportedFinding:
    f = session.scalar(select(ImportedFinding).where(ImportedFinding.id == finding_id, ImportedFinding.workspace_id == workspace_id))
    if f is None:
        raise NotFound("imported finding not found")
    return f


def link_prior(ctx: Any, session: Session, workspace_id: str, finding_id: str, gap_id: str, exercise_id: str, relation: str,
               note: str | None) -> GapPriorLink:
    if relation not in RELATIONS:
        raise Unprocessable("invalid relation", details={"allowed": list(RELATIONS)})
    f = get_finding(session, workspace_id, finding_id)
    gap = next((g for g in gaps_port.read_gaps(ctx, session, workspace_id, exercise_id) if g.get("id") == gap_id), None) \
        if gaps_port.gaps_available(ctx) else None
    if gap is None:
        raise NotFound("gap not found in this exercise")
    if session.scalar(select(GapPriorLink.id).where(GapPriorLink.gap_id == gap_id, GapPriorLink.imported_finding_id == f.id)):
        raise Conflict("link already recorded")
    link = GapPriorLink(workspace_id=workspace_id, gap_id=gap_id, gap_fingerprint=gap.get("fingerprint"), exercise_id=exercise_id,
                        imported_finding_id=f.id, relation=relation, note=note)
    session.add(link)
    session.flush()
    return link


def list_links(session: Session, workspace_id: str, report_id: str) -> list[GapPriorLink]:
    get_report(session, workspace_id, report_id)
    return list(session.scalars(select(GapPriorLink).join(ImportedFinding, ImportedFinding.id == GapPriorLink.imported_finding_id)
                                .where(ImportedFinding.report_id == report_id).order_by(GapPriorLink.id)))


def report_summary(session: Session, r: Report) -> dict[str, Any]:
    n = session.scalar(select(func.count()).select_from(ReportVersion).where(ReportVersion.report_id == r.id)) or 0
    return {"id": r.id, "kind": r.kind, "title": r.title, "exercise_id": r.exercise_id, "confidentiality": r.confidentiality,
            "origin": ORIGIN_PRIOR if r.kind == "imported" else "généré par l'exercice", "versions": n,
            "document": ({"sha256": r.document_sha256, "filename": r.document_filename, "media_type": r.document_media_type,
                          "bytes": r.document_bytes, "provenance": r.provenance} if r.kind == "imported" else None),
            "created_at": r.created_at.isoformat() if r.created_at else None}
