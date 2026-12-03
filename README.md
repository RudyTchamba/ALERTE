# ALERTE: practising the crisis before it happens

> **AI for Good Sandbox Hackathon, United Arab Emirates 2026 (ITU)**
> ALERTE runs a crisis drill in which AI agents stand in for a country's institutions. Each agent may act only within its documented legal mandate and must cite the text behind each decision. The drill exposes **policy gaps** (missing, unclear or conflicting rules) before a real disaster does.

All scenarios are **fictional** and are labelled as such. ALERTE is not a forecasting model, not a real alerting system and not a chatbot.

## Contents

1. [Where to start](#where-to-start)
2. [The problem and the objective](#the-problem-and-the-objective)
3. [How ALERTE works](#how-alerte-works)
4. [Main capabilities](#main-capabilities)
5. [Architecture and technologies](#architecture-and-technologies)
6. [Repository structure](#repository-structure)
7. [Knowledge Base](#knowledge-base)
8. [Architecture documentation](#architecture-documentation)
9. [Known limitations](#known-limitations)
10. [Team](#team)
11. [Licence and attribution](#licence-and-attribution)

## Where to start

| I want to | Go to |
|---|---|
| Install, configure and start the backend | [`alerte-platform/backend/README.md`](alerte-platform/backend/README.md) |
| Install, configure and start the frontend | [`alerte-platform/frontend/README.md`](alerte-platform/frontend/README.md) |
| Test the application once it is installed | [`alerte-platform/docs/ALERTE_TESTING_GUIDE.md`](alerte-platform/docs/ALERTE_TESTING_GUIDE.md) |
| Understand the design | [`alerte-platform/docs/architecture/00-index.md`](alerte-platform/docs/architecture/00-index.md) |

```bash
git clone <repository-url>
```

The code described here is on branch `Rudy` until it is merged into `main`.

ALERTE has been run on Ubuntu (developer machine) and Ubuntu 22.04 (demonstration instance). The macOS and Windows steps follow each tool's documentation and the Windows handling in `scripts/setup.py` and `scripts/dev.py`; they have not been run by the team.

**Language.** The interface is in English by default and can be switched to French with the language selector. Operational data and corpora stay in their original language: most Cameroon legal texts are in French, and the Cameroon scenario exists in French and in English. The application does not machine-translate them.

## The problem and the objective

Forecasts fail, even in well-equipped countries. The UN *Early Warnings for All* initiative aims at universal coverage by 2027, and AI is entering the alert chain: forecasting, targeting, drafting and translating messages.

When a warning system errs, the forecast is no longer the issue. What matters is how fast institutions respond and **what the law allows them to do**. Those rules are often unclear:

* Who may order the telecom operators to alert everyone if the official warning never arrived?
* Who must check an AI-drafted message before it is sent?
* Who answers for the harm of a false alarm, or of a missed one?

Such missing rules are usually found during a real disaster. The objective of ALERTE is to find them beforehand, in a drill that is recorded, citable and replayable, and to hand the candidate gaps to human experts for review.

## How ALERTE works

Each institution of a country is a **seat**, played by an AI agent or by a human. A run is an **exercise**.

1. **Choose a country.** Its laws, decrees and plans are ingested into a searchable knowledge base. Its institutions and their mandates are registered.
2. **Events arrive step by step.** Each event (an *inject*) goes only to the institutions that would receive it. Information is uneven and incomplete.
3. **Each agent decides within its mandate.** It searches only the knowledge bases it is granted and cites the text behind its decision. Deterministic code then checks that the quoted text exists word for word in the stored passage. A decision whose citation does not resolve is recorded as *not verified*. When no text covers the situation, the agent is instructed to answer "no legal basis found".
4. **Agents coordinate** through a board with the message types INFO, REQUEST, DECISION, OBJECTION and GAP_FLAG.
5. **Gaps are detected by explicit rules (G1 to G10)**, each with its chain of evidence, and are meant to be reviewed by humans.
6. **Everything is written to a SHA-256 hash-chained ledger**, designed to be verified and replayed without calling the model.

A drill can also produce a **CAP 1.2 public alert** (`status=Exercise`), so that a phone scanning a QR code shows whether, and when, an institution was empowered to alert (not yet run by the team).

**Run modes.** `ai` calls a real model. `scripted` and `cassette` run **without AI**: they check the technical chain and never the quality of a model.

## Main capabilities

| Area | What the application does |
|---|---|
| Knowledge | Ingestion of PDF and other documents with OCR; chunking by article; page, language and validity metadata; immutable versions; hybrid search (SQLite FTS5 plus BGE-M3 vectors in ChromaDB); portable archive export and import signed with Ed25519 |
| Institutions | Countries, institutions, mandates with source citations, action catalogue, mandate registry |
| Agents | Mandate-bounded agents with four tools (`search_kb`, `ask_legal`, `post`, `decide`), per-agent model profile, evidence guard, model-call budget per exercise |
| Scenarios | Time-ordered injects sent to named recipients; YAML import and export |
| Exercise | Live room, coordination board, decision traces, readiness checks before launch, pause and resume |
| Gaps | Rules G1 to G10, candidate gaps with evidence, human review, reform drafts, "What if" replay |
| Audit | Hash-chained ledger, integrity check, replay of what each seat knew, signed anchors |
| Reports | Versioned reports in MD, JSON, CSV, XLSX and PDF |

## Architecture and technologies

```mermaid
flowchart LR
  subgraph Browser["Browser / phones"]
    UI["React 19 + TypeScript (EN/FR)"]
    CIT["Citizen phone: CAP alert"]
  end
  subgraph Backend["FastAPI modular monolith"]
    API["REST API + SSE"]
    SIM["Simulation engine + agents"]
    KB["Knowledge: ingestion, hybrid retrieval"]
    GAP["Mandates, gaps G1-G10, reports"]
    LED["SHA-256 hash-chained ledger"]
  end
  DB[("SQLite WAL + FTS5")]
  VEC[("ChromaDB vectors")]
  LLM["Generation model (OpenAI-compatible server)"]
  EMB["Embedding model (OpenAI-compatible server)"]
  UI -- "HTTP + SSE" --> API
  CIT -- "scoped observer token" --> API
  API --> SIM & KB & GAP
  SIM --> LED
  SIM -- "prompts" --> LLM
  KB --> EMB
  KB --- VEC
  API --- DB
  LED --- DB
```

| Layer | Technology |
|---|---|
| Backend | Python 3.12 (3.11 is the declared minimum; only 3.12 has been used), FastAPI, SQLAlchemy 2, Alembic, Uvicorn |
| Storage | SQLite in WAL mode with FTS5 (a single writer), ChromaDB for vectors, content-addressed file storage |
| Document processing | pdfplumber, pypdfium2, Tesseract OCR (pytesseract), WeasyPrint for PDF reports |
| Frontend | Node.js 22 (22.12 or later), React 19, TypeScript, Vite, TanStack Query, i18next (English and French) |
| Generation model | Any OpenAI-compatible server. On the demonstration instance: vLLM serving `Qwen/Qwen2.5-14B-Instruct-AWQ` |
| Embeddings | `bge-m3`, served through an OpenAI-compatible endpoint (Ollama on the demonstration instance) |

The backend modules are `workspaces`, `audit`, `knowledge`, `mandates`, `agents`, `scenarios`, `simulation`, `gaps`, `evaluation` and `reports`. Authentication uses hashed bearer tokens with the roles owner, facilitator, player, observer and auditor. The backend needs the network only to reach the model servers it is configured with.

## Repository structure

```text
.
├── README.md                      This file
└── alerte-platform/
    ├── backend/                   FastAPI application
    │   ├── app/                   Modules and the command line (python -m app.cli)
    │   ├── migrations/            Alembic migrations
    │   ├── scripts/               Seed, knowledge-base build, export and evaluation scripts
    │   └── tests/                 Automated backend tests (pytest)
    ├── frontend/                  React application (src/), translations in src/i18n/{en,fr}
    ├── knowledge_bases/           Authoring metadata, schemas and evaluation questions (no PDF, no built data)
    ├── demo/rising-waters/        Scenario, mandate and setup files for the demonstration
    ├── scripts/                   setup.py, doctor.py, dev.py, hardware_probe.py, llm_bench.py, llm_target.py, aws/
    ├── deploy/                    Docker and compose files, environment template
    ├── docs/                      Testing guide, architecture, knowledge-base and validation documents
    └── .env.example               Environment template
```

Six things are kept apart in this repository and on disk.

| What | Where | In Git |
|---|---|---|
| Backend | `alerte-platform/backend/` | Yes |
| Frontend | `alerte-platform/frontend/` | Yes (`node_modules/` and `dist/` are generated) |
| Knowledge-base authoring metadata | `alerte-platform/knowledge_bases/` | Yes |
| Source documents (PDF) | Outside the repository; a local copy under the data directory | No (one exception, see below) |
| Evaluation resources | `alerte-platform/knowledge_bases/evaluation/` | Yes |
| Application and knowledge data (SQLite, blobs, vectors, keys) | The data directory set by `ALERTE_DATA_DIR` | No |

## Knowledge Base

ALERTE answers from documents. Five things must not be confused: the source documents, the data built from them, the pipeline that builds it, the resources that evaluate it, and the application database that uses it.

### 1. Source documents

The 44 source PDFs are **not in this repository**. `alerte-platform/knowledge_bases/` contains no PDF. Their redistribution rights are mostly unchecked, so the team keeps the PDFs outside Git. One PDF is tracked: `alerte-platform/backend/scripts/corpus_fixes/CM-07_Decree_No_98-031…pdf`, Decree No. 98/031 (1998), used only by a legacy script.

When a base is built, the pipeline copies each PDF into the data directory under `<data dir>/blobs/knowledge_sources/<CODE>/`. That copy is ignored by Git, and the original is never modified.

The documents are registered in [`alerte-platform/knowledge_bases/curation/documents.curation.json`](alerte-platform/knowledge_bases/curation/documents.curation.json), which holds 44 entries (title, type, language, reliability, redistribution status). The registry records no download URL. Most documents are public texts from their issuers and can be found by their registered title, but the exact files used are available only from the team.

| Code | Corpus | Documents | Pages |
|---|---|---:|---:|
| `CM` | Cameroon | 17 | 649 |
| `GL` | Global precedents and standards | 16 | 1 216 |
| `AE` | United Arab Emirates | 9 | 179 |
| `ITU` | ITU texts (Y.3172, AI Readiness) | 2 | 89 |
| | **Total** | **44** | **2 133** |

Page counts were read from the PDF files. The list of the 44 documents is the registry; it is not repeated here.

**Redistribution rights.** In the registry, 41 documents are `unknown`, 2 are `allowed` (GL-05, GL-06) and 1 is `restricted` (GL-07). `unknown` means the rights have not been checked. It does not mean the document is forbidden. The publication rules are in [`alerte-platform/docs/knowledge-base/publication-policy.md`](alerte-platform/docs/knowledge-base/publication-policy.md).

**Identification notes.**

* In the rebuilt CM base, document CM-07 carries the registry title "Rapport du Cameroun sur la Décennie internationale de la prévention des catastrophes naturelles (IDNDR)" but its content is decree 98/031; the registry entry is to be corrected.
* For seven documents the PDF file name does not match the registry title: CM-13, CM-14, CM-17, AE-04, AE-06, AE-12 and GL-07. The first page of each file matches the registry title.
* Document numbering has gaps (for example there is no CM-06). This has no effect on the application.

### 2. Data of the knowledge bases

Everything built from the documents is stored in the data directory (`ALERTE_DATA_DIR`, default `./data` relative to the directory from which the command or the server is started). None of it is versioned.

| Content | Location in the data directory |
|---|---|
| Extracted text, passages (chunks), page, article and language metadata, version chain | SQLite database `db/alerte.sqlite` |
| Lexical index (FTS5) and embeddings of each passage | Same database |
| Vector index (ChromaDB) | `vector/` |
| Stored sources and extractions | `blobs/` (sources under `blobs/knowledge_sources/<CODE>/`) |

Passages are cut by article (at most 2 000 characters, 200 characters of overlap) and embedded with `bge-m3` (1 024 dimensions). Versions are immutable: a published version is never edited.

**Numbers and their provenance.**

| Base | Documents | Passages | Source of the figure |
|---|---:|---:|---|
| `CM` | 17 | 1 351 | Local development data folder, read from the database; also built on the demonstration instance |
| `GL` | 16 | 2 110 | Built on the demonstration instance on 28 Nov 2026; recorded in `alerte-platform/docs/validation/real-run-2026-11-28.md` |
| `AE` | 9 | 341 | Built on the demonstration instance on 28 Nov 2026; recorded in `alerte-platform/docs/validation/real-run-2026-11-28.md` |
| `ITU` | 2 | not built | No base has been built from the two ITU documents |

On each built base, the number of vectors equals the number of passages.

### 3. Pipeline

The pipeline turns PDFs into a searchable base.

1. **Curation**: documents are registered and described from the registry.
2. **Extraction**: text is read from each PDF; scanned pages go through Tesseract OCR.
3. **Chunking**: the text is cut by article into passages with page and language metadata.
4. **Embeddings**: each passage is embedded by the configured embeddings server. A base cannot be published while a vector is missing.
5. **Indexes**: a lexical FTS5 index and a ChromaDB vector index are built.
6. **Hybrid search**: a query combines lexical and vector scores. If the embeddings server is unavailable, search falls back to lexical only and is marked as degraded.

The steps are exposed as `python -m app.cli knowledge …` (create, migrate sources, adopt, curate, build, status, check, embed, index, recover, import and publish commands). `alerte-platform/backend/scripts/build_kb_from_pdfs.py` chains them to build one base from a folder of PDFs and can be re-run to resume. Builds run one at a time because SQLite has a single writer. The rebuild procedure is in section 4 of the [testing guide](alerte-platform/docs/ALERTE_TESTING_GUIDE.md), and the embeddings server is set up in the [backend README](alerte-platform/backend/README.md). The design is described in [`07-knowledge-and-rag.md`](alerte-platform/docs/architecture/07-knowledge-and-rag.md).

### 4. Evaluation resources

[`alerte-platform/knowledge_bases/evaluation/questions.jsonl`](alerte-platform/knowledge_bases/evaluation/questions.jsonl) holds 50 retrieval questions. `alerte-platform/backend/scripts/kb_eval.py` scores them against a built base (not yet run by the team). No result file is versioned. An earlier lexical-only measurement is described in [`retrieval-evaluation.md`](alerte-platform/docs/knowledge-base/retrieval-evaluation.md), but the result file it cites is not in the repository. Retrieval quality of the hybrid search has not been measured.

### 5. Application database

The application keeps its own data in the same SQLite file as the knowledge bases (`db/alerte.sqlite`), in separate tables created by Alembic migrations: workspaces, countries, institutions and mandates, agents and their knowledge-base grants, scenarios, exercises with their injects, decisions and gaps, the hash-chained ledger with its anchors, and reports. An agent reads only the knowledge bases it has been granted. The data model is in [`06-data-model.md`](alerte-platform/docs/architecture/06-data-model.md).

### Limits of the corpus

* The PDFs must be supplied by the team; a reader cannot rebuild the bases from this repository alone.
* The ITU base is not built.
* The mandates in `knowledge_bases/curation/` are hypotheses or proposals, not legal findings. Absence of a provision in the PDFs does not prove its absence in law.
* The text of the PDFs is extracted by software. A "verified" citation means that the quoted text exists word for word in the extracted passage; it does not mean that the passage is relevant.
* `knowledge_bases/retrieval/config.yaml` is a design note that no code reads. `knowledge_bases/curation/expected_documents.jsonl` has 51 lines for 44 registered documents and is out of step with the registry.

## Architecture documentation

The design and explanation documents (architecture, data model, knowledge and retrieval, agents, gaps, audit, security, deployment) are indexed in [`alerte-platform/docs/architecture/00-index.md`](alerte-platform/docs/architecture/00-index.md). They were written before and during implementation, so the code and the testing guide prevail where they differ. The mapping to ITU-T Y.3172 and to the AI Readiness report is in [`03-hackathon-conformance.md`](alerte-platform/docs/architecture/03-hackathon-conformance.md). A partial record of the tests B5 to B7 run with a real model (exercises of four events) is in [`alerte-platform/docs/validation/real-run-2026-11-28.md`](alerte-platform/docs/validation/real-run-2026-11-28.md); the full CM-01 exercise is not recorded in the repository.

## Known limitations

* Gaps are **candidates for expert review**. ALERTE does not claim that they are legally correct.
* One full exercise with a real model was run on the demonstration instance (AWS `g5.2xlarge`, vLLM, `Qwen/Qwen2.5-14B-Instruct-AWQ`): Cameroon scenario CM-01, 15 events, 9 seats. Measured on 28 Nov 2026; not stored in a repository file. It used 234 model calls, so the target of fewer than 200 calls per exercise was not met. The model returned malformed output 18 times; all were recovered on retry except one decision, which was not recorded. Decision quality of the quantised 14B model was weak: frequent "no legal basis found" answers, some citations unrelated to the situation, some outcomes inconsistent with the action.
* A decision with no citation at all, for example "no legal basis found", is also displayed as verified.
* Gap detection and review, the responsibility map, ledger verification and replay, report generation, the public alert and presentation mode, human seats, evaluation metrics and the scorecard were not run by the team on that real exercise. Their behaviour is covered by automated tests.
* Not yet run by the team: knowledge-base archive import, scenario YAML export, the "What if" replay, the CAP public alert and `kb_eval.py`.
* `deploy/` contains Docker files for the application that have not been built by the team; they are not a supported installation method.
* The continuous-integration workflow is at `alerte-platform/.github/workflows/ci.yml`. GitHub runs workflows only from the repository root, so it does not run as the repository is organised today.
* Some texts stay in French: the exercise journal messages written by the simulation engine, the `origin` labels of reports, the notes of mandates imported from a CSV, server logs, reports published before the translation, and the language of the CAP alert (`fr-FR`).

## Team

| | |
|---|---|
| **Team** | **RAGnarok** |
| **Team leader** | Joyce Gloria Leumen Mbakop |
| **Team members** | Rudy Tchamba Tchaptche Itiel · Joyce Gloria Leumen Mbakop · Balekamen Babatack Landry |

## Licence and attribution

No licence has been chosen yet, and no licence file is present, so no licence is granted by default. The dependencies are open source; PyMuPDF (AGPL) is deliberately excluded. The 13 AI Readiness dimensions come from the ITU *AI Ready — Report 2.0*. Ideas from the ITU-cited reference repository `CrashingGuru/ITUAIReadiness` (MIT) are credited in [`A9-itu-reference-code-study.md`](alerte-platform/docs/architecture/appendix/A9-itu-reference-code-study.md). The bundled report fonts (Noto Sans, SIL OFL 1.1) carry their own licence file in `alerte-platform/backend/app/reports/render/fonts/`. National legal texts remain the property of their publishers, and the registered source PDFs are not redistributed here, apart from the one tracked legacy PDF described in the Knowledge Base section.
