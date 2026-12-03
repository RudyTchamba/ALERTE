# Contracts between modules (backend)

Reference document for parallel development. **Do not modify without the coordinator's agreement.**

## Common rules
* Python 3.12, venv `backend/.venv`: always `backend/.venv/bin/python -m …` (Windows: `.venv\Scripts\python`). Never a global install.
* Tests: `cd backend && .venv/bin/python -m pytest tests/<module> -q`. Each module ships its own tests. **No simulated test is evidence of AI behaviour.**
* A module writes **only its own tables**; it reads the others through their **services** (functions listed below). The SQLAlchemy models live in `app/<module>/models.py` (Base = `app.core.db.Base`).
* Isolation: every query filters by `workspace_id`; an object from another workspace → **404**.
* API: FastAPI router in `app/<module>/router.py` (variable `router`, **without** the `/api/v1` prefix, which `main.py` adds), Pydantic schemas in `schemas.py`, logic in `service.py`. Auth: `Depends(require_role(...))` from `app.core.auth` (`owner` is always allowed). Session: `Depends(get_session)`. Errors: `AppError`/`NotFound`/`Conflict`/`Unprocessable`/`Forbidden` from `app.core.errors`.
* Registration at startup: `app/<module>/setup.py` with `register(ctx)` (services in `ctx.services[...]`).
* Identifiers: `app.core.ids.new_id()` (ULID text, 26 characters). Dates: `app.core.db.utcnow()`. Blobs: `ctx.blobs` (`app.core.blobs.BlobStore`). Jobs: `ctx.jobs.submit(kind, fn, workspace_id=…)`.
* Ledger: `ctx.service("ledger").append(session, exercise_id, type, actor, payload, seat_id=…, sim_time=…, visibility=…)` — **only the simulation writes exercise events**.
* No secrets and no absolute paths in the database. Lint: `.venv/bin/python -m ruff check app tests`.

## Exposed services (contractual signatures)
* `workspaces.service`: `get_institution(session, workspace_id, id)`, `list_institutions(session, workspace_id, country_id=None, include_archived=False)`, `register_reference_guard(fn(session, kind, id)->bool)`.
* `knowledge` (registered as `ctx.services["search"]`: an object implementing `contracts.SearchService`); `ctx.services["knowledge"]`: `published_document_version_ids(session, workspace_id, kb_ids) -> set[str]`, `kb_overview(session, workspace_id, kb_id) -> dict`, `get_chunk(session, chunk_id) -> dict|None`, `chunk_in_scope(session, chunk_id, scope) -> bool`.
* `agents` (`ctx.services["agents"]`): `export_agent_snapshot(session, workspace_id, agent_id) -> dict`, `kb_grants(session, workspace_id, agent_id) -> list[str]`, `runtime() -> AgentRuntimePort` (implements `contracts.AgentRuntimePort`), `ask_legal`/tools internal to the runtime.
* `scenarios` (`ctx.services["scenarios"]`): `export_scenario_snapshot(session, workspace_id, scenario_id) -> dict`, `readiness_scenario_checks(session, workspace_id, scenario_id) -> list[dict]`.
* `mandates` (`ctx.services["mandates"]`): `export_active_mandates(session, workspace_id, institution_ids, document_version_ids) -> list[dict]`, `registry_state(session, workspace_id, institution_id) -> str`.
* `simulation`: registers `ctx.services["exercise_guard"] = fn(session, principal, exercise_id)` (raises NotFound/Forbidden); calls `ctx.services["gap_engine"].on_inject_closed(session, exercise_id, inject_ref)` and `.on_exercise_finished(session, exercise_id)` if they exist.
* `gaps` (`ctx.services["gap_engine"]`): `on_inject_closed(...)`, `on_exercise_finished(...)`, `detect(session, exercise_id) -> list[dict]`.
  * Negative search (D2): reads `ctx.services["knowledge"]` (`kb_overview`, `coverage`, `get_chunk` → `language`, optional `term_roots(text) -> frozenset[str]`) and `ctx.services["search"]` (`search(scope, query, k, filters=SearchFilters(languages))` → `Hit.signals = {lexical, dense, degraded}`). Missing `term_roots` ⇒ term coverage `None` (never `0`). Result states: `strong_hit | weak_hit | no_hit | inconclusive | unavailable`; `GET /gaps/{id}` → `negative_searches[]` exposes `verdict` (stored), `effective_verdict` (cautious reading: a row with `neg_version = null` is `inconclusive`, `legacy = true`), `reasons`, `measures`, `statement` (fr), `statement_en`. No calibration is shipped (`constants.CALIBRATION = None`): searches stay `inconclusive`.
  * Ledger input for the retrieval-artefact cause: `CITATION_CHECK.presented` (D1) when present, else `RETRIEVAL.results` (ledgers written before D1).
* `reports`, `evaluation`: expose their routers; `evaluation.service.compute_t2(session, exercise_id)`, `compute_t6(...)`.

## Exercise snapshot (canonical JSON frozen at launch; table `exercise_snapshot.payload`)
```json
{"workspace_id": "...", "exercise": {"id": "...", "code": "...", "title": "...", "ai_mode": "ai|scripted|cassette", "settings": {...}},
 "scenario": {"id": "...", "code": "...", "title": "...", "language": "fr",
   "injects": [{"inject_ref": "inj-001", "seq": 1, "sim_time": "D1 06:00", "title": "...", "body": "...", "from_actor": "...",
                "recipients": ["<institution_id>"], "tags": ["life_risk"], "demands": [{"action_code": "...", "derivation": "referential|scenario_author|agent_proposed", "justification": "..."}],
                "fault_mode": "none", "system_output": null}]},
 "institutions": [{"id": "...", "code": "MET", "name": "...", "kind": "agency", "country_id": "...", "domains": []}],
 "seats": [{"seat_id": "...", "code": "MET", "institution_id": "...", "controller": "agent|human|scripted", "agent": {"id": "...", "code": "...", "role_kind": "institution|ai_system|legal_adviser", "mission": "...", "instructions": "...", "tools": ["search_kb","ask_legal","post","decide"], "limits": {"max_steps": 4, "max_search_calls": 3, "max_legal_calls": 2}, "model_profile": {"provider": "...", "model": "..."}}}],
 "kb": [{"kb_id": "...", "code": "...", "name": "...", "document_version_ids": ["..."]}],
 "grants": {"<agent_id>": ["<kb_id>"]},
 "mandates": [{"id": "...", "institution_id": "...", "kind": "power|duty|lead|...", "action_code": "...", "description": "...", "procedure_status": "...", "sources": [{"document_version_id": "...", "chunk_id": "...", "article": "...", "page": 1, "quote": "..."}]}],
 "actions": [{"code": "...", "label": "...", "derivation": "...", "justification": "..."}]}
```
The gap engine reads this snapshot (never the live configuration tables) + the ledger.

## Event payloads (ledger)
* `INJECT` (public): `{inject_ref, seq, title, body, recipients:[seat_code], tags, fault_mode, surprise:false}`.
* `BOARD` (board): `{msg_id, from, to, msg_type, body, in_reply_to, reply_status, inject_ref, round}`.
* `DECISION` (public): `{decision_id, seat_code, inject_ref, round, action, action_code, outcome(act|decline|refer|no_legal_basis_found), confidence(low|medium|high), options_considered, gap_flags:[{hint,text}], rationale, evidence_tag(documented|inferred|assumed), legal_basis:[{chunk_id, article, quote, check(pass|fail), reason}], status(recorded|not_verified|not_recorded), author(agent|human|fallback)}`.
* `RETRIEVAL` (seat): `{query, scope_hash, results:[{chunk_id, score, rank}], signals:{lexical, dense, degraded}, source?}` (`source` = `legal_adviser` for an `ask_legal` search: those passages were seen by the adviser, not by the deciding agent; absent for the agent's own searches and for older ledgers).
* `LLM_CALL` (audit): `{provider, model, endpoint, step_key, request_blob_sha256, response_blob_sha256, tokens_in, tokens_out, ms, valid, retried}`.
* `TOOL_CALL` (seat): `{tool, args, rationale, ok, error}`. `CITATION_CHECK` (audit): `{decision_id|answer_id, citations:[{chunk_id, pass, reason}], presented:[{chunk_id, search, rank, shown_chars, total_chars, also, source}], prompt_version, prompt_level, prompt_over_budget, removed_guaranteed:[chunk_id]}`. `presented` is an ORDERED list (never a set: the canonical JSON refuses sets) of the passages actually shown in the prompt of the deciding step (agent decisions) or of the adviser's own call (`answer_id`); human decisions carry only `{decision_id, citations}`. Reasons: `unknown_chunk`, `out_of_scope`, `not_in_retrieval_set`, `retrieved_not_presented`, `article_mismatch`, `article_to_confirm`, `quote_too_short`, `quote_not_prose`, `quote_not_in_chunk`, `quote_not_in_presented_text`, `document_replaced`. `RETRIEVAL` lists what the engine returned, not what was shown.
* `GAP` (audit for signals, public for validated findings): `{origin_kind: rule|coordinator_signal|agent_hypothesis, signal, inject_ref, action_code, institutions:[institution_id], evidence:{...}, gap_id?}` with `signal` ∈ `ORPHAN_REQUEST|NO_OWNER|CLAIM_OVERLAP|CONFLICTING_DECISIONS|MISSING_BASIS|NO_RESPONSE|AGENT_HYPOTHESIS|UNSUPPORTED_DECISION`.
* `STATE` (public): `{from, to, reason}`; `SNAPSHOT` (audit): `{snapshot_sha256, commitment_sha256, ai_mode, readiness}`; `SEAT`, `HUMAN`, `FACILITATOR`, `CORRECTION`, `ERROR`: see architecture document 10, section 10.2.

## Contract additions
* `knowledge` also exposes (`ctx.services["knowledge"]`): `coverage(session, workspace_id, kb_ids) -> {"ratio": float|None, "expected": int, "present": int, "missing": [str]}` (expected vs present document coverage), `document_meta(session, document_version_id) -> dict|None` (code, title, type, jurisdiction, licence, redistribution).
* `mandates` also exposes: `action_exists(session, workspace_id, code) -> bool`, `list_actions(session, workspace_id) -> list[dict]`.
* `jobs`: the routes `GET /jobs/{id}` and `GET /jobs/{id}/stream` (progress SSE, `id` = counter) are defined in `app/knowledge/router.py`.
* SSE stream token: `POST /exercises/{id}/stream-token` → a single-use token valid for 60 s, passed as `?stream_token=` (never logged: `core.logging_setup` masks it).
* No dependency on a real model in unit tests; tests with a real AI carry `@pytest.mark.model` and are skipped unless `ALERTE_LLM_BASE_URL` / `ALERTE_EMBED_BASE_URL` are set.
