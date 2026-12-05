"""CLI applicative d'ALERTE : `python -m app.cli ...` — appelle DIRECTEMENT les services backend (aucune requête HTTP, aucun serveur).

La CLI et l'API REST partagent les mêmes services (`app/knowledge/services/*`, `kbops`, `ingest`) et donc les mêmes règles :
isolation par périmètre, contrôles d'entrée, états de traitement, historique. Aucune logique métier n'est écrite ici.

Toute opération sur une base EXIGE un périmètre explicite (`--country CM` ou `--kb-id <ID>`) ; sans périmètre la commande refuse et
explique pourquoi : il n'existe aucune construction « globale ». Les données utilisées sont celles de `ALERTE_DATA_DIR`
(comme le serveur) : arrêtez le serveur ou utilisez un autre dossier pour une construction longue.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import select

from . import modules
from .core.blobs import BlobStore
from .core.config import Settings, get_settings
from .core.context import AppContext
from .core.db import make_engine, make_sessionmaker
from .core.errors import AppError
from .core.jobs import JobRunner
from .knowledge import kbops
from .knowledge.models import Document, DocumentVersion, KnowledgeBase
from .knowledge.services import build as BLD
from .knowledge.services import pipeline as PL
from .knowledge.services import sources as S
from .migrate import init_database

EXIT_REFUSED = 2


class ConsoleJob:
    """Remplace le `JobContext` d'un job : affiche la progression au lieu de l'écrire en base."""

    job_id = None

    def __init__(self, quiet: bool = False) -> None:
        self.quiet, self._last = quiet, None

    def update(self, progress: float | None = None, message: str | None = None) -> None:
        if self.quiet or message is None or message == self._last:
            return
        self._last = message
        pct = f"{int((progress or 0) * 100):3d}% " if progress is not None else "     "
        print(f"  … {pct}{message}", flush=True)


def make_ctx(settings: Settings | None = None) -> AppContext:
    """Même assemblage que `create_app`, sans serveur : base migrée, modules enregistrés, aucun thread de job utilisé."""
    settings = settings or get_settings()
    settings.ensure_dirs()
    engine = make_engine(settings.database_url)
    factory = make_sessionmaker(engine)
    ctx = AppContext(settings=settings, engine=engine, session_factory=factory, blobs=BlobStore(settings.blobs_dir),
                     jobs=JobRunner(factory, 1), recover_on_start=False)
    init_database(settings, engine)
    modules.run_setups(ctx)
    return ctx


@contextmanager
def session(ctx: AppContext) -> Iterator[Any]:
    s = ctx.session_factory()
    try:
        yield s
    finally:
        s.close()


def workspace_id(ctx: AppContext, wanted: str | None) -> str:
    from .workspaces.models import Workspace
    with session(ctx) as s:
        rows = list(s.scalars(select(Workspace)))
    if wanted:
        if not any(w.id == wanted for w in rows):
            raise S.SourceError(f"workspace not found: {wanted}", "cli.workspace_unknown")
        return wanted
    if len(rows) == 1:
        return rows[0].id
    if not rows:
        raise S.SourceError("no workspace: create one (`workspace create --name …`)", "cli.no_workspace")
    raise S.SourceError("several workspaces: specify --workspace <ID> (" + ", ".join(f"{w.id}={w.name}" for w in rows) + ")",
                        "cli.workspace_ambiguous")


def scope_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("scope (required)")
    g.add_argument("--country", help="country or knowledge base code (e.g. CM, AE, GL, ITU): must designate ONE base")
    g.add_argument("--kb-id", help="knowledge base identifier")
    p.add_argument("--workspace", help="workspace identifier (if there are several)")


def _resolve(ctx: AppContext, a: argparse.Namespace) -> tuple[str, str]:
    ws = workspace_id(ctx, a.workspace)
    with session(ctx) as s:
        kb = BLD.resolve_scope(s, ws, country=a.country, kb_id=a.kb_id)
        return ws, kb.id


def _show(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


# --------------------------------------------------------------------------- commandes
def cmd_workspace_create(ctx: AppContext, a: argparse.Namespace) -> int:
    from .workspaces import service as ws_service
    with session(ctx) as s:
        ws, token = ws_service.create_workspace(s, a.name, None)
        s.commit()
        print(f"workspace created: {ws.id} ({ws.name})\nowner token (shown only once): {token}")
    return 0


def cmd_workspace_new_token(ctx: AppContext, a: argparse.Namespace) -> int:
    """Émet un NOUVEAU jeton pour un espace existant (jeton propriétaire perdu). Réservé à qui a accès au dossier de données : cet accès
    donne déjà tout pouvoir sur la base ; le jeton est affiché UNE fois, jamais écrit sur disque. Les jetons existants restent valables."""
    from .core.auth import Principal
    from .workspaces import service as ws_service
    from .workspaces.schemas import TokenCreate
    ws = workspace_id(ctx, a.workspace)
    if a.role in ("observer", "player"):
        print(f"error: a {a.role} token must be bound to an exercise; create it through the API (POST /tokens with exercise_id) "
              "or the seat invitation", file=sys.stderr)
        return 2
    with session(ctx) as s:
        plain, row = ws_service.create_token(s, Principal(workspace_id=ws, role="owner", token_id="-"),
                                             TokenCreate(role=a.role, label=a.label, expires_in_hours=a.expires_in_hours))
        s.commit()
        print(f"new '{a.role}' token for workspace {ws} (label: {row.label}) — shown only once:\n{plain}")
    return 0


def cmd_kb_create(ctx: AppContext, a: argparse.Namespace) -> int:
    ws = workspace_id(ctx, a.workspace)
    rt = ctx.services["knowledge"]
    with session(ctx) as s:
        kb = kbops.create_kb(rt, s, ws, code=a.code, name=a.name, kind=a.kind, scope_kind=a.scope_kind, domain=a.domain,
                             languages=a.language or [], description=a.description)
        s.commit()
        print(f"knowledge base created: {kb.id} code={kb.code} scope={kb.scope_kind} folder=blobs/knowledge_sources/{PL.kb_scope(kb)}")
    return 0


def cmd_kb_list(ctx: AppContext, a: argparse.Namespace) -> int:
    ws = workspace_id(ctx, a.workspace)
    rt = ctx.services["knowledge"]
    with session(ctx) as s:
        for kb in s.scalars(select(KnowledgeBase).where(KnowledgeBase.workspace_id == ws).order_by(KnowledgeBase.code)):
            st = BLD.kb_status(rt, s, kb)
            print(f"{kb.code:8} {kb.id}  {st['scope_kind']:12} documents={st['documents']:3} ready={st['documents_ready']:3} "
                  f"waiting={st['documents_waiting']:3} failed={st['documents_failed']:2} chunks={st['chunks']:5} "
                  f"vectors={st['embeddings']['embedded']}/{st['chunks']}  {st['general_status']}")
    return 0


def cmd_sources_migrate(ctx: AppContext, a: argparse.Namespace) -> int:
    jobs = []
    for m in a.map:
        scope, _, folder = m.partition("=")
        if not folder:
            raise S.SourceError(f"--map expects SCOPE=FOLDER (e.g. CM=../alerte/data/docs/CM), got: {m!r}", "cli.bad_map")
        jobs.append((scope, Path(folder).expanduser(), a.source_kind, a.label or folder))
    rep = S.migrate(ctx.settings.sources_dir, jobs, dry_run=not a.apply)
    for it in rep.items:
        print(f"{it.decision:18} {it.scope:18} {it.migration_filename}  ->  {it.destination or it.duplicate_of}")
    print(f"{'DRY RUN (nothing written) — add --apply to copy' if rep.dry_run else 'copy done'} : {rep.counts()}")
    if a.apply and a.manifest:
        S.write_manifest(Path(a.manifest), rep)
        print(f"provenance recorded in {a.manifest}")
    return 0


def _manifest_index(path: str | None) -> dict[str, dict]:
    if not path:
        return {}
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["sha256"]] = r
    return out


def cmd_sources_list(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    with session(ctx) as s:
        kb = s.get(KnowledgeBase, kb_id)
        files = kbops.list_unregistered(ctx.services["knowledge"], s, kb)
    for f in files:
        print(f"{f['path']}  ({f['bytes']} bytes)")
    print(f"{len(files)} file(s) with no document record in the folder of {PL.kb_scope(kb)}")
    return 0


def cmd_sources_verify(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    rt = ctx.services["knowledge"]
    with session(ctx) as s:
        rep = BLD.check_coherence(rt, s, s.get(KnowledgeBase, kb_id), verify_files=True)
    chk = next(c for c in rep["checks"] if c["id"] == "source_files_intact")
    print(("OK  " if chk["ok"] else "KO  ") + chk["detail"])
    return 0 if chk["ok"] else 1


def cmd_adopt(ctx: AppContext, a: argparse.Namespace) -> int:
    """Enregistre les fichiers déjà présents dans le dossier du périmètre (aucune copie) et lance leur traitement."""
    ws, kb_id = _resolve(ctx, a)
    rt = ctx.services["knowledge"]
    man = _manifest_index(a.manifest)
    meta = {k: v for k, v in (kv.split("=", 1) for kv in a.meta or [])}
    with session(ctx) as s:
        kb = s.get(KnowledgeBase, kb_id)
        todo = [f["path"] for f in kbops.list_unregistered(rt, s, kb)]
    if a.file:
        todo = [t for t in todo if t in a.file or Path(t).name in a.file]
    n_ok = n_err = 0
    for rel in todo:
        with session(ctx) as s:
            kb = s.get(KnowledgeBase, kb_id)
            try:
                sha = S.sha256_file(S.resolve(ctx.settings.sources_dir, rel))
                prov = {k: man[sha][k] for k in ("source_kind", "source_folder_label", "source_path", "migrated_at") if sha in man and man[sha].get(k)}
                dl = man[sha].get("download_name") if sha in man else None
                doc, ver = kbops.adopt_file(rt, s, kb, rel, dict(meta), provenance=prov, download_name=dl)
                s.commit()  # reste à l'état « uploaded » : la construction (ou `process`) le traitera
                print(f"registered  {rel}  -> document {doc.code} ({doc.id})")
                n_ok += 1
            except AppError as exc:
                s.rollback()
                print(f"REFUSED     {rel} : {exc.code} — {exc}")
                n_err += 1
    print(f"{n_ok} registered, {n_err} refused; to process: `process --{'country' if a.country else 'kb-id'} … ` or `build`")
    return 0 if not n_err else 1


def cmd_curate(ctx: AppContext, a: argparse.Namespace) -> int:
    """Applique à UNE base les métadonnées d'un registre de curation ; le lien registre → PDF passe par le SHA-256 du manifeste."""
    from .knowledge.services import curation
    ws, kb_id = _resolve(ctx, a)
    rows = json.loads(Path(a.curation).read_text(encoding="utf-8"))
    manifest = [json.loads(x) for x in Path(a.manifest).read_text(encoding="utf-8").splitlines() if x.strip()]
    with session(ctx) as s:
        res = curation.apply_curation(s, s.get(KnowledgeBase, kb_id), rows, manifest)
        s.commit()
    counts: dict[str, int] = {}
    for r in res:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
        if r["result"] != "applied":
            print(f"not applied: {r['code']} ({r['result']})")
    print(f"curation applied to the knowledge base: {counts}")
    return 0 if set(counts) <= {"applied"} else 1


def cmd_import(ctx: AppContext, a: argparse.Namespace) -> int:
    """Importe un ou plusieurs fichiers : chacun est un document INDÉPENDANT (échec isolé), rangé dans le dossier du périmètre."""
    ws, kb_id = _resolve(ctx, a)
    rt = ctx.services["knowledge"]
    meta = {k: v for k, v in (kv.split("=", 1) for kv in a.meta or [])}
    ids, bad = [], 0
    for f in a.files:
        path = Path(f).expanduser()
        try:
            with session(ctx) as s, path.open("rb") as fh:
                kb = s.get(KnowledgeBase, kb_id)
                sha, size, rel = kbops.store_original(rt, s, kb, fh, path.name)
                doc, ver = kbops.create_document(s, ws, kb, sha, size, path.name, dict(meta), storage_path=rel)
                s.commit()
                ids.append(ver.id)
                print(f"imported     {path.name}  -> {rel}  (document {doc.code}, {doc.id})")
        except (AppError, OSError) as exc:
            bad += 1
            print(f"REFUSED     {path.name} : {getattr(exc, 'code', 'io')} — {exc}")
    if not a.no_process:
        from .knowledge.ingest import ingest_version
        for vid in ids:
            r = ingest_version(rt, ConsoleJob(), vid, embed=False)
            print(f"processed   {vid}  state={r['status']} chunks={r['chunks']}")
    return 0 if not bad else 1


def cmd_status(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    rt = ctx.services["knowledge"]
    with session(ctx) as s:
        kb = s.get(KnowledgeBase, kb_id)
        _show(BLD.kb_status(rt, s, kb))
        if a.documents:
            names = {d.id: d.code for d in s.scalars(select(Document).where(Document.kb_id == kb_id))}
            for v in PL.latest_versions(s, kb_id):
                err = f"  ! {v.processing_error}" if v.processing_error else ""
                print(f"{names.get(v.document_id, '?'):12} {v.processing_state:14} v{v.version_no} {v.storage_path or '(legacy storage)'}{err}")
    return 0


def cmd_process(ctx: AppContext, a: argparse.Namespace) -> int:
    """Traitement INDIVIDUEL d'un document (relance incluse), ou des seuls documents en attente d'UNE base."""
    from .knowledge.ingest import ingest_version
    rt = ctx.services["knowledge"]
    if a.document or a.version:
        ws = workspace_id(ctx, a.workspace)
        with session(ctx) as s:
            if a.version:
                vid = a.version
            else:
                d = s.get(Document, a.document)
                last = s.scalar(select(DocumentVersion).where(DocumentVersion.document_id == a.document)
                                .order_by(DocumentVersion.version_no.desc()).limit(1))
                if d is None or d.workspace_id != ws or last is None:
                    raise S.SourceError("document not found", "cli.document_unknown")
                vid = last.id  # dernière version, même si le document n'a jamais été traité
            PL.prepare_reprocess(s, ws, vid)
            s.commit()
        r = ingest_version(rt, ConsoleJob(), vid, embed=False)
        print(f"state={r['status']} chunks={r['chunks']} pages to review={r['pages_to_review']}")
        return 0
    ws, kb_id = _resolve(ctx, a)
    rep = BLD.build_kb(rt, ConsoleJob(), kb_id, steps=("process",))
    _show({"documents": rep["documents"], "result": rep["result"]})
    return 0 if rep["result"] == "ok" else 1


def cmd_retry(ctx: AppContext, a: argparse.Namespace) -> int:
    """Relance les documents en échec (ou interrompus) d'UNE base, un par un."""
    from .knowledge.ingest import ingest_version
    ws, kb_id = _resolve(ctx, a)
    rt = ctx.services["knowledge"]
    with session(ctx) as s:
        failed = [(v.id, v.original_name) for v in PL.pending_versions(s, kb_id) if v.processing_state == "failed"]
    for vid, name in failed:
        with session(ctx) as s:
            PL.prepare_reprocess(s, ws, vid)
            s.commit()
        try:
            r = ingest_version(rt, ConsoleJob(quiet=True), vid, embed=False)
            print(f"retried     {name}  state={r['status']} chunks={r['chunks']}")
        except Exception as exc:  # noqa: BLE001
            print(f"FAILED      {name} : {str(exc)[:200]}")
    print(f"{len(failed)} document(s) retried")
    return 0


def cmd_recover(ctx: AppContext, a: argparse.Namespace) -> int:
    n = PL.recover_interrupted(ctx.session_factory)
    print(f"{n} interrupted version(s) marked failed (can be retried with `retry`)")
    return 0


def cmd_embed(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    r = kbops.embed_kb(ctx.services["knowledge"], ConsoleJob(), kb_id, reembed=a.reembed)
    _show(r)
    return 0


def cmd_index(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    _show(kbops.reindex_kb(ctx.services["knowledge"], ConsoleJob(), kb_id))
    return 0


def cmd_check(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    with session(ctx) as s:
        rep = BLD.check_coherence(ctx.services["knowledge"], s, s.get(KnowledgeBase, kb_id))
    for c in rep["checks"]:
        print(("OK  " if c["ok"] else "KO  ") + f"{c['id']:26} {c['detail']}")
    return 0 if rep["ok"] else 1


def cmd_build(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    steps = tuple(x for x in a.steps.split(",") if x)
    rep = BLD.build_kb(ctx.services["knowledge"], ConsoleJob(), kb_id, steps=steps, reembed=a.reembed, publish=a.publish, note=a.note)
    _show({k: rep[k] for k in ("kb_id", "steps", "documents", "result", "published", "publish_refused", "vectorization", "embedding", "embedding_error") if k in rep})
    return 0 if rep["result"] == "ok" else 1


def cmd_publish(ctx: AppContext, a: argparse.Namespace) -> int:
    ws, kb_id = _resolve(ctx, a)
    with session(ctx) as s:
        kv = kbops.publish_kb(s, ws, kb_id, a.note)
        s.commit()
        print(f"version {kv.version_no} published (manifest {kv.manifest_sha256[:12]}…)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.cli", description="ALERTE CLI: calls the backend services directly (no HTTP request, no server).")
    top = p.add_subparsers(dest="group", required=True)

    w = top.add_parser("workspace", help="workspaces").add_subparsers(dest="cmd", required=True)
    wc = w.add_parser("create", help="creates a workspace (shows the owner token only once)")
    wc.add_argument("--name", required=True)
    wc.set_defaults(fn=cmd_workspace_create)
    wt = w.add_parser("new-token", help="issues a new token for an existing workspace (owner token lost)")
    wt.add_argument("--role", default="owner", choices=["owner", "facilitator", "player", "observer", "auditor"])
    wt.add_argument("--label", default="Emergency token (CLI)")
    wt.add_argument("--expires-in-hours", type=int, default=None)
    wt.add_argument("--workspace", help="workspace identifier (if there are several)")
    wt.set_defaults(fn=cmd_workspace_new_token)

    k = top.add_parser("knowledge", help="documents and knowledge bases").add_subparsers(dest="cmd", required=True)
    c = k.add_parser("kb-create", help="creates a knowledge base; its sources folder is blobs/knowledge_sources/<code>")
    c.add_argument("--code", required=True)
    c.add_argument("--name", required=True)
    c.add_argument("--kind", default="national", choices=["national", "global_practices", "scenario", "prior_reports", "mixed"])
    c.add_argument("--scope-kind", choices=["country", "global", "organization"], help="country, global base or organization (ITU)")
    c.add_argument("--domain")
    c.add_argument("--language", action="append")
    c.add_argument("--description")
    c.add_argument("--workspace")
    c.set_defaults(fn=cmd_kb_create)
    ls = k.add_parser("kb-list", help="lists the knowledge bases and their status")
    ls.add_argument("--workspace")
    ls.set_defaults(fn=cmd_kb_list)

    m = k.add_parser("sources-migrate", help="NON-destructive copy of PDFs into blobs/knowledge_sources (dry run by default)")
    m.add_argument("--map", action="append", required=True, metavar="SCOPE=FOLDER",
                   help="e.g. CM=../alerte/data/docs/CM; organizations: organizations/ITU=…/ITU (repeatable)")
    m.add_argument("--source-kind", default="legacy_project", choices=["legacy_project", "platform_existing", "upload"])
    m.add_argument("--label", help="label of the starting folder (provenance)")
    m.add_argument("--apply", action="store_true", help="actually copy (otherwise dry run)")
    m.add_argument("--manifest", help="JSONL file where provenance is recorded (with --apply)")
    m.set_defaults(fn=cmd_sources_migrate)

    for name, fn, hlp in (("sources-list", cmd_sources_list, "files in the scope folder with no record"),
                          ("sources-verify", cmd_sources_verify, "presence and SHA-256 of the registered files"),
                          ("status", cmd_status, "knowledge base status (documents by state, chunks, vectors, index, version)"),
                          ("check", cmd_check, "consistency of documents/files/chunks/FTS/vectors"),
                          ("index", cmd_index, "rebuilds the lexical index of THIS base (atomic)"),
                          ("retry", cmd_retry, "retries the failed documents of THIS base")):
        sp = k.add_parser(name, help=hlp)
        scope_args(sp)
        if name == "status":
            sp.add_argument("--documents", action="store_true", help="also lists the status of each document")
        sp.set_defaults(fn=fn)

    ad = k.add_parser("adopt", help="registers the files already present in the scope folder (no copy)")
    scope_args(ad)
    ad.add_argument("--file", action="append", help="limit to these files (name or relative path)")
    ad.add_argument("--manifest", help="migration manifest (JSONL) to carry the provenance over")
    ad.add_argument("--meta", action="append", metavar="KEY=VALUE", help="common metadata (language, doc_type, jurisdiction, redistribution…)")
    ad.set_defaults(fn=cmd_adopt)

    cu = k.add_parser("curate", help="applies a curation register (validated metadata) to the documents of THIS base")
    scope_args(cu)
    cu.add_argument("--curation", required=True, help="JSON register (e.g. knowledge_bases/curation/documents.curation.json)")
    cu.add_argument("--manifest", required=True, help="JSONL migration manifest (file → SHA-256 link)")
    cu.set_defaults(fn=cmd_curate)

    im = k.add_parser("import", help="imports one or more files (each one is an independent document)")
    scope_args(im)
    im.add_argument("files", nargs="+")
    im.add_argument("--meta", action="append", metavar="KEY=VALUE")
    im.add_argument("--no-process", action="store_true", help="registers without starting processing")
    im.set_defaults(fn=cmd_import)

    pr = k.add_parser("process", help="processes ONE document (--document/--version), or the pending documents of a base")
    scope_args(pr)
    pr.add_argument("--document")
    pr.add_argument("--version")
    pr.set_defaults(fn=cmd_process)

    rc = k.add_parser("recover", help="marks as failed the versions left 'in progress' after a stop")
    rc.set_defaults(fn=cmd_recover)

    em = k.add_parser("embed", help="computes the MISSING embeddings of this base")
    scope_args(em)
    em.add_argument("--reembed", action="store_true", help="new model: old index kept until the switch-over")
    em.set_defaults(fn=cmd_embed)

    bd = k.add_parser("build", help="builds ONE base (pending documents, embeddings, index, check)")
    scope_args(bd)
    bd.add_argument("--steps", default="process,embed,index", help="among process,embed,index,check")
    bd.add_argument("--reembed", action="store_true")
    bd.add_argument("--publish", action="store_true", help="publishes a version if everything is consistent")
    bd.add_argument("--note")
    bd.set_defaults(fn=cmd_build)

    pu = k.add_parser("publish", help="publishes a version of THIS base")
    scope_args(pu)
    pu.add_argument("--note")
    pu.set_defaults(fn=cmd_publish)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(make_ctx(), a)
    except (S.SourceError, AppError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except KeyboardInterrupt:
        print("interrupted: documents being processed will be marked failed and can be retried (`retry`)", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
