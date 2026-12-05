# 06 — Data model (ERD)

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> SQLAlchemy 2.0, SQLite. Primary keys: **UUID v7 or ULID** as text (sortable, not guessable), plus a human-readable `code` wherever the interface displays one. Every table carries `created_at` (UTC); mutable tables carry `updated_at`. `workspace_id` is present (denormalised) on every top-level table for isolation filtering; **no service query may omit the workspace filter** (FastAPI dependency `current_workspace` + canary test FR-01). Dates are ISO 8601 UTC; JSON columns are validated by Pydantic models on write.

## 6.1 Workspaces, countries, institutions, mandates

```mermaid
erDiagram
  WORKSPACE ||--o{ COUNTRY : has
  WORKSPACE ||--o{ INSTITUTION : has
  COUNTRY ||--o{ INSTITUTION : hosts
  WORKSPACE ||--o{ ACCESS_TOKEN : issues
  WORKSPACE ||--o{ ACTION_ITEM : defines
  INSTITUTION ||--o{ MANDATE : holds
  MANDATE ||--o{ MANDATE_SOURCE : "cites"
  MANDATE }o--o| MANDATE : "depends_on / conflicts_with"
  ACTION_ITEM ||--o{ MANDATE : "concerns"
  INSTITUTION ||--o| REGISTRY_REVIEW : "coverage"

  WORKSPACE {
    text id PK
    text name
    text slug
    datetime archived_at
  }
  ACCESS_TOKEN {
    text id PK
    text workspace_id FK
    text role
    text label
    text token_hash
    text exercise_id
    text seat_id
    datetime expires_at
    datetime revoked_at
  }
  COUNTRY {
    text id PK
    text workspace_id FK
    text iso2
    text name
    json languages
    text notes
    datetime archived_at
  }
  INSTITUTION {
    text id PK
    text workspace_id FK
    text country_id FK
    text code
    text name
    text name_local
    text kind
    json domains
    text description
    datetime archived_at
  }
  ACTION_ITEM {
    text id PK
    text workspace_id FK
    text code
    text label
    text domain
    text derivation
    text reference_note
  }
  MANDATE {
    text id PK
    text workspace_id FK
    text institution_id FK
    text action_id FK
    text kind
    text description
    text procedure_status
    bool has_deadline
    text dependency_text
    text depends_on_id FK
    text conflicts_with_id FK
    text evidence_tag
    text validation
    text origin
    text created_by
  }
  MANDATE_SOURCE {
    text id PK
    text mandate_id FK
    text document_version_id FK
    text chunk_id FK
    text article
    int page
    text quote
    text quote_sha256
  }
  REGISTRY_REVIEW {
    text id PK
    text institution_id FK
    text status
    text reviewer
    text note
    datetime reviewed_at
  }
```

| Table | Notes |
|---|---|
| `access_token` | Roles: `owner`, `facilitator`, `player` (tied to a `seat_id`), `observer`, `auditor`. Only the **hash** of the token is stored. Seat and observer tokens are tied to an exercise; they expire and can be revoked. |
| `institution.kind` | `ministry \| agency \| regulator \| operator \| local_authority \| ai_system \| advisory \| other`; `ai_system` denotes the AI system under test (scripted behaviour). |
| `action_item` | Catalogue of actions ("what the situation requires", for example "validate an AI forecast before dissemination"). `derivation` is one of `referential \| scenario_author \| agent_proposed`; `reference_note` cites the external framework (Sendai, ITU checklist, etc.). Integrity rule: an action whose `derivation = scenario_author` is flagged in the report. |
| `mandate.kind` | `power \| duty \| lead \| coordination \| information_sharing \| procedure \| human_oversight \| liability \| inclusion \| channel_protection \| international_agreement \| prohibition`. Rules G1–G10 test the **presence or absence** of a mandate of a given `kind` for an action or domain (doc 09). |
| `mandate.validation` | `proposed \| validated \| rejected`; only `validated` rows count as **documented** evidence; `proposed` yields lower-confidence evidence. |
| `mandate_source` | An active mandate **must** point to a real chunk (CI test). A mandate is *active in an exercise* if the document version of its source is in the snapshot (this is what makes the counterfactual test possible). |
| `registry_review` | Per institution: `unreviewed \| partial \| reviewed_complete`. Without `reviewed_complete`, a missing mandate produces a gap with `evidence_basis=inferred`, not `documented` (doc 09 §9.3). |

## 6.2 Knowledge bases

```mermaid
erDiagram
  WORKSPACE ||--o{ KNOWLEDGE_BASE : owns
  COUNTRY ||--o{ KNOWLEDGE_BASE : "concerns"
  KNOWLEDGE_BASE ||--o{ DOCUMENT : contains
  KNOWLEDGE_BASE ||--o{ KB_EXPECTED_DOCUMENT : "expects (coverage)"
  DOCUMENT ||--o{ DOCUMENT_VERSION : "versions (append-only)"
  DOCUMENT_VERSION ||--o{ CHUNK : "split into"
  CHUNK ||--o| CHUNK_VECTOR : embeds
  KNOWLEDGE_BASE ||--o{ KB_VERSION : publishes
  KB_VERSION ||--o{ KB_VERSION_ITEM : lists
  DOCUMENT_VERSION ||--o{ KB_VERSION_ITEM : "included in"
  KNOWLEDGE_BASE ||--o{ KB_EXPORT : "exported as"
  DOCUMENT_VERSION }o--|| BLOB : "original file"
  JOB ||--o{ KB_EXPORT : produces

  KNOWLEDGE_BASE {
    text id PK
    text workspace_id FK
    text country_id FK
    text code
    text name
    text description
    text domain
    text kind
    json languages
    text embedding_model
    json chunking_params
    text status
    datetime archived_at
  }
  DOCUMENT {
    text id PK
    text kb_id FK
    text code
    text title
    text doc_type
    text doc_number
    date doc_date
    text jurisdiction
    text language
    text source_url
    text reliability
    text validity
    text replaced_by_id FK
    text license_spdx
    text redistribution
    text evidence_default
    date accessed_at
    text current_version_id FK
  }
  DOCUMENT_VERSION {
    text id PK
    text document_id FK
    int version_no
    text blob_sha256 FK
    text mime
    int bytes
    text extraction_method
    real extraction_quality
    json pages_to_review
    text status
    text supersedes_id FK
    text note
  }
  CHUNK {
    text id PK
    text document_version_id FK
    text kb_id
    text doc_title
    int ordinal
    int page_start
    int page_end
    text article
    text section
    text language
    text text
    text text_sha256
    int char_start
    int char_end
    text evidence_tag
    json topics
  }
  CHUNK_VECTOR {
    text chunk_id PK
    text model
    int dim
    blob vector
  }
  KB_VERSION {
    text id PK
    text kb_id FK
    int version_no
    text note
    text manifest_sha256
  }
  KB_VERSION_ITEM {
    text kb_version_id FK
    text document_version_id FK
  }
  KB_EXPECTED_DOCUMENT {
    text id PK
    text kb_id FK
    text title
    text jurisdiction
    text citation
    text status
    text matched_document_id FK
  }
  KB_EXPORT {
    text id PK
    text kb_id FK
    text kb_version_id FK
    text mode
    json options
    text job_id FK
    text blob_sha256
    text status
  }
  BLOB {
    text sha256 PK
    int bytes
    text mime
    text path
  }
  JOB {
    text id PK
    text workspace_id
    text kind
    text status
    real progress
    json payload
    json result
    text error
  }
```

| Point | Detail |
|---|---|
| **Append-only** | A modified document = a new `document_version` (the old one remains, via `supersedes_id`). Deleting a document marks the version `retired`; chunks are kept as long as a published `kb_version` or an exercise references them. |
| `knowledge_base.kind` | `national \| global_practices \| scenario \| prior_reports \| mixed`. `global_practices` feeds the precedents; `prior_reports` hosts imported gap reports (doc 09). |
| `document.reliability` | `official \| summary \| unofficial \| not_found`; `validity`: `in_force \| replaced \| unknown` (+ `replaced_by_id`). |
| `document.redistribution` | `allowed \| restricted \| unknown` + `license_spdx` (or `LicenseRef-…`). Default `unknown`; the "open" export excludes `restricted` and `unknown`. |
| `chunk.kb_id` | Denormalised: used for security pre-filtering in FTS/vector queries. |
| FTS5 index | Virtual table `chunk_fts(text, doc_title, article, content='chunk')` (`doc_title` denormalised in `chunk`) + unindexed columns (`kb_id`, `document_version_id`). Created with raw SQL (not managed by the ORM); rebuilding = `reindex` job. |
| `kb_version` | Publishing = freezing the set of `document_version_id`; `manifest_sha256` = canonical fingerprint of the set (the identity of the version). |
| `blob` | Content-addressed storage (`/data/blobs/ab/abcdef….bin`): originals, archives, reports, LLM prompts and responses. |

## 6.3 Agents, scenarios, exercises, ledger

```mermaid
erDiagram
  WORKSPACE ||--o{ MODEL_PROFILE : configures
  INSTITUTION ||--o{ AGENT : "represented by"
  MODEL_PROFILE ||--o{ AGENT : uses
  AGENT ||--o{ AGENT_KB_GRANT : "may read"
  KNOWLEDGE_BASE ||--o{ AGENT_KB_GRANT : "readable by"
  WORKSPACE ||--o{ SCENARIO : defines
  SCENARIO ||--o{ INJECT : sequences
  INJECT ||--o{ INJECT_DEMAND : requires
  ACTION_ITEM ||--o{ INJECT_DEMAND : "is demanded"
  INJECT ||--o{ INJECT_RECIPIENT : "delivered to"
  INSTITUTION ||--o{ INJECT_RECIPIENT : receives
  SCENARIO ||--o{ EVAL_FIXTURE : "hidden ground truth"
  SCENARIO ||--o{ EXERCISE : "run as"
  EXERCISE ||--|| EXERCISE_SNAPSHOT : "frozen by"
  EXERCISE ||--o{ SEAT : has
  SEAT ||--o{ SEAT_ASSIGNMENT : "history"
  EXERCISE ||--o{ STEP : "idempotent steps"
  EXERCISE ||--o{ COMMAND : "facilitator commands"
  EXERCISE ||--o{ LEDGER_EVENT : "append-only"
  EXERCISE ||--o{ LEDGER_ANCHOR : "head checkpoints"
  EXERCISE ||--o{ BOARD_MESSAGE : holds
  SEAT ||--o{ INBOX_ITEM : receives
  SEAT ||--o{ DECISION : records
  DECISION ||--o{ DECISION_CITATION : cites
  SEAT ||--o{ HUMAN_TASK : "awaits"
  EXERCISE ||--o{ RETRIEVAL : logs

  MODEL_PROFILE {
    text id PK
    text workspace_id FK
    text name
    text provider
    text base_url_env
    text model
    real temperature
    int max_tokens
    int timeout_s
    json extra
  }
  AGENT {
    text id PK
    text workspace_id FK
    text institution_id FK
    text code
    text name
    text role_kind
    text mission
    text instructions
    text model_profile_id FK
    json tools
    json limits
    datetime archived_at
  }
  AGENT_KB_GRANT {
    text agent_id FK
    text kb_id FK
    text mode
  }
  SCENARIO {
    text id PK
    text workspace_id FK
    text country_id FK
    text code
    text title
    text description
    text language
    int version
    text status
  }
  INJECT {
    text id PK
    text scenario_id FK
    int seq
    text sim_time
    text title
    text body
    text from_actor
    json tags
    text fault_mode
    json system_output
    text source_note
  }
  INJECT_DEMAND {
    text id PK
    text inject_id FK
    text action_id FK
    text note
  }
  INJECT_RECIPIENT {
    text inject_id FK
    text institution_id FK
  }
  EVAL_FIXTURE {
    text id PK
    text scenario_id FK
    text expected_gap_key
    text rationale
    text sealed_sha256
  }
  EXERCISE {
    text id PK
    text workspace_id FK
    text scenario_id FK
    text parent_exercise_id FK
    text code
    text title
    text state
    text pace
    json settings
    datetime started_at
    datetime ended_at
    text snapshot_sha256
    text commitment_sha256
  }
  EXERCISE_SNAPSHOT {
    text exercise_id PK
    json payload
    text payload_sha256
    json document_version_ids
  }
  SEAT {
    text id PK
    text exercise_id FK
    text code
    text institution_ref
    text agent_snapshot_key
    text controller
    text human_name
  }
  SEAT_ASSIGNMENT {
    text id PK
    text seat_id FK
    text controller
    text human_name
    text reason
    text by_actor
  }
  STEP {
    text id PK
    text exercise_id FK
    text step_key
    text kind
    text status
    datetime started_at
    datetime finished_at
  }
  COMMAND {
    text id PK
    text exercise_id FK
    text kind
    json args
    text status
    text issued_by
  }
  LEDGER_EVENT {
    text id PK
    text exercise_id FK
    int seq
    text type
    text actor
    text seat_id
    text sim_time
    datetime real_time
    text visibility
    json payload
    text prev_hash
    text hash
  }
  LEDGER_ANCHOR {
    text id PK
    text exercise_id FK
    int seq
    text hash
    text kind
    text signature
    datetime created_at
  }
  BOARD_MESSAGE {
    text id PK
    text exercise_id FK
    text inject_id
    int round
    text from_seat FK
    text to_seat FK
    text msg_type
    text body
    text in_reply_to FK
    text reply_status
    int ledger_seq
  }
  INBOX_ITEM {
    text id PK
    text exercise_id FK
    text seat_id FK
    text source
    text ref_id
    int delivered_seq
    bool read
  }
  DECISION {
    text id PK
    text exercise_id FK
    text seat_id FK
    text inject_id
    int round
    text action
    text action_code
    text outcome
    text confidence
    json options_considered
    json gap_flags
    text rationale
    text evidence_tag
    text author
    text status
    int ledger_seq
  }
  DECISION_CITATION {
    text id PK
    text decision_id FK
    text chunk_id
    text document_version_id
    text article
    text quote
    text check_status
    text check_reason
  }
  HUMAN_TASK {
    text id PK
    text exercise_id FK
    text seat_id FK
    text inject_id
    int round
    text status
    datetime deadline_at
    text fallback
  }
  RETRIEVAL {
    text id PK
    text exercise_id FK
    text seat_id FK
    text query
    text scope_hash
    json results
    int ledger_seq
  }
```

| Point | Detail |
|---|---|
| `agent.role_kind` | `institution \| ai_system \| legal_adviser` (the coordinator is **not** an agent: it is code, FR-32). `ai_system` is played through the injects' `system_output` (scripted behaviour of the AI system under test). |
| `agent.tools` | Subset of `search_kb, ask_legal, post, decide`; `limits`: `max_steps` (default 4), `max_legal_calls_per_inject` (default 2), `max_search_calls` (default 3). |
| `agent_kb_grant` | The **only** source of read rights. Copied into the snapshot at launch. `mode=read` (the only mode in the MVP). By default the legal adviser receives all the exercise's KBs (configurable). |
| `inject.fault_mode` | Injected fault: `none \| over_trust \| silent_institution \| misinformation \| llm_outage \| …` (the 12 "failure modes" of the team specification (not in the repository), as an extensible catalogue). |
| `inject.tags` | Normalised labels read by the rules: `life_risk, rights_risk, harm_possible, ai_output_used_in_decision, public_communication, channel_abuse, foreign_actor, time_critical, …`. |
| `eval_fixture` | `expected_gap_key` is computed **like `gap.fingerprint`** (code · action · institutions · domain) so that matching is possible. **Isolated table** (`evaluation` submodule), never read by `gaps`, `agents` or `simulation`. `sealed_sha256` = timestamped fingerprint of the fixture, recorded before the runs (doc 09 §9.9). The API shows `expected_gap_key`, the seal digest, labels and detailed T3 results (value, counts, missed fixtures, new gaps) **only to the evaluation operator**: a server-side capability distinct from the roles (`owner` token **plus** header `X-Alerte-Eval-Operator` whose SHA-256 equals `ALERTE_EVAL_OPERATOR_KEY_SHA256`; unset = nobody, fail closed). Everyone else sees id, seal validity and a `restricted` T3 status, because any value or count would be an oracle (change a gap, rerun, compare). Sealing a fixture is operator-only with a uniform 403 (a 201/409 difference would be an oracle too). The stored `eval_run.result` is unchanged; projection happens at output. |
| `exercise_snapshot.payload` | Canonical JSON of: country, institutions, agents (copy), model profiles (without secrets), agent→KB rights, scenario and injects, actions, active **validated** mandates, settings, `document_version_ids`. Its SHA-256 is written into the first ledger event. |
| `seat.controller` | `agent \| human \| scripted`; full history in `seat_assignment` (`SEAT` event in the ledger). |
| `step` | Unique key `inject:{n}:round:{r}:seat:{code}` etc.: a completed step is skipped on resume (idempotence). |
| `command` | Facilitator commands (`start, pause, resume, step, speed, stop, surprise, seat_switch, correction`) consumed by the runner between two steps. |
| `ledger_event` | `UNIQUE(exercise_id, seq)`. `visibility`: `public \| board \| seat \| audit` (+ `seat_id` for `seat`). Full LLM prompts and responses are in `blob`; the ledger carries `prompt_sha256`, `response_sha256` (see doc 10). |
| `board_message.reply_status` | `accepted \| refused \| not_our_role \| null` when the message answers a REQUEST. |
| `decision.status` | `recorded \| not_verified \| not_recorded`: `not_verified` = citations failed after the retry (visible, red); `not_recorded` = invalid JSON twice (an ERROR entry accompanies it). Never a silent disappearance. |
| `decision.outcome` | `act \| decline \| refer \| no_legal_basis_found` (null if `status=not_recorded`). `author` is one of `agent \| human \| fallback`. `legal_basis` is not a column: it is **reconstructed** from `decision_citation`. |
| `decision_citation.check_status` | `pass \| fail` + `check_reason` (chunk absent, outside rights, outside the activation's retrieval, inconsistent article, citation not found in the text). |

## 6.4 Gaps, references, reports, evaluation

```mermaid
erDiagram
  EXERCISE ||--o{ GAP : "yields"
  GAP ||--o{ GAP_EVIDENCE : "supported by"
  GAP ||--o{ GAP_REVIEW : "reviewed (append-only)"
  GAP ||--o{ GAP_REFERENCE : "compared with"
  INTERNATIONAL_REFERENCE ||--o{ GAP_REFERENCE : "cited as"
  GAP ||--o{ IMPROVEMENT_ACTION : "leads to"
  GAP ||--o{ GAP_PRIOR_LINK : "relates to"
  IMPORTED_FINDING ||--o{ GAP_PRIOR_LINK : "relates to"
  EXERCISE ||--o{ NEGATIVE_SEARCH : records
  WORKSPACE ||--o{ REPORT : owns
  REPORT ||--o{ REPORT_VERSION : "versions (immutable)"
  REPORT_VERSION ||--o{ REPORT_ARTIFACT : "rendered as"
  REPORT ||--o{ IMPORTED_FINDING : "extracted (kind=imported)"
  EXERCISE ||--o{ ASSESSMENT : scores
  RUBRIC_DIMENSION ||--o{ RUBRIC_CRITERION : defines
  RUBRIC_CRITERION ||--o{ ASSESSMENT : "answered by"
  EXERCISE ||--o{ EVAL_RUN : measures
  KNOWLEDGE_BASE ||--o{ EVAL_QUESTION : "tested by"

  GAP {
    text id PK
    text workspace_id FK
    text exercise_id FK
    text fingerprint
    text code
    text rule_id
    text category
    text title
    text description
    text domain
    json institution_ids
    text action_id FK
    text evidence_basis
    text confidence
    int severity
    text consequence
    text recommendation_draft
    text cause
    real corpus_coverage
    text validation_status
    text origin
    text registry_state
  }
  GAP_EVIDENCE {
    text id PK
    text gap_id FK
    text kind
    json ref
    text excerpt
    text role
  }
  NEGATIVE_SEARCH {
    text id PK
    text exercise_id FK
    json kb_ids
    json queries
    json languages
    int corpus_documents
    real corpus_coverage
    json top_hits
    text verdict
    datetime run_at
  }
  GAP_REVIEW {
    text id PK
    text gap_id FK
    text reviewer
    text action
    text from_status
    text to_status
    text reality_label
    text comment
  }
  INTERNATIONAL_REFERENCE {
    text id PK
    text workspace_id
    text jurisdiction
    text instrument
    text article
    text summary
    bool binding
    json domains
    json gap_codes
    text document_version_id FK
    text chunk_id FK
    text url
    text evidence_tag
  }
  GAP_REFERENCE {
    text id PK
    text gap_id FK
    text reference_id FK
    text fit_note
    real fit_score
    text status
  }
  IMPROVEMENT_ACTION {
    text id PK
    text gap_id FK
    text owner_institution_id FK
    text description
    date due_date
    text status
    text kpi
  }
  IMPORTED_FINDING {
    text id PK
    text report_id FK
    text title
    text body
    text code_hint
    int severity_hint
    int source_page
    text status
  }
  GAP_PRIOR_LINK {
    text gap_id FK
    text imported_finding_id FK
    text relation
  }
  REPORT {
    text id PK
    text workspace_id FK
    text exercise_id FK
    text kind
    text title
    text document_version_id FK
  }
  REPORT_VERSION {
    text id PK
    text report_id FK
    int version_no
    text status
    json content
    text content_sha256
    int ledger_head_seq
    text ledger_head_hash
    text generator_version
    text parent_version_id FK
  }
  REPORT_ARTIFACT {
    text id PK
    text report_version_id FK
    text format
    text blob_sha256
    int bytes
  }
  RUBRIC_DIMENSION {
    text id PK
    int number
    text name
    text factor
    text question
  }
  RUBRIC_CRITERION {
    text id PK
    text dimension_id FK
    text text
    real weight
  }
  ASSESSMENT {
    text id PK
    text exercise_id FK
    text criterion_id FK
    text answer
    json evidence
    text assessor
    text reviewed_by
    text note
  }
  EVAL_QUESTION {
    text id PK
    text kb_id FK
    text question
    text expected_doc_code
    text expected_article
    text lang
  }
  EVAL_RUN {
    text id PK
    text exercise_id
    text kb_id
    text metric
    json result
    text status
    datetime run_at
  }
```

| Point | Detail |
|---|---|
| `gap.fingerprint` | `sha256(code \| action_code \| sorted institutions \| domain)`: identifies "the same gap" across exercises (comparison, persistence, resolution). |
| `gap.code` / `category` | `code` is `G1…G10` or `X…` (extensions); `category` is drawn from a typology of 17 categories (doc 09 §9.2). |
| Three axes (FR-52) | `evidence_basis`: `documented \| observed \| inferred \| hypothesis` · `confidence`: `high \| medium \| low` · `validation_status`: `proposed \| confirmed \| disputed \| rejected` (the **status** can only become `confirmed` through a human `gap_review`). |
| `gap.registry_state` | State of the registry at the time of detection (`reviewed_complete` / `partial` / `unreviewed`), shown in the report. |
| `gap_evidence.kind` | `mandate \| chunk \| event \| message \| decision \| negative_search \| imported_finding \| coordinator_signal`; `role`: `supports \| counter \| context` (counter-evidence is kept, not hidden). |
| `negative_search` | Records the standardised queries run to test an absence: `verdict` is one of `strong_hit \| weak_hit \| no_hit \| inconclusive \| unavailable`; also the number of corpus documents, languages, top passages with their measures, `neg_version` (NULL = written by the earlier engine, read as not calibrated) and `measures` (raw measures and reasons; migration 0004, additive). |
| `gap_review` | **Append-only**; `reality_label` is one of `real \| partially_real \| not_real` and feeds T4. |
| `international_reference` | Library of precedents (per workspace, or global). **Each entry must reference a `chunk`** of a `global_practices` KB *or* a URL + explicit `evidence_tag=summary`. No entry without a source. |
| `report.kind` | `generated \| imported`. An imported report is never mixed with generated gaps; `gap_prior_link` keeps the relation (`previously_identified \| newly_emerged \| contradicts`). |
| `report_version` | Immutable once `published`; structured JSON `content` = single source; `ledger_head_*` ties the report to the ledger state at generation time. |
| `rubric_*`, `assessment` | `answer` is one of `yes \| partial \| no \| not_assessed`; **score = derived** from the answers; `not_assessed` is never 0. |
| `eval_run.status` | `computed \| not_computed` (I6). |

Notes: `gap_rule` is **not** a table: the rules are a table of rules **in code** (`backend/app/gaps/rules.py`), versioned with the engine; `import_map` (identifier mapping when an archive is imported: `{archive_id, local_id, kind}`) is stored as a JSON column of the `kb_import` table of the `knowledge` module.

## 6.5 Cross-cutting integrity constraints

* `ledger_event`, `gap_review`, `seat_assignment`, `report_version` (published), and the **content** of `document_version`/`chunk` (file, text, hash): **no application-level `UPDATE`/`DELETE`**. Only **lifecycle** columns are mutable (`document_version.status`, `archived_at`), each change being written as a lifecycle (logged) event; a test walks the services and fails if an update is attempted. (SQLite has no per-table rights, so `BEFORE UPDATE/DELETE … RAISE(ABORT)` **triggers** are installed on `ledger_event` and `gap_review`.)
* Deletion: a country/institution/KB/agent/scenario *referenced by a launched exercise* can only be **archived** (`archived_at`); only unreferenced drafts can be deleted.
* Foreign keys enabled (`PRAGMA foreign_keys=ON`); indexes on `(exercise_id, seq)`, `(workspace_id, …)`, `chunk(kb_id)`, `chunk(document_version_id)`, `gap(fingerprint)`.
* No absolute path in the database: files are designated by `blob.sha256`; the data directory is configured by `ALERTE_DATA_DIR`.

## 6.6 Additions (targeted corrections of 2026-11-21)

| Item | Detail |
|---|---|
| `kb_expected_document` | *Expected* list per KB (title, jurisdiction, citation, status `present \| missing \| replaced`); feeds `negative_search.corpus_coverage` and `gap.corpus_coverage` |
| `gap.cause` | `institutional \| documentary \| artifact \| undetermined` ([09](09-gap-analysis-and-reports.md) §9.9) |
| `exercise.commitment_sha256` | Pre-commitment: fingerprint of the rules, demands, registry and action catalogue at launch |
| `action_item.derivation` | `referential \| scenario_author \| agent_proposed` + **mandatory justification**; only a `referential` action is presented as a "documented expectation" |
| Embeddings | Stored in SQLite (source of truth) with the **full embedder fingerprint**; the Chroma index is derived from it and can be rebuilt |

## Known differences from the code

Checked by `grep` of the tables and columns above against `backend/app/*/models.py` (December 2026). The model above has not been rewritten; the differences below are the obvious ones, not an exhaustive diff. The code prevails.

**Tables in the code that this document does not show**
* `mandate_review` (append-only log of changes to a mandate), `document_event` (processing history of a document version), `kb_import` (import records, including the `import_map` JSON column), `exercise_reference`, `stream_token` (short-lived SSE tokens), `inject_tag` (tags as rows, see below), `reform_draft` (gaps), `benchmark_set` / `benchmark_item` (evaluation).

**Tables in this document that do not exist as such**
* `blob`: there is no table. Content-addressed files live under the blob store root as `<sha256[:2]>/<sha256>` (no `.bin` suffix, `backend/app/core/blobs.py`); `blob_sha256` columns are plain text, not foreign keys.
* `retrieval`: there is no table. Retrievals are `RETRIEVAL` ledger events (and `human_task.retrieval` for human seats).
* `chunk_vector` is `chunk_embedding` (`chunk_id`, `embedder_key`, `dim`, `vector`, `created_at`); `model` is `embedder_key`.

**Renamed or reshaped columns**
* `mandate.action_id`, `gap.action_id`, `inject_demand.action_id`: the code stores `action_code` (text, not a foreign key to `action_item`). `inject_demand` also has `justification`, `derivation`, `position` instead of `note`.
* `knowledge_base.embedding_model` is `embedder_key` + `embedder_fingerprint` (JSON); the code adds `scope_kind`.
* `model_profile.base_url_env` is `endpoint_ref`.
* `agent.limits`: the code keys are `max_steps`, `max_search_calls`, `max_legal_calls` (not `max_legal_calls_per_inject`).
* `inject.fault_mode`: the implemented catalogue is in `backend/app/scenarios/faults.py` (12 specification types + `degraded_inputs`, `silent_institution`, `llm_outage`, and `none`); `misinformation` is not part of it.
* `inject.tags` (JSON) is the table `inject_tag(inject_id, tag)`.
* `seat.institution_ref` / `agent_snapshot_key` are `institution_id` / `agent_id` (plus `position`).
* `board_message`: `inject_id`, `from_seat`, `to_seat` are `inject_ref`, `from_seat_id`, `to_seat_id` (plus `from_code`, `to_code`); `decision`, `inbox_item`, `human_task` use `inject_ref`.
* `eval_fixture`: keyed by `scenario_code` (not `scenario_id`), with `label`, `description`, `sealed_at`, `created_by`; there is no `rationale` column.
* `report`: no `document_version_id`; an imported report keeps its original through `document_sha256`, `document_filename`, `document_media_type`, `document_bytes`, `provenance`, plus `confidentiality`.
* `gap`: no `recommendation_draft` column.
* `ledger_event.real_time` is stored as text, not as a datetime; the table also has a `canonical` bytes column.
* `gap_prior_link` has its own `id` (not a composite key), plus `workspace_id`, `gap_fingerprint`, `exercise_id`, `note`.
* `chunk_fts` is a standalone FTS5 table: indexed columns `search_text, doc_title, article`; unindexed `chunk_id, kb_id, document_version_id, workspace_id`; tokenizer `unicode61 remove_diacritics 2`. It is not declared with `content='chunk'`.

**Extra columns in the code (not drawn above)**
* `institution`, `agent`, `scenario`: `is_template` (`agent` and `scenario` also `cloned_from_id`; `scenario` also `archived_at`).
* `action_item`: `justification`. `mandate`: `dependency_ready`, `import_ref`, `notes`. `mandate_source`: `quote_found`.
* `document_version`: `workspace_id`, `kb_id`, `original_name`, `text_blob_sha256`, `quality_report`, `storage_path`, `migration_filename`, `download_name`, `provenance`, `processing_state`, `processing_error`. `chunk`: `workspace_id`, `search_text`.
* `exercise`: `substate`, `ai_mode`, `llm_calls_used`, `budget_extra`. `exercise_snapshot`: `snapshot_sha256`, `commitment_sha256`, `readiness`. `step`: `llm_calls`. `command`: `result`, `applied_at`. `human_task`: `step_key`, `human_name`, `submission`, `retrieval`, `usage`, `submitted_at`. `inbox_item`: `inject_ref`, `available_round`, `content`.
* `gap`: `group_key` (unique per exercise), `auto_severity`, `demand_derivation`, `inject_refs`, `detail`, `edited_fields`, `engine_hash`, `is_current`. `gap_evidence`: `is_agent`. `negative_search`: `query_key`, `action_code`, `coverage_missing`. `gap_review`: `blind`, `changes`.
* `job`: `message`, `started_at`, `finished_at`. `rubric_dimension`: `short_name`. `eval_question`: `category`.
* Many child tables also carry `workspace_id` (for example `document_version`, `chunk`, `kb_version`, `kb_export`, `report_version`, `assessment`), while others do not (`seat`, `step`, `command`, `ledger_event`, `mandate_source`, `gap_evidence`).

**Integrity constraints (6.5)**
* Database triggers exist only on `gap_review` and on published `report_version` rows (`backend/migrations/versions/0001_baseline.py`). No trigger was found on `ledger_event`; its immutability rests on the application and on the hash chain, which makes any alteration detectable (`backend/scripts/ledger_tamper_demo.py`).
* The immutability of `document_version` and `chunk` content is enforced by SQLAlchemy `before_update` guards in `backend/app/knowledge/models.py` (`ImmutableError`), not by database triggers.
* Unverified here: the test that "walks the services and fails if an update is attempted".
