> **Appendix — Study of the reference repository cited by the hackathon (CrashingGuru/ITUAIReadiness).**
> Raw research material produced on 2026-11-21 by a sub-agent (Haiku 5.5 model), partly reviewed by the architect. The markers "not verified" / `[NV]` / `[V]` / `[P]` / `[S]` / `[READ]` / `[ASSUMED]` are the sub-agent's (originally `[LU]` and `[SUPPOSÉ]` in French). Supporting document, not a specification. The repository studied is an external project; none of its files are part of this repository.

---

# A9 — Analysis of the ITU reference repository: CrashingGuru/ITUAIReadiness

Date of analysis: 2026-11-21. Shallow clone (`--depth 1`) in a temporary working folder (outside this repository). No code of the repository was executed. Read-only (cat, grep, awk on the notebook JSON files, WebFetch of the GitHub API).

Certainty legend: **[READ]** = read in the code or the files; **[DEDUCED]** = inferred from concordant clues; **[ASSUMED]** = general knowledge not verified in the repository.

---

## 0. Identity of the repository (READ)

- Repository: `github.com/CrashingGuru/ITUAIReadiness`, owner `CrashingGuru`, **a single contributor** (CrashingGuru, 23 contributions), not a fork, not archived.
- GitHub description: "This repo contains code for training for ITU AI Readiness". README.md: two lines, no installation doc at the root.
- Created on 2026-03-22; last push on 2026-10-20; 3 stars, 5 forks, 3 open issues; size 163 MB (API) / 321 MB (working clone).
- HEAD: `84010da` "Change default example country from Ethiopia to UAE" (Vishnu Ram OV, 2026-10-20). A shallow clone shows only one commit: total number of commits **not verified**.
- Authors cited: "Vishnu & Jiaying" (header of the root notebook, 22 March 2026).
- **This is not an official ITU repository.** The ITU name appears only in the content (framework, data). The hackathon page links it as "Reference code for KB creation" [READ via WebFetch].
- Maintenance: recent activity (October 2026), 1 maintainer, no tests (see section J).

---

## A. What the code actually does (end to end)

Two distinct pipelines coexist. Only the first is a "simulation game"; the second is a generic RAG notebook.

### A.1 Pipeline 1: `simulation/` (FastAPI server + ChromaDB + Ollama)

1. **Ingestion (CLI)**: `python -m server.knowledge.ingest [--dir] [--reset] [--framework-only]` [READ, `simulation/server/knowledge/ingest.py`, function `main`].
   - `ingest_framework_definitions(kb)` reads `data/framework/dimensions.json` and creates 13 "dimension" documents + 6 "factor" documents in the `kb_framework` collection. Executed **at every launch** of the ingestion, without deduplication.
   - `ingest_directory(dir, kb)` walks the files of the root folder (category `general`) and of each subfolder (category = subfolder name). Supported extensions: `.pdf .txt .md .csv .html`. `Inputs.md` is ignored.
   - `ingest_file`: `parse_file` → `chunk_text` → `embed_texts` (Ollama) → `kb.add_documents` (collection `kb_main`).
   - `ingest_usecase_docs` then writes the files of `AI_Use_Cases/` into `kb_usecase`.
2. **Parsing** [READ]: `_parse_pdf` tries `docling.document_converter.DocumentConverter` (optional import, `try/except ImportError`), then falls back to PyMuPDF (`fitz`) if docling is absent or if the produced text is shorter than 100 characters. `.txt/.md/.csv`: raw UTF-8 reading; `.html`: naive tag removal by regex. **docling is not in `requirements.txt`** nor in the Dockerfile: in practice, PyMuPDF is the parser used [DEDUCED].
3. **Chunking** [READ]: `chunk_text(text, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap, max_chars=2000)`. Splitting by **words** (not tokens): window of 256 words, overlap of 30 words (values of `server/config.py`). Hard cap of 2000 characters per chunk. Paragraphs are read but boundaries are not strictly respected (words are flattened).
   - **Inconsistency**: the docstring of `ingest.py` announces "~512 tokens, 50 overlap"; the docstring of `embed_texts` announces a truncation at 7500 characters; the code truncates at 2000. The code prevails.
4. **Embeddings** [READ]: `embed_texts` calls `ollama.Client.embed(model=settings.embed_model)` in batches of 16; `embed_model` = `nomic-embed-text` (config). Truncation to 2000 characters before sending. Fallback one by one, then truncation to 4000 characters as a last resort.
5. **Storage** [READ]: `server/knowledge/kb.py`, `chromadb.PersistentClient(path=data/chromadb)`. Collections (cosine): `kb_main`, `kb_framework`, `kb_decisions`, `kb_usecase`. IDs = `uuid4()`.
6. **Query (agents)** [READ]: `BaseAgent.run` (`server/agents/base.py`):
   - embed the query;
   - `_retrieve`: top-3 framework (10 in clarification); for evaluation/what-if: `search_by_dimension` per dimension of the agent (filter `dimension_id`), global top-5, top-5 filtered by `country`; deduplication on the first 100 characters; cap of 20;
   - prompt (system + evidence truncated to 300 or 800 characters);
   - call `ollama.Client.chat(model=llm_model, format="json", options={temperature 0.3, num_predict 8192, num_ctx 12288})`;
   - JSON parsing → `AgentResponse` (scores 0-5, confidence, gaps, recommendations). On failure, fallback to raw text.
   - **Confirmed defect**: `search_by_dimension` filters on `where={"dimension_id": ...}` in `kb_main`, but the chunks of `kb_main` do **not** have a `dimension_id` metadata (only the `kb_framework` documents have it). These searches therefore silently return empty (`try/except: pass`). The `kb_decisions` collection is never queried by the search.
7. **Routing** [READ]: `server/agents/router.py`: `_DIMENSION_AGENT_MAP` (dimension → agents) and `_KEYWORD_DIMENSION_HINTS` (keywords → dimensions). Merge: for each dimension, the highest-confidence score is kept; narratives are concatenated (evaluation) or the longest is kept (clarification, what-if).
8. **Business flow** (`server/game/engine.py`, `GameEngine`):
   - `register_delegate` → SQLite session (`DelegateSession`);
   - `assess_country` → `router.assess` (the 13 dimensions) → `aggregate_agent_responses` (13 scores, unassessed dimension = score 0, confidence 0) → `save_scenario` (JSON + `DimensionScoreRecord`);
   - `clarify` → `router.clarify` (without country context);
   - `whatif` → ephemeral cache `KnowledgeCache` (ChromaDB `EphemeralClient`) filled with 20 KB documents + 10 documents of the country + hypothesis; agents; propagation in the causal graph (`causal_graph.py`, `apply_propagation`, depth 3, decay 0.5, threshold 0.01); comparison; cache deleted in `finally`;
   - `decide` → `router.assess` on the decision text → `DecisionRecord` (SQLite) + `kb.add_decision` (collection `kb_decisions`, **never read back**) → new scenario computed by the LLM → propagation → `AuditLog`. The `applied` field is never set to `True` (grep).
   - `standardise_usecase` / `usecase_readiness`: `UseCaseAgent` (`server/agents/usecase.py`): maps a use case onto the Y.3172 nodes (SRC, C, PP, M, P, D, SINK, MLFO, Sandbox), produces requirements and gaps (LLM, JSON). Search in `kb_usecase` then `kb_framework`.
9. **Interfaces**: FastAPI REST API (`server/main.py`, routers `routes/*.py`, 22 route decorators; the README announces 24), WebSocket `/ws/{session_id}` (echo, no business logic), Rich CLI (`cli/app.py`, `httpx` HTTP client), and Colab notebook (see C and J).

### A.2 Pipeline 2: `Colab Free Tier LLM Notebook.ipynb` (root, independent)

Standalone RAG notebook (READ, cells 1 to 12 read):
- `pypdf` for PDFs, raw reading for `.txt/.md`;
- chunks of 800 characters, overlap 120, cut on a space, minimum 80 characters;
- embeddings `sentence-transformers/all-MiniLM-L6-v2` (normalised, 384 dimensions [ASSUMED]);
- FAISS `IndexFlatIP` index saved in Google Drive with `metadata.pkl`;
- local GGUF LLM `bartowski/Llama-3.2-1B-Instruct-GGUF` (Q4_K_M, ~700 MB) via `llama-cpp-python`;
- `ask_kb(query)`: top-4, prompt "answer only from the context", citation of the source files.
This pipeline produces no structured knowledge record (only `source`, `chunk_id`, `text`).

### A.3 What does NOT exist in the repository (READ, verified by `find`)

- No front-end (no React, no HTML/JS). No `tests` folder containing real tests (only `tests/__init__.py`, empty).
- No scraping / LLM extraction into a structured schema: extraction is textual + metadata by regex on the file name.
- No distribution or hosting of the KB (local ChromaDB, Docker volumes).

---

## B. Annotated tree (READ)

```
ITUAIReadiness/
├── README.md                         2 lines ("This repo contains code for training for ITU AI Readiness")
├── LICENSE                           MIT, © 2026 Vishnu Ram OV
├── .gitignore                        standard Python (212 lines)
├── Colab Free Tier LLM Notebook.ipynb  RAG FAISS + Llama 1B GGUF (pipeline 2, 31 cells)
└── simulation/                       the game (pipeline 1)
    ├── README.md                     main doc (Docker, CLI, API, env config AIREADY_*)
    ├── PARTICIPANT_GUIDE.md          284 lines, step-by-step guide for participants (Docker)
    ├── AI_Readiness_Game_Colab.ipynb  Colab notebook that calls the API (broken, see J)
    ├── AI_Readiness_Simulation_Game_Plan.docx, AI_Readiness_Game_Slides.pptx  (not read, binaries)
    ├── requirements.txt              13 dependencies, lower bounds only
    ├── Dockerfile                    python:3.11-slim, COPY server/ cli/ data/ run_*.py
    ├── docker-compose.yml            services ollama + server, volumes chromadb_data, game_db
    ├── setup.sh                      pull qwen2.5:14b + nomic-embed-text, ingestion
    ├── run_server.py, run_cli.py     launchers
    ├── .gitignore, .dockerignore
    ├── data/
    │   └── framework/dimensions.json  13 dimensions, 111 metrics, 6 factors (ITU framework v2.0 Jan. 2026)
    ├── server/
    │   ├── main.py                   FastAPI app, CORS "*", echo WebSocket, /health, /
    │   ├── config.py                 pydantic Settings (prefix AIREADY_)
    │   ├── database.py               SQLite via SQLModel (data/game.db)
    │   ├── models.py                 Pydantic + SQLModel tables (DelegateSession, AuditLog, DecisionRecord, DimensionScoreRecord)
    │   ├── agents/
    │   │   ├── base.py               BaseAgent: RAG retrieval + prompt + Ollama JSON + parsing (508 lines)
    │   │   ├── router.py             dimension→agent mapping, keywords, merge
    │   │   ├── dataset.py            D1, D2 (data marketplace, generated content)
    │   │   ├── opensource.py         D2, D5
    │   │   ├── sandbox.py            D10, D11
    │   │   ├── research.py           D3, D4, D9
    │   │   ├── deployment.py         D5, D12, D13
    │   │   ├── standards.py          D6, D7, D8
    │   │   └── usecase.py            Y.3172 (9 nodes), kb_usecase
    │   ├── knowledge/
    │   │   ├── kb.py                 persistent ChromaDB, 4 collections
    │   │   ├── cache.py              ephemeral ChromaDB for what-if
    │   │   ├── ingest.py             parsing, chunking, embeddings, ingestion (CLI)
    │   │   ├── dimensions.py         reading of dimensions.json (lru_cache)
    │   │   └── InputDocs/            corpus (62 AI_Strategies files + 5 AI_Use_Cases + Inputs.md)
    │   ├── game/
    │   │   ├── engine.py             orchestrator (assess, clarify, whatif, decide, usecase)
    │   │   ├── session.py            CRUD sessions, scenarios, decisions, AuditLog
    │   │   ├── scoring.py            aggregation of 13 dimensions, maturity levels, composite
    │   │   └── causal_graph.py       NetworkX DiGraph, 20 weighted edges ("derived" weights without a numerical source)
    │   └── routes/                   delegates, query, whatif, usecase, decisions, dashboard
    ├── cli/app.py                    Rich client (579 lines)
    └── tests/__init__.py             empty
```

---

## C. Exact schema of the knowledge records (READ)

There is **no single schema**. Each Chroma collection has its own format. All IDs are `uuid4` strings (non-deterministic). All metadata are strings (`str(v)`) except those of `add_decision`.

**C.1 `kb_main` / `kb_usecase`: a document chunk**
| Field | Type | Source |
|---|---|---|
| `id` | str (uuid4) | `kb.add_documents` |
| `document` | str, ≤ 2000 chars, ~256 words | `chunk_text` |
| `embedding` | float[] (nomic-embed-text, dim. [ASSUMED] 768) | Ollama |
| `metadata.source_file` | str (file name) | `build_metadata` |
| `metadata.source_type` | str, deduced by regex from the name (`standards_document`, `international_org_report`, `national_strategy`, `policy_document`) | `infer_source_type` |
| `metadata.country` | str, deduced by regex from the name, default `global` | `infer_country` |
| `metadata.chunk_index`, `total_chunks` | str | |
| `metadata.ingested_at` | ISO str (`datetime.utcnow`) | |
| `metadata.document_category` | str (`AI_Strategies`, `AI_Use_Cases`, `general`) | `ingest_directory` |
| `metadata.<extra>` | str | `extra_metadata` |

Absent: title, author, year, URL, publisher, licence, publication date, page, file hash, document version, stable document identifier.

**C.2 `kb_framework`**: two families.
- Dimension: `dimension_id` (str), `dimension_name`, `short_name`, `source_type="framework_definition"`, `entity_type="dimension"`, `factors` (comma-separated list). Document = title + description + factors + list of metrics.
- Factor: `factor_id`, `factor_name`, `source_type="framework_definition"`, `entity_type="factor"`.

**C.3 `kb_decisions`**: `document` = `"DECISION by <country>: <text>"`, `metadata` = `country`, `session_id`, `affected_dimensions` (comma-separated list), `timestamp`, `entity_type="decision"`. Never read back by the code.

**C.4 Ephemeral cache**: IDs prefixed `c_<id>`, `hyp_<8 chars>` for the hypothesis; `is_hypothetical=True`.

**C.5 SQLite records** (`models.py`, READ): `DelegateSession(id, country_name, delegate_name, created_at, is_active, scenario_json)`, `DecisionRecord(id, session_id, delegate_id, country_name, decision_text, affected_dimensions, timestamp, applied)`, `DimensionScoreRecord(id, session_id, delegate_id, country_name, dimension_id, score, confidence, evidence_json, timestamp)`, `AuditLog(id, timestamp, action, user_id, entity_type, entity_id, old_value, new_value, source, reason)`.

**C.6 Agent response** (`AgentResponse`, READ): `agent_name`, `dimensions_assessed[]`, `scores[]` (`dimension_id`, `dimension_name`, `score` 0-5, `evidence[]`, `metrics{}`, `confidence` 0-1, `gaps[]`, `recommendations[]`), `narrative`, `sources_used[]`, `reasoning_chain[]`.

---

## D. Technical stack and runtime requirements

| Item | Choice (READ) | Remark |
|---|---|---|
| Language / web | Python 3.11 (Docker), FastAPI ≥0.115, uvicorn, websockets | no front-end |
| LLM | Ollama, `qwen2.5:14b` by default (`AIREADY_LLM_MODEL`) | alt. `llama3.1:8b` in the guide |
| Embeddings | Ollama `nomic-embed-text` | dimension [ASSUMED] 768 |
| Vector store | persistent ChromaDB ≥0.5 (`data/chromadb`), ephemeral for what-if | local, not distributed |
| PDF parsing | docling (optional, not packaged), PyMuPDF ≥1.24 | PyMuPDF = AGPL-3.0 or commercial licence [ASSUMED] |
| Relational database | SQLite via SQLModel ≥0.0.22 | |
| Graph | NetworkX ≥3 | |
| Client | httpx, rich | |
| Notebook 2 | FAISS-cpu, pypdf, sentence-transformers, llama-cpp-python, torch, huggingface_hub | |

**Runtime requirements (READ, README and PARTICIPANT_GUIDE)**:
- RAM: 16 GB minimum, 24 GB recommended (`qwen2.5:14b`). Disk: ~15 GB.
- GPU: optional (comment in `docker-compose.yml`).
- Paid API keys: **none**. External services at runtime: **none** (except the download of the Ollama models, and Hugging Face / Google Drive for notebook 2).
- Download size of `qwen2.5:14b`: the README says ~4.7 GB, the guide says ~9 GB: inconsistency.
- First launch: 10 to 20 min (README).
- Versions: all lower bounds (`>=`), no lock; `instructor` and `smolagents` are mentioned in a docstring but absent from `requirements.txt`.

---

## E. Licences (READ unless stated)

**E.1 Repository**: MIT, © 2026 Vishnu Ram OV (`LICENSE` file). Certainty: high. Note: the copyright mentions neither CrashingGuru nor the ITU.

**E.2 Dependencies**: no licence is indicated in the repository. Usual licences [ASSUMED, to be verified]:
- chromadb: Apache-2.0; fastapi, uvicorn, pydantic, httpx, rich, sqlmodel (MIT or Apache-2.0), networkx (BSD-3), ollama (MIT client).
- **PyMuPDF: AGPL-3.0 or Artifex commercial licence**: potential blocking point for a distributed or SaaS platform.
- docling: MIT [ASSUMED].
- Models: `qwen2.5:14b` (Apache-2.0 [ASSUMED]), `nomic-embed-text` (Apache-2.0 [ASSUMED]), `llama3.1:8b` and `Llama-3.2-1B` (Llama community licence, usage restrictions and user-threshold [ASSUMED]), `all-MiniLM-L6-v2` (Apache-2.0 [ASSUMED]).

**E.3 Included data and documents** (READ): the repository publicly redistributes about 67 files: ITU reports (`T-REC-Y.3172-201906-I!!PDF-E.pdf`, `KSA.T-AI4G-AI4GOOD-2024-2-PDF-E.pdf`, AI for Good Use Cases, Innovate-for-Impact Geneva 2025), ITU reports (`AI_Ready_Framework_2025.pdf`, `Digital Progress Trends Report 2025.pdf`), UNCTAD, WTO, UN, WHO (`WHO Content 9789240029200.pdf`), G7, G20, GPAI, various declarations, and many **national government strategies** (China, Japan, India, Kenya, Saudi Arabia, etc.).
- No licence is indicated for these documents. Their rights belong to the publishers (ITU, governments, WHO, etc.). Their presence in an MIT repository gives them no licence. Certainty about the risk: high; about the exact status of each document: not verified.
- `InputDocs/Inputs.md` states: "All documents are used solely for building the knowledge base and are not redistributed." This statement is **contradicted** by the fact that the PDFs are versioned in the public repository.
- `sample_national_strategy_ethiopia.txt` and `sample_national_strategy_saudi.txt`: **synthetic** data ("estimated dimension scores for simulation testing"), not to be treated as sources.
- `ITU_AI4G_Sandbox_summary.txt`, `ITU-T_Y.3172_summary.txt`, `EU_AI_Act_summary.txt`, `Kenya_..._summary.txt`: summaries written by the authors, without a precise reference source.
- `dimensions.json`: content of the ITU framework (13 dimensions, 111 metrics, 6 factors). Content licence: not indicated; ITU attribution to be kept as a minimum.
- `List_of_natl_and_multilateral_Initiatives_updated_2026_03_15 (2).docx`: working document, not ingested (see J).

**E.4 Overall certainty level**: strong on the MIT licence of the code, strong on the absence of a licence for the documents, medium on the licences of the dependencies (not verified in the repository).

---

## F. Ranking of the components for our platform (FastAPI + React, crisis-exercise simulation, KB per country, agents, permissions)

**Directly reusable (after licence and quality review)**
- `data/framework/dimensions.json`: clean structure (dimensions, metrics with stable identifiers `d1_m01`, factors). Useful as a reference for the evaluation grid, provided its content is checked against the original ITU report.
- Text model of the Y.3172 nodes (`usecase.py`, `Y3172_PIPELINE_NODES`): idea reusable as vocabulary, not as code.
- Pattern "ephemeral KB per simulation session" (`cache.py`): useful concept for the isolation of crisis scenarios.

**To adapt**
- `ingest.py`: parsing (replace docling/PyMuPDF by our chain, check the AGPL licence), chunking (switch to tokens), metadata (add title, date, validated country, access level, hash, version), **deterministic identifiers** (content hash + source) to make ingestion idempotent.
- `kb.py`: add systematic permission and country filters; read back `kb_decisions`; remove the `dimension_id` confusion on `kb_main`.
- `base.py` (`BaseAgent`): the RAG + JSON prompt logic is reusable as a skeleton; to refactor in order to inject our crisis prompts and a schema validation (Pydantic) instead of manual parsing.
- `session.py` / `AuditLog`: good starting point, but the audit is not written for KB mutations (see I).
- `scoring.py` / `causal_graph.py`: the idea of weighted propagation is useful; weights are unsourced, to calibrate or replace.

**To develop separately**
- Permissions and roles (none in the repository).
- Real multi-agent simulation (in the repository, the "agents" are single LLM calls, without interaction).
- React front-end, real WebSocket (the current WebSocket is an echo).
- Document and version management (adding, deleting, withdrawing from a country KB).
- Complete and immutable audit, source traceability for each claim.
- Evaluation of the quality of the LLM outputs (no metric in the repository).

---

## G. Integration with a third-party document pipeline (import/export adapter)

Proposal of an adapter based on the real structure (READ for the fields, DEDUCED for the design):

1. **Export**: write a JSON Lines file with one record per chunk: `{id: sha256(source_file|chunk_index|text), text, embedding (optional), metadata: {source_file, source_type, country, document_category, chunk_index, total_chunks, ingested_at}}`. The `country` and `source_type` fields come from the regex on the file name: to be replaced by our validated metadata.
2. **Import**: read the same format, recompute the embeddings if the model differs (do not mix dimensions), then `KnowledgeBase.add_documents` with provided `ids` (the `ids` parameter already exists in `kb.add_documents`).
3. **Target schema**: align our fields with C.1 (add `title`, `publisher`, `year`, `license`, `access_level`, `version`).
4. **Verification**: compare the number of chunks per file, and the sum of the `total_chunks` (completeness check).
5. Do not import `kb_decisions` nor `kb_framework` as they are: regenerate them from our own reference.

---

## H. Attribution and licence obligations

- Keep the MIT `LICENSE` file and the copyright notice ("Copyright (c) 2026 Vishnu Ram OV") for any reused code.
- Cite the original repository (`github.com/CrashingGuru/ITUAIReadiness`) and the ITU framework ("ITU AI Ready - Analysis Towards a Standardized Readiness Framework, Report 2.0, January 2026", source cited in `dimensions.json`).
- For third-party documents: **do not redistribute** the PDFs; reference the official URLs of the publishers and do not version them in our repository. To be validated legally for the ITU and WHO publications.
- For dependencies: check the AGPL of PyMuPDF before any deployment beyond internal use.
- Do not use the `sample_national_strategy_*.txt` files as real data.

---

## I. What the repository does NOT do (READ)

- **No permissions**: no authentication, no role, no access control; CORS open to `*`; the session identifier is the only protection.
- **No reliable audit**: `AuditLog` is written for sessions, scenarios and decisions (SQLite); **KB mutations are not audited**, despite the docstring of `kb.py` ("Every mutation is audit-logged"). `applied` is never updated.
- **No real multi-agent simulation**: each agent is an LLM call; no exchange between agents; no time and no events.
- **No crisis-exercise simulation**: the game is about the assessment of countries' AI maturity, not crisis management.
- **No isolated KB per country**: a single shared `kb_main`; the `country` filter is a metadata derived from the file name.
- **No versioning** of documents nor deletion of chunks (only `--reset` exists).
- **No distribution**: a single local ChromaDB instance.
- **No tests** (`tests/` empty).
- **No evaluation** of the scores (no reference set).
- **No React front-end**, no functional WebSocket.

---

## J. Doubts and unread items

**Defects observed in the code (READ):**
1. `search_by_dimension` filters on `dimension_id` in `kb_main`, where this metadata does not exist: silently empty retrieval.
2. Re-ingestion without `--reset`: `uuid4` IDs and `ingest_framework_definitions` at each run: **duplicates**.
3. `ingest_directory` walks `AI_Use_Cases/` and writes into `kb_main`; `main()` then writes the same files into `kb_usecase`: **double indexing** of the use cases.
4. Unsupported files ignored without error: `List_of_natl...docx` (not ingested).
5. Source-type regex `policy|regulation|act|governance` catches "Impact" (e.g. `AI Impact Summit Declaration…`).
6. Colab notebook `AI_Readiness_Game_Colab.ipynb`: calls `/delegates/register` with the key `country` (the server expects `country_name`, `RegisterDelegateRequest`) and `/dashboard/...` routes that do not exist (the routes are under `/game/...`). **This notebook does not work as is** [READ, by comparison of the routes].
7. The notebook's `dashboard()` reads `data["scores"]`, a key absent from the server's response.
8. Docstrings inconsistent with the code (chunks 512 tokens vs 256 words; truncation 7500 vs 2000).
9. The README announces "27 seed documents" and the code/API "57+"; the manifest `Inputs.md` announces "53 + 4 = 57" files; **on disk: 62 files in `AI_Strategies/` and 5 in `AI_Use_Cases/` (67 in total, including 2 `sample_*.txt` and the Y.3172 PDF absent from the manifest)**. The figure "57" therefore comes from the manifest, not from an actual count. The notebook says "Parses all 57 documents". **The 57 seed documents mentioned in our project (ITU-03) are not a verified figure: the real count on disk is 67 files (excluding Inputs.md), and the exact list of what is ingested depends on the supported extensions.**
10. In `ingest_directory`, the `AI_Use_Cases` subfolder is also ingested into `kb_main` (see point 3).

**Items not read or not verified:**
- Content of the binary files: `AI_Readiness_Simulation_Game_Plan.docx`, `AI_Readiness_Game_Slides.pptx`, the content of the PDFs (not opened, only their name and size were checked).
- The agent files `opensource.py`, `standards.py`, `deployment.py`, `research.py`: only their definition (name, dimensions) was read, not their complete prompt.
- `causal_graph.py` beyond line 150 and `scoring.py` beyond line 120: not read in detail.
- `cli/app.py`: partially read (API client).
- `PARTICIPANT_GUIDE.md`: partially read (beginning).
- Complete Git history: not available (shallow clone). Total number of commits unknown.
- No execution: reproducibility, performance and score quality are not assessed.
- The link between the hackathon and the repository is confirmed by the hackathon page ("Reference code for KB creation"), but the page does not state that the repository is an official ITU one. Certainty: medium.
- Hackathon dates (read via WebFetch): submission on 10 Nov. 2026, hackathon on 9 Dec. 2026 (Dubai), first evaluation from 11 to 18 Nov. 2026. These dates are **inconsistent** with each other (submission before the hackathon): to be confirmed on the official page.
