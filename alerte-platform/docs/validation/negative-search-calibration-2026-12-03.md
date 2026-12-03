# Negative search — measurement and calibration report (2026-12-03)

**Status: D2-mes DONE · D2-cal BLOCKED · D2-ver NOT STARTED.** Every negative search therefore stays `inconclusive`
(`constants.CALIBRATION = None`); `no_hit`, `weak_hit` and `strong_hit` are produced only when a calibration is supplied, which no
shipped configuration does.

## 1. What was measured, and how

Tool: `backend/scripts/measure_negative_search.py` (read-only). It opens the SQLite database with `mode=ro`, copies it (SQLite backup API)
and the vector index to a temporary folder, runs the Alembic migrations **on the copy**, and measures there. The original database,
documents, versions, embeddings and vector index are not opened for writing (the source `alerte.sqlite` modification time is unchanged
before/after the run). No model is downloaded and no external service is called; the query embedding was served by the configured
**local** embedding endpoint (`localhost`), so the dense signal was genuinely available. No secret is printed or written (the application settings, `.env` included, are loaded so that the configured embedder can be reached; the measured database remains the temporary copy).

Cases: each **validated** mandate with at least one source is a *positive* case (the text that founds it is in scope). Its *near-negative*
twin is built by **ablation**: the document versions that found the validated mandates of the same action are removed from the scope.
Split dev/test is deterministic, **by action**.

## 2. Local corpus (workspace measured)

| Item | Value |
|---|---|
| Knowledge bases (national) | 1 (`CM`) |
| Declared languages | `ENG`, `FR` (non-canonical codes; normalised to `en`, `fr` by the new code) |
| Document versions in scope / chunks | 17 / 1 351 |
| Chunks with language `und` or null | 0 |
| Expected-document coverage | `None` (no expected-document list recorded) |
| Mandates total / validated / validated with a source | 14 / 2 / 2 |

## 3. Raw measures (6 queries per case: 3 templates × 2 languages)

| Case | Action | Max term coverage | Best lexical rank | Best dense rank | Source document in top 5? | Verdict (uncalibrated) |
|---|---|---|---|---|---|---|
| positive (test) | `act_on_local_warning` | 0.40 | 1 | 1 | **no** (`CM-11` absent) | `inconclusive` |
| ablation (test) | `act_on_local_warning` | 0.40 | 1 | 1 | n/a | `inconclusive` |
| positive (dev) | `block_spoofed_alert` | 0.17 | 1 | 1 | **no** (`CM-04` absent) | `inconclusive` |
| ablation (dev) | `block_spoofed_alert` | 0.33 | 1 | 1 | n/a | `inconclusive` |

Passages excluded by the language filter per case: 4–7 per language; none had language `und`.

## 4. Findings

1. **Effectives are far too small.** 2 positive cases on 2 actions (one per split). With 0/2 positives, the Wilson 95 % interval of the
   recall is (0.00, 0.66). The target (≥ 95 % of positives in `weak`/`strong`, ≤ 5 % `strong` on near-negatives, with usable intervals)
   needs on the order of several dozen independent positives on at least ten actions. **Calibration cannot be established → BLOCKED.**
2. **The term-coverage hypothesis does not discriminate on the data available.** Positives reach 0.17–0.40 and their near-negatives
   0.17–0.40 as well; the hypothesised `weak` floor (0.5) would classify **0/2 positives** as weak. The action labels are short English
   identifiers while the corpus mixes French and English legal text, so the label's content roots rarely appear in the founding passage.
   The formula therefore needs rethinking (multilingual labels or synonyms per action) **before** any threshold is chosen; this is a
   hypothesis to test with a larger set, not a conclusion.
3. **The retrieval does not surface the founding document.** For both positives the document that founds the validated mandate is not in
   the top 5 passages of any of the 6 queries. A `no_hit` on such a case would have been a **false negative** — which is why `no_hit` stays
   disabled until calibrated, and why an uncalibrated search is `inconclusive` rather than a conclusion.
4. **Circularity.** The mandate sources were chosen by hand in these same documents; even a good score on this set would partly reflect that
   choice. Independent positives (written by a second person from the legal text, not from the search results) are required.
5. **Engine weakness found and handled.** With an active language filter, the hybrid search's recall guard is off; a missing or empty vector
   index then returns an empty dense list **without** flagging `degraded`. The measure now counts the dense signal as available only if at
   least one returned passage has a dense rank (`measures.dense_available`), so this case yields `dense_unavailable` instead of a false
   "complete" search. (Search code itself was not changed for this.)

## 5. What is needed to unblock D2-cal / D2-ver

- A validated, **independent** positive set: ≥ 30 mandates on ≥ 10 distinct actions, with sources reviewed by someone who did not pick them.
- A decision on the coverage measure for multilingual labels (per-language labels or configured synonyms per action).
- A recorded expected-document list per knowledge base (document coverage is `None` today, which alone forbids `no_hit`).
- Re-run `scripts/measure_negative_search.py`, then fill `constants.CALIBRATION` **only** from that report, with the report path in
  `calibration.source`, and bump `NEG_VERSION`.

## 6. Verification level

| Item | Level |
|---|---|
| Measurement tool runs on a copy of the local database | PASS (run 2026-12-03, output above) |
| Source database unmodified | PASS (modification time unchanged; read-only open) |
| Independent review (Opus sub-agent, read-only) | DONE: 5 defects reported, fixed (settings isolation of the tool, unverified language exclusion, exercise-supplied thresholds, per-passage weak rule, vacuous assertion); re-run of D2 suites 143 passed |
| Rules (`decide`, `classify_hit`) | PASS as mechanics, tested with a **synthetic** profile — not a calibration |
| Thresholds calibrated | **BLOCKED** (effectives, circularity, coverage formula) |
| D2-ver on the real engine | **NOT TESTED** (requires a calibration) |
