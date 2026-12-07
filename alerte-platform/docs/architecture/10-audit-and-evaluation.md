# 10 — Audit, Traceability and Evaluation

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> Official criterion C4: "transparency of agent reasoning through logs, chain-of-thought traces, and source attribution". Decision: the ledger is both the journal and the source of the SSE stream.

## 10.1 Principle: audit verifiable acts, not private reasoning

| What ALERTE records | What ALERTE does not require |
|---|---|
| The exact inputs of each model call (context, queries, retrieved chunks **with scores**) | Disclosure of the model's "internal reasoning" (unfaithful, unverifiable) |
| The raw model output, its validation, its rejections and retries | — |
| Actions (tools) and their results; structured decisions with **verified sources** | — |
| **Public `rationale`**: justification ≤ 280 characters *produced as a field of the action* (declared, hence controllable and kept) | — |

This is the answer to the "chain-of-thought traces" criterion: a complete, replayable **decision trace**, more reliable than a narrative of reasoning. To be explained on one slide for the jury.

## 10.2 Event catalogue (central contract — frozen first)

Common fields: `seq`, `exercise_id`, `type`, `actor` (`system | coord | facilitator | seat:<code> | human:<name> | legal`), `seat_id?`, `sim_time`, `real_time` (UTC), `visibility`, `payload` (JSON), `prev_hash`, `hash`.

In the code the 15 types are defined in `backend/app/audit/events.py`; the visibility values are `public`, `board`, `seat` and `audit`.

| Type | When | Payload (main keys) | Visibility |
|---|---|---|---|
| `SNAPSHOT` | At launch | `snapshot_sha256`, `kb_versions`, `ai_mode` (`ai \| scripted \| cassette`), `readiness` | audit |
| `STATE` | State change | `from`, `to`, `reason` | public |
| `INJECT` | Release of an event | `inject_id`, `title`, `body`, `recipients[]`, `tags`, `fault_mode`, `surprise` | public (or seat if targeted) |
| `SEAT` | Assignment/switch | `seat`, `from`, `to`, `human_name?`, `reason` | board |
| `RETRIEVAL` | Search by a seat | `query`, `scope_hash`, `hits[{chunk_id, score, rank}]`, `signals` | seat |
| `LLM_CALL` | Model call | `provider`, `model`, `params`, `prompt_sha256`, `response_sha256`, `tokens_in/out`, `ms`, `step_key`, `valid`, `retry` — **full prompt and response in `blob`** | audit |
| `TOOL_CALL` | Agent action | `tool`, `args`, `rationale`, `result_ref`, `ok`, `error?` | seat |
| `BOARD` | Message on the board | `msg_id`, `from`, `to`, `type`, `body`, `in_reply_to`, `reply_status` | board |
| `DECISION` | Recorded decision | full decision (`outcome`, `legal_basis[]`, `confidence`, `options`, `gap_flags`, `rationale`, `status`) | public (depending on the exercise) |
| `CITATION_CHECK` | Citation check | `decision_id\|answer_id`, per citation `{chunk_id, pass, reason}`; for agent decisions and adviser answers also `presented[]` (ordered, what the prompt really showed), `prompt_version`, `prompt_level`, `prompt_over_budget`, `removed_guaranteed[]` | audit |
| `GAP` | Candidate or signal | `origin` (`rule \| coordinator \| agent_hypothesis`), `gap_id?`, `signal`, `code`, `evidence_refs[]` | public for findings, audit for signals |
| `HUMAN` | Action of a human | `task_id`, `kind` (`task_opened \| submitted \| expired`), `by` | seat/audit |
| `FACILITATOR` | Facilitator command | `command`, `args` | audit |
| `CORRECTION` | Correction | `corrects_seq`, `reason`, `replacement?` — **the corrected entry remains** | audit |
| `ERROR` | Failure | `component`, `message`, `next_action` (e.g. "fallback decide", "pause") | audit |

Each event carries **provenance data** (engine version, `step_key`, model reference). Since prompts/responses are voluminous, they go into `blob` (addressed by SHA-256); the ledger keeps their fingerprint (the chain therefore covers their content).

## 10.3 Hash chain

```
canon(e)  = RFC8785_JCS({ exercise_id, seq, type, actor, seat_id, sim_time, real_time, visibility, payload })
hash(e)   = SHA256( prev_hash || 0x0A || canon(e) )                # chaining, domain separation
genesis   = SHA256( "ALERTE-LEDGER-v1:" || exercise_id )           # prev_hash of seq=1
```

The first `SNAPSHOT` event carries `snapshot_sha256`, which binds the snapshot to the chain. (The initial design also put `snapshot_sha256` into the genesis hash; the code, `backend/app/audit/ledger.py`, hashes only the prefix and the exercise id.)

* `seq` strictly increasing, **gap-free**; written in the **same transaction** as the business action, under a per-exercise write lock held until commit (the initial design called for `BEGIN IMMEDIATE`; the code uses the lock described in `ledger.py`).
* **SQLite triggers** `BEFORE UPDATE/DELETE` on `ledger_event` (refusal) — a defence against application errors, not against an administrator.

### Replay fingerprint (`replay_digest`) — distinct from the chain head

The **chain head** covers *everything* (including `real_time`, `ms` durations, run-specific ULID identifiers): it serves to detect tampering, not to compare two runs. For reproducibility (cassette replay, golden test) a **stable projection** of each event is computed: `(seq, type, actor_code, seat_code, sim_time, visibility, payload_stable)` where `payload_stable` removes `ms`, `real_time`, latencies, and replaces each entity identifier (ULID) by its **ordinal of appearance** in the exercise; the contents (prompts, responses, decisions, citations) are kept. `replay_digest = SHA256` chained over these projections. **Two runs of the same snapshot with the same cassette must produce the same `replay_digest`**; the `exercise_id` plays no part. The chain head, for its part, differs at each run (expected).

### Verification (`GET /exercises/{id}/ledger/verify`)

1. Recompute the `hash` of each event in order; compare with the stored `hash` and check `prev_hash`; 2. check there is no `seq` gap; 3. recompute the fingerprints of the referenced `blob`s; 4. compare the **head** (last `seq`, `hash`) with the **anchors**: table `ledger_anchor` + anchor file `data/anchors/<exercise>.jsonl` (append-only, written at the end of each round; **on the same volume as the database: this is not an external anchor**) + head included in each report; 5. result: `{ok, checked, first_bad_seq?, anchor_mismatch?, truncated_after_anchor?}` → **"intact"** or **"first altered entry no. N"**.

### Detection of modification and truncation

| Attack | Detected by |
|---|---|
| Modification of an event | Recomputed hash ≠ stored, or chain broken at `seq` N |
| Deletion of an event in the middle | `seq` gap / inconsistent `prev_hash` |
| **Deletion at the end** | Anchor: `anchor_seq > max_seq` or anchor hash absent → "truncated after the anchor" (P0: anchor in the database + file on the same volume + head in each exported report; P1: **Ed25519-signed** head exported **off the server**, key outside the database) |
| Complete rewrite of the chain | **Not detectable** if the attacker controls the database, the anchor files and the key — accepted limit |

Implementation note: Ed25519-signed anchors exist in the code (`backend/app/audit/signing.py`; public key at `GET /ledger/public-key`; test `test_signed_anchors_verify_and_tampered_anchor_is_detected` in `backend/tests/test_ledger.py`). Exporting the signed head off the server remains an operator action.

**Honest wording (to publish in the Audit page and the report)**: "*Any modification or deletion at the end is detectable from the last exported or published head. An administrator who controls the database, the anchor files and the signing key at the same time can rewrite the journal; to guard against this, export the signed head off the server.*" We do not say "tamper-proof".

## 10.4 Replay and decision trace

| Function | Detail |
|---|---|
| Read replay | State rebuilt (boxes, board, decisions, gaps) from the stored events, without a model; time cursor; "see what each seat knew". In the implementation, the Audit page rebuilds the state at a ledger position by re-reading the events returned by `GET /exercises/{id}/ledger`; the endpoint `GET /exercises/{id}/replay?until_seq=N` imagined in the design does not exist (planned, not implemented) |
| Cassette re-execution | See doc 08 §8.14; compares the `replay_digest` (reproducibility test); the digest is exposed by `GET /exercises/{id}/replay-digest` |
| **Decision trace** (Audit page → a decision) | Path: *context provided* (box, board) → *queries and chunks (scores)* → *raw model output* → *Pydantic validation* → *citations: pass/fail with reason* → *possible retry* → *recorded decision* → *linked gaps*; link to each chunk (page/article/excerpt). No private chain of thought |
| Error journal | Fallback, retries, budget, failures (robustness demonstration) |
| Export | Ledger as JSONL (with fingerprints, `GET /exercises/{id}/ledger/export`) for verification **outside** ALERTE. An independent script `scripts/verify_ledger.py` was planned but does not exist (planned, not implemented); the only related script in the repository is `backend/scripts/ledger_tamper_demo.py`, which demonstrates that tampering is detected ([testing guide, section 13.4](../ALERTE_TESTING_GUIDE.md)) |

## 10.5 Evaluation: metrics T1–T6 (Spec L883-894) and protocols

| Target | Measured protocol | Threshold | Data | Where | Prio |
|---|---|---|---|---|---|
| **T1 Retrieval** | Set of ≥ 40 questions with a known answer; the right document **and** the right article in the top 5 | ≥ 80 % (32/40) | `eval_question` (knowledge base); suggested split 20/10/10 (national / UAE / global) | `t1_retrieval` in `backend/app/evaluation/metrics.py`; also computes MRR, nDCG, recall@10 | P1 |
| **T2 Citations** | `pass` / total of the `CITATION_CHECK`s of the exercise | ≥ 95 % | ledger | automatic | P0 |
| **T3 Expected gaps** | Share of the scenario's `eval_fixture`s found by the detector (by `fingerprint`) | ≥ 80 % | **hidden** (sealed) fixtures | `t3_expected_gaps` / `_t3` in `evaluation` — the only module that reads the fixtures | P1 |
| **T4 Not invented** | Share of reviewed gaps whose `reality_label` is `real` or `partially_real` (with two or more reviewers, only when all agree) | ≥ 85 % | `gap_review` | computed from the reviews (no extra work) | P1 |
| **T5 Stability** | 3 cloned exercises (same snapshot, real model); share of `fingerprint`s found in ≥ 2/3 | ≥ 80 % | 3 exercises (`parent_exercise_id`) | `t5_stability` | P1 |
| **T6 Time and calls** | Wall-clock duration (first INJECT → last event) and number of `LLM_CALL` events | < 20 min and < 200 calls | ledger | automatic | P0 |
| Independent verification | IFRC gaps (CM-12) touching the scenario, found by ALERTE | no threshold | external list | `benchmark_match` (benchmark sets) | P2 |
| Simple measures | Understanding of the report by a non-specialist; IFRC "most" coverage | non-blocking | review | outside code | — |

Rules: a metric that cannot be computed → `status=not_computed` + reason; never 0 (I6); each measurement is attached to an exercise and a knowledge-base version (reproducible). In the implementation, the metrics are pure functions in `backend/app/evaluation/metrics.py`, orchestrated by `backend/app/evaluation/service.py` (the separate `evaluation.t1`, `evaluation.t3`, `evaluation.t5` and `evaluation.benchmark` modules of the design do not exist as such). Measured status of T1–T6 on real exercises: see [testing guide](../ALERTE_TESTING_GUIDE.md) sections 14.4 and 17.5 (T6 not met: 234 calls).

Complementary RAG measures: `recall@5/10`, `MRR`, `nDCG@10`, **citation precision** (deterministic), *groundedness* and *completeness* by LLM judge (P1, human agreement measured on 50 answers), **leak between knowledge bases = 0** (blocking test).

## 10.6 Audit & Evaluation page (UI)

* **Audit**: timeline filterable by type/seat; "Verify the ledger"; JSONL export; opening of the **decision trace**; anchor state; "NO AI" banner where applicable; replay with cursor.
* **Evaluation**: T1–T6 table (threshold, value, status, where the figure comes from), launching of the measures, comparison between exercises; scorecard (doc 09 §9.11).
