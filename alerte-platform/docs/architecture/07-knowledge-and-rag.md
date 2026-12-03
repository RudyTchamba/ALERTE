# 07 — Knowledge bases, document pipeline, RAG and export

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> This document also absorbs the earlier, separate documentation of the knowledge bases (pipeline, hybrid retrieval, record schema). **To use or rebuild the knowledge bases, see [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md) section 4 (including 4.9, rebuild from the PDFs) and the Knowledge Base section of the [root README](../../../README.md)**; this document explains the design. Decisions: ADR 004 (versions) and 005 (permissions in the SQL), see the ADR index in [05](05-architecture-overview.md) §5.9.

## 7.1 Document pipeline

```mermaid
flowchart LR
  U["Upload<br/>PDF · DOCX · MD · TXT · CSV"] --> V{"Checks<br/>type · size · hash<br/>readable?"}
  V -- refused --> X["Rejection + reason"]
  V --> B[("Blob addressed<br/>by SHA-256")]
  B --> J[["Ingest job"]]
  J --> E["Extraction<br/>text per page<br/>(+ OCR of scanned pages)"]
  E --> N["Normalisation<br/>NFC · invisible characters<br/>repeated headers/footers"]
  N --> S["Structure detection<br/>articles · sections · tables"]
  S --> C["Chunking<br/>article-aware"]
  C --> Q["Quality control<br/>coverage · OCR · pages to review"]
  Q --> I["FTS5 index<br/>+ BGE-M3 embeddings + vector index (Chroma)"]
  I --> R["document_version = ready<br/>/ needs_review"]
  R --> H["Human review<br/>metadata · licence · validity"]
  H --> P["Publication:<br/>new kb_version"]
```

| Step | Choice | Detail |
|---|---|---|
| Input checks | Allow-list of extensions + check of the real type (signature); maximum size per file (default 100 MB, configurable); the file name is **never** used as a path (generated name = hash); duplicate detection by SHA-256 | Explicit refusal with a message; encrypted PDF = refusal |
| PDF extraction | `pdfplumber` (text layer, per page); a page without text or with very little (< 80 characters) → image rendering + **Tesseract** (`ara+fra+eng`, existing tessdata) | Quality = mean of the "recognised characters/page" ratio and OCR confidence; stored in `extraction_quality` |
| DOCX / MD / TXT / CSV | `python-docx` (P1); Markdown/text: direct read; CSV: one row = one chunk with headers | CSV is useful for mandate registries (see doc 09) |
| Normalisation | Unicode NFC; removal of control and **invisible** characters (zero-width, Unicode "tag" characters); RTL direction preserved for Arabic; removal of repeated headers/footers (heuristic) | Prompt-injection defence; each modification is counted in the quality report |
| Structure detection | Multilingual regular expressions: `Article N`, `Art. N`, `المادة N`, `Section`, `Chapitre/Chapter/الفصل` | Reuses the proven logic of the former prototype's `chunk.py` (reusable after review) |
| Chunking | One chunk = one article; if > `max_chars` (2 000) it is split by paragraphs with a 200-character overlap, and the `article` is kept; without structure: windows of ~512 tokens with 25 % overlap; a `title · article · page` prefix is stored separately (not embedded by default) | Parameters saved in `knowledge_base.chunking_params` and in the archive |
| Quality control | Per document: pages, characters/page, % of OCR pages, number of articles detected, detected language, pages to review; **alert** if an expected document has < 500 useful characters | Feeds the KB quality report (criterion C1); fixes the known cases: nearly empty scan, wrong file |
| Index | FTS5 (`unicode61 remove_diacritics 2`) on `text`, `title`, `article` **and** vector index (persistent ChromaDB) fed by **real** embeddings (BGE-M3 by default); embeddings are also stored in SQLite (source of truth) | Arabic tokenisation **to be tested**; the full embedder fingerprint is recorded |
| Review | The user sees each document: page-by-page preview, metadata (title, number, date, jurisdiction, reliability, **validity**, licence, redistributable), chunks, warnings; can correct and re-run indexing | Nothing is published without clicking "Publish" |

### Metadata proposed automatically

Title (first page), language (detection), text number/date (regex), type (law/decree/order/strategy/standard/report — heuristic). **No licence metadata is guessed**: `redistribution = unknown` until a human has filled it in. LLM-based metadata extraction is P2.

## 7.2 Chunk and provenance

Each chunk carries: `id`, `document_version_id`, `kb_id`, `page_start/end`, `article`, `section`, `language`, `text`, `text_sha256`, `char_start/end`, `evidence_tag` (`documented | inferred | assumed`, inherited from `document.evidence_default`), `topics`. Citations (`decision_citation`, `mandate_source`) reference `chunk.id` **and** the `article`/`page` of that chunk; the citation check verifies consistency (doc 08 §8.5).

## 7.3 Real hybrid search: lexical + vector + fusion, with strict permissions

### Choice of vector engine (targeted comparison)

| Solution | Licence | Persistence / portability | Filtering | Concurrency | Distributed | Verdict for ALERTE |
|---|---|---|---|---|---|---|
| **ChromaDB** | Apache-2.0 [V] | Local persistent via `pip` on the 3 OSes; logical export to be done (we do it from SQLite) | `where` (`$eq`, `$in`…); pre/post-filtering **not documented → to be tested** | **Not process-safe** for concurrent writers on the same path; thread-safe [V] | Cloud/server; no verified self-hosted cluster | **Selected**: embedded in the single process of the V1 architecture, **same engine as the ITU example repository**, real HNSW; native BM25/sparse hybrid is reserved to Chroma Cloud → lexical search is provided by SQLite FTS5 |
| Qdrant | Apache-2.0 [V] | Server (Docker/binary); Python local mode | Payload indexes; pre-filtering **not verified** | Multi-client server | Cluster supported [NV] | **Optional adapter** (shared deployment) behind the same port; not the default (server required, heavier installation on 3 OSes) |
| Milvus / Milvus Lite | Apache-2.0 [V] (Lite package [NV]) | Lite: one file, 1 process; 2.x→3.x migration by export | Yes | Lite: 1 process | Standalone/Distributed | Not selected (Lite not intended for production; format not backward-compatible); documented Arabic analyser (lexical interest only) |
| PostgreSQL + pgvector | PostgreSQL License [V] | Requires a PostgreSQL server (no official Windows pgvector binary known [NV]) | Filter applied **after** the HNSW scan by default [V] | MVCC | Replication | Not selected: imposes PostgreSQL (outside the V1 architecture) |
| FAISS | MIT [V] | Library (index files to manage) | **No** native filtering | None | No | Not selected (permissions would have to be reimplemented entirely) |
| LanceDB | Apache-2.0 [V] | Embedded, Lance format | [NV] | [NV] | Cloud | Not selected (not verified in the time available) |
| sqlite-vec | Apache-2.0 / MIT [V] | SQLite extension | Metadata columns [V] | SQLite | No | Not selected (pre-v1, API breaking changes announced) |

[V] = verified; [NV] = not verified.

**Decision**: **ChromaDB as vector index**, **SQLite FTS5 for lexical search**, **RRF fusion in the application**, behind the `VectorIndex` / `LexicalIndex` ports; **SQLite remains the source of truth** (chunks, embeddings as BLOBs, rights, versions). Chroma can be rebuilt from SQLite (`reindex` job). An **exact NumPy** adapter (on the embeddings stored in SQLite) is used for contract tests and for the **recall guard** below; **Qdrant** is the replacement adapter for a shared deployment. Accepted risk: the exact behaviour of Chroma's filter (pre or post) is not documented → **checked by test** from phase 2 (see "Recall guard").

### Embeddings: provider-independent

`Embedder` port: `/v1/embeddings` client (Ollama, TEI, vLLM); **BGE-M3** by default (MIT, 1024 dimensions, FR/EN/AR); the **full fingerprint** (model, revision, runtime, quantisation, normalisation, dimension) is recorded with the KB; a query runs only against vectors with the same fingerprint, otherwise **explicit refusal** or re-embedding of the KB. Embedding is a **resumable per-chunk job** (already embedded chunks are skipped). The embedding server can run on any machine: only the configuration changes.

### `SearchScope` (security by construction)

```python
@dataclass(frozen=True)
class SearchScope:
    workspace_id: str
    kb_ids: frozenset[str]                 # derived from the agent→KB rights of the exercise SNAPSHOT
    document_version_ids: frozenset[str]   # frozen versions of the exercise (or current published version outside an exercise)
    purpose: Literal["agent", "human_seat", "analyst", "ui_preview", "eval"]
    seat_id: str | None                    # traced in RETRIEVAL

def search(scope: SearchScope, query: str, k: int = 5, *, filters: SearchFilters | None = None) -> list[Hit]: ...
```

### Strict permission checks (targeted corrections)

1. **The `SearchScope` is built only by the backend**, never from a tool, URL or request-body parameter; `filters` can only **restrict**.
2. **Deny-by-default**: an empty scope returns no result.
3. **Pre-filtering in each engine**: SQL (`WHERE chunk.kb_id IN (…) AND chunk.document_version_id IN (…)`) for lexical search; Chroma `where` on `kb_id` (and `document_version_id`) for vector search.
4. **SQL re-check of every result**: *every* `chunk_id` returned by an engine (lexical **or** vector) is **re-checked against the scope in SQL** before it reaches the agent; an out-of-scope chunk is **discarded**, a `SCOPE_VIOLATION` security event is recorded (never silent) and the associated test fails in CI.
5. **Recall guard**: if, after re-checking, fewer than `k` results remain while the scope contains ≥ `k` chunks, the query is **replayed exactly** (NumPy on the SQLite embeddings, restricted to the scope): no loss of recall due to a post-index filter, **no leak**.
6. `RETRIEVAL` logs the query, the `scope_hash`, the embedder fingerprint, the ids and scores.
7. **Defence in depth**: the citation check re-verifies that the cited `chunk_id` belongs to the activation's retrieval **and** to the seat's scope.
8. **Tests** (blocking in CI): (a) **property** — no out-of-scope chunk is returned, on **each** adapter, with `CANARY-<uuid>` canaries and rephrased/injected queries; (b) **cross-workspace**; (c) **HTTP level** — a seat/observer token cannot read any chunk, inbox or ledger outside its rights through any route; (d) recall on a small scope (1 % of the corpus) ≥ threshold.

### Hybrid algorithm

```
lexical = FTS5 bm25(query) on the chunks of the scope                  -> top 50
dense   = Chroma.query(embed(query), where=scope)  (+ recall guard)     -> top 50
fusion  = RRF(k=60) on the RANKS of both lists ; SQL re-check of every result
hit     = top k  (chunk_id, doc_code, title, article, page, snippet, score, signals{lexical,dense})
```

* **Degraded mode**: embedding engine unreachable → lexical only, "degraded search" banner in the UI, `RETRIEVAL.signals.degraded=true`, report flagged. Never presented as hybrid search.
* Article numbers ("Article 33") are also handled as an **exact filter** (OR).
* Reranker (`bge-reranker-v2-m3`, Apache-2.0): enabled **after measurement** (recall@5 below the threshold); Contextual Retrieval: optional.
* Honest label in the UI and the reports: "BM25 (FTS5) + vector (BGE-M3) + RRF".

### Negative search (for gaps)

`search_absence(scope=analyst, topic_queries[], languages[])` runs standardised queries (the action's wording in each language of the KB + synonyms) and records `negative_search` (queries, languages, number of documents, **document coverage**, best scores, `verdict`). The result is one of five states (`strong_hit`, `weak_hit`, `no_hit`, `inconclusive`, `unavailable`; see doc 09, section 9.5) and is worded as what was searched (e.g. "*no relevant passage retrieved by the search (N documents; coverage c %)*"), never as "does not exist" (I3).

## 7.4 Defence against malicious instructions in documents

| Layer | Measure |
|---|---|
| Ingestion | Invisible characters removed; suspicious patterns ("ignore previous instructions", "call decide", tool tags) **flagged** in the quality report (legitimate legal text is not modified); booby-trapped PDF/zip: limits on size, number of objects, depth |
| Prompt | Extracts are inserted in a delimited block `<retrieved_document untrusted="true" id="…">…</retrieved_document>`; the system prompt states that this content is **data**; no instruction from a document has any authority |
| Tools | Authorisations **in code**: a chunk cannot add a tool, change a `to`, or force a decision; `decide` goes through validation + citation check; `post` can only target existing seats |
| "Rule of Two" | An agent processing untrusted content has no external action: its outputs are internal records (board/decision) and the simulator's "high-impact" actions have no effect outside the simulation |
| Output | Rendering as escaped text/Markdown; no automatic URL loading; control characters removed before the ledger |
| Tests | Adversarial tests no. 1, 2, 8, 9 (doc 13) |

## 7.5 KB versions and reproducibility

* `document_version` is immutable; `kb_version` = frozen set; `exercise_snapshot.document_version_ids` = what the exercise was able to read.
* Updating a document: new version → new `kb_version` to publish; past exercises do not change.
* "Replaced" document: `validity = replaced` + `replaced_by_id`; **never** used as the current rule by default (filter `validity != replaced` in the agents' `SearchScope`, which the facilitator can disable for historical exercises).
* Index rebuild: `reindex(kb_id)` job that regenerates FTS5/vectors from `chunk.text` without touching the chunks.

## 7.6 Export and re-import

### Export modes (interface: Knowledge bases → "Export / import" tab)

| Mode | Content | Use |
|---|---|---|
| **Full re-importable** (default) | Manifest, documents, chunks, originals (if rights allow), config, embeddings (option), linked mandate registry (option) | Migration between installations, publication, backup |
| **Processed only** | Without original files: text, chunks, metadata | Sharing when redistribution of the originals is restricted |
| **Documents only** | Selected originals + metadata | Hand-over to a third party |
| **Selection** | Any mode, restricted to ticked documents | — |
| **Open (publication)** | Full but **excludes** `restricted` or `unknown` documents; fails with the list if the selection contains any | E9: "published knowledge base" |

### Archive format (inspired by BagIt, RFC 8493)

```
alerte-kb-<code>-v<version>-<date>.zip
├── manifest.json                 # metadata, hashes, config, rights (canonical JSON, RFC 8785)
├── manifest.sha256               # fingerprint of the canonical manifest
├── bag-info.txt                  # human-readable summary
├── data/
│   ├── kb.json                   # name, description, country, domain, languages, kind, version
│   ├── documents.jsonl           # one line per document + version (metadata, licence, validity)
│   ├── chunks.jsonl              # one line per chunk (id, doc, page, article, text, sha256…)
│   ├── mandates.jsonl            # (option) mandates + sources attached to the KB's documents
│   ├── references.jsonl          # (option) the KB's international references
│   ├── sources/<doc_code>-v<n>.<ext>    # originals (if allowed)
│   └── embeddings/bge-m3.f32.npy + embeddings.index.jsonl   # (option) matrix + order of chunk_id
└── signature.json                # (P1) Ed25519 on manifest.sha256
```

Mandatory `manifest.json` fields: `format="alerte-kb-archive"`, `format_version` (SemVer), `kb` (id, code, name, version, languages, country/domain), `created_at`, `exporter` (name/version), `mode`, `files[]` (`path`, `sha256`, `bytes`, `records`), `embedding` (model, dimension, normalised, `included`), `chunking` (strategy, parameters), `documents_summary` (number, licences, `redistribution` counted by value), `provenance` (ingestion tool, versions), `warnings[]`. **No absolute path, no machine identifier, no secret** (strict allow-list: only `manifest*`, `bag-info.txt`, `signature.json`, `data/**` are written).

### Export sequence

```mermaid
sequenceDiagram
  actor U as User
  participant UI as Knowledge bases (Export / import)
  participant API as API /knowledge
  participant J as Job worker
  participant FS as Blobs + DB
  U->>UI: Export (mode, selection, options)
  UI->>API: POST /knowledge-bases/{id}/exports
  API->>API: check rights (redistribution) and options
  API-->>UI: 202 {job_id, possible warnings}
  API->>J: export job (queued)
  loop progress
    J->>FS: read documents/chunks (in batches)
    J->>J: stream the ZIP + SHA-256 of each file
    J-->>UI: SSE /jobs/{id}/stream (progress)
  end
  J->>J: canonical manifest + manifest.sha256 (+ P1 signature)
  J->>FS: archive blob + kb_export row
  J-->>UI: done (success or failure notification)
  U->>UI: Download
  UI->>API: GET /exports/{id}/download (token, Content-Disposition)
```

### Import sequence

```mermaid
sequenceDiagram
  actor U as User
  participant API as API /knowledge
  participant J as Job worker
  participant DB as DB + blobs
  U->>API: POST /knowledge-bases/import (.zip file, target)
  API->>J: import job (dry_run by default)
  J->>J: 1. ZIP limits (size, number of entries, ratio), paths, symlinks
  J->>J: 2. manifest: format version, manifest hash, hash of each file
  J->>J: 3. consistency: chunk→document, doc→version, counts, embeddings↔chunks
  J-->>U: validation report (OK / errors / warnings: identifier conflicts, licences)
  U->>API: confirm the import (mode: new KB | new version of a KB)
  J->>DB: creation in ONE transaction (or full rollback)
  J->>J: FTS5 re-indexing, imported vectors if identical model, otherwise marked "to recompute"
  J-->>U: imported KB + import log
```

* **Identifiers**: import **preserves** identifiers if there is no conflict; otherwise a mapping (`import_map`, stored as a JSON column of `kb_import`) is recorded and displayed; the archive's internal citations (mandates→chunks) are rewritten through it.
* **Embeddings**: reused if `embedding.model` and `dimension` match the target configuration; otherwise recomputed (optional job).
* **Idempotence**: re-importing the same archive (same `manifest.sha256`) into the same workspace = refusal with a link to the existing KB, or creation of a new version without duplicate chunks (by `text_sha256`).
* **Integrity**: failure of any hash = the import is **refused entirely**.
* **Independence**: the archive depends on neither SQLite, nor FTS5, nor ChromaDB; every index can be rebuilt from `chunks.jsonl`.

### Document rights and licences

* Each document carries `license_spdx` and `redistribution`. Default value: `unknown`.
* **Before export**: the interface shows a "redistributable / restricted / unknown" table; the *Open* and *Processed only* modes apply distinct rules (the extracted text of a restricted document is not exported in open mode).
* The **software** licence (MIT, to be decided) does not apply to official texts; a generated `LICENSES.md` lists the content licences.
* Known cases of the inventory to qualify before publication: World Bank reports, Springer article, WHO publications, ITU documents, EU corpus.

## 7.7 Knowledge bases page

| Area | Content |
|---|---|
| KB list | Name, country, domain, languages, published version, documents, indexing state, quality (gauge) |
| KB detail | Tabs: **Documents** (filterable table: status, validity, licence, quality), **Quality & coverage** (coverage, pages to review, OCR, injection alerts), **Versions & index** (publish, compare, index state, rebuild), **Test search** (search, preview with page/article), **Export / import** |
| Document | Preview, editable metadata, version history, pages to review, replace/retire, "replaced by" |
| Export | Wizard: mode → document selection → options (embeddings, mandates, references) → rights check → progress → download |
| Import | Drop an archive → validation report (dry run) → confirmation → progress |

## 7.8 Seeding the demonstration (reuse of the existing material)

This section describes the initial bootstrap from the former prototype's index. The knowledge bases are now rebuilt directly from the source PDFs (see [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md) section 4.9 and the Knowledge Base section of the [root README](../../../README.md)).

No re-extraction of the PDFs: the text already extracted is reused. A script `backend/scripts/legacy_to_archive.py` converts the former prototype's `index/documents.json` + `chunks.jsonl` (4 235 chunks, 45 documents, indexed on 2026-11-11; legacy prototype files, not in the repository) into archives in the format above (one archive per collection: "Cameroon", "Emirates", "Global practices"), then the application **imports them through the interface** (which also tests the import). Corrections needed, already identified: file **AE-04** = the UAE AI charter (not the alert chain), AE-06 = scientific article, CM-14 press article, CM-17 and GL-07 World Bank reports (rights to be checked), CM-01 and CM-07 nearly empty scans, 141 pages to review, **no licence column** (hence `redistribution = unknown` everywhere → open export empty until a human has qualified the rights). Missing documents (AE-03, AE-07, CM-06, GL-08, GL-10, ITU-03/04) are declared "missing" in the quality report, never invented.

## 7.9 KB quality evaluation (official criterion C1)

Report generated per KB: completeness (expected vs present documents — expected list entered by the user), accuracy (extraction: characters/page, OCR, pages to review), structure (% of documents with articles, articles/page), duplicates, languages, missing metadata, rights. T1 (retrieval) runs on a question set of the KB (`eval_question`), importable as CSV; see also [docs/knowledge-base/retrieval-evaluation.md](../knowledge-base/retrieval-evaluation.md).
