# 14 — Access and scope matrix

> Status: written 2026-12-04 from the code, checked by `backend/tests/security/test_scope_matrix.py` (route inventory taken from the running
> application, behaviour checked with real tokens). Any new route fails the tests until it is listed here. Roles: **O** owner, **F** facilitator,
> **A** auditor, **Ob** observer, **P** player. `owner` always passes every role check.

## 1. Two kinds of scope

| Kind | What it is | How it is enforced |
|---|---|---|
| **Workspace** | Every object carries a `workspace_id`. A token never sees another workspace: by-id access to a foreign object answers **404** (never 403, so existence is not revealed); lists are filtered. | `Principal.workspace_id` in every query. |
| **Exercise** | A token may be *bound* to one exercise (`access_token.exercise_id`). A bound token reads and writes **only that exercise** and what hangs from it (ledger, board, decisions, gaps, reports, jobs of that exercise). | `exercise_guard` / `Principal.ensure_exercise`, fail closed (an unknown or foreign exercise answers 403/404, a missing exercise guard answers 404). |

Observer and player tokens **must** be bound (the interface asks for 12 h for QR tokens of the audience and of the public alert; the server accepts 1 to 720 h for a seat invitation, 24 h by default). A legacy observer/player token without an exercise is *inert*:
every route answers 403 `token.exercise_required`. Staff tokens (facilitator, auditor) may be bound or not; a bound staff token is
limited on exercise-scoped resources only (see reservation R1).

## 2. Resource families

| Family | Scope | owner / F | auditor | observer | player | Other workspace |
|---|---|---|---|---|---|---|
| Scenarios and injects | workspace | read + write | read | **403** | **403** | 404 |
| Knowledge bases, documents, search, quality | workspace | read + write | read | **403** | **403** | 404 |
| Mandates, registry reviews, actions | workspace | read + write | read | **403** | **403** | 404 |
| International references | workspace | read + write | read | **403** | **403** | 404 |
| Agents, model profiles, fault modes | workspace | read + write | read | **403** | **403** | 404 |
| Countries | workspace | read + write | read | read, **`notes` withheld** | read, **`notes` withheld** | 404 |
| Institutions | workspace | read + write | read | read, **`description` withheld** | read, **`description` withheld** | 404 |
| Exercise (state, board, ledger, decisions, inbox, public alerts) | exercise | read + write | read | its exercise only, **public projection** (inject title and body never shown, no free text, no author names) | its exercise only, public projection (own seat in full) | 404 |
| Gaps, improvement actions, reform drafts | exercise | read + write | read | gaps read only, confirmed findings, no hypotheses | none | 404 |
| Reports and artifacts | exercise (imported reports: workspace) | read + write | read | **403** | **403** | 404 |
| Evaluation (T1–T6, scorecard) | exercise | read + write; **T3 details and fixtures: evaluation operator only** | read; T3 restricted | **403** | **403** | 404 |
| Tokens | workspace | create/revoke (children never widen: role, exercise, expiry) | none | none | none | 404 |
| Reform verification (`/verify/reform/{sha256}`) | public, by content hash | everyone: a verdict and a hash, no content | | | | |

"Evaluation operator" is a server-side capability separate from the roles: an `owner` token plus the `X-Alerte-Eval-Operator` header whose
SHA-256 equals `ALERTE_EVAL_OPERATOR_KEY_SHA256` (unset = nobody).

## 3. Unauthenticated routes (exact list)

`GET /health`, `GET /ready`, `GET /ledger/public-key` (public key only), `POST /workspaces` (first start only, or `ALERTE_BOOTSTRAP_ENABLED=true`; otherwise an owner token is
required), `GET /verify/reform/{sha256}` (verdict only), `GET /exercises/{exercise_id}/stream` (server-sent events: carries a
single-use **stream token** (60 s) obtained from `POST /exercises/{id}/stream-token`; the underlying token's liveness, including its parent chain, is re-checked at each poll), and the static
front-end fallback.

## 4. Reservations (documented, not silently changed)

* **R1 — a staff token bound to one exercise still reads all workspace-level reference data and can edit it** (scenarios, knowledge bases,
  countries, institutions, **and the T1 question sets and benchmark sets of `/evaluation/kbs/{kb_id}/questions` and `/evaluation/benchmark-sets`,
  which never check the exercise**): those objects are shared by every exercise of the workspace, so binding cannot limit them. Binding limits exercise
  resources only. Decision for the owner: a staff token, bound or not, should only be given to people who may edit shared reference data.
* **R2 — a player bound to an exercise sees decisions of other seats of that exercise** (public projection of the board); seat isolation is by seat code,
  and `seat_id` is not validated against the exercise at token creation.
* **R4 — public reports** withhold the summary totals, the scorecard and metrics T2–T5 (counts and values), but the public decision timeline still
  carries `entries_by_kind["DECISION"]`, `legal_basis_total`, `citation_checks_total` and per-decision citation checks, as does the public ledger view
  (same exposure by design: the public ledger already shows every public decision). Reports are also never produced with the evaluation
  operator capability: T3 is always shown as restricted in a report, internal or public.
* **R3 — embedding servers** (`app/knowledge/embedders.py`) are not behind the pinned connection of model servers (out of scope of the access-control work).

## 5. Route table (generated from the application)


#### `access-matrix`

| Route | Roles |
|---|---|
| `GET /access-matrix` | O F A |

#### `actions`

| Route | Roles |
|---|---|
| `GET /actions` | O F A |
| `POST /actions` | O F |
| `POST /actions/import-csv` | O F |
| `GET /actions/{action_id}` | O F A |
| `PATCH /actions/{action_id}` | O F |

#### `agents`

| Route | Roles |
|---|---|
| `GET /agents` | O F A |
| `POST /agents` | O F |
| `DELETE /agents/{agent_id}` | O F |
| `GET /agents/{agent_id}` | O F A |
| `PATCH /agents/{agent_id}` | O F |
| `POST /agents/{agent_id}/archive` | O F |
| `POST /agents/{agent_id}/clone` | O F |
| `PUT /agents/{agent_id}/kb-grants` | O F |
| `GET /agents/{agent_id}/prompt-preview` | O F A |

#### `auth`

| Route | Roles |
|---|---|
| `GET /auth/me` | O F A Ob P |

#### `countries`

| Route | Roles |
|---|---|
| `GET /countries` | O F A Ob P |
| `POST /countries` | O F |
| `DELETE /countries/{country_id}` | O F |
| `GET /countries/{country_id}` | O F A Ob P |
| `PATCH /countries/{country_id}` | O F |
| `POST /countries/{country_id}/archive` | O F |

#### `documents`

| Route | Roles |
|---|---|
| `DELETE /documents/{doc_id}` | O F |
| `GET /documents/{doc_id}` | O F A |
| `PATCH /documents/{doc_id}` | O F |
| `GET /documents/{doc_id}/versions` | O F A |
| `POST /documents/{doc_id}/versions` | O F |
| `GET /documents/{doc_id}/versions/{version_no}/chunks` | O F A |
| `GET /documents/{doc_id}/versions/{version_no}/events` | O F A |
| `GET /documents/{doc_id}/versions/{version_no}/preview` | O F A |
| `POST /documents/{doc_id}/versions/{version_no}/reprocess` | O F |

#### `evaluation`

| Route | Roles |
|---|---|
| `GET /evaluation/benchmark-sets` | O F A |
| `POST /evaluation/benchmark-sets` | O F |
| `POST /evaluation/benchmark-sets/{set_id}/items` | O F |
| `GET /evaluation/exercises/{exercise_id}` | O F A |
| `POST /evaluation/exercises/{exercise_id}/run` | O F |
| `GET /evaluation/fixtures` | O F A |
| `POST /evaluation/fixtures` | O F (in practice the evaluation operator only) |
| `GET /evaluation/kbs/{kb_id}/questions` | O F A |
| `POST /evaluation/kbs/{kb_id}/questions` | O F |
| `POST /evaluation/kbs/{kb_id}/questions/import` | O F |

#### `exercises`

| Route | Roles |
|---|---|
| `GET /exercises` | O F A Ob P |
| `POST /exercises` | O F |
| `DELETE /exercises/{exercise_id}` | O F |
| `GET /exercises/{exercise_id}` | O F A Ob P |
| `GET /exercises/{exercise_id}/anchors` | O F A |
| `POST /exercises/{exercise_id}/archive` | O F |
| `GET /exercises/{exercise_id}/board` | O F A Ob P |
| `POST /exercises/{exercise_id}/commands` | O F |
| `GET /exercises/{exercise_id}/decisions` | O F A Ob P |
| `POST /exercises/{exercise_id}/detect-gaps` | O F |
| `GET /exercises/{exercise_id}/inbox` | O F A Ob P |
| `GET /exercises/{exercise_id}/ledger` | O F A Ob P |
| `GET /exercises/{exercise_id}/ledger/export` | O F A |
| `GET /exercises/{exercise_id}/ledger/verify` | O F A |
| `GET /exercises/{exercise_id}/llm-calls/{seq}` | O F A |
| `GET /exercises/{exercise_id}/public-alerts` | O F A Ob P |
| `GET /exercises/{exercise_id}/readiness` | O F |
| `POST /exercises/{exercise_id}/ready` | O F |
| `GET /exercises/{exercise_id}/replay-digest` | O F A |
| `POST /exercises/{exercise_id}/reports` | O F |
| `PUT /exercises/{exercise_id}/seats` | O F |
| `POST /exercises/{exercise_id}/seats/{seat}/invite` | O F |
| `GET /exercises/{exercise_id}/snapshot` | O A |
| `GET /exercises/{exercise_id}/stream` | none (unauthenticated) |
| `POST /exercises/{exercise_id}/stream-token` | O F A Ob P |

#### `exports`

| Route | Roles |
|---|---|
| `GET /exports/{export_id}` | O F A |
| `GET /exports/{export_id}/download` | O F A |

#### `fault-modes`

| Route | Roles |
|---|---|
| `GET /fault-modes` | O F A |

#### `gap-references`

| Route | Roles |
|---|---|
| `PATCH /gap-references/{ref_id}` | O F |

#### `gaps`

| Route | Roles |
|---|---|
| `GET /gaps` | O F A Ob |
| `GET /gaps/compare` | O F A Ob |
| `GET /gaps/{gap_id}` | O F A Ob |
| `PATCH /gaps/{gap_id}` | O F |
| `GET /gaps/{gap_id}/improvement-actions` | O F A |
| `POST /gaps/{gap_id}/improvement-actions` | O F |
| `GET /gaps/{gap_id}/reference-suggestions` | O F A |
| `POST /gaps/{gap_id}/references` | O F |
| `GET /gaps/{gap_id}/reform-drafts` | O F A |
| `POST /gaps/{gap_id}/reform-drafts` | O F |
| `POST /gaps/{gap_id}/reviews` | O F |

#### `health`

| Route | Roles |
|---|---|
| `GET /health` | none (unauthenticated) |

#### `imported-findings`

| Route | Roles |
|---|---|
| `POST /imported-findings/{finding_id}/links` | O F |

#### `imports`

| Route | Roles |
|---|---|
| `GET /imports/{import_id}` | O F A |
| `POST /imports/{import_id}/confirm` | O F |

#### `improvement-actions`

| Route | Roles |
|---|---|
| `PATCH /improvement-actions/{action_id}` | O F |

#### `injects`

| Route | Roles |
|---|---|
| `DELETE /injects/{inject_id}` | O F |
| `GET /injects/{inject_id}` | O F A |
| `PATCH /injects/{inject_id}` | O F |
| `PUT /injects/{inject_id}/demands` | O F |
| `PUT /injects/{inject_id}/recipients` | O F |

#### `institutions`

| Route | Roles |
|---|---|
| `GET /institutions` | O F A Ob P |
| `POST /institutions` | O F |
| `DELETE /institutions/{institution_id}` | O F |
| `GET /institutions/{institution_id}` | O F A Ob P |
| `PATCH /institutions/{institution_id}` | O F |
| `POST /institutions/{institution_id}/archive` | O F |
| `GET /institutions/{institution_id}/registry-review` | O F A |
| `PUT /institutions/{institution_id}/registry-review` | O F |

#### `international-references`

| Route | Roles |
|---|---|
| `GET /international-references` | O F A |
| `POST /international-references` | O F |

#### `jobs`

| Route | Roles |
|---|---|
| `GET /jobs/{job_id}` | O F A |
| `GET /jobs/{job_id}/stream` | O F A |

#### `knowledge-bases`

| Route | Roles |
|---|---|
| `GET /knowledge-bases` | O F A |
| `POST /knowledge-bases` | O F |
| `POST /knowledge-bases/import` | O F |
| `GET /knowledge-bases/{kb_id}` | O F A |
| `PATCH /knowledge-bases/{kb_id}` | O F |
| `POST /knowledge-bases/{kb_id}/adopt` | O F |
| `POST /knowledge-bases/{kb_id}/archive` | O F |
| `POST /knowledge-bases/{kb_id}/build` | O F |
| `GET /knowledge-bases/{kb_id}/check` | O F A |
| `GET /knowledge-bases/{kb_id}/documents` | O F A |
| `POST /knowledge-bases/{kb_id}/documents` | O F |
| `POST /knowledge-bases/{kb_id}/embed` | O F |
| `GET /knowledge-bases/{kb_id}/expected` | O F A |
| `POST /knowledge-bases/{kb_id}/expected` | O F |
| `DELETE /knowledge-bases/{kb_id}/expected/{eid}` | O F |
| `PATCH /knowledge-bases/{kb_id}/expected/{eid}` | O F |
| `POST /knowledge-bases/{kb_id}/exports` | O F |
| `POST /knowledge-bases/{kb_id}/publish` | O F |
| `GET /knowledge-bases/{kb_id}/quality` | O F A |
| `POST /knowledge-bases/{kb_id}/reindex` | O F |
| `POST /knowledge-bases/{kb_id}/search` | O F A |
| `GET /knowledge-bases/{kb_id}/status` | O F A |
| `GET /knowledge-bases/{kb_id}/unregistered` | O F A |
| `GET /knowledge-bases/{kb_id}/versions` | O F A |

#### `ledger`

| Route | Roles |
|---|---|
| `GET /ledger/public-key` | none (unauthenticated) |

#### `mandates`

| Route | Roles |
|---|---|
| `GET /mandates` | O F A |
| `POST /mandates` | O F |
| `POST /mandates/import-csv` | O F |
| `DELETE /mandates/{mandate_id}` | O F |
| `GET /mandates/{mandate_id}` | O F A |
| `PATCH /mandates/{mandate_id}` | O F |
| `GET /mandates/{mandate_id}/history` | O F A |
| `POST /mandates/{mandate_id}/reject` | O F |
| `POST /mandates/{mandate_id}/sources` | O F |
| `DELETE /mandates/{mandate_id}/sources/{source_id}` | O F |
| `POST /mandates/{mandate_id}/validate` | O F |

#### `model-profiles`

| Route | Roles |
|---|---|
| `GET /model-profiles` | O F A |
| `POST /model-profiles` | O F |
| `DELETE /model-profiles/{profile_id}` | O F |
| `GET /model-profiles/{profile_id}` | O F A |
| `PATCH /model-profiles/{profile_id}` | O F |
| `POST /model-profiles/{profile_id}/test` | O F |

#### `ready`

| Route | Roles |
|---|---|
| `GET /ready` | none (unauthenticated) |

#### `registry-reviews`

| Route | Roles |
|---|---|
| `GET /registry-reviews` | O F A |

#### `report-versions`

| Route | Roles |
|---|---|
| `GET /report-versions/{version_id}` | O F A |
| `GET /report-versions/{version_id}/artifacts/{fmt}` | O F A |
| `PUT /report-versions/{version_id}/content` | O F |
| `POST /report-versions/{version_id}/publish` | O F |

#### `reports`

| Route | Roles |
|---|---|
| `GET /reports` | O F A |
| `POST /reports` | O F |
| `GET /reports/compare-exercises` | O F A |
| `POST /reports/import` | O F |
| `GET /reports/{report_id}` | O F A |
| `GET /reports/{report_id}/compare` | O F A |
| `GET /reports/{report_id}/document` | O F A |
| `GET /reports/{report_id}/findings` | O F A |
| `POST /reports/{report_id}/findings` | O F |
| `GET /reports/{report_id}/links` | O F A |

#### `scenarios`

| Route | Roles |
|---|---|
| `GET /scenarios` | O F A |
| `POST /scenarios` | O F |
| `POST /scenarios/import` | O F |
| `DELETE /scenarios/{scenario_id}` | O F |
| `GET /scenarios/{scenario_id}` | O F A |
| `PATCH /scenarios/{scenario_id}` | O F |
| `POST /scenarios/{scenario_id}/archive` | O F |
| `POST /scenarios/{scenario_id}/clone` | O F |
| `GET /scenarios/{scenario_id}/export.yaml` | O F A |
| `GET /scenarios/{scenario_id}/injects` | O F A |
| `POST /scenarios/{scenario_id}/injects` | O F |
| `PUT /scenarios/{scenario_id}/injects/order` | O F |
| `GET /scenarios/{scenario_id}/lint` | O F A |

#### `scorecard`

| Route | Roles |
|---|---|
| `GET /scorecard/exercises/{exercise_id}` | O F A |
| `PUT /scorecard/exercises/{exercise_id}` | O F |
| `POST /scorecard/exercises/{exercise_id}/assess` | O F |

#### `seats (player seat)`

| Route | Roles |
|---|---|
| `GET /seats/me` | O P |
| `POST /seats/me/ask-legal` | O P |
| `POST /seats/me/decision` | O P |
| `POST /seats/me/post` | O P |
| `POST /seats/me/search` | O P |
| `GET /seats/me/task` | O P |

#### `tokens`

| Route | Roles |
|---|---|
| `GET /tokens` | O |
| `POST /tokens` | O F |
| `DELETE /tokens/{token_id}` | O F |

#### `verify`

| Route | Roles |
|---|---|
| `GET /verify/reform/{sha256}` | none (unauthenticated) |

#### `workspaces`

| Route | Roles |
|---|---|
| `POST /workspaces` | none (unauthenticated) |
| `GET /workspaces/current` | O F A Ob P |
| `PATCH /workspaces/current` | O |
