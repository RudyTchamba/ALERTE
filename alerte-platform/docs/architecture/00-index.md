# ALERTE Platform — Architecture documents

> Status: design documents written in November 2026, before and during implementation. Where they differ from the code or from [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md), the code and the guide prevail. For installation, configuration and day-to-day use, start with [docs/ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md); for the API and event contracts, see `backend/CONTRACTS.md`.

This folder keeps only the documents that explain how ALERTE is designed. Everything about running the platform is in the guide.

## Documents

| # | Document | What it covers |
|---|---|---|
| 01 | [Vision and scope](01-vision-and-scope.md) | What ALERTE is and is not, where gaps come from, integrity rules I1–I7, the seven generic levels, the user journey and the demonstration targeted for the jury. |
| 03 | [Hackathon conformance](03-hackathon-conformance.md) | Official criteria and requirements mapped to features (C1–C5, E1–E11), a status check against the repository, the ITU-T Y.3172 mapping and the study of the ITU example repository. |
| 05 | [Architecture overview](05-architecture-overview.md) | C4 views (context, containers, components), the ten backend modules and their allowed dependencies, execution model, technology stack and the decision index. |
| 06 | [Data model](06-data-model.md) | Entity-relationship diagrams and the integrity rules of the data model. |
| 07 | [Knowledge and RAG](07-knowledge-and-rag.md) | Document pipeline, hybrid search with permissions, knowledge-base export/import, and licences. |
| 08 | [Agents and simulation](08-agents-and-simulation.md) | Agent tools and loop, citation checking, scenarios, exercise states, the deterministic coordinator, human seats and replay. |
| 09 | [Gap analysis and reports](09-gap-analysis-and-reports.md) | Gap typology, rules G1–G10, evidence, international references, human review, reports and scorecard. |
| 10 | [Audit and evaluation](10-audit-and-evaluation.md) | Hash-chained ledger, anchors, decision trace, and the evaluation metrics T1–T6. |
| 13 | [Security, testing, deployment](13-security-testing-deployment.md) | Threats, adversarial tests, container deployment and Sandbox options. |
| A9 | [ITU reference code study](appendix/A9-itu-reference-code-study.md) | Reading of the example repository cited by the hackathon: what is reusable, what is not. |
| A10 | [ITU PDFs findings](appendix/A10-itu-pdfs-findings.md) | Full reading of the AI Readiness report 2.0 and ITU-T Y.3172. |
| A14 | [Licences, SBOM, models](appendix/A14-licenses-sbom-models.md) | Software and model licences and the software bill of materials. |

## Related documents elsewhere in `docs/`

* [ALERTE_TESTING_GUIDE.md](../ALERTE_TESTING_GUIDE.md) — the testing guide: workspace, knowledge bases, agents, scenarios, exercises, reports, audit, reset. Installation is in the [backend](../../backend/README.md) and [frontend](../../frontend/README.md) READMEs.
* [knowledge-base/](../knowledge-base/) — publication policy, retrieval evaluation, and the Cameroon mandate sources.
* [validation/real-run-2026-11-28.md](../validation/real-run-2026-11-28.md) — record of the first multi-agent run with a real model (partial).

## Reading notes

* Diagrams are Mermaid (rendered natively on GitHub, or in VS Code with an extension).
* Several documents describe the design as planned in November 2026. Where a file, test or directory named in them does not exist in the repository, the text says "planned, not implemented"; claims that could not be checked are marked "to be verified".
