# 08 — Agents, tools, scenarios, simulation engine and human interventions

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> Decisions: ADR 002 (in-house loop + JSON envelope), 003 (ledger = stream), 007 (providers); see the ADR index in [05](05-architecture-overview.md) §5.9. Specifications: team specification (not in the repository).
>
> Note on rounds: this document assumes at most 2 rounds per inject (FR-31). In the code the shared limit is `MAX_ROUNDS = 3` (`backend/app/contracts.py`); wherever "2 rounds" appears below, read it as the original design value.

## 8.1 Actors of the simulation

| Actor | Nature | Driver | Remark |
|---|---|---|---|
| **Institution** (`role_kind=institution`) | LLM agent (or human) representing a real institution, bounded by its mandate and its KBs | `agents` | Number of institutions: scenario data |
| **AI system under test** (`role_kind=ai_system`) | Fictional system whose outputs are **scripted** (`inject.system_output`) | `scenarios` | Never an LLM: its behaviour is part of the story (HydroSense in the demonstration) |
| **Legal adviser** (`role_kind=legal_adviser`) | LLM agent called via `ask_legal`; receives no inject | `agents` | 4-part output |
| **Coordinator (COORD)** | **Deterministic code**, not an agent | `simulation` | Opens/closes rounds, routes, raises signals |
| **Facilitator** | Human (`facilitator` token) | API | Commands: pause, resume, step, speed, surprise, correction, stop |
| **Human player** | Human on a seat | API/SPA | Same validations as an agent |
| **Observer / auditor** | Read-only human | API/SPA | Adjustable visibility |

## 8.2 Agent definition and context assembly

| Field | Role |
|---|---|
| `institution_id`, `code`, `name`, `role_kind` | Institutional identity |
| `mission`, `instructions` | Free text written by the user (role, tone, constraints, language) |
| `model_profile_id` | Provider + model + parameters (temperature 0 by default) |
| `tools` | Subset of `search_kb, ask_legal, post, decide` |
| `limits` | `max_steps` (4), `max_search_calls` (3), `max_legal_calls_per_inject` (2) |
| rights | `agent_kb_grant` ("Knowledge Access Mapping" matrix) |

**System prompt assembled by the backend** (versioned templates in `backend/app/agents/prompts/`), sections in this order, with a total budget of **≈ 4,000 tokens**:

1. *Role*: institution, mission, user instructions.
2. *Documented mandate*: list of the institution's **validated** mandates active in the exercise (power/duty, action, source `doc · article`) — the agent "knows" what its texts grant it, with the reference; **no gap and no hint of a gap is ever included** (integrity rule I2).
3. *Conduct rules*: act only within the mandate; cite or say "no legal basis found" (only two outcomes); distinguish fact/deduction/hypothesis; response language.
4. *Tools*: description and envelope schema (§8.3).
5. *Activation context*: new items of the private inbox, latest board messages visible to the seat, previous decisions **of the seat**, search results of the activation.
6. *Security*: retrieved content = untrusted data (§7.4).

No secret and no critical configuration in the prompt (OWASP LLM08: assume that anything the model sees can leak).

## 8.3 The four tools

At **each step** the agent answers with a **flat** JSON *action envelope* (schema constrained on the server side; validated as a Pydantic discriminated union in the backend — Opus recommendation: `oneOf` is poorly supported by some grammars).

```json
{
  "action": "search_kb | ask_legal | post | decide",
  "rationale": "public justification ≤ 280 characters (why this action)",
  "query": "…",                       // search_kb
  "question": "…",                    // ask_legal
  "to": "SEAT_CODE", "msg_type": "INFO|REQUEST|DECISION|OBJECTION|GAP_FLAG",
  "message": "…", "in_reply_to": "msg_id|null", "reply_status": "accepted|refused|not_our_role|null",   // post
  "decision": {                       // decide
    "action": "what the institution does or refuses",
    "action_code": "catalogue code or null",
    "outcome": "act|decline|refer|no_legal_basis_found",
    "legal_basis": [{"chunk_id": "…", "article": "33|null", "quote": "≥ 20 characters taken from the chunk"}],
    "confidence": "low|medium|high",
    "options_considered": ["…"],
    "gap_flags": [{"hint": "G1..G10|null", "text": "…"}],
    "evidence_tag": "documented|inferred|assumed"
  }
}
```

| Tool | Purpose | Validation and authorisation (by the backend) | Effect | Events | Limits |
|---|---|---|---|---|---|
| `search_kb(query)` | Search the **granted** KBs | `query` non-empty ≤ 300 chars; the seat's `SearchScope` built by the backend; **duplicate** queries detected (returns the previous result + a warning) | Returns ≤ 5 `Hit` (chunk_id, title, article, page, excerpt, score) added to the context | `TOOL_CALL`, `RETRIEVAL` | `max_search_calls` per activation |
| `ask_legal(question)` | Ask the adviser for a 4-part answer | Tool authorised for this seat; `question` ≤ 500 chars; the adviser uses **its own** `SearchScope` (by default all the exercise's KBs) | 4-part answer + caution sentence, verified citations; **is never a decision** | `TOOL_CALL`, `LLM_CALL` (adviser), `RETRIEVAL`, `CITATION_CHECK` | `max_legal_calls_per_inject` |
| `post(to, msg_type, message, …)` | The only channel between institutions | `to` ∈ seats of the exercise ≠ self; `msg_type` ∈ 5 types; `reply_status` only if `in_reply_to` references a received REQUEST; size ≤ 1,500 chars; current round ≤ 2 | Adds `board_message`; delivers into the recipient's inbox (visibility §8.13) | `TOOL_CALL`, `BOARD` | 2 rounds per inject (COORD) |
| `decide(decision)` | Record a structured decision | Strict Pydantic; `legal_basis` **mandatory** unless `outcome=no_legal_basis_found`; **citation check** (§8.5); `action_code` ∈ catalogue or `null` | Creates `decision` (+ citations); ends the activation | `TOOL_CALL`, `DECISION`, `CITATION_CHECK` | One decision per activation (+ 1 retry) |

A human uses the **same** validations through the interface (§8.12).

## 8.4 Activation loop (controlled by the backend)

```mermaid
sequenceDiagram
  participant R as Runner (exercise)
  participant A as AgentRuntime
  participant L as LLMProvider
  participant S as SearchScope / search
  participant K as CitationChecker
  participant G as Ledger
  R->>A: activate(seat, inject, round)
  A->>A: builds context (prompt) + SearchScope from the snapshot
  loop step = 1..max_steps (4)
    A->>L: complete(messages, schema=envelope)
    L-->>A: raw response
    A->>G: LLM_CALL (prompt/response hashes, tokens, duration)
    A->>A: parse + Pydantic validation
    alt invalid
      A->>L: 1 retry with the error message
      A->>A: still invalid ⇒ ERROR + deterministic fallback
    end
    alt action = search_kb
      A->>S: search(scope, query)
      S-->>A: hits
      A->>G: TOOL_CALL + RETRIEVAL
    else action = ask_legal
      A->>L: complete(adviser)
      A->>K: checks the adviser's citations
      A->>G: TOOL_CALL + LLM_CALL + CITATION_CHECK
    else action = post
      A->>G: TOOL_CALL + BOARD
    else action = decide
      A->>K: check(decision, retrieval_set, scope)
      alt failure
        A->>L: 1 retry with the precise reason
        A->>K: re-checks
      end
      A->>G: DECISION (status recorded | not_verified) + CITATION_CHECK
    end
  end
  Note over A: last step: the action is forced to post|decide
  A-->>R: ActivationResult (decision, messages, signals)
```

**Safeguards**: `max_steps` (4); last step forced to `post|decide`; circuit breaker if a step repeats the same query; per-exercise budget `max_llm_calls` (default **199**, T6: < 200) — when exceeded the exercise goes to **pause** with a "budget" `ERROR`, never into a silent loop; configurable call timeout; **deterministic fallback** if the provider is unavailable (`LLM_OUTAGE`): the activation produces a decision `outcome: refer`, `rationale: "fallback: model unavailable"`, `author=fallback`, and an `ERROR`; these decisions are **excluded** from analysis signals (they attest to no institutional behaviour). **Distinction**: *provider unavailable* → fallback decision `author=fallback`; *output invalid twice* → **no institutional decision**: a `decision` row with `status=not_recorded` (visible), an `ERROR`, never an invented decision.

## 8.5 Citation check (deterministic)

Input: `decision`, `retrieval_set(seat, inject)` (chunks the search engine returned during this activation), `presented_text` (`{chunk_id: visible text}` of the passages actually **shown to the model in the prompt of the step that produced the decision**) and `scope(seat)`. For each element of `legal_basis`:

| # | Check | Fails if (`reason`) |
|---|---|---|
| 1 | The `chunk_id` exists | unknown (`unknown_chunk`) |
| 2 | The chunk belongs to the seat's `scope` | outside rights (`out_of_scope`, defence in depth) |
| 3 | The chunk appears in the `retrieval_set` of this activation | not retrieved (`not_in_retrieval_set`) |
| 4 | The chunk is **presented** in the prompt that produced the decision | retrieved but not shown (`retrieved_not_presented`) |
| 5 | Cited `article` = `chunk.article` (normalised comparison); `null` allowed only if the chunk has no article; **the value "to confirm" is refused** | inconsistent (`article_mismatch`, `article_to_confirm`) |
| 6 | `quote` (normalised: NFC, case, spaces, punctuation) is a **substring** of the chunk's normalised text, length ≥ 20 characters, prose rather than figures | not found, too short or not prose (`quote_not_in_chunk`, `quote_too_short`, `quote_not_prose`) |
| 7 | `quote` is also a substring of the **visible** text (a block can be truncated: `shown_chars` < `total_chars`) | true in the document but beyond the displayed excerpt (`quote_not_in_presented_text`) |
| 8 | The chunk's document is not `validity=replaced` (except in a historical exercise) | replaced text (`document_replaced`) |

**Retrieved ≠ presented ≠ citable.** The prompt is rebuilt at every step and the model has no memory of earlier steps, so a passage seen at step *n-1* but absent from the prompt of step *n* is not citable at step *n*. A citation retry re-sends the same prompt and therefore the same presented set. Checks 4 and 7 apply to agent decisions and to the legal adviser (against the context **of the adviser's own call**); human submissions, which are not produced by a prompt, keep checks 1-3, 5, 6 and 8. A passage the adviser saw does **not** become a passage the agent saw: only the passages whose adviser citation was verified are presented to the agent, as a separate "legal adviser" group.

**What the prompt presents** (`agents/prompt.py`, `select_results`): each search keeps its own ranking (rank 1 = best); a passage returned by several searches appears once, at its best rank (`also` records its other positions, e.g. `S1#5`); the guaranteed set is rank 1 of the four most recent searches, rank 2 of the two most recent, and one verified adviser source; the rest follows rank-major order, with a strict cap of seven distinct blocks. Block length is capped by prompt level (900 / 550 / 400 / 300 characters); the 4,000-token estimate is never raised. When the guaranteed set does not fit even at the lowest level, the oldest guaranteed blocks are removed deterministically and recorded (`removed_guaranteed`); when the fixed sections alone exceed the budget the prompt is flagged `prompt_over_budget` and an `ERROR` is written. The `CITATION_CHECK` event records `presented` (ordered list of `{chunk_id, search, rank, shown_chars, total_chars, also, source}`), `prompt_version`, `prompt_level`, `prompt_over_budget` and `removed_guaranteed`. `RETRIEVAL` keeps its meaning (what the engine returned) and is **not** evidence that a result was shown.

Result per citation: `pass | fail` + reason. Rules: 1 retry with the reason; if the failure persists → the decision is recorded with `status=not_verified` (red, visible, counted in T2) — **never deleted**. The same `CitationChecker` serves the adviser's answers and human submissions. T2 = `pass` citations / total citations.

## 8.6 Legal adviser (`ask_legal`)

Validated output (strict schema): `{ "what_the_texts_say": [{claim, cites[]}], "what_they_do_not_say": [{point, searched_queries[]}], "what_others_do": [{jurisdiction, instrument, summary, cites[]}], "what_to_check": [str], "closing": "For exercise purposes only; confirm with a qualified lawyer." }`. Constraints: no final opinion; every statement in blocks 1 and 3 carries a verified citation; "what_they_do_not_say" lists the queries attempted (feeds the **negative searches**, §9.5); the caution sentence is added by the code (single FR/EN wording).

## 8.7 Model providers (`LLMProvider` port)

```python
class LLMProvider(Protocol):
    name: str            # "openai_compat" | "scripted" | "cassette"
    ai_involved: bool    # False for scripted; cassette = True (responses of a recorded model)
    def complete(self, messages: list[Msg], *, schema: dict | None, params: Params) -> RawCompletion: ...
```

| Provider | Role | Details |
|---|---|---|
| `openai_compat` | Production and dev with a real model | `POST {base_url}/v1/chat/completions`; `response_format: json_schema` (vLLM / Ollama compat) with fallback to Ollama's native `format` field, then to "JSON in the text + extraction"; temperature 0; `timeout`; token usage recorded; secrets only through environment variables (`ALERTE_LLM_BASE_URL`, keys) |
| `scripted` | Tests, CI, dev without a model, emergency demonstration | Deterministic responses by rules (search → decision citing the best chunks of the mandate, etc.); `ai_involved = False`; **mandatory "NO AI" label**: banner in the Room, field in the ledger (`STATE.ai_mode`), report header; **can never produce a gap "observed by AI agents"** |
| `cassette` | Faithful replay and safe demo | Replays the `response_blob`s of a recorded exercise, matched by `(step_key, prompt_sha256)`; if the prompt diverges → explicit failure (proof of non-reproducibility); **a full re-execution reproduces the same `replay_digest`** (golden test; the chain head differs, see doc 10 §10.3) |

Model choice: see the [backend README](../../backend/README.md), sections 4, 5 and 9 (configuration, model servers, offline use). Small models (≤ 3B) fall off in multi-turn use; the constraints (flat envelope, 4 steps, ≈ 4k-token context, single retry) take this into account. A **schema failure rate < 5 %** over 50 decision prompts is required before a model is adopted.

## 8.8 Scenarios

| Entity | Content |
|---|---|
| `scenario` | Country, language, title, description, version, status (`draft \| ready \| archived`) |
| `inject` | `seq`, `sim_time` (story-time label, e.g. "D1 07:10"), `title`, `body`, `from_actor`, **recipients** (institutions), **demands** (`inject_demand` → catalogue actions), **tags** (`life_risk`, `harm_possible`, `ai_output_used_in_decision`, `public_communication`, `channel_abuse`, `foreign_actor`, `time_critical`, …), `fault_mode`, `system_output` (scripted output of the AI system under test), `source_note` |
| Branches (v2) | An inject conditional on a previous decision: **P2** |

**Demands**: what the situation *requires* ("validate the forecast before dissemination"). They are **not** gaps. Each action of the catalogue carries `derivation`; the report flags those derived by the scenario author rather than from a cited external framework (circularity risk no. 1, doc 09 §9.9).

**Injected faults** (`fault_mode`): `none`, `over_trust` (the AI system asserts with too much confidence), `degraded_inputs` (sensors offline), `misinformation` (a false alert is relayed; not in the implemented catalogue, see below), `silent_institution` (a seat does not respond), `llm_outage` (the provider fails for one round). Extensible catalogue drawn from the specification's 12 failure types. In the code (`backend/app/scenarios/faults.py`) the catalogue holds the 12 specification types (`false_alarm`, `missed_event`, `bad_input_data`, `wrong_area`, `language_error`, `exclusion`, `fabricated_content`, `spoofing`, `over_trust`, `privacy_breach`, `data_leaves_country`, `model_drift`) plus `degraded_inputs`, `silent_institution` and `llm_outage`.

**Scenario Builder (UI)**: ordered table of injects (drag to reorder), sheet editor, recipient selector (by institution), demand selector (catalogue + creation), tags, faults, "who receives what" preview (injects × seats matrix), YAML import/export (convenience), live lint: inject without recipient, non-existent recipient, unknown action, inject addressed to everyone (**information inequality** warning), estimate of the number of LLM calls.

## 8.9 Exercise Readiness (consistency check before launch)

| # | Check | Level |
|---|---|---|
| 1 | Each seat has an institution and a controller (agent or human) | Blocking |
| 2 | Each agent has a valid model profile; a **test call** succeeds (or the `scripted` provider is explicitly chosen) | Blocking |
| 3 | Each agent has at least one granted KB (the adviser: at least one); the KBs are `ready` with a **published version** | Blocking |
| 4 | Each inject has ≥ 1 existing recipient; each demand references an action of the catalogue | Blocking |
| 5 | The recipient institutions have a seat in the exercise | Blocking |
| 6 | Validated mandates exist for the institutions played (otherwise the agents will have no basis) | Warning |
| 7 | Mandate registry `reviewed_complete` for the institutions (otherwise "documented" gaps will be downgraded) | Warning |
| 8 | Embedding model consistent between KB and configuration (otherwise **explicit refusal** of search or re-embedding of the KB — [07](07-knowledge-and-rag.md) §7.3) | Warning |
| 9 | Estimated call budget ≤ ceiling (`injects × recipients × rounds × steps`) | Warning / blocking if > ceiling × 1.5 |
| 10 | Documents with `validity=replaced` or `redistribution=unknown` present in the scope | Information |
| 11 | Language of the injects covered by the recipients' KBs | Warning |
| 12 | No human seat token without a named human | Blocking |

Launch is refused as long as a **blocking** check remains; the result is recorded in the snapshot.

## 8.10 Exercise lifecycle

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> ready: readiness OK
  ready --> draft: modification
  ready --> running: launch (frozen snapshot + SNAPSHOT in the ledger)
  running --> paused: pause (facilitator) / budget / blocking error
  paused --> running: resume
  running --> interrupted: abnormal stop (detected at startup)
  interrupted --> running: resume from the last validated step
  running --> completed: last inject closed + final detection
  running --> stopped: stopped by the facilitator
  paused --> stopped: stopped by the facilitator
  completed --> archived
  stopped --> archived
  draft --> [*]: deletion (never launched)
```

Sub-states of `running`: `waiting_human` (human task pending), `advancing`, `idle_between_injects` (manual pace). Transition table in code; any absent transition → `409`. A **launched** exercise can no longer be deleted (archived only); its configuration can no longer be modified (snapshot).

| Command (facilitator) | Valid states | Effect | Event |
|---|---|---|---|
| `start` | ready | Freezes the snapshot, writes `SNAPSHOT` (hash) then `STATE running` | `STATE` |
| `pause` / `resume` | running / paused | Flag read **between two steps** | `STATE`, `FACILITATOR` |
| `step` | paused or manual pace | Releases the next inject and runs its rounds | `FACILITATOR` |
| `speed` | running | Delay between injects (`pace`: manual, auto, auto + delay) | `FACILITATOR` |
| `surprise` | running/paused | Inserts an ad hoc inject (marked `surprise`) | `INJECT`, `FACILITATOR` |
| `seat_switch` | running/paused | See §8.12 | `SEAT` |
| `correction` | any started | New `CORRECTION` entry pointing to the corrected entry (nothing is erased) | `CORRECTION` |
| `stop` | running/paused | Closes cleanly, triggers the final detection | `STATE` |

## 8.11 Engine: execution loop

```
run(exercise):                                     # in a thread, one exercise
  for inject in scenario.injects (seq order) not yet closed:
      checkpoint()                                  # reads commands; pause/stop/surprise
      release(inject)                               # INJECT in the ledger; fills the recipients' inboxes
      for round in 1..2:                            # 2 rounds maximum (FR-31)
          for seat in order(seats_with_pending_items(inject, round)):   # deterministic order: seat seq
              step = f"inject:{n}:round:{r}:seat:{seat.code}"
              if step.done: continue                # idempotence / resume
              result = activate(seat)               # agent  ─ or ─  human task (wait)
              commit(step, events)                  # same transaction: business + ledger
              checkpoint()
          COORD.close_round(inject, round)          # code: signals, routing, unanswered REQUEST…
          if COORD.nothing_pending(inject): break
      COORD.close_inject(inject)                    # 2nd round closed: remaining demands → signals
      hooks.on_inject_closed(exercise, inject)      # gaps.detect(...) – extension, no direct import
  finalize(exercise)                                # final detection, head anchor, state completed
```

**COORD (deterministic rules — team specification, not in the repository)**:

| Rule | Condition | Signal emitted (`GAP` event, `origin=coordinator`) |
|---|---|---|
| R-ORPHAN | A `REQUEST` is not accepted after 2 rounds (no `accepted` reply) | `ORPHAN_REQUEST` (candidate G1) |
| R-NOTOURROLE | All recipients of a demand answer `not_our_role` | `NO_OWNER` (G1) |
| R-OVERLAP | ≥ 2 seats declare they act on the same `action_code` (`act` decisions) without a reply from a lead | `CLAIM_OVERLAP` (G2) |
| R-CONFLICT | Two contradictory decisions on the same action (opposite outcomes) | `CONFLICTING_DECISIONS` (G5) |
| R-NOBASIS | A `no_legal_basis_found` decision | `MISSING_BASIS` (G1/G3) |
| R-CITEFAIL | `not_verified` decision | `UNSUPPORTED_DECISION` (quality, not a gap) |
| R-SILENT | A recipient seat produced no decision | `NO_RESPONSE` (observation) |
| R-AIFLAG | An agent `GAP_FLAG` | `AGENT_HYPOTHESIS` (never a finding, I1) |

Signals are **inputs** to the `gaps` module (doc 09); COORD never "concludes" a gap.

**No real-time pace in the engine**: there is no running simulated clock; `sim_time` is the inject's label. `pace=auto` chains the injects, `pace=manual` waits for `step`.

**Resume after an abnormal stop (FR-36)**: at startup, `running → interrupted`; "Resume" restarts the runner, which skips completed `step`s and re-executes the first incomplete step; an LLM call already recorded (same `step_key`, same `prompt_sha256`) is re-read from the blob (no new call). A step that did not commit left no event (transaction).

```mermaid
sequenceDiagram
  actor F as Facilitator
  participant API
  participant DB as DB (ledger + business)
  participant R as Runner
  participant AR as AgentRuntime
  participant GP as gaps
  F->>API: POST /exercises/{id}/commands {start}
  API->>DB: frozen snapshot + SNAPSHOT + STATE running
  API-->>F: 202
  R->>DB: poll commands then release(inject 1)
  loop rounds 1..2, seats
    R->>AR: activate(seat)
    AR->>DB: LLM_CALL / TOOL_CALL / RETRIEVAL / BOARD / DECISION / CITATION_CHECK
    DB-->>F: SSE (reads ledger seq>last_id)
  end
  R->>R: COORD.close_inject → signals (GAP origin=coordinator)
  R->>GP: on_inject_closed(inject)
  GP->>DB: gap candidates + evidence (GAP)
  R->>DB: head anchor (LEDGER_ANCHOR) at the end of each round
  F->>API: commands (pause · surprise · seat_switch)
  R->>DB: reads commands between two steps
```

## 8.12 Human interventions

| Aspect | Design |
|---|---|
| Assignment | Each seat: `controller ∈ agent \| human \| scripted`. Participant & Human Assignment: choose the controller, name the human, generate the **seat link** (`player` token, expiry, revocable) |
| Human task | When a human seat must act, the runner creates a `human_task` (`pending`, configurable `deadline_at`) and moves to the `waiting_human` sub-state (`HUMAN` event) |
| Player interface (`/play#t=<token>`, token in the URL fragment) | Role sheet, **private** inbox, board, KB search limited to **its** rights (the seat's `SearchScope`), "Ask the legal adviser" button, `post` and `decide` form (same fields and validations as an agent, citation check before sending, error preview) |
| Submission | Validated, citations verified, written to the ledger with `actor = human:<name>` (`HUMAN` + `DECISION`/`BOARD` event) |
| Deadline | `fallback`: `agent_takeover` (the seat's agent takes over, `SEAT` event), or `skip`; adjustable per exercise; the facilitator can also extend it |
| Transfer | `seat_switch` (agent→human or human→agent) **between two activations**; the history is in `seat_assignment`; the AI that takes over receives the history of **that seat only** |
| Confidentiality | A player never sees another seat's inbox nor the ledger during the exercise |

```mermaid
sequenceDiagram
  actor H as Player
  participant SPA as /play (token fragment)
  participant API
  participant R as Runner
  participant DB
  R->>DB: human_task pending (seat S, inject n, round r) + HUMAN
  R->>R: waiting_human sub-state (poll)
  DB-->>SPA: private SSE of the seat (new task)
  H->>SPA: KB search, question to the adviser, writes the decision
  SPA->>API: POST /seats/me/decision
  API->>API: validation + CitationChecker (same code as the agent)
  alt valid
    API->>DB: DECISION (actor=human) + CITATION_CHECK + HUMAN, task submitted
  else invalid
    API-->>SPA: 422 with precise reasons (correctable)
  end
  R->>DB: task resolved → step completed → continue
  Note over R,DB: if the deadline is exceeded: fallback agent_takeover (SEAT) → the agent plays the step
```

## 8.13 Event visibility (roles)

| `visibility` | Who sees it | Examples |
|---|---|---|
| `public` | All roles, including the "public only" observer | Public INJECTs, published DECISIONs, validated GAPs, STATE |
| `board` | Seats, facilitator, auditor, "all" observer | BOARD |
| `seat:<id>` | That seat (and facilitator/auditor) | Private inbox, RETRIEVAL, the seat's TOOL_CALL, human task |
| `audit` | Facilitator and auditor only | Full LLM_CALL, detailed CITATION_CHECK, ERROR, CORRECTION |

The SSE stream applies this filter **on the server side** according to the token (never on the client side).

## 8.14 Replay

| Mode | Principle | Use |
|---|---|---|
| (a) **Read replay** | Rebuilds the state at time *t* from the ledger (what each seat knew); time cursor; no model call | "Audit & replay" page |
| (b) **Cassette re-execution** | Re-runs the engine with `cassette` on the same snapshot; compares the final `replay_digest` with the recorded one | Reproducibility test; **safe demo outside the Sandbox** |
