# 05 — Overall architecture (C4, modules, technology stack)

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> Style: **modular monolith** (BP-08) — a single FastAPI process, a single application process (can be packaged in a Docker or Podman container, **not mandatory**), ten business modules whose boundaries are checked by tests. Ports only for what really varies (LLM, embeddings, clock, file storage) (BP-09). The "BP-nn" tags refer to the best-practice register of the design phase, which is no longer kept in the repository.

## 5.1 C4 level 1 — Context

```mermaid
flowchart TB
  fac(["Facilitator / owner<br/>of the workspace"])
  ply(["Player of a human seat"])
  obs(["Observer · judge · auditor"])
  alerte[["ALERTE Platform<br/>simulates multi-agent crisis exercises,<br/>reveals and documents institutional gaps"]]
  llm[("Model server<br/>OpenAI-compatible<br/>Ollama (dev) · vLLM (Sandbox)")]
  src[/"Official documents of the country<br/>(PDF, DOCX, MD, TXT, CSV)"/]
  arc[/"KB archives .zip<br/>(import/export)"/]
  fac --> alerte
  ply --> alerte
  obs --> alerte
  src -->|import| alerte
  arc <-->|export · re-import| alerte
  alerte -->|completion and embedding requests| llm
```

## 5.2 C4 level 2 — Containers

```mermaid
flowchart LR
  subgraph browser["Browser"]
    spa["React 19 + TypeScript + Vite SPA<br/>Studio · Room · Gaps · Reports · Audit"]
  end
  subgraph app["'app' container (a single uvicorn process)"]
    api["REST + SSE API<br/>FastAPI · Pydantic v2"]
    run["Exercise runners<br/>(threads, 1 per active exercise)"]
    jobs["Job worker<br/>(ingestion · export · import · reports)"]
    db[("SQLite (WAL)<br/>business data · ledger · FTS5<br/>embeddings (source of truth)")]
    vec[("Persistent ChromaDB<br/>HNSW vector index<br/>rebuildable from SQLite")]
    blobs[("/data volume<br/>blobs: originals, archives,<br/>reports, LLM prompts/responses")]
    api --- db
    run --- db
    jobs --- db
    api --- vec
    run --- vec
    jobs --- vec
    jobs --- blobs
    run --- blobs
  end
  spa -- "HTTPS · JSON" --> api
  spa -- "SSE (exercise stream)" --> api
  run -- "HTTP /v1/chat/completions" --> llm[("Model server")]
  jobs -- "HTTP /v1/embeddings (documents)" --> llm
  run -- "HTTP /v1/embeddings (queries)" --> llm
```

* The Docker image contains the **already built** SPA (multi-stage build: `node:22` → `python:3.12-slim`); FastAPI serves `/` (SPA) and `/api/v1` (API). The Dockerfile (`deploy/docker/Dockerfile`) is written from the repository files; its header states that the full build was not executed in the development environment.
* The model server is **outside the container** (Ollama in dev, vLLM on the Sandbox); the URL is an environment variable.
* No Redis, no broker, no database service (BP-05).

## 5.3 C4 level 3 — Components (backend)

```mermaid
flowchart TB
  subgraph core["core — config · db · ids · jobs · tokens · errors"]
  end
  ws["workspaces<br/>workspaces · countries · institutions · domains"]
  man["mandates<br/>mandate registry · actions · graph"]
  kn["knowledge<br/>KB · documents · versions · ingestion · chunks<br/>FTS5/vector indexes · SearchScope · archive"]
  ag["agents<br/>definitions · rights · LLM providers · tools<br/>loop · citations · decisions"]
  sc["scenarios<br/>scenarios · injects · requests · faults · preparation"]
  sim["simulation<br/>exercises · snapshot · seats · state · runner<br/>board · coordinator · human · SSE stream"]
  au["audit<br/>ledger · verification · anchors · event catalogue"]
  gp["gaps<br/>rules · signals · candidates · evidence · reviews<br/>references · precedents"]
  rp["reports<br/>generation · versions · renderings · imported reports"]
  ev["evaluation<br/>T1-T6 · scorecard · hidden fixtures"]
  ws --> core
  man --> ws & kn
  kn --> ws
  ag --> kn & ws & au
  sc --> ws & man
  sim --> ag & sc & au & kn & ws
  gp --> man & kn & au & ws & sc
  sim -. "hook: end of inject" .-> gp
  rp --> gp & au & sim & ev & ws
  ev --> au & gp & kn & sc
```

Arrows point to the **allowed dependency** (`A --> B`: A may import B). Any import absent from the graph is forbidden (architecture test, §5.5). `simulation` calls `gaps` only through an extension point (`on_inject_closed`), so that `gaps` remains testable without the engine.

## 5.4 Modules: responsibilities, interfaces, dependencies

> Note: the interface names in the "Public interface" column are **design-time names**. In the code, only some exist under exactly that name (`Ledger`, `AgentRuntime`, `ExerciseRunner`, `GapEngine`, `EvaluationService`, `Settings`, `BlobStore`, `HybridSearchService` for `search`, and the ports `Embedder`, `VectorIndex`, `LLMProvider` in `backend/app/contracts.py`); the others (`WorkspaceService`, `KbService`, `IngestPipeline`, `ArchiveService`, `ScenarioService`, `ReadinessChecker`, `ExerciseService`, `GapService`, `ReportService`, `MandateRegistry`, `MandateGraph`, `ReferenceMatcher`, `Scorecard`, `JobQueue`, `Clock`) were not found as classes — their role is carried by functions in each package's `service.py`, `setup.py` and sub-modules. `CitationChecker` is implemented as the function `check_citations` in `backend/app/agents/citations.py`. The `Clock` port is planned, not implemented.

| Module | Responsibility | Public interface (service) | Depends on |
|---|---|---|---|
| `core` | Configuration (env), DB session, identifiers, typed errors, access tokens, job queue, clock (port), `lifespan` | `get_session()`, `Settings`, `JobQueue`, `Clock` | — |
| `workspaces` | Workspaces, countries, institutions, domains; archiving | `WorkspaceService`, `CountryService`, `InstitutionService` | core |
| `mandates` | Mandate registry (powers, duties, relations), action catalogue, human validation, graph (NetworkX in memory) | `MandateRegistry.active_for(snapshot)`, `MandateGraph` | workspaces, knowledge |
| `knowledge` | KB, documents/versions, ingestion (extraction, OCR, chunking), indexes, **scope-constrained search**, archive export/import, licences | `KbService`, `IngestPipeline`, `search(scope, query, k)`, `ArchiveService` | workspaces |
| `agents` | Agent definitions, agent→KB rights, model profiles, providers (scripted, cassette, openai-compat), tools, execution loop, citation verification, decision | `AgentRuntime.activate(ctx) -> ActivationResult`, `CitationChecker`, `LLMProvider` | knowledge, workspaces, audit |
| `scenarios` | Scenarios, injects, recipients, **requests**, tags, faults, readiness checks | `ScenarioService`, `ReadinessChecker` | workspaces, mandates |
| `simulation` | Exercises, snapshot, seats, state machine, runner, board, mailboxes, coordinator, human tasks, SSE stream | `ExerciseService`, `ExerciseRunner`, `stream(exercise, token, last_event_id)` | agents, scenarios, audit, knowledge, workspaces |
| `audit` | Event catalogue, chained append, verification, head anchors, decision trace | `Ledger.append()`, `Ledger.verify()`, `Ledger.read(range, visibility)` | core |
| `gaps` | Rules G1–G10, signals, candidates, evidence, negative searches, reviews, references/precedents | `GapEngine.detect()`, `GapService`, `ReferenceMatcher` | mandates, knowledge, audit, workspaces, scenarios |
| `reports` | Content assembly, immutable versions, MD/PDF/CSV/XLSX/JSON renderings, imported reports, comparison | `ReportService.generate()`, `render(version, format)` | gaps, audit, simulation, evaluation, workspaces |
| `evaluation` | T1–T6, scorecard, **hidden fixtures** | `EvaluationService`, `Scorecard` | audit, gaps, knowledge, scenarios |

## 5.5 Dependency rules and how they are checked

1. **Only the §5.3 graph is allowed**: a test (`tests/architecture/test_imports.py`) parses the imports of each package and fails on any link absent from the graph (equivalent of `import-linter`, without a dependency) (planned, not implemented: this file does not exist). What does exist are targeted tests: `backend/tests/gaps/test_architecture.py` (the `gaps` package imports only `core`, `contracts`, `audit`, `workspaces`, `mandates` and never `evaluation.fixtures`) and `backend/tests/evaluation/test_scorecard_and_architecture.py` (fixtures private to `evaluation`; `reports` never reads the fixtures table).
2. **A module writes only its own tables.** The others go through its service. PR review + a test that lists the tables touched per module (the test is planned, not implemented).
3. **`evaluation.fixtures` is private**: no other module may import it (same tests) — guarantees I2 (no expected gaps in the detection path). The production container may exclude the fixtures directory (see doc 09 §9.9).
4. **Routers** (`router.py`) contain no logic: they validate, call a service, serialise (BP-02).
5. **Ports** (`LLMProvider`, `Embedder`, `VectorIndex`, `BlobStore`; `Clock` planned, not implemented) are the only abstractions; tests inject fakes.

## 5.6 Execution model

| Element | Choice | Justification |
|---|---|---|
| Process | **one** uvicorn (no `--workers N`) | Worker and runners live in the process; BP-05 |
| Endpoints | synchronous `def` (Starlette thread pool); the SSE endpoint is also a synchronous `def` returning a streaming response over a synchronous generator that reads the ledger in short reads | Synchronous SQLAlchemy, simple, sufficient (BP-10) |
| Exercise runner | one `threading.Thread` per active exercise (ceiling `ALERTE_MAX_CONCURRENT_EXERCISES`, default 2); each step = one transaction; facilitator commands read from the database **between** steps | Pause/resume without in-memory state; resume after a crash |
| LLM calls | synchronous `httpx.Client` with timeout; never in the event loop | No blocking of the SSE streams |
| SSE stream | Reads `ledger_event` by `seq > Last-Event-ID` about every 300 ms | A single source of truth (ledger); native resume; no in-memory bus |
| Ledger write | `BEGIN IMMEDIATE`, `seq = max+1`, chained hash, commit together with the business action | Atomicity, one writer at a time |
| Jobs | `job` table + a worker thread (ingestion, export, import, reports); statuses `queued/running/done/failed/interrupted` | BP-05 |
| Recovery | At start-up: `running` exercises → `interrupted`, `running` jobs → `interrupted`; manual resume from the last validated step | BP-03, FR-36 |
| SQLite | WAL, `busy_timeout=30000`, `foreign_keys=ON`, `synchronous=NORMAL` (`busy_timeout` was 5000 in the original design; the code uses 30000 ms so that concurrent writers wait instead of failing) | BP-12 |

## 5.7 Technology stack: choices and justification

| Technology | Decision | Why / trade-off |
|---|---|---|
| FastAPI + Pydantic v2 | ✔ (imposed) | OpenAPI → TS types; schemas shared with the agent tools |
| SQLAlchemy 2.0 (synchronous) | ✔ | Simplicity; BP-10; async brings nothing here (the slow calls are the LLMs, already outside the event loop) |
| Alembic | ✔ Migrations exist in `backend/migrations/versions` (`0001_baseline`, `0002_reform_draft`, `0003_document_pipeline`); `backend/app/migrate.py` falls back to `create_all` when no revision applies | Originally planned from the model freeze (`create_all` on a throw-away database before); a migration is generated at the freeze (`render_as_batch=True`) |
| SQLite (WAL) | ✔ | Zero services; database export = file copy. **PostgreSQL** only if several instances (not planned) |
| **ChromaDB** (vector index) | ✔ **retained as vector engine**: persistent HNSW index, Apache-2.0, in-process, installable by `pip` on all 3 OSs, **same technology as the ITU example repository**; ✗ as source of truth | Comparison and decision: [07](07-knowledge-and-rag.md) §7.3: **SQLite remains the source of truth** (chunks, embeddings, rights); Chroma is rebuildable; verified limit: not process-safe for concurrent writers → **a single writer process** (V1 architecture); server alternative **Qdrant** (Apache-2.0) behind the same port |
| BM25 (SQLite FTS5) | ✔ P0 | Lexical component of the hybrid search (articles and exact words); Arabic tokenisation **to be tested** (`unicode61 remove_diacritics 2`); application-level FR/AR analyser |
| **BGE-M3** embeddings (dense, 1024 d) | ✔ **P0, real**, through the `Embedder` port (`/v1/embeddings` client: Ollama, TEI, vLLM; local server, team machine or Sandbox) | Multilingual FR/EN/AR, 8192 tokens; **full fingerprint** (model, revision, runtime, quantisation, normalisation) recorded; a query is run only against vectors with the same fingerprint; the code is identical whatever the machine |
| RRF fusion (k=60) | ✔ **P0** | Fusion of lexical + vector **ranks**; exact NumPy = test adapter and recall fallback (§7.3) |
| NetworkX | ✔ in memory only | Mandate-graph computations for the rules; **not persisted** (source of truth = `mandate` tables) |
| asyncio | ✔ for light I/O only | Avoids rewriting the whole business layer in async |
| SSE | ✔ | One-way is enough; native `Last-Event-ID` resume (BP-04) |
| Docker / Compose | ✔ | An application compose file (`deploy/compose.app.yml`, one `alerte` service) and a model-server compose file (`deploy/compose.models.yml`: `ollama`, optional `vllm` profile, plus a GPU override in `deploy/compose.models.gpu.yml`) |
| Ollama / vLLM / TEI | ✔ **configurable** model and embedding servers (local, team machine, Sandbox) | The same code calls any OpenAI-compatible server; real AI tests run on a suitable machine ([13](13-security-testing-deployment.md) §13.3) |
| vLLM / OpenAI-compatible API | ✔ Sandbox if GPU | Native structured outputs; same HTTP client |
| Frontend | React 19 · TS · Vite 8 · React Router · TanStack Query · Tailwind · lucide-react · react-i18next · openapi-typescript | Imposed + BP-15..19; drag-and-drop graph **rejected** (access matrix, more accessible and quicker to deliver). Radix/shadcn were planned in the design; they are not among the dependencies in `frontend/package.json` |
| Cryptography | `hashlib` (SHA-256), RFC 8785 (`canonicaljson` or a simple internal implementation); `cryptography` (Ed25519, used to sign the ledger anchors) | — |
| Report PDF | WeasyPrint (dependency of the backend) with a pure-Python text-only fallback renderer when WeasyPrint or Pango is missing | System dependencies (Pango) are costly to make reliable |
| XLSX | `openpyxl` | P2 |
| PDF extraction | `pdfplumber` (MIT) + Tesseract (`ara+fra+eng`; language data under `backend/data-kb-build/tessdata`); **PyMuPDF avoided** while the AGPL question is not settled (the code never uses it) | — |

## 5.8 Environments (the sizing of the personal machine is not a criterion)

| Environment | Role | Remarks |
|---|---|---|
| **Development workstation** (any OS) | Write/test the code; backend in a **dedicated Python venv** (`backend/.venv`), frontend with Node/nvm | Unit tests use fixtures; real AI calls point to a team server |
| **Powerful team machine(s)** | **Real AI tests**: generation model, BGE-M3 embeddings, heavy OCR, load; hosts an OpenAI-compatible server reachable by the rest of the team | Configuration through `ALERTE_LLM_BASE_URL` / `ALERTE_EMBED_BASE_URL` |
| **Shared deployment / acceptance** | Team demos, end-to-end acceptance | Docker/Podman optional |
| **ITU Sandbox** | **Deployment after local validation**; no feature depends on it | Unknown capabilities: see [13](13-security-testing-deployment.md) §13.4 |
| **Final demonstration** | **Labelled** replay (cassette) + real execution if a model server is available | — |

Facts noted at design time (not constraints): Docker 29 was present; the generation and embedding models are **not** installed locally — they live on a configurable server. See the [backend README](../../backend/README.md) (sections 2 to 5) for the current requirements and configuration.

## 5.9 Index of architecture decisions (ADR)

Each decision below was to be recorded as a minimal ADR (`docs/adr/NNN-title.md`, BP-07) **after validation** (planned, not implemented: the `docs/adr/` directory does not exist).

| ADR | Decision |
|---|---|
| 001 | Modular monolith, one process, SQLite WAL |
| 002 | In-house agent loop + constrained JSON action envelope (no agent framework) |
| 003 | Ledger = audit log **and** source of the SSE stream |
| 004 | Documents/versions append-only; KB version = set of versions; exercise snapshot by references |
| 005 | Read permissions enforced in `SearchScope` (SQL), never in the prompt |
| 006 | Gap detection: mandate registry + requests + signals; hidden fixtures; three status axes |
| 007 | LLM providers: `openai_compat`, `scripted`, `cassette`; "NO AI" labelling |
| 008 | Authentication by workspace tokens and capability links; no accounts |
| 009 | Reports: immutable versions, canonical MD, derived renderings |
| 010 | Alembic migrations at the model freeze |
