> **Appendix — Full reading of the AI Readiness 2.0 report and of ITU-T Y.3172 (local PDFs).**
> Raw research material produced on 2026-11-21 by a sub-agent (Haiku 5.5 model), partly reviewed by the architect. The markers "not verified" / `[NV]` / `[V]` / `[P]` / `[S]` / `[READ]` / `[ASSUMED]` are the sub-agent's (originally `[LU]` and `[SUPPOSÉ]` in French). Supporting document, not a specification. The two PDFs themselves are not in the repository.

---

# ITU findings: AI Readiness Report 2.0 (a) and Y.3172 (b)

Date of reading: 2026-11-21. Scope: two local PDFs read in full via `pdftotext -layout` (text extracted into a temporary working folder, outside this repository), plus PNG renderings of three figures of Y.3172 (Fig. 3, Fig. 4, Fig. I.1) to read their graphical content.

Conventions:
- **[READ]** = read in the PDF (text or figure). The page numbers are the printed folios.
- **[ASSUMED]** = inference by the reader, not written in the text.
- Verbatim quotations between quotation marks, in English as in the source document.
- The ALERTE project documentation was not consulted; the list of the nodes "attributed to Y.3172" comes from the brief (SRC, C, PP, M, P, D, SINK, MLFO, ML sandbox, ML intent). For the dimensions, the comparison is made with the 13 labels provided in the brief.

---

## Part (a): "AI Ready – Analysis Towards a Standardized Readiness Framework", Report 2.0, ITU, January 2026, 55 p.

### a.0 Structure [READ]

- Ch. 1 Introduction (p. 7-11). Ch. 2 Basic Framework (p. 12-16). Ch. 3 Structural Approach: factors and dimensions (p. 17-34). Ch. 4 AI Readiness Gap Analysis (p. 35-36). Ch. 5 Toolkit "AI Readiness Enablement Toolkit" (AI-RE Toolkit) and requirements ITU-AI-RE-Toolkit-REQ-001 to 028 (p. 37-42). Ch. 6 Future work (p. 43). FAQ (p. 46-50). References (p. 51-52).
- The text is at "Report 2.0"; the latest version of the text dates from January 2026, but the disclaimer states "Information provided is correct as of June 2025" (p. ii).

### a.1 Factors, "pillars" and dimensions

**Six factors** (introduction list, p. 7, then Ch. 3 p. 17-18):

| Intro, p. 7 (Sept. 2024) | Ch. 3, p. 17-18 (preliminary May 2024) |
|---|---|
| Open Data | Data ("Accessibility and quality of datasets") |
| Research | Research |
| Deployment | Deployment Support |
| Standards | Standards |
| Open source | Open source and Code |
| Sandbox | Sandbox Environments |

Label inconsistency noted [READ]: "Open Data" vs "Data", "Deployment" vs "Deployment Support", "Open source" vs "Open source and Code", "Sandbox" vs "Sandbox Environments". The date of the preliminary version also differs (Sept. 2024 p. 7; May 2024 p. 17).

**Five "pillars" of Ch. 2** (p. 12-16): Data; Digital Infrastructure; Digital Skills; Innovation Ecosystem; AI Policy. Each pillar has "Indices" then "Metrics" (table p. 12-13). The word "Dimensions" in the Ch. 2 table designates these 5 pillars, whereas Ch. 3 calls "dimensions" the 13 entries. **Terminological ambiguity of the report** [READ].

In Ch. 2 p. 16: "The AI Policy dimension evaluates the maturity of institutional frameworks..."; in Ch. 2 p. 15: Innovation Ecosystem announced as "six key dimensions: standards, Engagement in Open source, R&D, investment, GenAI Content, and AI Technology market size", whereas the table lists only five (no "GenAI content") [READ].

**Thirteen dimensions** (Ch. 3, p. 18-34) — exact names, starting pages:

1. Dimension 1: Data/model Marketplace (p. 18)
2. Dimension 2: Generated Content Marketplace (p. 19)
3. Dimension 3: Cross-domain correlation analysis (p. 20)
4. Dimension 4: Contextualization and Regional Impact (p. 21)
5. Dimension 5: Level of Integration of AI in Workflows (p. 22)
6. Dimension 6: Human Interface (p. 23)
7. Dimension 7: Strategy Alignment (p. 24)
8. Dimension 8: Collaboration with AI (p. 25)
9. Dimension 9: Impacts of Humans in AI Integration (p. 26)
10. Dimension 10: AI & Policies (p. 28)
11. Dimension 11: AI for Inclusion (p. 29)
12. Dimension 12: Granular Priorities (p. 32)
13. Dimension 13: Digital Infrastructure (p. 33)

Attachment to the factors, as written in the text [READ]:
- D1: "mapped to the factor of open data and open source" (p. 19).
- D2: "mapped to the open data and open-source factor" (p. 20).
- D3: "mapped to open data and standards" (p. 21).
- D4: "mapped to open data, research, and deployment" (p. 22).
- D5: "mapped to the Standards factor" (p. 23).
- D6: "mapped to Standards and deployment factors" (p. 24).
- D7: "mapped to the Standards factor due to the need for a standardized format for intent coordination" (p. 25).
- D8: "mapped to the open-source and Standards factor" (p. 26).
- D9: "could be mapped with the Sandbox factor" (p. 27, hypothetical wording).
- D10: "mapped to Sandbox and deployment factors" (p. 28).
- D11: "mapped with the Sandbox factor" (p. 30).
- D12: "mapped to the deployment factor" (p. 32).
- D13: "mapped to deployment" (p. 33).

Consequence [READ + ASSUMED]: the **Research** factor has an explicit attachment only for D4. The **Deployment** factor is the most frequent (D4, D6, D10, D12, D13).

**Selection of the dimensions** [READ]: "The dimensions are chosen based on whether they fit some axis (e.g., X, Y) and whether it is possible to plot the progress of different levels of entities across these axes" (p. 17).

**Indices** [READ] (p. 17): two types, "(1) 0/1 filter, (2) weightage, which goes from 0-1". The weightings "reflect the relative importance given to different metrics and dimensions in different countries or companies". **Metrics**: "domain-specific Key Performance Indicators (KPIs) under each dimension, which will be designed and reviewed by domain experts" (p. 17).

### a.2 Correspondence table: dimensions of our project to the report

The labels of our project come from the brief. Their detailed content (metrics, attachments) could not be compared because the project was not read.

| # | Dimension of our project | Dimension of the report (page) | Correspondence | Remark |
|---|---|---|---|---|
| 1 | Data/model marketplace | Dimension 1: Data/model Marketplace (p. 18) | Identical | FAQ 25 (p. 49-50) proposes to rename; answer: "Data is not a product but an asset"; the report cites ITU-T Y.3176 for the definition of "machine learning marketplace". |
| 2 | Generated content marketplace | Dimension 2: Generated Content Marketplace (p. 19) | Identical (case) | Defined as an ecosystem for creating new datasets/models (p. 19), distinct from D1 (FAQ 2, p. 47). |
| 3 | Cross-domain correlation | Dimension 3: Cross-domain correlation analysis (p. 20) | Close label | Add "analysis". |
| 4 | Contextualisation and regional impact | Dimension 4: Contextualization and Regional Impact (p. 21) | Identical (spelling) | FAQ 3 (p. 47): distinction with Dimension 12. |
| 5 | Integration of AI in workflows | Dimension 5: Level of Integration of AI in Workflows (p. 22) | Close label | Add "Level of". |
| 6 | Human interface | Dimension 6: Human Interface (p. 23) | Identical | — |
| 7 | Strategy alignment | Dimension 7: Strategy Alignment (p. 24) | Identical | "Intent distribution" concept in 6 steps (p. 24). Caution: "intent" has an organisational meaning here, different from "ML intent" in Y.3172. |
| 8 | Collaboration with AI | Dimension 8: Collaboration with AI (p. 25) | Identical | — |
| 9 | Impacts of humans in AI integration | Dimension 9: Impacts of Humans in AI Integration (p. 26) | Identical (case) | — |
| 10 | AI and policies | Dimension 10: AI & Policies (p. 28) | Close label | "&" vs "and". |
| 11 | AI for inclusion | Dimension 11: AI for Inclusion (p. 29) | Identical (case) | — |
| 12 | Granular priorities | Dimension 12: Granular Priorities (p. 32) | Identical | — |
| 13 | Digital infrastructure | Dimension 13: Digital Infrastructure (p. 33) | Identical | The report also has a "Digital Infrastructure" pillar in Ch. 2 (p. 15) with other sub-indices. |

**Summary**: 13 dimensions out of 13 match by label. The differences are only in case, spelling or added words. **Difference of substance**: the report does not fix a single attachment per dimension (sometimes several factors), and Ch. 2 proposes another breakdown into 5 pillars, with other sub-indices. This must be kept in mind if our project uses one or the other hierarchy.

### a.3 Requirements and recommendations on the requested themes

All quotations are [READ]. "REQ" = requirement of Ch. 5; the requirement is worded "it is required that" unless stated otherwise.

**Knowledge records (format, form)**
- p. 37: "Users provide unstructured data ... The materials will be transformed into knowledge records using the standardized ITU AI Readiness record format. The knowledge records will be stored in the ITU AI Readiness Knowledge Base, which serves as the brain and the foundation of the toolkit."
- REQ-024 (p. 41): "the knowledge base uses a uniform/standard record format for the storage and processing of knowledge records. NOTE: knowledge records are a processed form of data inputs. An example of a knowledge record format is vectorized data records."
- Ambiguity: the "standardized ITU AI Readiness record format" is **never defined** in the report (no schema, no field). Only the note "vectorized data records" exists as an example.
- REQ-023 (p. 41): structured data "machine-readable properties".

**Vectorisation**: the only mention is the example "vectorized data records" (REQ-024 NOTE, p. 41). No requirement on the embedding, its model, or reversibility. [ASSUMED]: the report does not address the fact that a vector may retain part of the information of the source (hence of private data). This point is for us to handle, not the report.

**Distributed vs central knowledge bases** (tensions):
- REQ-015 (p. 40): "it is required that the knowledge base be hosted in the ITU AI4G Sandbox." (Central KB.)
- REQ-025 (p. 41): "it is required that the knowledge base be distributed, and the consumers of the knowledge base select, process the knowledge records from the distributed knowledge base based on user preferences/priorities."
- REQ-026 (p. 41): "it is required that the toolkit be used locally, and data not be moved from the country of use. NOTE: knowledge base is updated in the ITU AI4G Sandbox with AI Readiness Record formats."
- REQ-007 NOTE (p. 39): "multiple instances of the toolkit can exist at the same time, being connected to the ITU AI4G Sandbox in parallel (for KB records transfer only). Since these instances do not transfer data between each other, there are no data privacy concerns between the users."
- p. 43 (Ch. 6): "Toolkit and models would be hosted locally using ITU standards-based Sandbox, providing a trusted and secure environment ..."
- **Tension** [READ + ASSUMED]: the report describes at the same time a **centrally hosted** KB (REQ-015), a **distributed** KB (REQ-025), a **local** use without data transfer (REQ-026), and instances that **transfer KB records** to the sandbox (REQ-007). It does not say: which copy is authoritative; whether a "knowledge record" (processed data) is data in the sense of REQ-026 (the report itself says it is "a processed form of data inputs"); nor how the records go up to the central KB.

**Localisation / data sovereignty / local processing**
- REQ-026 (above): local processing, "data not be moved from the country of use".
- REQ-027 (p. 41): "local rules be respected for data privacy and governance. NOTE: regular compliance reports would be produced for this by agents."
- REQ-028 (p. 41): "the only persistent records in the toolkit be knowledge base Records, and input materials be stored only temporarily during training and fine-tuning and be deleted immediately afterwards."
- Metric p. 29: "Data sovereignty metrics: policies related to ownership and movement of data." (metric, not requirement).
- Pilot (p. 43): "Pilot users would be chosen and encouraged to run the toolkit locally."
- **Tension**: FAQ 16 (p. 48): "Even if private data is used to train the model, it will only be stored in the knowledge base temporarily and will be deleted when the training is done." Apparent contradiction with REQ-028 (only the records persist), since here private data is "stored in the knowledge base temporarily".
- Tension: user story 1 (p. 38): "The materials are handled in a trusted sandbox and analyzed by the ITU AI RE Toolkit." Whereas REQ-026 asks for local processing.

**Hosting / sandbox**
- Our project and the report speak of an "ITU AI4G Sandbox" (REQ-015, REQ-016, p. 40): it is a named platform, not a generic concept.
- The word "sandbox" covers at least five meanings in the report: (i) the **factor** "Sandbox Environments: Platforms for AI experimentation and validation" (p. 18); (ii) the **platform** ITU AI4G Sandbox (p. 40, 43); (iii) a "**trusted sandbox**" for processing the inputs (p. 38); (iv) "**vertical sandboxes**" for policy simulation (p. 29); (v) **simulators** and "virtual sandbox for policy" (p. 28, FAQ 6 p. 46-47). The report does not establish a link with the ML sandbox of Y.3172 (see part b).
- REQ-016 (p. 40): "it is recommended that the toolkit interface with the ITU AI4G Sandbox with input data or simulated data in the sandbox." NOTE: uses = simulate regulatory interventions, evaluate applications in a controlled setting, provide gap analyses and scenario-based recommendations.

**Interoperability**
- Standards factor (p. 18): "Standards: Ensuring trust, interoperability, and compliance."
- Dimension 5 (p. 22): "A standardized interface to host the APIs will be needed."
- Dimension 7 (p. 24-25): "A standard template for tasks should be developed."
- Index "Data Interoperability: Standard data formats" (p. 12). Metric "Standards-compliant data formats" (p. 19). The report names no precise format.
- FAQ 13 (p. 48-49): "interoperability between existing platforms and the ITU AI-RE Toolkit can be realized using ITU standards." And: "The AI Readiness project itself does not provide or use platforms such as Hugging Face for data/model exchange."

**Open data / open source**
- Factor Open data: "Accessibility and quality of datasets for analysis of AI applications" (p. 17); "public data, open for analysis by anyone, requires cleaning and anonymization to remove confidential or personal information" (p. 17).
- Factor Open source: "Enabling rapid adoption through an open developer ecosystem" (p. 18).
- Insight 9 (p. 9): "Open-source technologies lower entry barriers for AI adoption worldwide."
- Index "Open Datasets and models" (p. 12).
- Dimension 8 (p. 26): "The collaboration may require both open-source and closed-source models."
- Ch. 6 (p. 43): "Open standards development processes, such as ITU, increase the trust among stakeholders ..." and "ITU AI Readiness Challenge ... to crowdsource solutions for building an open knowledge base" (p. 43).
- No open-licence requirement for the outputs of the toolkit; licences appear as a metric ("license metrics (types of licenses)", p. 19).

**Data governance**
- Data pillar: "Data Governance" (index, p. 12); "lack of data governance frameworks limits effective and trustworthy data use" (Insight 6, p. 9).
- Metric p. 19: "Data governance metrics, such as: the percentage of datasets under partner agreements ..."
- REQ-010 (p. 39): "verify 1) dataset metadata and provenance verification, 2) model training, tuning, versioning, and deployment lifecycle assessment, and 3) data privacy, security, and ethical compliance tracking consistent with international standards."

**Provenance**
- REQ-010 (above, p. 39): "dataset metadata and provenance verification".
- p. 15: "Transparency mechanisms: disclosure of data provenance and labeling practices".
- p. 28: "new policies may be recommended, related to new sources of data: datasets, provenance of data, models, and risk assessment via Sandbox/Policy/SINK as per ITU-T Y.3172." (Note: the report cites SINK as an output of Y.3172 here.)

**Sharing of models and data**
- Dimension 1 (p. 18-19): "The number of open datasets and downloads from the data marketplace"; "Metrics and Properties of open-source models, such as openly published weights".
- Dimension 1: "Privacy and security — ... Authentication, Authorization mechanisms, and just-in-time deletion of private data."
- Dimension 1: "Data collection sources (location: home/enterprise/public ...)".
- Standard mentioned: "Standards on personal data protection." (p. 19).
- No requirement of federated model sharing in the toolkit; the only mention is the requirement to generate a fine-tuned model (REQ-005, p. 39).

**AI Lab**: absent (0 occurrences in the report).

**Agents**: three occurrences [READ] — REQ-027 NOTE ("regular compliance reports would be produced for this by agents", p. 41); p. 31 ("Use of agents for the user interface, e.g., question answers on the domain, such as navigation"; the agent is an inclusion metric). No definition or control of the agents.

**Sandbox**: see above and dimensions 9, 10, 11 (p. 27-31). Explicit requirement: REQ-016 (recommended), REQ-015 (required). For policy AI: "AI is used in the sandbox to provide implications of policy in the verticals" (FAQ 7, p. 47); "Feedback and advice on the policy, per se, are provided by domain experts ... Hence, the use of AI in policies is limited to validating the impact." This point is an explicit safeguard: humans for decisions.

**Human safeguards** [READ]: p. 29 "This includes accountability of final decisions, which remains with humans."; Dimension 9 (p. 26) "There are scenarios when AI decisions are referred back to domain experts to guarantee the accountability of the decision."

### a.4 Chapter "AI Readiness Gap Analysis" (Ch. 4, p. 35-36)

**Method** [READ] (p. 35): "bottom-up" approach: analysis of use cases, then plugfests, then expert consultation. The 13 dimensions and metrics are "derived from the plugfest project reports" after "several rounds of consultation with experts". **No quantitative gap computation**. The "gap" is a qualitative comparison between the status quo and the target.

**Three categories of gaps** (p. 35-36):
1. **Gaps in international standards** — examples: "data harmonization, generative AI, and energy readiness for AI". Sub-points: Data Readiness (dataset quality, multimodal collection/preprocessing pipeline, "discoverability, reusability, and customization of datasets"), GenAI Readiness (local fine-tuning, trust), Energy AI Readiness (energy metrics, "energy cost of data collection").
2. **Gaps in implementations** — "some countries achieve high efficiency of AI technology, yet due to the lack of supporting infrastructure, suggestions and predictions provided by AI could not be transformed into effective applications"; "lack of digitalized datasets and models" (p. 36).
3. **Gaps in policies** — "Approaches to framing AI policies, especially for cross-domain AI governance and policies for domain-specific integration of AI, differ between countries"; need for alignment between ministries (p. 36).

**Reusable for a gap typology** [ASSUMED for the wording]: the triple typology standards / implementation / policies is simple and explicit, and each category cites examples. Other reusable building blocks: the notion of "compound gap" (REQ-012, p. 40 NOTE: "a combined or interconnected gap that arises when multiple dimensions interact"); the distinction "status quo / gap / recommendations" (Ch. 5, p. 37); and the possibility of weighting the gaps by indices (p. 37-38).

### a.5 Maturity scales and criteria

- The report asks for them to be evaluated: REQ-004 (p. 39): "it is required that the maturity levels per dimension be evaluated." **No scale is defined** in the text.
- A mention "basic level of assessment, as defined in the levels, is the first level of adoption" (FAQ 24, p. 49) refers to undefined "levels".
- Three levels of AI skills are given as an **example of an index** (p. 38): "AI literacy level" (basic); "Specialized AI skills" (intermediate); "Workforce upskilling" (highest). These are not maturity levels of a dimension.
- Aggregation: REQ-021 (p. 40): "composite scoring is calculated by aggregating weighted metrics within each dimension." No formula.
- Weighting: 0/1 or 0-1 indices (p. 17, p. 37). For a ranking based on weightings, the report requires: "(1) publishing the weightages in a policy paper, (2) results from the baseline foundational model" (p. 37-38).
- The report therefore has **no** maturity scale nor fixed scoring. Any maturity score will have to be designed by us.

---

## Part (b): ITU-T Recommendation Y.3172 (06/2019), "Architectural framework for machine learning in future networks including IMT-2020", 34 p.

### b.0 Normative character [READ]

- "Compliance with this Recommendation is voluntary. However, the Recommendation may contain certain mandatory provisions ..." (p. ii).
- Normative keywords: "is required to" (mandatory), "is recommended" (recommended), "can optionally" (optional); "shall/should/may" are to be interpreted in the same way, except in the annexes (p. 3).
- Appendix I and II: "does not form an integral part of this Recommendation" (informative).
- Keywords listed: "Architectural framework, high-level architecture, IMT-2020, intent, machine learning, ML, orchestrator, overlay, pipeline, requirements, sandbox, training, underlay" (p. i).

### b.1 Definitions (clause 3.2) [READ]

- 3.2.2 **machine learning function orchestrator (MLFO)**: "A logical node with functionalities that manage and orchestrate the nodes in a machine learning pipeline." (p. 2)
- 3.2.3 **machine learning model**: model resulting from learning, usable for predictions on new data. (p. 2)
- 3.2.4 **machine learning overlay**: "A loosely coupled deployment model of machine learning functionalities whose integration and management with network functions are standardised." (p. 2)
- 3.2.5 **machine learning pipeline**: "A set of logical nodes, each with specific functionalities, that can be combined to form a machine learning application in a telecommunication network." (p. 2)
- 3.2.6 **machine learning sandbox**: "An environment in which machine learning models can be trained, tested and their effects on the network evaluated." NOTE: "designed to prevent a machine learning application from affecting the network, or to restrict the usage of certain machine learning functionalities." (p. 2)
- 3.2.7 **machine learning underlay network**: telecommunication network (e.g. IMT-2020) interfaced with ML overlays. (p. 2)

Note: **"ML intent" is not defined in clause 3**.

### b.2 Nodes and components: definitions and presence [READ]

Clause 8.1 "High-level architectural components" (p. 14-16) and Figure 3 (p. 14). Figure 3 legend: "PP : Pre-producer" (typo in the figure; the text says "PP (preprocessor)").

- **SRC (source)** (8.1, item 1): "This node is the source of data that can be used as input to the ML pipeline." NOTE 2: UE, SMF, AF.
- **C (collector)**: "This node is responsible for collecting data from one or more SRC nodes." NOTE 3: can configure the SRCs (RRC for UE; vendor OAM for SMF).
- **PP (preprocessor)**: "This node is responsible for cleaning data, aggregating data or performing any other preprocessing needed for the data to be in a suitable form so that the ML model can consume it."
- **M (model)**: "This is a machine learning model, in a form which is usable in a machine learning pipeline." NOTE 4: e.g. ML algorithm implemented as an NF.
- **P (policy)**: "This node enables the application of policies to the output of the model node." NOTE 5: "Specific rules can be put in place by a network operator to safeguard the sanity of the network, e.g., major upgrades may be done only at night time or when data traffic in the network is low."
- **D (distributor)**: "This node is responsible for identifying the SINK(s) and distributing the output of the M node to the corresponding SINK nodes." NOTE 6: can configure the SINKs (RRC for UE).
- **SINK**: "This node is the target of the ML output on which it takes action." NOTE 7: e.g. UE that adjusts the measurement periodicity.
- **Service egress / ingress points** (NOTE 8; symbol Figure 2, p. 4): egress = producer role; ingress = consumer role.
- Inconsistency [READ]: the text of 8.3 (p. 19) describes the chain "collector → preprocessor → model → policy → SINK" **without D**; D appears only in 8.1 and the figures.

**MLFO** (8.1, item 2, p. 15): "a logical node with functionalities that manage and orchestrate the nodes of ML pipelines based on ML Intent and/or dynamic network conditions." NOTE 9: "selects and reselects the ML model based on, e.g., its performance." NOTE 10: placement responsibility. NOTE 11: chaining. **In clauses 7.x** the word "MLFO" does not appear: the requirements speak of "orchestration functionality" (REQ-ML-MNG-004, p. 13) or "management and orchestration functions" (REQ-ML-DEP-003, p. 8). The link is made by Table II.1 (p. 23).

**ML sandbox** (8.1, item 3, p. 15): "An ML sandbox is an isolated domain which allows the hosting of separate ML pipelines to train, test and evaluate them before deploying them in a live network. For training or testing, the ML sandbox can use data generated from simulated ML underlay networks and/or live networks." NOTE 13: supervised ML to train the models in the sandbox.

**ML intent** (NOTE 12 under MLFO, p. 16): "Figure 4 includes ML Intent to emphasise its important role as input to the MLFO. ML Intent is a declarative description which is used to specify an ML application. ML Intent does not specify any technology-specific network functions to be used in the ML application and provides a basis for mapping ML applications to diverse technology-specific network functions. ML Intent may use a metalanguage specific for machine learning to define ML applications."

### b.3 Presence of the nodes and components attributed to Y.3172 (requested table)

| Node / component (our project) | Present in the text? | Where (clause / page) | Remark |
|---|---|---|---|
| SRC (source) | Yes, defined | 8.1 item 1 (p. 14-15); Fig. 3; Fig. 4 | Defined as a data source; instantiated on UE, SMF, AF (NOTE 2). |
| C (collector) | Yes, defined | 8.1 item 1 (p. 14); NOTE 3 | Collects from SRC; can configure SRC. |
| PP (preprocessor) | Yes, defined | 8.1 item 1 (p. 15); abbreviations (p. 3) | Figure 3 writes "Pre-producer" (typo). |
| M (model) | Yes, defined | 8.1 item 1 (p. 15); abbreviations (p. 3) | The generic term "machine learning model" is in 3.2.3 (p. 2). |
| P (policy) | Yes, defined | 8.1 item 1 (p. 15); NOTE 5 | Example of an operator rule (off-peak hours). |
| D (distributor) | Yes, defined | 8.1 item 1 (p. 15); NOTE 6; Fig. 3 | Absent from the chain of 8.3 (p. 19). |
| SINK | Yes, defined | 8.1 item 1 (p. 15); NOTE 7 | Target of the ML output. |
| MLFO | Yes, defined | 3.2.2 (p. 2); 8.1 item 2 (p. 15); 8.2 (p. 17-19); Table II.1 (p. 23) | Absent from the requirements of clause 7 (which speak of "orchestration functionality"). |
| ML sandbox | Yes, defined | 3.2.6 (p. 2); 8.1 item 3 (p. 15); 8.2 "ML sandbox subsystem" (p. 18-19); 8.3 (p. 19); Table II.1 (p. 23) | The word "sandbox" does not appear in the requirements of clause 7; "isolated environment" appears in REQ-ML-DEP-002 NOTE 1 and REQ-ML-MNG-004. |
| ML intent | Yes, but **not defined in clause 3** | NOTE 12 under 8.1 item 2 (p. 15); 8.2 (p. 17, 18); 8.3 (p. 19); App. I (p. 22); Table II.1 (p. 24) | Absent from the requirements of clause 7 (which speak of "declarative specification"). The word "intent" appears in clause 3 only in the expression "no normative intent" (p. 3, unrelated meaning). |

Other terms met in Y.3172 (not requested but useful): ML pipeline (3.2.5), ML overlay (3.2.4), ML underlay network (3.2.7), data handling reference points (8.1), SBA (8.1, "may be used").

Terms of the AI Readiness report and their presence in Y.3172 [READ]: "knowledge record", "vectoriz", "AI Lab", "agent", "provenance", "explain", "privacy", "audit" (a single occurrence: "network security auditing" in the introduction, p. 4), "trace", "record": **absent** from Y.3172.

### b.4 Reference points and interfaces [READ]

- **Figure 4** (p. 17), read from the image: 1, 2 = data-handling reference points between simulated underlay networks and the ML pipeline in the sandbox; 3 = sandbox ↔ ML pipeline; 4 = ML pipeline ↔ ML underlay networks; 5, 6 = management ↔ ML pipeline and management ↔ sandbox; 7 = MLFO ↔ other M&O functions (e.g. Y.3111); 8, 9 = reference points between pipeline nodes located at different levels. In the figure, the "ML intent" feeds the MLFO, which is in the "Management subsystem".
- Three subsystems (8.2): management subsystem (MLFO + M&O); ML pipeline subsystem; ML sandbox subsystem.
- SBA ([b-ETSI TS 129 500]): "may be used" (8.1, p. 15-16; 8.2 NOTE 3). Figure 3: the "Service ingress/egress points" are service points, not normative reference points.
- Data-handling reference points: "Using these reference points, any impact to the ML underlay networks is localised to the source of data and target of configurations" (8.1, p. 16).
- Interface requirements: REQ-ML-DEP-001 (recommended, "Well-defined reference points ... are required", p. 7); REQ-ML-INT-003 (recommended; a) existing standard protocols; b) NF-specific interfaces/APIs; c) logical interfaces between multi-level ML functions) (p. 9-10).

### b.5 Requirements (clause 7) [READ]

Table of the requirements with the conformance type (as the requirement is worded in the text):

| ID | Type | Content (faithful summary) | Page |
|---|---|---|---|
| REQ-ML-COR-001 | recommended | Correlate data from multiple sources | 5 |
| REQ-ML-COR-002 a) | required | Support several technologies (IMT-2020) | 6 |
| REQ-ML-COR-002 b) | recommended | Interface with external non-IMT-2020 entities | 6 |
| REQ-ML-COR-003 | required | Distributed instantiation at several levels | 6 |
| REQ-ML-DEP-001 | recommended | Define the interaction points ML / underlying NFs (description: "Well-defined reference points ... are required") | 7 |
| REQ-ML-DEP-002 | required | Split or combined deployment across underlying NFs; NOTE 1: GPU training in an isolated environment | 7 |
| REQ-ML-DEP-003 | required (text: "should provide the ability") | Flexible placement of ML functions, coordinated with M&O | 8 |
| REQ-ML-DEP-004 | required | Add/remove data sources or configuration targets on the fly | 8 |
| REQ-ML-INT-001 | recommended | Transfer of trained models between levels | 9 |
| REQ-ML-INT-002 | required | Transfer of data for training or testing between levels | 9 |
| REQ-ML-INT-003 | recommended | Standard interfaces, specific APIs, logical interfaces | 9-10 |
| REQ-ML-INT-004 | recommended | Data sharing between ML functions via "distributed data sharing mechanisms" | 10 |
| REQ-ML-SPEC-001 | required | Standard representation of ML applications, translatable into ML functions | 10 |
| REQ-ML-SPEC-002 | required | Specify data sources, model repositories, output targets, resource and time constraints | 10 |
| REQ-ML-SPEC-003 | required | Flexible split according to the specifications | 11 |
| REQ-ML-SPEC-004 | required | Specification by third parties (sources, model repositories, targets, constraints) | 11 |
| REQ-ML-MNG-001 | required | Model selection at set-up; dynamic selection for new sources | 12 |
| REQ-ML-MNG-002 | required | Training and updating of models without network impact | 12 |
| REQ-ML-MNG-003 | required | Monitor the effect of ML on the network; update models and/or policies without impact | 12 |
| REQ-ML-MNG-004 | required | Orchestration function to manage all ML functions; reconfiguration if a performance threshold is crossed; comparison in an isolated environment | 13 |
| REQ-ML-MNG-005 | required | Flexible multi-level chaining | 13 |

Notes: conformance rests on the text "is required to" (5 and following); internal wordings may diverge (e.g. DEP-001, DEP-003). The requirements are described using "NOTE"s which are informative.

### b.6 Security, traceability, policies (useful for our audit journal and our safeguards) [READ]

Clause 9 (p. 19-20): this is the only security paragraph, without a requirement identifier: "It is required to prevent from unauthorized access to, and data leaking from, an ML pipeline, whether or not they have a malicious intention, with implementation of mechanisms regarding authentication and authorization, external attack protection, etc." And: the general security requirements of IP-based networks "should be applied [ITU-T Y.2701] [ITU-T Y.3101]".

Elements usable as safeguards:
- **Isolation**: definition of the sandbox "designed to prevent a machine learning application from affecting the network" (3.2.6); "isolated environment" for GPU training (REQ-DEP-002 NOTE 1) and model comparison (REQ-MNG-004).
- **Policy gate**: node P that applies operator rules to the model output before SINK (8.1; NOTE 5: "major upgrades may be done only at night time or when data traffic in the network is low"). REQ-DEP-001 NOTE 1: "Such application of ML output may be controlled by network operator policies."
- **Monitoring and reconfiguration**: REQ-MNG-003 (monitor the effect, update without impact); REQ-MNG-004 (performance threshold → reconfiguration; selection according to "internal policies").
- **Declarative specification = intent traceability**: REQ-SPEC-001/002; NOTE 12 (ML intent describes the application without technical functions). A trace of the ML intent and of its translation by the MLFO would be consistent with this model, but Y.3172 does not impose it.
- **Declared chaining**: NOTE 11 (chain declared in the application specification, implemented by the MLFO).
- **Controlled interfaces**: service egress/ingress points (NOTE 8); SBA (optional).
- **Third parties**: REQ-ML-SPEC-004 (specification by third parties): no right control described.

**Notable absences** [READ]: no requirement of audit log, trace, recording of decisions, model versioning (the only occurrence of "version" is in the bibliography), data provenance, explainability, encryption, privacy/consent, data retention/deletion, nor human intervention. The AI Readiness report has these subjects (REQ-010 provenance and versioning; REQ-028 deletion of the inputs) but does not derive them from Y.3172.

---

## Summary of points of attention for the project

1. **Naming**: the word "intent" has two meanings. In AI Readiness (Dimension 7), it is an organisational intent broken down into sub-intents (p. 24). In Y.3172, it is a declarative description of an ML application (NOTE 12, p. 16). To be distinguished in our documentation.
2. **Y.3172 is not a source for "knowledge records", vectorisation, agents, AI Lab or provenance.** These concepts come from the AI Readiness report.
3. **Local vs distributed**: the report is itself contradictory (REQ-015, REQ-025, REQ-026, REQ-007, FAQ 16, p. 43). Do not cite it as a single rule.
4. **Format of the records**: not defined in the report. The only lead is "vectorized data records" (REQ-024 NOTE).
5. **No maturity scale** in the report (REQ-004 only). Scoring is also unspecified (REQ-021).
6. **Dimension 9**: the attachment to Sandbox is hypothetical ("could be mapped"); do not state it as established.
7. **Figure I.1 and Figure 4** are figures; the PNG renderings were kept in a temporary working folder, not in the repository.

## Files

The text extracted from the AI Readiness report, the text extracted from Y.3172 and the PNG renderings of the Y.3172 figures (p. 20, 23, 27) were kept only in a temporary working folder during the research; they are not in this repository (the paths of that folder are not recorded here).
