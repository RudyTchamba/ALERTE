# 03 — Hackathon conformance matrix

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> Official sources read on 2026-11-20 (by a sub-agent): the [event page](https://aiforgood.itu.int/event/ai-for-good-sandbox-hackathon-united-arab-emirates/) and the [proposals page](https://aiforgood.itu.int/ai-for-good-sandbox-project-proposals-united-arab-emirates/). Quotations in English are verbatim; verification was done by a Haiku sub-agent — **the team must re-read both pages before the final** (the final dates differ: 8 Dec. on the event page, 9 Dec. on the proposal sheet). These external facts were not re-checked when this document was reviewed in December 2026.

> **How to read the "Prio" column and the statuses.** The matrix below was written as a design plan: "P0/P1/P2" are *priorities*, not proof that a requirement is met. Section 3.2b records what could be checked in the repository on 2026-12-01; any line that asserts conformity which could not be verified in the code is marked "to be verified".

## 3.1 Official facts that shape the architecture

| Fact | Consequence |
|---|---|
| "Accuracy of the AI Prototype does not fall under any evaluation criteria" (FAQ) | We do not sell model performance; we sell **the method, traceability and the quality of the gaps** |
| "the relevance of the gaps and accuracy of the global policy examples would be a critical part of the evaluation" | Sourced and verifiable precedents (I4); no artificial minimum number |
| "Rather than analysing specific geographies or country specific recommendations, participants should focus on domain specific policy gaps" | Each gap carries a **domain** and international references; the report separates "national finding" from "global good practice" |
| "audit logging and chain-of-thought tracing" / "chain-of-thought traces" | Decision trace (actions, sources, scores, validated raw output) + short public `rationale`; explanation: more reliable than a CoT |
| "sequenced, chunked events released progressively (not all at once)" | Progressive release of events (inject engine) |
| "vectorized, distributed knowledge base hosted in the ITU AI for Good Lab" | Exportable KB; embeddings included in the archive; possibility of re-hosting on the Sandbox |
| Deliverables: 5-page technical report, GitHub repository, knowledge base, **video ≤ 7 min mandatory if selected** | Reproducible demo kit (doc 13); video is outside the code |
| Sandbox: "cloud credits … to fine-tune AI models"; GPU, amount, duration **not specified** | No architecture choice assumes a Sandbox GPU |

## 3.2 Criteria → features matrix (C = evaluation criterion; E = requirement/deliverable)

| # | Official criterion / requirement | ALERTE feature | Module (doc) | Evidence (test / artefact) | Prio |
|---|---|---|---|---|---|
| **C1** | **Knowledge base quality**: "completeness, accuracy, and structure of ingested national material" | Ingestion with quality control (extraction quality, pages to review, duplicates); complete metadata; versions; verified export; visible document coverage | knowledge (07) | KB quality report; T1 (P1); archive round trip | P0 |
| **C2** | **Agent capability**: "relevance and accuracy of agent responses during simulated error scenarios" | Mandate-bounded agents with tools; injected faults (over-confident AI, silent institution, disinformation, LLM unavailable); verified citations | agents, scenarios (08) | Role-discipline tests; T2; demonstration cassette | P0 |
| **C3** | **Gap identification**: "unclear responsibilities, standards, technology and legislative gaps, coordination problems, conflicts between objectives" | Gap Analysis module (G1–G10 + categories) with evidence, domains, global precedents, human review | gaps (09) | T3, T4; counterfactual test | P0 (G1, G2, G3, G8 + signals) · P1 (G4–G7, G9, G10; T3/T4) |
| **C4** | **Auditability**: "transparency of agent reasoning through logs, chain-of-thought traces, and source attribution" | SHA-256 ledger; decision trace; public rationale; replay; verification | audit (10) | Modification/truncation tests; Audit page | P0 |
| **C5** | **Alignment with ITU standards**: Y.3172 + AI Readiness "in the solution architecture" | Y.3172 → modules mapping table; 13-dimension scorecard; ITU vocabulary in the UI | 05, 10 | §3.3; scorecard | P0 (mapping) · P1 (scorecard) |
| E1 | "mapped to and adhere to the published and open documents provided by the country" | Licence/provenance register per document; coverage report; mandatory citations | knowledge | Inventory | P0 |
| E2 | Vectorised and distributed base | **Real embeddings** (BGE-M3 by default, `Embedder` port) + vector index; embeddings included in the archive with their fingerprint | knowledge | Archive with `embeddings/`; scope-property test | **P0** |
| E3 | Agents "assum[ing] the role of a specific government actor" | Agent = institution + mandate + sources | agents | Role card | P0 |
| E4 | "Inter-agent coordination protocols should orchestrate the interaction" | Board with 5 message types, 2 rounds, deterministic coordinator | simulation | Round tests | P0 |
| E5 | Sequenced/progressive events | Inject engine, step by step, surprise | scenarios/simulation | Ordering test | P0 |
| E6 | Gaps by domain; global examples | `domain` field; attached international references | gaps | Report | P0 |
| E7 | 5-page technical report | Outside the platform (team document); **the existing team technical report (not in the repository) was written before the current platform and must be aligned with it as implemented** | — | — | team |
| E8 | GitHub repository | `alerte-platform/`; README; the repository contains no licence file yet (to be decided) | — | — | P0 |
| E9 | Published knowledge base | "Open" export (without restricted documents) | knowledge | Archive | P0 |
| E10 | 7-minute demo video | Demo kit: scripted/cassette replay + short live run | 13 | Demo script | team |
| E11 | "Contribution to regional perspective"; "open local dataset" | KB + mandate registry exportable and reusable by other countries | knowledge/mandates | Archive + CSV | P1 |

### 3.2b Status check against the repository (2026-12-01)

What follows states only what could be found by reading the code and the file tree; no test or application was run for this review, and no measured result is claimed here. Measured runs with a real model are recorded in [docs/validation/real-run-2026-11-28.md](../validation/real-run-2026-11-28.md) (partial; criterion T6 on the full exercise is still to be measured).

| Row | Status | What was found / what is missing |
|---|---|---|
| C1 | Partly verified | Ingestion computes an extraction quality and a list of pages to review and sets the version to `needs_review` below thresholds (`backend/app/knowledge/ingest.py`); archive tests exist (`backend/tests/knowledge/test_archive.py`). Duplicate detection was found for source-folder staging (by SHA-256), not confirmed for document ingestion; the "visible document coverage" in the interface is **to be verified**. The measured T1 value is **to be verified** (not recorded in the repository). |
| C2 | Partly verified | The fault catalogue has 15 modes, including over-trust, fabricated content, spoofing, silent institution and LLM outage (`backend/app/scenarios/faults.py`); the citation checker is `backend/app/agents/citations.py`. "Relevance and accuracy" of agent answers with a real model: only the partial run of 2026-11-28 is recorded; the rest is **to be verified**. |
| C3 | Partly verified | Rules G1–G10 exist as a table (`backend/app/gaps/rules.py`); the counterfactual is implemented as the "What if…? (reform)" page (hypothetical mandates, scripted replay), not as "add a text to the KB and re-run" — the latter is **to be verified** (see doc 01 §1.7). T3/T4 values: **to be verified**. |
| C4 | Verified in code | Hash-chained ledger with anchors, Ed25519 signature of anchors, tamper tests (`backend/tests/test_ledger.py`, `backend/scripts/ledger_tamper_demo.py`), "Verify the ledger" action in the Audit & replay page. |
| C5 | Verified in code | The Architecture page (frontend `features/about`) shows the Y.3172 → module mapping and states that it is a conceptual mapping, not a conformance claim; the 13-dimension framework is in `backend/app/evaluation/framework/dimensions.json`. The scorecard grid is designed by the team (see §3.4). |
| E1 | Partly verified | Per-document licence field exists (`license_spdx`); the open export refuses restricted or unknown-rights documents (`backend/app/knowledge/archive.py`). "Coverage report" is **to be verified**. |
| E2 | Partly verified | Embedder port and fingerprint exist; the archive format has an `embeddings/` directory (`backend/app/knowledge/archive_format.py`); ChromaDB is the vector index adapter. Real embeddings were used in the run of 2026-11-28 (BGE-M3 via Ollama). |
| E4 | Verified in code | Five message types (`INFO`, `REQUEST`, `DECISION`, `OBJECTION`, `GAP_FLAG`) and a maximum number of rounds (`backend/app/simulation/common.py`); deterministic coordinator in `backend/app/simulation/coord.py`. |
| E5 | Verified in code | Progressive injects in the simulation engine; "surprise" command **to be verified**. |
| E7 | Not in the repository | The 5-page report is a team document. |
| E8 | Open | No licence file in the repository. |
| E9 | Partly verified | The open export exists (see E1); the published KB itself is under `knowledge_bases/`. |
| E10 | Open | A `demo/` folder and demo scripts exist; the video is outside the code. |
| E11 | Partly verified | The KB archive includes the mandates (`data/mandates.jsonl`); a CSV import exists for the action catalogue; **a CSV export of the mandate registry was not found** — to be verified. |

## 3.3 ITU-T Y.3172 mapping (**verified in the text of the Recommendation** — [A10](appendix/A10-itu-pdfs-findings.md))

Y.3172 (06/2019, "In force"): the nodes **SRC, C, PP, M, P, D, SINK, MLFO and ML sandbox are defined** (clauses 3.2.2, 3.2.6, 8.1); "ML intent" is described in NOTE 12 (8.1) but **is not defined in clause 3**; Y.3172 requires **no audit, no traceability, no provenance and no human intervention** (clause 9: prevent unauthorised access and leaks). The concepts "knowledge record", vectorisation, agents and AI Lab do not appear in it (they come from the AI Readiness report).

| Y.3172 element | Clause | Role in ALERTE | Component |
|---|---|---|---|
| ML intent | NOTE 12 under 8.1 | Declarative configuration of the exercise | Exercise Studio, `exercise_snapshot` |
| SRC (source) | 8.1 | Documents and scenario events | `knowledge`, `scenarios` |
| C (collector) | 8.1 | Driven ingestion; release of injects | `knowledge.ingest`, runner |
| PP (preprocessor) | 8.1 | Extraction, OCR, chunking, analyser, embeddings | `knowledge.ingest` |
| M (model) | 8.1 | Agents and the AI system under test | `agents` |
| P (policy) | 8.1 (NOTE 5) | Permissions, citation check, gap rules, guardrails | `SearchScope`, `agents.citations`, `gaps.rules` |
| D (distributor) | 8.1 (absent from the chain of 8.3) | Board and mailbox router | `simulation` (message handling in `simulation.engine`, `simulation.coord`) |
| SINK | 8.1 | Interface, reports, ledger | frontend, `reports`, `audit` |
| MLFO | 3.2.2, 8.1 | Exercise orchestrator | `sim` job runner |
| ML sandbox | 3.2.6, 8.1 | Isolated and reproducible execution | snapshot + labelled execution mode |

## 3.4 AI Readiness (13 dimensions) — verification status (cleared on 2026-11-21)

The ITU v2.0 report was read **in full** ([A10](appendix/A10-itu-pdfs-findings.md)): the **13 dimension labels** used by the project match those of the report (differences of case/spelling). Points of attention: the report also uses 5 "pillars" and 6 "factors" whose labels vary between sections; it **defines neither a maturity scale nor a scoring formula** (REQ-004, REQ-021 only): the scorecard grid is **designed by the team**; it contains **contradictory requirements** on local/distributed and **does not define the knowledge-record format** — see §3.6.

## 3.5 What will be demonstrated live (jury order)

| Criterion | Demonstration sequence |
|---|---|
| C1 | Open the KB → document → chunks → metadata/licence → export → re-import → verify the hashes |
| C2 | Launch the exercise → injected fault → an agent that cites, an agent that answers "no legal basis found", an agent "not our role" |
| C3 | Open a gap → chain of evidence → precedents → *counterfactual* (adding/removing a text; see §3.2b for what is implemented) |
| C4 | Open a decision → trace (sources + scores + raw output + validations) → "Verify the ledger" → modify a row in the database → "entry no. … altered" |
| C5 | "Architecture" page: Y.3172 → modules; 13-dimension scorecard |

## 3.6 Study of the ITU reference repository (`CrashingGuru/ITUAIReadiness`) — read on 2026-11-21

Detailed study: [A9](appendix/A9-itu-reference-code-study.md) (repository cloned and read, **no code executed**); ITU PDFs read in full: [A10](appendix/A10-itu-pdfs-findings.md). This section reports that study as of its date; it was not re-verified against the external repository in December 2026.

**1. What the code actually does.** The hackathon page cites it as "Reference code for KB creation", but it is an **unofficial, non-ITU repository** (one contributor, **MIT** licence). Two pipelines: `simulation/` (FastAPI + **ChromaDB** + **Ollama** `qwen2.5:14b` / `nomic-embed-text`, a game for **assessing the AI maturity** of countries; 7 "agents" = isolated LLM calls) and a generic RAG Colab notebook (FAISS). Ingestion: PyMuPDF (AGPL) in practice, 256-word chunks, `uuid4` IDs, flat metadata (country deduced from the file name). **Confirmed defects**: `dimension_id` filter on a collection that does not have this metadata (silently empty retrieval), double indexing, `kb_decisions` never read back, audit not applied to KB mutations, no tests. **Absent**: permissions, crisis simulation, real multi-agent behaviour, per-country isolation, versioning.

**2. Reusable / to adapt / to develop separately.**

| Category | Elements |
|---|---|
| **Reusable** (after checking) | `data/framework/dimensions.json` (13 dimensions, 6 factors: labels aligned with the ITU report); **ChromaDB as vector engine** (same technology: direct interoperability); text model of the Y.3172 nodes (vocabulary) |
| **To adapt** | Ingestion (replace PyMuPDF, chunking by article, complete metadata, **deterministic IDs** for idempotence); KB access (systematic permissions); RAG skeleton + JSON prompt (Pydantic validation) |
| **To develop separately** | Permissions and roles, multi-agent crisis simulation, immutable audit, document versioning, export/import, evaluation, React interface |

**3. Integration with the document pipeline.** JSONL **record** adapter (one per chunk: deterministic `id`, `text`, metadata `source_file`, `source_type`, `country`, `chunk_index`, `total_chunks`, `ingested_at`, `document_category` + our title/page/article/licence/version fields); **import** that recomputes embeddings if the model differs; **export** to a compatible Chroma collection. Automated round-trip test (export → Chroma format of the repository → their unmodified retrieval → re-import). *Status: the repository contains a JSONL export of knowledge records (`backend/scripts/kb_export.py`) and the ChromaDB index adapter; an export to a Chroma collection compatible with the ITU repository and the round-trip test against its retrieval were not found — **to be verified** (planned, not implemented).*

**4. Attribution and licence.** Keep the MIT licence and the copyright ("Vishnu Ram OV") for any code or data reused; cite the repository and the "AI Ready — Report 2.0" report (source of `dimensions.json`); **do not redistribute** their ~65 PDFs (no licence); do not use their `sample_national_strategy_*.txt` (synthetic); PyMuPDF **not used** (AGPL). The attribution notice for the dimension grid is in `backend/app/evaluation/framework/NOTICE`.

**5. Matrix of the organisers' requirements → components actually used** (R = code reused · I = interoperable, tested · S = inspired · — = not covered by the repository):

| Requirement | ALERTE component | Status |
|---|---|---|
| KB aligned with the country's open documents | `knowledge` (provenance, validity, licence, coverage) | — (designed in-house) |
| Extraction/ingestion with the reference code | ALERTE `ingest` pipeline | **S** (idea) — **not R**: their ingestion has defects and depends on AGPL |
| Vectorised KB | **ChromaDB** vector index + BGE-M3 embeddings | **I** (same engine; "tested" interoperability **to be verified**, see point 3) |
| Distributed KB / hosted at the Lab | Record export/import, Sandbox deployment | **I** (record profile); Lab arrangements **to be confirmed** |
| Uniform record format (REQ-024) | `alerte-kb-archive` archive + ITU record profile | **S/I** (their format is not defined) |
| 13 dimensions | `dimensions.json` → scorecard | **R** (data, attribution) |
| Y.3172 | Mapping table §3.3 | **S** (nodes verified in the text) |
| Agents, coordination, audit, gaps, crisis | `agents`, `simulation`, `audit`, `gaps` | — (absent from the repository) |

**6. Tensions in the AI Readiness report** (REQ-015 KB hosted on the Sandbox, REQ-025 distributed KB, REQ-026 "data not leaving the country", REQ-007 record transfer, FAQ 16 vs REQ-028: [A10](appendix/A10-itu-pdfs-findings.md)). ALERTE's position: **no automatic transfer** of national data; export and any sharing of records are **explicit acts of the user**, with rights checks; the endpoint of every model call is recorded. Questions for the organisers: expected record format, status of the embeddings, Sandbox capabilities.

**7. How to demonstrate it to the evaluators.** Present this matrix with its "—" entries; write "example repository cited by the hackathon page (unofficial)"; show the record round trip and the use of ChromaDB (only to the extent that point 3 is confirmed); show the ITU report's standards / implementation / policies typology in the gap report.
