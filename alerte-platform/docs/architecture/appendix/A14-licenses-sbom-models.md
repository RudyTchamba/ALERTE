> **Appendix — Research: software licences, models, SBOM.**
> Raw research material produced on 2026-11-21 by a sub-agent (Haiku 5.5 model), partly reviewed by the architect. The markers "not verified" / `[NV]` / `[V]` / `[P]` / `[S]` are the sub-agent's. Supporting document, not a specification.

> **No licence has been chosen for the ALERTE project yet** (there is no `LICENSE` file in the repository; see the Licence section of the root `README.md`). This appendix is the reference for the licences of the **dependencies** and of the **models**; it is a survey, not a statement of the project's own licence. Choosing the project licence must take into account the findings below (in particular the AGPL, LGPL and non-commercial points) and requires legal advice.
>
> Reading note for the current code: the direct dependencies actually used by the backend are listed in `backend/requirements.in` (pinned in `backend/requirements.txt`) and those of the frontend in `frontend/package.json`. The platform uses SQLite and ChromaDB, WeasyPrint, pypdfium2 and pdfplumber; PyMuPDF is not used (and the CI `licences` job rejects it). Several components of the table below (for example PostgreSQL, psycopg, asyncpg, Procrastinate, pgqueuer, Qdrant, Milvus, pgvector, FAISS, LanceDB, Docker Desktop) are **alternatives that were examined**, not dependencies of the current code. The survey was not updated after implementation, and the licence statuses below are those of 2026-11-21.

---

# A14 — Licences, SBOM and models (ALERTE)

Date of research: 2026-11-21. Working document, **not legal advice**.

Legend of the statuses:
- **[V]** verified on an official source that was read (repository page, Hugging Face model card, Hugging Face API, legal page), or on a search result citing the official source.
- **[P]** from general knowledge, not re-read in this session. To be confirmed before any decision.
- **[NV]** not verified (source inaccessible or uncertain information).

---

## 1. Inventory of software licences

### 1.1 Software table

| Component | SPDX licence | Status | Risk (for an MIT/Apache-2.0 publication) | Replacement / action |
|---|---|---|---|---|
| **PyMuPDF** | AGPL-3.0 (separate commercial licence offered by the publisher) | [V] (COPYING read) | **High**: AGPL network and linking obligations; incompatible with distribution under MIT/Apache-2.0 without a commercial licence | **Do not use.** Replace with pypdfium2 (rendering) + pdfplumber/pdfminer.six/pypdf (text) |
| **Docker Desktop** | Conditional: Docker Subscription Service Agreement | [V] (Docker FAQ, search results) | **Medium to high**: free use only if < 250 employees AND < USD 10 M revenue; otherwise paid subscription per user | Docker Engine (Apache-2.0) + Compose (Apache-2.0), or Podman (Apache-2.0) |
| **psycopg (3)** | LGPL-3.0 | [P] | **Low to medium**: LGPL, acceptable as an unmodified dependency; to be documented (possibility to re-link) | Keep if accepted; alternative: asyncpg (Apache-2.0) |
| FastAPI | MIT | [P] | Low | - |
| Starlette | BSD-3-Clause | [P] | Low | - |
| Uvicorn | BSD-3-Clause | [P] | Low | - |
| Pydantic | MIT | [P] | Low | - |
| SQLAlchemy | MIT | [P] | Low | - |
| Alembic | MIT | [P] | Low | - |
| asyncpg | Apache-2.0 | [P] | Low | - |
| httpx | BSD-3-Clause | [P] | Low | - |
| NetworkX | BSD-3-Clause | [P] | Low | - |
| NumPy | BSD-3-Clause | [P] | Low | - |
| pdfplumber | MIT | [P] | Low | - |
| pdfminer.six | MIT | [P] | Low | - |
| pypdf | BSD-3-Clause | [P] | Low | - |
| pypdfium2 | Apache-2.0 OR BSD-3-Clause | [P] | Low | Recommended replacement for PyMuPDF |
| docling | MIT | [P] | Low to medium (model dependencies to be checked separately) | Check the licence of the models it downloads |
| WeasyPrint | BSD-3-Clause | [P] | Low | - |
| ReportLab | BSD (open source); separate commercial offer for some extensions | [P] | Low to medium (check the modules used) | - |
| openpyxl | MIT | [P] | Low | - |
| python-docx | MIT | [P] | Low | - |
| pytesseract | Apache-2.0 | [P] | Low | - |
| Tesseract OCR | Apache-2.0 | [P] | Low | - |
| tessdata (tessdata_fast / tessdata_best) | Apache-2.0 | [P] | Low; check the LICENSE file of the tessdata repository | - |
| cryptography | Apache-2.0 OR BSD-3-Clause | [P] | Low | - |
| canonicaljson | Apache-2.0 | [P] | Low | - |
| rfc8785 (JCS) | [NV] | [NV] | [NV] | Check the licence of the PyPI package before use |
| Procrastinate | MIT | [P] | Low | - |
| pgqueuer | MIT | [P] | Low | - |
| ChromaDB | Apache-2.0 | [P] | Low | - |
| Qdrant | Apache-2.0 | [P] | Low | - |
| Milvus | Apache-2.0 | [P] | Low | - |
| pgvector | PostgreSQL License | [P] | Low | - |
| FAISS | MIT | [P] | Low | - |
| LanceDB | Apache-2.0 | [P] | Low | - |
| sqlite-vec | MIT OR Apache-2.0 | [P] | Low | - |
| React | MIT | [P] | Low | - |
| Vite | MIT | [P] | Low | - |
| TypeScript | Apache-2.0 | [P] | Low | - |
| React Router | MIT | [P] | Low | - |
| TanStack Query / Table | MIT | [P] | Low | - |
| Tailwind CSS | MIT | [P] | Low | - |
| Radix UI | MIT | [P] | Low | - |
| shadcn/ui | MIT (code copied into the repository) | [P] | Low; it is a code copy: keep the attribution | - |
| lucide-react | ISC | [P] | Low | - |
| Recharts | MIT | [P] | Low | - |
| react-i18next | MIT | [P] | Low | - |
| openapi-typescript | MIT | [P] | Low | - |
| Vitest | MIT | [P] | Low | - |
| Playwright | Apache-2.0 | [P] | Low | - |
| Docker Engine | Apache-2.0 | [P] | Low | - |
| Podman | Apache-2.0 | [P] | Low | - |
| PostgreSQL | PostgreSQL License (permissive, MIT/BSD type) | [P] | Low | - |
| SQLite | Public domain | [P] | None | - |
| Ollama | MIT | [P] | Low | - |
| vLLM | Apache-2.0 | [P] | Low | - |
| llama.cpp | MIT | [P] | Low | - |
| Hugging Face TEI | Apache-2.0 | [P] | Low | - |

**Components to flag (none must be introduced without an explicit decision):** PyMuPDF (AGPL-3.0), Docker Desktop (conditional), psycopg (LGPL-3.0, to be documented). Not retained in the list: Elastic License, Redis RSAL/SSPL, MongoDB SSPL, BSL: to be avoided if added later (check the recent versions of Redis, which changed their licence policy [NV]).

**Compatibility with MIT/Apache-2.0 publication:** MIT, Apache-2.0, BSD, ISC, PostgreSQL and public-domain components are compatible. LGPL (psycopg) is compatible as an unmodified dependency, with documentation obligations. AGPL (PyMuPDF) is not compatible with a permissive publication if the code is linked or distributed: **legal advice required** before any exception.

### 1.2 Transitive dependencies

Transitive licences are not listed here: they must be extracted automatically (see section 3).

---

## 2. Models and weights

### 2.1 Distinction code / weights / conditions of use

For a Hugging Face model, three levels may have different licences: the **inference code** (often Apache-2.0 or MIT), the **weights** (licence of the model, often identical to the code but not guaranteed), and the **conditions of use** (Acceptable Use Policy, threshold clauses, attribution). Each card must be read.

### 2.2 Models table

| Model | Displayed licence (HF card) | Status | Notable conditions | Compatibility with "open source preferred" | Languages (FR/EN/AR) |
|---|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct | [NV] | [NV] | - | - | - |
| Qwen2.5-1.5B-Instruct | [NV] | [NV] | - | - | - |
| Qwen2.5-3B-Instruct | **qwen-research** | [V] | Research licence: not permissive for commercial use | **No** (unless agreed) | Multilingual 29+ languages (card) [V] |
| Qwen2.5-7B-Instruct | **apache-2.0** | [V] | Standard Apache-2.0 | **Yes** | 29+ languages including FR, EN, AR [V] |
| Qwen2.5-14B-Instruct | **apache-2.0** | [V] | Standard | **Yes** | 29+ languages [V] |
| Qwen2.5-32B-Instruct | **apache-2.0** | [V] | Standard | **Yes** | 29+ languages [V] |
| Qwen2.5-72B-Instruct | **qwen** (Qwen license) | [V] | Own licence, not Apache; user-threshold clause (100 M) [P] | **No** | 29+ languages [V] |
| Qwen3-{…} (Apache-2.0 expected for the family) | [NV] (HF API not read) | [NV] | To be checked card by card | [NV] | 119 languages announced [P] |
| Llama 3.x (e.g. Llama 3.1 8B Instruct) | **Llama 3.1 Community License** (custom proprietary licence, not OSI) | [V] | Threshold of 700 M monthly active users (Meta licence required beyond); "Built with Llama" attribution; derivatives named "Llama…"; Acceptable Use Policy | **No** | Multilingual (official list to be checked) [NV] |
| Mistral 7B | [NV] | [NV] | - | - | - |
| Mistral Nemo 12B Instruct (mistralai/Mistral-Nemo-Instruct-2407) | **apache-2.0** | [V] (search, official card cited) | A third-party mirror (llmware, "mistral-research") differs: use the official repository | **Yes** | Multilingual (FR, AR: [P]) |
| Mistral Small | [NV] | [NV] | - | - | - |
| Gemma (e.g. gemma-2-9b-it) | **Gemma Terms of Use** (proprietary licence) | [V] (summary of the official page, page partially read) | Prohibited-use policy incorporated; redistribution with a copy of the terms and clauses passed on downstream; Gemma 4 governed by a separate licence | **No** (custom terms) | [NV] |
| Phi-3 / Phi-4 | MIT [P] | [NV] | - | Yes [P] | Mostly EN [P] |
| DeepSeek (distilled models / V-series) | MIT for the code; model licence to be checked [NV] | [NV] | - | [NV] | - |
| BGE-M3 (BAAI/bge-m3) | **mit** | [V] | - | **Yes** | 100+ languages (XLM-RoBERTa), FR, EN, AR included [V] |
| bge-reranker-v2-m3 (BAAI) | **apache-2.0** | [V] (HF API) | - | **Yes** | Multilingual [V] |
| multilingual-e5-small / base / large (intfloat) | **mit** (large verified) | [V] for large; small and base [P] | Notes on low-resource languages | **Yes** | ~94-100 languages (XLM-R) [V] |
| jina-embeddings-v3 | **cc-by-nc-4.0** | [V] (HF API) | **Non-commercial**: incompatible with commercial use / permissive publication | **No** | Multilingual [P] |
| nomic-embed-text-v1.5 / v2 | Apache-2.0 expected | [NV] (HF API not read) | Check the card; v1.5 mostly English [P] | [NV] | Mostly EN [P] |
| Qwen3-Embedding | Apache-2.0 expected [P] | [NV] | To be checked | [NV] | Multilingual [P] |

### 2.3 Recommendations (subject to verification of the cards and to tests)

**Generation (structured JSON Schema outputs under vLLM/Ollama):**
1. **Qwen2.5-7B-Instruct** (Apache-2.0 [V]): option for L4/A10-class GPUs. Multilingual support announced (FR, AR).
2. **Qwen2.5-14B-Instruct** (Apache-2.0 [V]): A10/A100 option, better quality.
3. **Qwen2.5-32B-Instruct** (Apache-2.0 [V]): 30B+ option, requires a larger GPU (A100 80 GB or equivalent, to be confirmed).
- Apache-2.0 alternative: **Mistral Nemo 12B** [V].
- To be **avoided** for a permissive publication: Qwen2.5-72B (Qwen license), Qwen2.5-3B (qwen-research), Llama 3.x (community licence), Gemma (proprietary terms).

**Embeddings:** **BGE-M3** (MIT [V]), multilingual 100+ languages, suited to FR/AR/EN. Alternative: multilingual-e5-large (MIT [V]).

**Reranker:** **bge-reranker-v2-m3** (Apache-2.0 [V]).

**What cannot be verified without execution:** real quality in Arabic and in legal French, reliability of the JSON Schema (failure rate, validation report), real latency and VRAM on A10/L4/A100, behaviour of the models after quantisation (GGUF/AWQ weights: **the licence of the quantised version may differ or be derived, to be checked**).

**Note on derived weights:** quantised versions (GGUF, AWQ, GPTQ) published by third parties generally inherit the original licence, but their cards may add conditions. Download from the publisher's official repository.

(For information, the models actually served in the measured demonstration are `Qwen/Qwen2.5-14B-Instruct-AWQ` for generation and `bge-m3` for embeddings, see the [backend README](../../../backend/README.md), section 5. The licence statuses above have not been re-verified since 2026-11-21.)

---

## 3. SBOM tooling and licence inventory [P]

| Tool | Role | Licence [P] |
|---|---|---|
| cyclonedx-py (Python) | CycloneDX SBOM generation | Apache-2.0 |
| @cyclonedx/cyclonedx-npm (Node) | CycloneDX SBOM generation | Apache-2.0 |
| SPDX tools (spdx-tools) | SPDX SBOM generation/validation | Apache-2.0 |
| Syft | SBOM generation (images, repositories) | Apache-2.0 |
| Grype | Vulnerability scan from an SBOM | Apache-2.0 |
| pip-licenses | Python licence inventory | MIT |
| license-checker (npm) | npm licence inventory | BSD-3-Clause |
| licensee | Licence detection | MIT |
| pip-audit | Python vulnerability audit | Apache-2.0 |
| npm audit | npm audit (built in) | - |
| OSV-Scanner | OSV audit | Apache-2.0 |
| ORT (OSS Review Toolkit) | Compliance review, licence policy | Apache-2.0 |
| REUSE (FSFE) | Per-file SPDX headers, compliance | Tool: GPL-3.0-or-later; specification: CC0 [P] |

**SBOM formats [P]:** CycloneDX 1.6 (ECMA-424 standard) and SPDX 2.3 (or SPDX 3.0 for ecosystem support). Recommendation: **CycloneDX 1.6** for dependencies and models, **SPDX** if the team or a buyer requires it; both are convertible.

**Proposed procedure (to be validated):**
1. Generate the Python SBOM (`cyclonedx-py`) and the npm SBOM (`@cyclonedx/cyclonedx-npm`) at each build, including transitive dependencies.
2. Produce a licence inventory (`pip-licenses`, `license-checker`) and compare it with an allow-list (MIT, Apache-2.0, BSD-2/3, ISC, PostgreSQL, public domain, documented LGPL-3.0).
3. Block in CI any licence outside the list (AGPL, GPL, SSPL, BSL, RSAL, "NOASSERTION", "other").
4. Scan for vulnerabilities (pip-audit, npm audit, OSV-Scanner, Grype).
5. For Docker images: Syft for the SBOM, Grype for the scan.
6. Publish the SBOMs as build artefacts (CycloneDX JSON).

(Current state, checked in the repository: only the PyMuPDF/`fitz` ban is enforced in CI, by the `licences` job of `.github/workflows/ci.yml`; the SBOM generation, the licence inventory with an allow-list and the vulnerability scans above are planned, not implemented.)

**GitHub Actions integration [P]:**
- `actions/dependency-review-action` (official GitHub): blocks the PRs that introduce a forbidden licence or a vulnerability.
- `anchore/sbom-action` (Syft): SBOM generation in CI, with upload.
- Transitive dependencies are covered by the lockfile (`uv.lock`/`poetry.lock`/`package-lock.json`): SBOMs must be generated from the lockfile, not from the direct dependencies only.

**Documentation of the licences of models and data:** create two files in the repository:
- `MODEL_LICENSES.md`: for each model, HF identifier, version (commit), code licence, weights licence, conditions of use, verification date, card URL.
- `DATA_LICENSES.md`: for each imported corpus or document, `license_spdx` (or `LicenseRef-...` if not SPDX), `redistribution` (yes/no/to be confirmed), official source, access date, and the mention "legal advice required".

(These two files do not exist yet. The knowledge-base metadata already has `license_spdx` and `redistribution` fields; in the implemented schema the `redistribution` values are `allowed`, `restricted` and `unknown`.)

---

## 4. Imported data and documents

**Method (no legal assumption):**
- For each imported document: record the official source (URL), the access date, the **`license_spdx`** if an open licence is explicitly published (e.g. Etalab-2.0, CC-BY-4.0, CC0), otherwise a **`LicenseRef-`** describing the condition as displayed by the source.
- Add a **`redistribution`** field: `yes` (explicit open licence), `no` (explicit prohibition), `to be confirmed` (silence or ambiguous conditions). Do not redistribute the documents marked `no` or `to be confirmed` without advice.
- Official texts (laws, decrees) often have reuse conditions specific to each State: **do not assert** a licence for the texts of Cameroon, the United Arab Emirates or other countries without a read official source.
- The ITU documents present in the repository (`T-AI4G-AI4GOOD-2025-6-PDF-E.pdf`, `T-REC-Y.3172-201906-I!!PDF-E.pdf`): check the ITU reuse policy before any redistribution. **[NV]**
- Generated test or sample data: state their licence explicitly (e.g. CC0 if created by the team).

**Legal advice required** for: any redistribution of official texts, any conclusion on the reuse of documents of a State, and any decision on the use of a model whose licence restricts commercial use.

---

## 5. Points not verified

- Exact licences of Qwen2.5-0.5B, 1.5B, Qwen3 (all formats), Mistral 7B, Mistral Small, Phi-3/4, DeepSeek, nomic-embed (v1.5/v2), Qwen3-Embedding: **[NV]** (API or page not read).
- Licence of the rfc8785 **package** on PyPI: **[NV]**.
- Licence of the tessdata and of the Arabic languages: **[P]**, to be read in the official repository.
- Licences of all the other libraries: **[P]** (general knowledge, not re-read).
- Current Docker pricing: contradictory depending on the sources; **[NV]**.
- Current Redis licence policy (RSAL/SSPL/AGPL since recent versions): **[NV]**.
- Quality, real languages, JSON Schema, VRAM: **not verifiable without execution**.
- Licence of the ITU texts: **[NV]**.
- Partial reading of the Gemma page (search result, not complete).

**Legal advice required** for: PyMuPDF (AGPL), psycopg (LGPL) if modified, Llama and Gemma (proprietary licences), Qwen2.5-72B and 3B, Docker Desktop (commercial conditions), jina-embeddings-v3 (non-commercial), and any data document.
