# 09 — Gap Analysis, International References and Report Manager

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

> This is the **core of ALERTE's value**. Data model: doc 06 §6.1 and §6.4. Integrity rules I1–I7: doc 01 §1.2. Methods: HSEEP (AAR/IP), EW4All, CAP, IFRC IDRL (their clauses were not read in full: check them before citing). In this document "Spec" and "Simple" designate the team specification documents (not in the repository) and "brief" designates the hackathon brief; line numbers refer to those documents.

## 9.1 Detection pipeline

```mermaid
flowchart TB
  subgraph inputs["Independent inputs"]
    REG["Mandate registry<br/>active in the snapshot<br/>(validated by a human)"]
    DEM["Demands + labels<br/>of the injects"]
    SIG["Observed signals<br/>coordinator · decisions · citations"]
    HYP["Agent hypotheses<br/>GAP_FLAG"]
  end
  REG --> RULES
  DEM --> RULES
  RULES["1. Rules G1-G10 + extensions<br/>(code, rule table)"] --> MERGE
  SIG --> MERGE
  HYP --> MERGE
  MERGE["2. Grouping by fingerprint<br/>code · action · institutions · domain"] --> NEG
  NEG["3. Negative search<br/>over the corpus (analyst role)"] --> SCORE
  SCORE["4. Severity · confidence · evidence basis<br/>(explicit rules)"] --> REFS
  REFS["5. International references<br/>≥ 2 sourced jurisdictions or 'insufficient'"] --> STORE
  STORE["6. Persisted candidates: status proposed<br/>+ evidence + GAP events in the ledger"] --> REVIEW
  REVIEW["7. Human review<br/>confirm · dispute · reject · comment"] --> REPORT["Versioned report"]
```

Trigger: after **each closed inject** (incremental detection, so that the Room shows emerging gaps) and **at the end of the exercise** (final detection, deduplication). Execution: pure function `detect(snapshot, registry, demands, events) -> [GapCandidate]` (testable without engine or model). In the code this function is `detect` in `backend/app/gaps/detection.py`.

## 9.2 Typology: 17 categories (brief) ↔ rules G1–G10 (Spec)

`code` (rule family) and `category` (typology) are two distinct axes: the code says **which rule** fired; the category says **which type of gap** it is (filter of the Gap Analysis page).

| Category (brief U §7.2) | Rule(s) / signal | Prio |
|---|---|---|
| Missing or incomplete institutional mandate | **G1** Orphan responsibility; signal `NO_OWNER`/`MISSING_BASIS` | P0 |
| Ambiguous institutional responsibility | **G2** (no lead), `CLAIM_OVERLAP` | P0 |
| Overlapping responsibilities | **G2** Overlapping mandate | P0 |
| Contradiction between mandates | **G5** Conflict of objectives; signal `CONFLICTING_DECISIONS` | P1 |
| Missing coordination mechanism | Signal `ORPHAN_REQUEST` (P0); G2/G3; missing `coordination` mandate (P1) | P0 |
| Information-sharing deficit | Rule **X1**: missing `information_sharing` mandate between holders of related actions | P1 |
| Regulatory gap | **G3** Missing procedure; **G4** Dependency on a missing piece | P0 (G3) · P1 (G4) |
| Legislative gap | **G1/G6** on a law-level text (`doc_type` field of the sources) | P1 |
| Public-policy gap | Rule X1/X2 on `strategy`/`policy` documents | P2 |
| Standardization gap | References (CAP, Y.3172) + corroborated agent signal; no dedicated G rule | P2 |
| Technical gap | Technical-type `AGENT_HYPOTHESIS` signal **or** negative search for a standard; category `technical_capacity` (extension **X2**, outside G1–G10) | P2 |
| Operational gap | Signals `NO_RESPONSE`, `ORPHAN_REQUEST`, missed deadline | P1 |
| Governance gap | **G2** (P0); **G6** (accountability), **G7** (inclusion) (P1) | P0/P1 |
| Institutional capacity gap | Extension **X2** (agent signal confirmed by a 2nd source) | P2 |
| Interoperability gap | **G10** Cross-border, rule X3 | P1/P2 |
| Oversight-mechanism gap | **G8** AI oversight gap | P0 |
| Crisis preparedness or response gap | G1+G3 combination on `time_critical` actions (P0); **G9** Security gap (P1) | P0/P1 |

## 9.3 Rules G1–G10: executable definition

The rules are **entries of a table**, each one a predicate on the active mandate registry + demands + inject labels, not scattered code. In the code the table is `RULES` in `backend/app/gaps/rules.py` (a code table; there is no `gap_rule` database table). Vocabulary: `holders(action, kinds)` = institutions having a *validated* mandate of one of the `kind`s for the `action_id` (or the `domain`); `M` = active registry (mandates whose source document version ∈ snapshot).

| Code | Name (Spec L553-564) | Trigger (per inject, for each `action` demand) | Required labels | Default severity |
|---|---|---|---|---|
| **G1** | Orphan responsibility | `holders(action, {power, duty}) = ∅` | — | 3 if `life_risk`/`rights_risk`, otherwise 2 |
| **G2** | Overlapping mandate | `\|holders(action, {power})\| ≥ 2` **and** no `lead` mandate for the action | — | 2; 3 if `time_critical` and `life_risk` |
| **G3** | Missing procedure | `holders ≠ ∅` and all their mandates have `procedure_status ∈ {none, general, unknown}` or `has_deadline=false` with `time_critical` | — | 2; 3 if `life_risk` |
| **G4** | Dependency on a missing piece | a mandate of `holders` has an unresolved `dependency_text` (`depends_on` absent or whose source is missing/`replaced`) | — | 2 |
| **G5** | Conflict of objectives | two `duty` mandates linked by `conflicts_with` are both triggered by the demands of the inject | — | 2 |
| **G6** | Liability gap | no `liability` mandate for the action/domain | `harm_possible` | 3 if `life_risk`/`rights_risk`, otherwise 2 |
| **G7** | Inclusion gap | no `inclusion` mandate (languages, accessibility, non-telephone channel) for the action/domain | `public_communication` | 1; 2 if `life_risk` |
| **G8** | AI oversight gap | no `human_oversight` mandate covering the action where the **output of the AI system** is used | `ai_output_used_in_decision` | 3 if `life_risk`, otherwise 2 |
| **G9** | Security gap | no `channel_protection` mandate | `channel_abuse` | 2; 3 if `life_risk` |
| **G10** | Cross-border gap | no `international_agreement` mandate for the action | `foreign_actor` | 2 |

Remarks:
* The rules use **no country or institution name**: they read `kind`s, actions and labels (genericity, U§3).
* **Registry integrity condition**: if for the institutions concerned `registry_review.status ≠ reviewed_complete`, an absence produces a candidate with `evidence_basis = inferred` ("incomplete registry") and never `documented`; `gap.registry_state` keeps the state.
* `proposed` (unvalidated) mandates count as **weak**: they prevent the automatic firing of a "documented" G1, but the gap is created with `confidence=low` and the mention "proposed mandate not validated".
* P0 implements G1, G2, G3, G8; P1: G4–G7, G9, G10; X1–X3: P1/P2 (see §9.2). The automated tests of the repository cover rules G1 to G10 (`backend/tests/gaps/test_rules.py`; see [backend README, section 10](../../backend/README.md#10-automated-tests)).

### Observed signals → candidates

| Signal (doc 08 §8.11) | Candidate | `evidence_basis` |
|---|---|---|
| `ORPHAN_REQUEST`, `NO_OWNER` | G1 (+ coordination category) | `observed` (reinforces a documentary G1; alone: `inferred`) |
| `CLAIM_OVERLAP` | G2 | `observed` |
| `CONFLICTING_DECISIONS` | G5 | `observed` |
| `MISSING_BASIS` | G1/G3 (depending on the registry) | `observed` + negative search |
| `NO_RESPONSE` | Operational observation | `observed` |
| `AGENT_HYPOTHESIS` | Hypothesis | `hypothesis` (separate report section) |
| `UNSUPPORTED_DECISION` | None (quality T2) | — |

**Promotion rule**: a candidate enters the "Findings" section of the report only if it has **at least one non-agent evidence** (documentary mandate/rule, or corroborated coordinator signal). Otherwise: "Hypotheses".

## 9.4 Evidence basis, confidence, severity

| Axis | Values | Rule |
|---|---|---|
| `evidence_basis` | `documented` (rule + `reviewed_complete` registry + negative search without counter-evidence) · `observed` (coordinator signal in simulation) · `inferred` (rule on an incomplete/proposed registry, or a signal alone) · `hypothesis` (agent alone) | Computed by the engine; a human cannot "raise" it without a recorded review |
| `confidence` | `high`: `documented` **and** corroborated by an observed signal; `medium`: `documented` alone or `observed` + partial registry; `low`: the rest | Written, tested rule |
| `severity` (1-3) | 1 = nuisance; 2 = delay/extra cost/poor coordination; 3 = risk to life or rights (Spec L570) | Table §9.3 + inject labels; editable through review with a reason |
| `validation_status` | `proposed → confirmed \| disputed \| rejected` (+ `reopened`) | **Only** a human review can change it; the axis is never merged with confidence |

## 9.5 Negative search protocol

For each "absence" candidate (G1, G3, G6–G10): (1) generate standardized queries from the action label and the configured synonyms, **in each language** of the knowledge bases concerned (codes are normalised: `FR`, `fr-FR`, `fra` → `fr`; `und` is never a query language); (2) run `search` with an **analyst** `SearchScope` (all national knowledge bases of the exercise, not only the agent's); (3) measure, for each returned passage, its **term coverage** (share of the content roots of the action label found in the passage text, computed with the knowledge analyzer; `None` = not computable, never `0`), its lexical rank, its dense rank and whether the dense signal was available; also count the passages the language filter excluded (`und` separately); (4) record `negative_search` (queries, languages, documents, top passages with their measures, `neg_version`, raw `measures` and `reasons`).

A negative search **never proves an absence**. Its result is one of five states:

| State | Meaning | Effect on the gap |
|---|---|---|
| `strong_hit` | a passage covers the label terms **and** ranks high in **both** lists | counter-evidence (`role=counter`), basis capped at `inferred`; the gap is kept |
| `weak_hit` | a passage covers part of the terms and ranks in one list | basis capped at `inferred`; human review |
| `no_hit` | no relevant passage, search **complete and reliable** (document coverage 100 %, dense signal present, no `und` passage excluded, no failed query) **and calibrated** | the only state that supports an absence (`role=supports`) |
| `inconclusive` | the search ran but cannot conclude (thresholds not calibrated, degraded/incomplete search, zero passages returned, term coverage unknown) | basis capped at `inferred`; evidence role `context` |
| `unavailable` | no search could run (empty scope, no search service, all queries failed, engine failure) | basis capped at `inferred`; never `no_hit` |

**Calibration.** The decision thresholds are *not* frozen. `constants.CALIBRATION` is `None` by default, so every negative search is `inconclusive` (reason `uncalibrated`) and no gap is `documented` on the strength of a negative search until a calibration exists (the old thresholds on the RRF score, 0.65/0.35, were unreachable: a fused RRF score is at most ≈ 0.041). The measurement tool `backend/scripts/measure_negative_search.py` is strictly read-only (it copies the database and the vector index to a temporary folder) and produces the data of the calibration report; the report of 2026-12-03 concludes **BLOCKED** (see `docs/validation/negative-search-calibration-2026-12-03.md`). Rule hypotheses to be tested, not adopted: strong = coverage ≥ 0.8 ∧ lexical rank ≤ 3 ∧ dense rank ≤ 3 ∧ dense available; weak = coverage ≥ 0.5 ∧ (lexical ≤ 10 ∨ dense ≤ 10). A calibration can only come from the code (`constants.CALIBRATION`, with a mandatory `source` pointing to the measurement report) or be injected by the application (`ctx.services["negative_calibration"]`); free-form exercise settings cannot supply thresholds. If the language-exclusion count cannot be established (reason `language_exclusion_unknown`) the search cannot be `no_hit`. Gaps created before D2 keep their old description text in storage until they are re-detected (their negative-search row is read as not calibrated, and the old sentence is neutralised when read: see "Historical wording" below). The mechanics exist (`negative_search.Calibration`, `decide`) and are unit-tested with a *synthetic* profile; they are not a calibration. Operator-facing summary of the status, the consequences and the measurement procedure: [testing guide, section 14.6](../ALERTE_TESTING_GUIDE.md#146-calibration-of-the-negative-search-d2).

**Wording** (UI and report, FR/EN, per state — never "does not exist"): *no_hit* "No relevant passage retrieved by the search (N documents; languages L; Q queries; coverage c %). A search result, not proof of non-existence." · *inconclusive* "Inconclusive search …: absence is neither confirmed nor excluded." · *weak_hit* "Possibly relevant passage found: absence is not established, human review required." · *strong_hit* "Relevant passage found: counter-evidence to review." · *unavailable* "Negative search unavailable: absence was not tested." A report finding without any recorded negative search carries no absence statement.

**Versioning.** `NEG_VERSION` (`neg-2`) is part of the query key and stored in `negative_search.neg_version`; `ENGINE_VERSION` is `gaps-1.1`. A row with `neg_version = NULL` was written by the earlier engine: it is read as **not calibrated** (`effective_verdict = inconclusive`, `legacy = true`) and is never rewritten. When a re-detection changes the machine-derived evidence of a gap already confirmed or disputed by a human, the status is untouched and an append-only `gap_review` entry (`comment`, reviewer `system:gap-engine`, with the old and new values) flags it for review.

**Historical wording.** Gaps created before D2 keep, in their stored `description`, the sentence "Non trouvé dans le corpus (…)" (and a `supports` negative-search evidence). Nothing is rewritten: at **read time** (API, report assembly, reform prompt) that exact sentence is replaced by "recorded by an earlier engine version, not calibrated", and a negative-search evidence without `neg_version` is presented with role `context`. A description edited by a human is never altered. The stored `evidence_basis`/`confidence` of such a gap are those computed by the earlier engine until the exercise is re-detected (re-detection is the designed update path; it never touches the ledger or published reports). In reports, passages returned by the negative search (role `context`) are listed apart as "to review; not sources".

Published report versions are immutable. Accepted limit: a lexical search can miss a synonym; hence the human review and the `reviewed_complete` state of the registry.

## 9.6 International references and precedents

| Item | Design |
|---|---|
| Library | `international_reference`: jurisdiction, instrument, article, summary, `binding`, domains, gap codes concerned; **each entry references a chunk** of a `global_practices` knowledge base (or, failing that, a URL with a marked `evidence_tag=summary`) — no entry without a source (I4) |
| Seeding | Re-entry of the old `precedents.yaml` (21 actions) **with identifiers realigned on the documents actually present** (the old `GL-S0x` link no longer matched the index) |
| Matching | (1) filter by `gap_codes`/`domain`; (2) hybrid query `description` + `action` on the `global_practices` knowledge bases (P1); (3) score = tags + retrieval; (4) the user accepts/refuses each suggestion (`gap_reference.status`) |
| Requirement | **≥ 2 distinct jurisdictions** per confirmed gap; otherwise `gap_reference` indicates `insufficient_sources` and the UI/report display it ("insufficient international sources: 1 found"). No entry is fabricated to reach the number |
| Adequacy note | Generated by an LLM (P1) **only** from the cited chunks, with citation check; in P0: human entry/validation |
| Domain frameworks | Attaching gaps to recognised frameworks: EW4All (4 pillars; attachment of pillar 3 "dissemination" to the ITU: secondary source, not read), CAP 1.2, IFRC IDRL, HSEEP — **to be read before citing clauses** (not read in full) |
| Distinction | The report separates "national finding" from "global good practice" (official criterion: global domains and examples, not geographic recommendations) |
| Independent verification | Comparison with the IFRC gap list (CM-12): `evaluation` (P2), no threshold |

## 9.7 Human review and management from the interface

```mermaid
stateDiagram-v2
  [*] --> proposed: detection (rule / signal)
  proposed --> confirmed: confirm (with comment)
  proposed --> disputed: dispute (reason mandatory)
  proposed --> rejected: reject (reason mandatory)
  disputed --> confirmed
  disputed --> rejected
  confirmed --> disputed
  rejected --> proposed: reopen
  confirmed --> [*]
```

* Every transition creates an **append-only** `gap_review` row (who, what, when, `from→to`, `reality_label` ∈ real/partially_real/not_real, comment). A `rejected` gap stays in the database and the ledger but **leaves the summary** of the report (Simple l.702-703).
* **Gap Analysis & Institutional Assessment page**: filterable table (country, institution, domain, category, G code, severity, confidence, evidence basis, status, origin); detail panel with a **clickable evidence chain**: mandate → text (page/article/excerpt) → scenario event → message(s) → decision(s); negative searches; references and precedents; review history; observations; improvement actions (owner, deadline, status, KPI — HSEEP IP); comparison with other exercises (new / persistent / resolved / severity changed, by `fingerprint`).
* **Recommendations ≠ observations** (HSEEP): the observation is in the finding; the proposed recommendations are in `improvement_action` and the "Improvement plan" section.

## 9.8 Mandate registry (feeds the rules)

| Function | P0 | P1 |
|---|---|---|
| Manual creation of a mandate in the UI: institution, `kind`, action, description, **source** chosen by searching the knowledge base (document, article, page, excerpt copied from the chunk) | ✔ | |
| CSV import (the ~31 rows of the old `ae_mandates.csv`/`cm_mandates.csv`), status `proposed`; **sources to re-link** (old dead `source_doc`) | ✔ | |
| Row-by-row validation: accept / correct / reject (Simple l.354) | ✔ | |
| Coverage review per institution (`reviewed_complete`) | ✔ | |
| **LLM-proposed** extraction from chunks (constrained JSON) then human validation | | P2 |
| Visualisation of the mandate graph (NetworkX → view) | | P2 |

A mandate without a resolvable source is **inactive** (CI test: `mandate_source.chunk_id` must exist). The seeding of demonstrations goes through **data entered/imported in the interface**, not through constants in the code.

## 9.9 Safeguards against circularity (answer to the identified risks)

| # | Where circularity can come back | Mitigation | Evidence |
|---|---|---|---|
| 1 | The `required_actions` encode the gaps | `derivation` mandatory (`referential` with a cited `reference_note`, `scenario_author`, `agent_proposed`); the report lists the "author-derived" share; the reference actions are **committed before** the registry is built | Table in the report; hash of the demands in the snapshot |
| 2 | Registry curated by the team ⇒ every absence = gap "by construction" | Honest label: documentary analysis (`documented`) ≠ `observed`; `reviewed_complete` condition; negative search with counter-evidence | Visible `registry_state` field |
| 3 | The agent prompts reveal the gap | Prompts without any mention of a gap; review of the prompt template; test: the prompt contains no `fixture` nor G code | Automatic test |
| 4 | Demo in `scripted` ⇒ gaps literally pre-written | "NO AI" label; in `scripted`, signals are marked `scripted` and **excluded** from `evidence_basis=observed`; the reference demonstration is a **cassette** exercise of a real model | Banner + ledger field |
| 5 | Precedent library curated for the expected gaps | Entries require a source chunk; review against the reference; "insufficient sources" displayed | Test I4 |
| 6 | Lexical negative search ≠ legal absence | Five-state result, never "does not exist"; coverage and measures recorded; thresholds uncalibrated ⇒ `inconclusive`; human review | Report |
| 7 | The T3 fixtures leak into the detector | `evaluation.fixtures` private (import test, implemented: `backend/tests/gaps/test_architecture.py`, `backend/tests/evaluation/test_scorecard_and_architecture.py`); fixtures **sealed** (SHA-256 + date) before the runs; the production container excludes the fixtures directory (planned, not implemented: the Dockerfile does not exclude it); report: **new** gaps (outside fixtures) and **missed** fixtures (honest recall) | Architecture test + report |

### Reinforced independence safeguards (targeted corrections)

| # | Requirement | Mechanism |
|---|---|---|
| 8 | **Provenance of expected actions** | Each action carries `derivation` ∈ `referential` (cited and verifiable reference → "documented expectation"), `scenario_author` ("expectation set by the scenario designer" — **never** "official institutional obligation"), `agent_proposed`; a **justification** is mandatory; prefer international frameworks; the demands entered by the designer remain **identifiable** in the UI and the report |
| 9 | **Verifiable registry** | Each mandate is linked to a real chunk (CI test); human validation; **an institution whose registry is not `reviewed_complete` can never be described as "without mandate"** (at best: candidate "registry not reviewed") |
| 10 | **Documentary coverage** | *Expected* list entered by the user (`kb_expected_document`); present/expected ratio displayed with **every** claim of absence; an absence in an incomplete base is never proof of non-existence |
| 11 | **Cause** | `gap.cause` ∈ `institutional` · `documentary` (insufficient coverage) · `artifact` (the relevant document was **in scope but was not retrieved**: retrieval failure, not an institutional gap) · `undetermined` |
| 12 | **Pre-commitment** | `exercise.commitment_sha256` (demands + active mandates + action catalogue + registry review states of the institutions holding a seat) recorded at the first ledger event; the G1–G10 rules are covered by their own `rules_sha256` (reported separately in the integrity block, NOT part of the commitment hash — changing the formula would invalidate every commitment already declared): no after-the-fact tuning |
| 13 | **Independent detection** | Hidden and sealed T3 fixtures; **independent validation scenarios** written by a 2nd person; **negative control** (complete mandates → ≈ 0 gaps, published false-positive rate); **external benchmark** (IFRC, EW4All, AI Readiness categories); **ablation tests** (corpus, registry); **variance** (≥ 3 runs; the gaps coming from rules must be identical whatever the model); **blind review** by 2 reviewers → precision with confidence interval and κ |
| 14 | **Nature of the results** | Always distinguished: agent hypothesis (`hypothesis`), observed signal (`observed`), gap deduced by rule (`inferred`/rule), supported by the documents (`documented`), **validated / disputed / rejected** (`validation_status`); signals of a `scripted` run **never** count as `observed` |

The ablation/counterfactual test below is useful but **does not prove by itself** the absence of pre-programming: the registry and the demands remain human entries, hence safeguards 8 to 14, presented with denominators, confidence intervals and κ.

### Counterfactual test (flagship demonstration)

1. Exercise A: knowledge base without a text giving action X to an institution → G1 gap *proposed* with evidence.
2. Import/add a document that confers the mandate (new `kb_version`), validate the corresponding mandate → exercise B (same scenario, cloned with `parent_exercise_id`) → the gap **disappears**.
3. Remove the document → it **comes back**. The scenario has not changed; only the corpus has: **detection depends on the corpus** (limit: registry and demands remain human entries, see safeguards 1-2).
4. The **twin** scenario (same story, two countries) shows different gaps.

(Status: the automated gap tests include a corpus-ablation case ([backend README, section 10](../../backend/README.md#10-automated-tests)); the counterfactual "What if…?" test on real exercises is `NOT TESTED`, see [testing guide, section 14.5](../ALERTE_TESTING_GUIDE.md).)

## 9.10 Report manager

### Two distinct capabilities

| | A. Existing reports (imported) | B. New reports (generated) |
|---|---|---|
| Input | PDF/DOCX/MD dropped (e.g. the team's technical report v2, section 6: 6 policy gaps + 5 standards gaps; not in the repository) | A finished (or running) exercise |
| Storage | Original kept as a document of a `prior_reports` knowledge base (hash, provenance, date) | Immutable `report` + `report_version` |
| Extraction | Assisted structured entry (P1): the user creates `imported_finding`s (title, text, probable code, page) next to the document; LLM extraction + validation in P2 | Automatic assembly from `gap`, `audit`, `evaluation` |
| Status | **Origin "prior analysis"** (banner, never mixed with generated gaps) | Origin "generated by exercise X, version n" |
| Link | `gap_prior_link`: *previously_identified / newly_emerged / contradicts* | Same (comparison) |

### Structure of the generated report (inspired by the HSEEP AAR/IP)

| § | Heading | Source |
|---|---|---|
| 0 | Cover page and **integrity**: exercise, report version, snapshot hash, **ledger head (seq, hash)**, `NO AI`/with-AI mode, date | `exercise`, `audit` |
| 1 | Executive summary (figures: gaps by severity/status, decisions, verified citations) | computation |
| 2 | Exercise context: country, institutions and seats (agent/human), scenario, knowledge-base versions, models | snapshot |
| 3 | Methodology: rules used, evidence levels, negative search, AI labelling, what is a "finding" vs a "hypothesis" | static + config |
| 4 | **Findings** (observations) by severity: id, title, description, type/category, domain, institutions, mandates, **sources** (document, article, page, excerpt), events, messages, decisions, consequences, confidence, evidence basis, validation status | `gap` + `gap_evidence` |
| 5 | Unconfirmed hypotheses (agents) | `gap.origin=agent_hypothesis` |
| 6 | International references and precedents (per gap; "insufficient sources" if < 2) | `gap_reference` |
| 7 | **Improvement plan** (recommendations; owner, deadline, status, KPI) — distinct from findings | `improvement_action` |
| 8 | Human validations and disputes (summary + history) | `gap_review` |
| 9 | Scorecard (13 dimensions, explicit "not assessed") | `assessment` |
| 10 | Metrics T1–T6 (computed or "not computed") | `eval_run` |
| 11 | Limits of the analysis (corpus, languages, OCR, absence ≠ non-existence, scripted mode, fictional exercises) | static + data |
| A | Annexes: evidence index, inventory of knowledge bases with licences, ledger verification | — |

### Versions, formats, comparison

* A `report_version` is an **immutable structured JSON** once `published` (editable draft before); any change (new gap review, correction) produces a **new version** linked to the previous one (`parent_version_id`).
* **Renderings** (derived from the JSON, never edited by hand): **canonical Markdown** (P0), **JSON** (P0), **CSV** of the gap list (P0), **PDF** (P1; P0 fallback: "Save as PDF" print HTML page), multi-sheet **XLSX** (gaps, evidence, references, plan, reviews) (P2). Each artefact: SHA-256 + size recorded; the PDF/MD show the ledger head. Implementation note: the five formats exist in the code (`backend/app/reports/render/`); the PDF uses WeasyPrint when it is installed and otherwise a plain built-in fallback renderer ([testing guide, section 14.1](../ALERTE_TESTING_GUIDE.md)).
* **Comparison**: of two versions of the same report (structural diff) or of **two exercises** (by `fingerprint`: new, persistent, resolved, severity/status changed); side-by-side view for twin scenarios (CM/AE).
* **Report Center**: list of reports (generated/imported), versions, publish, download (format of choice), compare, open the linked evidence page.

```mermaid
sequenceDiagram
  actor U as User
  participant UI as Report Center
  participant API as API /reports
  participant J as Job worker
  participant R as reports.service
  participant G as gaps / audit / evaluation
  U->>UI: Generate the report (exercise, options)
  UI->>API: POST /exercises/{id}/reports
  API->>J: generate job (progress)
  J->>R: assemble()
  R->>G: validated/proposed gaps, evidence, references, plan, reviews, metrics, ledger head
  R->>R: content JSON + SHA-256, version n (draft)
  J-->>UI: done → preview in the application
  U->>UI: Publish (locks the version)
  U->>UI: Download PDF / MD / CSV (XLSX)
  UI->>API: GET /report-versions/{id}/artifacts/{format}
  API->>R: render(format) (cache by hash) → file + SHA-256
```

## 9.11 Scorecard: the 13 ITU AI Readiness dimensions

| Aspect | Design |
|---|---|
| Source of the grid | `rubric_dimension` (13) seeded from `backend/app/evaluation/framework/dimensions.json` (controlled copy of the dimensions file of the old prototype, see the `NOTICE` file next to it) **after review against the ITU report v2.0** (see doc 03 §3.4); 3–5 `rubric_criterion` per dimension (yes/partial/no question to check in the documents/the run) |
| Independence | The criteria are assessed **without consulting the gap list**; answer = `yes \| partial \| no \| not_assessed` + evidence (chunks, events); assessor: `manual` (P0) or `llm_judge` (P1, with citation check, judge ≠ agents' model if possible), then human review |
| Computation | `score(dim) = Σ(weight × value) / Σ(assessed weights)` on the 0–5 scale; a dimension with no assessed criterion = **"not assessed"** (never 0) |
| Link to gaps | Each gap can be **associated** with dimensions (cross display), without being used in the score computation |
| UI | Radar + table with evidence; side by side for twins (Spec UI p.6) |
