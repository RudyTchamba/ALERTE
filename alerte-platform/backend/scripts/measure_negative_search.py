#!/usr/bin/env python3
"""D2-mes — mesure STRICTEMENT EN LECTURE SEULE de la recherche négative, pour la calibration (D2-cal).

Garanties :
* la base source n'est ouverte qu'en lecture (`mode=ro`) et COPIÉE (API de sauvegarde SQLite) dans un dossier temporaire ; toutes les
  mesures s'exécutent sur la copie (migrations Alembic comprises) ; l'original, les documents, les versions, les embeddings et l'index
  vectoriel ne sont ni ouverts en écriture ni modifiés ;
* aucun modèle n'est téléchargé, aucun service externe n'est appelé : sans serveur d'embeddings configuré, le signal dense est
  indisponible et le rapport le DIT (`dense_available=false`) ; il n'est jamais simulé ;
* aucun secret n'est AFFICHÉ ni écrit (la configuration — `.env` compris — est chargée pour joindre l'embedder configuré ; la base mesurée reste la copie).

Cas mesurés : chaque mandat VALIDÉ ayant au moins une source = un cas POSITIF (le texte qui le fonde est dans la portée) ; son cas
PRESQUE-NÉGATIF s'obtient par ABLATION : on retire de la portée les versions de document qui fondent les mandats validés de la même action.
Limite connue (circularité) : les sources des mandats ont été choisies à la main dans ces mêmes documents ; un score élevé sur un cas
positif peut refléter ce choix plutôt qu'une pertinence indépendante.

Usage : python scripts/measure_negative_search.py [--data-dir DIR] [--workspace ID] [--out RAPPORT.json] [--md RAPPORT.md]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Intervalle de Wilson à 95 % d'une proportion k/n (None si n = 0)."""
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)


def copy_db(src_db: Path, dst_db: Path) -> None:
    """Copie cohérente de la base en LECTURE SEULE (aucune écriture sur la source)."""
    ro = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(dst_db)
        try:
            ro.backup(dst)
        finally:
            dst.close()
    finally:
        ro.close()


def split_of(action_code: str) -> str:
    """Partition développement / test DÉTERMINISTE, par ACTION (jamais par ligne : un même texte ne traverse pas la frontière)."""
    return "test" if int(hashlib.sha256(action_code.encode()).hexdigest(), 16) % 2 else "dev"


def measure(data_dir: Path, workspace: str | None) -> dict[str, Any]:
    from sqlalchemy import func, select

    from app.cli import make_ctx
    from app.core.config import Settings
    from app.gaps.negative_search import run_negative_search
    from app.knowledge.models import Chunk, Document, DocumentVersion, KnowledgeBase
    from app.mandates.models import ActionItem, Mandate, MandateSource
    from app.workspaces.models import Workspace

    src = data_dir / "db" / "alerte.sqlite"
    if not src.is_file():
        raise SystemExit(f"base introuvable : {src}")
    tmp = Path(tempfile.mkdtemp(prefix="alerte-negmeasure-"))
    try:
        (tmp / "db").mkdir(parents=True)
        copy_db(src, tmp / "db" / "alerte.sqlite")
        vec = data_dir / "vector"
        if vec.is_dir():  # l'index vectoriel est COPIÉ (35 Mo) : sans lui la mesure dense serait vide, pas « indisponible »
            shutil.copytree(vec, tmp / "vector", dirs_exist_ok=True)
        settings = Settings(data_dir=tmp, db_url=None, log_json=False, log_level="ERROR")  # db_url=None : ignore ALERTE_DB_URL / .env
        if not str(settings.database_url).startswith(f"sqlite:///{tmp.as_posix()}"):
            raise SystemExit("refus : la base mesurée n'est pas la copie temporaire")
        ctx = make_ctx(settings)
        rt, search = ctx.services["knowledge"], ctx.services["knowledge"].search
        out: dict[str, Any] = {"tool": "measure_negative_search", "read_only": True, "source_db": "opened mode=ro and copied",
                               "embedder": type(rt.embedder).__name__, "cases": []}
        with ctx.session_factory() as s:
            wss = list(s.scalars(select(Workspace)))
            ws = next((w for w in wss if w.id == workspace), None) if workspace else (wss[0] if len(wss) == 1 else None)
            if ws is None:
                raise SystemExit("espace ambigu : préciser --workspace (" + ", ".join(f"{w.id}={w.name}" for w in wss) + ")")
            kbs = [k for k in s.scalars(select(KnowledgeBase).where(KnowledgeBase.workspace_id == ws.id))
                   if k.kind not in ("global_practices", "prior_reports")]
            kb_ids = [k.id for k in kbs]
            languages = sorted({lg for k in kbs for lg in (k.languages or [])})
            dvs: set[str] = set()
            for k in kbs:
                dvs |= set(rt.ui_scope(s, ws.id, k.id).document_version_ids)
            und = s.scalar(select(func.count()).select_from(Chunk).where(Chunk.kb_id.in_(kb_ids), Chunk.document_version_id.in_(dvs),
                                                                     (Chunk.language.is_(None)) | (Chunk.language == "und"))) or 0
            total = s.scalar(select(func.count()).select_from(Chunk).where(Chunk.kb_id.in_(kb_ids), Chunk.document_version_id.in_(dvs))) or 0
            cov = rt.coverage(s, ws.id, kb_ids)
            out["corpus"] = {"knowledge_bases": [k.code for k in kbs], "declared_languages": languages, "document_versions": len(dvs),
                             "chunks": total, "chunks_language_und_or_null": und, "expected_document_coverage": cov["ratio"],
                             "expected_documents_missing": len(cov["missing"])}
            labels = {a.code: a.label for a in s.scalars(select(ActionItem).where(ActionItem.workspace_id == ws.id))}
            mandates = list(s.scalars(select(Mandate).where(Mandate.workspace_id == ws.id, Mandate.validation == "validated")))
            srcs: dict[str, set[str]] = {}
            for m in mandates:
                srcs[m.id] = {x.document_version_id for x in s.scalars(select(MandateSource).where(MandateSource.mandate_id == m.id))}
            out["mandates"] = {"total": s.scalar(select(func.count()).select_from(Mandate).where(Mandate.workspace_id == ws.id)),
                               "validated": len(mandates), "validated_with_source": sum(1 for v in srcs.values() if v)}
            by_action: dict[str, set[str]] = {}
            for m in mandates:
                by_action.setdefault(m.action_code, set()).update(srcs[m.id])

            def language_of(cid: str) -> str | None:
                with ctx.session_factory() as s2:
                    c = rt.get_chunk(s2, cid)
                return (c or {}).get("language")

            def doc_of(dv: str) -> str | None:
                return s.scalar(select(Document.code).join(DocumentVersion, DocumentVersion.document_id == Document.id)
                                .where(DocumentVersion.id == dv))

            from app.contracts import SearchScope
            for m in mandates:
                if not srcs[m.id] or m.action_code not in labels:
                    continue
                for kind, scope_dvs in (("positive", dvs), ("ablation", dvs - by_action[m.action_code])):
                    scope = SearchScope(ws.id, frozenset(kb_ids), frozenset(scope_dvs), purpose="analyst")
                    r = run_negative_search(search, scope, action_code=m.action_code, label=labels[m.action_code], languages=languages,
                                            corpus_documents=len(scope_dvs), coverage=cov["ratio"] if kind == "positive" else None, coverage_missing=cov["missing"],
                                            calibration=None, roots_of=rt.term_roots, language_of=language_of)
                    sources_hit = [h["document_version_id"] in srcs[m.id] for h in r.top_hits]
                    out["cases"].append({
                        "kind": kind, "split": split_of(m.action_code), "mandate_id": m.id, "action_code": m.action_code,
                        "source_documents": sorted(filter(None, (doc_of(d) for d in srcs[m.id]))), "queries": len(r.queries),
                        "languages_queried": r.languages, "scope_document_versions": len(scope_dvs), "verdict": r.verdict,
                        "reasons": r.reasons, "max_term_coverage": r.measures["max_term_coverage"],
                        "best_lexical_rank": r.measures["best_lexical_rank"], "best_dense_rank": r.measures["best_dense_rank"],
                        "dense_available": r.measures["dense_available"], "hits_total": r.measures["hits_total"],
                        "excluded_by_language": r.measures["excluded_by_language"], "queries_failed": r.measures["queries_failed"],
                        "top_hit_is_mandate_source": bool(sources_hit and sources_hit[0]), "any_top_hit_is_mandate_source": any(sources_hit),
                        "top_hits": [{k: h[k] for k in ("doc_code", "article", "term_coverage", "lexical_rank", "dense_rank", "language")}
                                     for h in r.top_hits]})
        out["summary"] = summarize(out)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def summarize(out: dict[str, Any]) -> dict[str, Any]:
    cases = out["cases"]
    pos = [c for c in cases if c["kind"] == "positive"]
    neg = [c for c in cases if c["kind"] == "ablation"]
    dense_any = any(c["dense_available"] for c in cases)

    def weak(c: dict[str, Any]) -> bool:  # hypothèse D2-ver (NON gelée) : couverture ≥ 0,5 ET rang lexical ≤ 10, sur le MÊME passage
        return any(h["term_coverage"] is not None and h["term_coverage"] >= 0.5 and (h["lexical_rank"] or 99) <= 10
                   for h in c.get("top_hits", []))

    k_pos, k_neg = sum(weak(c) for c in pos), sum(weak(c) for c in neg)
    splits = Counter(c["split"] for c in pos)
    reasons = []
    if not dense_any:
        reasons.append("no dense signal available (no embedding server): the strong rule (both lists) cannot be evaluated")
    if len(pos) < 30:
        reasons.append(f"only {len(pos)} positive cases (<30 needed for a usable Wilson interval); split dev/test = {dict(splits)}")
    if len(set(c["action_code"] for c in pos)) < 10:
        reasons.append(f"only {len(set(c['action_code'] for c in pos))} distinct actions: a dev/test split BY ACTION is not meaningful")
    return {"positives": len(pos), "ablations": len(neg), "split_positive_by_action": dict(splits),
            "weak_rule_hypothesis": {"rule": "term_coverage>=0.5 AND lexical_rank<=10 (hypothesis, not frozen)",
                                     "positives_in_weak_or_better": k_pos, "positive_recall_wilson95": wilson(k_pos, len(pos)),
                                     "ablations_in_weak_or_better": k_neg, "ablation_rate_wilson95": wilson(k_neg, len(neg))},
            "dense_signal_available": dense_any, "verdict_counts": dict(Counter(c["verdict"] for c in cases)),
            "calibration_status": "BLOCKED" if reasons else "EVALUABLE", "blocking_reasons": reasons}


def markdown(out: dict[str, Any]) -> str:
    sm, co = out["summary"], out["corpus"]
    lines = ["# Negative search — measurement report (read-only)", "",
             f"Embedder: `{out['embedder']}` · dense signal available: **{sm['dense_signal_available']}**", "",
             "## Corpus", "", f"- KBs: {', '.join(co['knowledge_bases']) or '—'} · declared languages: {', '.join(co['declared_languages']) or '—'}",
             f"- document versions in scope: {co['document_versions']} · chunks: {co['chunks']} · chunks with language `und`/null: "
             f"{co['chunks_language_und_or_null']}", f"- expected-document coverage: {co['expected_document_coverage']} "
             f"({co['expected_documents_missing']} expected document(s) missing)", "",
             f"## Mandates\n\n- total {out['mandates']['total']} · validated {out['mandates']['validated']} · validated with a source "
             f"{out['mandates']['validated_with_source']}", "", "## Cases", "",
             "| kind | split | action | max coverage | best lex | best dense | dense | und excluded | verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for c in out["cases"]:
        lines.append(f"| {c['kind']} | {c['split']} | {c['action_code']} | {c['max_term_coverage']} | {c['best_lexical_rank']} | "
                     f"{c['best_dense_rank']} | {c['dense_available']} | {c['excluded_by_language'].get('und', 0)} | {c['verdict']} |")
    w = sm["weak_rule_hypothesis"]
    lines += ["", "## Calibration status", "", f"**{sm['calibration_status']}**", ""] + [f"- {r}" for r in sm["blocking_reasons"]]
    lines += ["", f"Hypothesis `{w['rule']}`: positives {w['positives_in_weak_or_better']}/{sm['positives']} "
              f"(Wilson95 {w['positive_recall_wilson95']}), ablations {w['ablations_in_weak_or_better']}/{sm['ablations']} "
              f"(Wilson95 {w['ablation_rate_wilson95']}).", "",
              "Known bias: mandate sources were chosen by hand in these same documents (circularity). Thresholds stay UNFROZEN; "
              "`constants.CALIBRATION` remains `None` and every negative search stays `inconclusive` until a sufficient calibration exists."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", type=Path, default=BACKEND / "data")
    ap.add_argument("--workspace")
    ap.add_argument("--out", type=Path, help="rapport JSON")
    ap.add_argument("--md", type=Path, help="rapport Markdown")
    a = ap.parse_args(argv)
    res = measure(a.data_dir, a.workspace)
    if a.out:
        a.out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    md = markdown(res)
    if a.md:
        a.md.write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
