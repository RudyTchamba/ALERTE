# 01 — Functional vision and scope

> Status: design document written in November 2026, before and during implementation. Where it differs from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail.

## 1.1 What ALERTE is

**ALERTE is a multi-agent crisis-exercise simulation platform. It brings out a country's institutional, regulatory, organisational and operational gaps by confronting the documented mandates of real institutions with events that arrive progressively.**

| ALERTE is | ALERTE is not |
|---|---|
| A test bench where each institution is played by an AI agent (or a human) limited to its mandate and its sources | A chatbot that answers questions about laws |
| An analysis instrument: gaps are **deduced** from evidence (texts, mandates, observed behaviour) | A game in which agents are asked to "find" gaps written in advance |
| An auditable system: every decision has its sources, its context and its fingerprint | A system whose "reasoning" must be taken on trust |
| A **generic** platform: the country, institutions, documents and scenarios are data entered in the interface | An application coded for Cameroon or the Emirates |

## 1.2 Guiding principle: where gaps come from

A gap exists in ALERTE only if it rests on at least one element that is **not** a mere assertion by an agent. Seven sources of evidence, combined:

1. **Official documents** of the country (knowledge bases, versions, article-level citations).
2. **Real responsibilities**: the *mandate registry* (who holds which power or duty, according to which text).
3. **Events injected** by the scenario, which *require* actions ("requests").
4. **Agent behaviour**: decisions, refusals, "not our role", "no legal basis found".
5. **Interactions**: unanswered requests, crossed claims, contradictory decisions (observed by the deterministic coordinator).
6. **Explicit rules** G1–G10 (+ extensions), executed by code, not by a model.
7. **International good practices**: sourced precedents, attached to the gap's domain.

Then **human validation** (confirmed / contested / rejected), with history.

```mermaid
flowchart LR
  DOC["Official documents<br/>(knowledge bases)"] --> REG["Mandate registry<br/>validated by a human"]
  SCN["Scenario: events<br/>+ requests"] --> SIM["Simulation<br/>agents + coordinator"]
  REG --> RULES["Rules G1-G10<br/>(deterministic code)"]
  SCN --> RULES
  SIM --> SIG["Observed signals<br/>(unanswered, conflicts,<br/>'no basis'...)"]
  RULES --> CAND["Gap candidates<br/>+ evidence + negative search"]
  SIG --> CAND
  GLB["International<br/>good practices"] --> CAND
  CAND --> REV["Human review<br/>proposed → confirmed / contested / rejected"]
  REV --> RPT["Versioned report<br/>PDF · MD · CSV · XLSX"]
```

**Integrity rules (non-negotiable)** — they guide the whole architecture:

| # | Rule | Mechanism |
|---|---|---|
| I1 | An agent's `GAP_FLAG` alone is a **hypothesis**, never a finding | `evidence_basis = hypothesis`, separate report section |
| I2 | "Expected gaps" do not exist in the detection path | Hidden fixtures, read only by the `evaluation` module (import test) |
| I3 | An absence is not proof of non-existence | "Not found in corpus X (N documents, languages L)" + record of negative searches |
| I4 | No invented precedent; if fewer than 2 sourced jurisdictions: "insufficient sources" is displayed | Constraint on `GapReference`, test |
| I5 | Any run without AI is labelled **NO AI** everywhere (UI, report, ledger) | `scripted` provider; never presented as a result of agents |
| I6 | Any metric that cannot be computed is displayed as "not computed", never 0 | Evaluation API contract |
| I7 | Nothing is erased after launch; corrections are new entries | Append-only ledger, `CORRECTION` pointing to the corrected entry |

## 1.3 Generic platform: separation into seven levels

| Level | Content | Where it is stored | Never hard-coded |
|---|---|---|---|
| 1. Engine | Simulation rules, tools, state, audit, reports | Python code | — |
| 2. Workspace | Isolation of a user/team; access tokens | `workspace` | ✔ |
| 3. Countries and institutions | Countries, institutions, domains, mandate registry | `country`, `institution`, `mandate` | ✔ (Cameroon/UAE = example data sets) |
| 4. Knowledge bases | Versioned documents, chunks, indexes, licences | `knowledge_base`, `document*`, `chunk` | ✔ |
| 5. Agents and access | Definitions, models, tools, agent→KB rights | `agent`, `agent_kb_grant` | ✔ |
| 6. Scenarios | Events, recipients, requests, injected faults | `scenario*` | ✔ |
| 7. Exercises and results | Frozen snapshot, seats, ledger, decisions, gaps, reports | `exercise*`, `ledger_event`, `gap*`, `report*` | ✔ |

An exercise keeps the **exact context** (configuration snapshot + document versions) in which it was run; later changing a KB or an agent does not change a past exercise.

## 1.4 End-to-end user journey

```mermaid
flowchart TD
  A["1. Create the workspace"] --> B["2. Create the country + institutions"]
  B --> C["3. Create a knowledge base"]
  C --> D["4. Import documents → automatic ingestion"]
  D --> E["5. Review documents, metadata, licences, extraction quality"]
  E --> F["6. Publish the KB version · export / re-import"]
  F --> G["7. Enter or validate the mandate registry"]
  G --> H["8. Create the agents · role, mission, model, tools"]
  H --> I["9. Agent × KB access matrix"]
  I --> J["10. Build the scenario · events, recipients, requests"]
  J --> K["11. Assign the seats: AI or human"]
  K --> L["12. Exercise readiness: consistency check"]
  L --> M["13. Launch → frozen snapshot"]
  M --> N["14. Simulation Room: follow, pause, intervene"]
  N --> O["15. Gap analysis: validate / contest / reject"]
  O --> P["16. Report: generate, version, download"]
  P --> Q["17. Audit: verify the ledger, replay"]
```

Steps 1 to 13 can be done **entirely in the interface** (no Python/YAML/JSON file to edit). YAML import/export of a scenario is a convenience, not an obligation.

## 1.5 Two experiences, plus cross-cutting areas

| Experience / area | Role | Main pages |
|---|---|---|
| **Exercise Studio** | Prepare | Countries & institutions · Knowledge bases · Mandate registry · Agents · Knowledge access · Scenarios · Exercises (seat assignment, human or AI; exercise readiness) |
| **Simulation Room** | Run live | Event timeline · agent cards · coordination board · decisions · human interventions · controls (pause, resume, speed, surprise, stop) |
| Player seat | Play a human seat | Role card · private inbox · KB search limited to the seat's rights · decision form |
| Observer view | Watch | Read-only, visibility set by the facilitator |
| Gap analysis and institutional assessment | Analyse | Filterable list, evidence, references, review, history, comparison |
| Reports | Publish | Generated reports, versions, downloads, imported earlier reports |
| Audit & replay | Verify | Ledger, integrity check, replay, decision trace |
| Evaluation | Measure | T1–T6, 13-dimension scorecard |

## 1.6 Personas (taken from the team's plain-language specification, 1.2 — team specification, not in the repository)

Aminatou (player, civil protection), Mr Ndi (jurist, reads the report), Sara (ITU trainer, same story played by several countries), **the judge in Dubai (10 minutes: clicks a decision, checks its source, checks the log)**. This last persona is the design criterion for the demonstration.

## 1.7 Targeted demonstration for the jury

1. Exercise created *in the interface* for a country, from an imported KB.
2. An event fails (early-warning AI system); the agents react according to their mandate; a human takes a seat.
3. A gap appears **with its chain of evidence** (mandate → text → event → message → decision).
4. **Counterfactual test**: a text conferring the missing mandate is added to the KB (new version) → re-run → the gap disappears. It is removed → it comes back. The test shows that **the gap depends on the corpus**, not that it is written in the scenario; it does not by itself prove the absence of pre-writing (the mandate registry and the requests are human inputs — hence the safeguards and the transparency of document 09 §9.9).
   *Implementation note:* what the code provides is the "What if…? (reform)" page (frontend `features/whatif`), which replays two scripted clones of an exercise, one without and one with hypothetical mandates added to the registry (never to the real registry), and compares their gaps. The variant described above, which adds a text to the KB and re-runs, is **to be verified** (no corresponding code was found).
5. Report downloaded; ledger verified; decision trace opened (sources, scores, raw output, validation).
6. An injected fault (LLM unavailable) shows the recorded fallback.

## 1.8 Out of scope (for this deadline)

Slack (v2 of the specification), federated authentication, multi-instance, Arabic in the interface, guaranteed accuracy of model outputs (the prototype's accuracy is not an official criterion — hackathon FAQ), automatic generation of a scenario from a described AI system (UC-24 of the team's plain-language description, not in the repository: "not a prototype item").

## 1.9 Cross-cutting principles (targeted corrections of 2026-11-21)

| # | Principle | Consequence |
|---|---|---|
| P-1 | **The power of the development machine is not a design criterion.** The same code runs everywhere; only the configuration changes (URL of the model/embedding server, database, paths) | Real AI tests run on a suitable team machine or on the Sandbox ([13](13-security-testing-deployment.md) §13.3-13.4) |
| P-2 | **No essential function is postponed for lack of local resources**: vector search, BGE-M3, hybrid RAG, real tool calls, full multi-agent scenarios | Interchangeable `Embedder`/`LLMProvider`/`VectorIndex` ports ([05](05-architecture-overview.md)) |
| P-3 | **`scripted` and `cassette` never prove that the AI works**: they serve unit tests and replay; an AI feature is "operational" only after a test with a real model and real embeddings | "NO AI" / "REPLAY" label everywhere |
| P-4 | **The application is independent of the Sandbox**: local installation, import, KB, RAG, agents, scenarios, simulations, gaps, reports, export work without it; the Sandbox is a **later deployment** target | [13](13-security-testing-deployment.md) §13.4 |
| P-5 | **Windows / Ubuntu / macOS portability**, with CI on all three (CI: planned, not implemented — the repository contains no CI configuration) | [13](13-security-testing-deployment.md) §13.4 |
