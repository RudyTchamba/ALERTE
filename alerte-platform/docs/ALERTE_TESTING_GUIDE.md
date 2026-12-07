# ALERTE Testing Guide

This guide tests an ALERTE installation that is already running: it starts after the [backend README](../backend/README.md) and the [frontend README](../frontend/README.md) have been completed. It follows the order of the application: workspace, country, knowledge bases, institutions, mandates, agents, scenario, exercise, results, reset. Each operation is described through the web interface (Method A) and through the command line or a script (Method B) where one exists.

**Contents**

- 0. Before you start
- 1. Check that the application is running
- 2. Workspace and tokens
- 3. Country
- 4. Knowledge bases
- 5. Institutions
- 6. Mandates, missions and responsibilities
- 7. Agents
- 8. Scenarios
- 9. Populating with the seed scripts
- 10. Exercise: set-up and launch
- 11. Watching the simulation
- 12. Gaps and evidence
- 13. Audit trail and replay
- 14. Reports, evaluation and exports
- 15. Reset and repeat
- 16. The AWS demonstration instance
- 17. Demonstration rehearsal
- 18. Troubleshooting
- Appendix A. Command line reference
- Appendix B. Scripts reference

---

## 0. Before you start

This guide tests an application that is already installed and running. It contains no installation procedure: install and start ALERTE with the [backend README](../backend/README.md) and the [frontend README](../frontend/README.md), then come back here. Sections describe what the code does. Operations the team ran on the demonstration instance are identified in Section 16. An operation marked "(not yet run by the team)" exists in the code but has not been repeated.

### 0.1 What you need

| Item | Where it is explained | Needed for |
|---|---|---|
| Backend installed and startable | [backend README, Section 3](../backend/README.md#3-install-the-backend) and [Section 6](../backend/README.md#6-start-the-backend) | everything |
| Frontend installed, or built and served by the backend | [frontend README, Section 3](../frontend/README.md#3-install-the-frontend) | every "Method A" step |
| `backend/.env` with an embeddings server (`ALERTE_EMBED_BASE_URL`, `ALERTE_EMBED_MODEL`) | [backend README, Section 4](../backend/README.md#4-configure-the-backend) and [Section 5](../backend/README.md#5-model-servers) | building and publishing knowledge bases (Section 4) |
| A generation server (`ALERTE_LLM_*`) | [backend README, Section 5](../backend/README.md#5-model-servers) | exercises in "real model" (`ai`) mode only |
| The 44 source PDFs | not in the repository (Section 4.9) | rebuilding the CM, GL, AE and ITU bases |
| The API address and port | you chose it when starting the backend (8000 by default; 8010 on the demonstration instance) | every command that takes `--api` or `curl` |
| The data folder (`ALERTE_DATA_DIR`) | Section 1.5 | every command line operation |
| A web browser | | every "Method A" step |

Without the PDFs, the Cameroon seed stops at its step 3 (Section 9.2). The only alternative that needs no PDF is the fictional `seed_demo.py` (Section 9.5), which still needs an embeddings server.

### 0.2 How to read this guide

Each operation is described in two ways when both exist.

* **Method A** uses the web interface. Menu names and button labels are quoted from the English interface in bold.
* **Method B** uses the command line (`python -m app.cli ...`, or a script). Commands run from `alerte-platform/backend/` with the virtual environment active, unless the text says otherwise.
* **Web Interface Only**: the operation exists only in the application.
* **Command Line Only**: the operation exists only as a command or script.
* **HTTP API / script only**: the operation is reachable only through `/api/v1/...`, called by a named script or by you. The interactive API documentation is at `/api/v1/docs`.

Each command block states the folder to run it from, what it changes, whether it can be repeated, the expected result and how to verify it. Placeholders in angle brackets (`<owner-token>`, `<api-key>`, `<instance-ip>`, `<PDF>`) are values you supply. Never paste a real token or key into a document, a chat or a screenshot.

Cross-references use section numbers ("Section 4.3"). The commands of the Linux shell are written in `bash`. On Windows, use the PowerShell equivalents (call `.\.venv\Scripts\python` in place of `python`, and `curl.exe`); the Windows commands of this guide follow each tool's documentation and have not been run by the team.

### 0.3 Language

* The interface is in English by default. French is selectable with the language selector in the top bar (entries `EN` and `FR`); the choice is stored in the browser. The browser language is ignored.
* Operational data and corpora stay in their original language: scenario events, action labels and mandate descriptions of the Cameroon pack are in French, agent briefs are in English, legal documents are in their own language (French or English). Expect French text inside the English interface wherever institution, mandate, scenario or document content appears.
* Messages of scripts, of the command line and of the API are in English. The exercise journal written by the simulation engine and server logs stay in French.

### 0.4 Offline operation

ALERTE needs the network only to reach the model servers named in `backend/.env`; when they run on the same machine or on a private network, nothing else needs Internet access. What must be downloaded beforehand (model weights, OCR languages) is listed in [backend README, Section 9](../backend/README.md#9-prepare-for-offline-use).

### 0.5 Reproducing this as a third party

* Get the code as described in the [backend README, Section 3.1](../backend/README.md#31-get-the-code). The code described here is on branch `Rudy` until it is merged into `main`.
* The 44 source PDFs are not in the repository, and the document registry records no download URL for them. You must obtain them from the project team. Without them you cannot rebuild the knowledge bases, and the Cameroon seed stops at its step 3.
* The fictional "Demoland" seed (`seed_demo.py`, Section 9.5) needs no PDF. It needs a running embeddings server, because publication is refused without vectors.
* Figures quoted as measured come from the demonstration instance on 28 November 2026. They are not stored in a repository file, so you cannot re-check them from the repository; repeat the operation to confirm them.


---

## 1. Check that the application is running

Do this before every session. If a check does not give the expected result, the correction is in the [backend README, Section 7](../backend/README.md#7-verify-the-backend); do not repair the installation from this guide.

### 1.1 Probes

Run from any folder. Use the port you started (8000 by default; 8010 on the demonstration instance). On Windows use `curl.exe`, not the PowerShell alias `curl`.

```bash
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/api/v1/ready
```

* Effect: read only. Repeatable.
* Expected: `{"status":"ok"}` for `/health`. For `/ready`: HTTP 200 and `{"ready": true, "checks": {...}}`; HTTP 503 if one check is false.
* `/ready` reports `database`, `data_dir` and the `knowledge` module (`fts5`, `chunks`, `fts_rows`, and `embedder` with `configured` true or false). It does not probe any model server: `ready` stays true when no embeddings server is configured (search is then lexical only), and the generation server is never probed. If `fts_rows` differs from `chunks`, `ready` is false and asks for a re-index.
* If you use the Vite development server, `curl http://localhost:5173/api/v1/health` must give the same answer (proxy to the backend).

### 1.2 Interface and API documentation

| Check | Address | Expected |
|---|---|---|
| Entry page | `<application-url>/access` (`http://localhost:5173/access` with the development server; the backend port when the built frontend is served by the backend) | the page with the cards **Create a workspace** and **Sign in with a token** |
| API documentation | `http://localhost:8000/api/v1/docs` (schema at `/api/v1/openapi.json`) | Swagger UI |

### 1.3 Models and tools (`doctor.py`)

Run from `alerte-platform/` with a Python 3 interpreter:

```bash
python3 scripts/doctor.py
```

* Options: `--backend-only` (skip the Node check), `--strict` (warnings also count as blocking).
* Effect: read only; probes the configured model servers on the network. Repeatable.
* Expected: one line per check (`OK`, `INFO`, `WARNING`, `BLOCKING`), the embeddings server line saying the configured model is served, and the last line `0 blocking issue(s).` (exit code 0). The generation server is required only for `ai` mode exercises.
* Use `doctor.py` here as a check. Its installation hints are explained in the backend README.

### 1.4 First start

After the first start the data folder contains `db/`, `blobs/`, `vector/`, `anchors/` and `exports/` (and `keys/` once the signing key exists). If they are missing, the backend runs on another folder than the one you think (Section 1.5).

### 1.5 Which data folder? (the trap)

The server and the command line always read `backend/.env` (its path is resolved from the code, not from the current folder), but the data folder `ALERTE_DATA_DIR` defaults to `./data`, **relative to the current folder** of the process. The folders `alerte-platform/backend/data` and `alerte-platform/data` can both exist: running a command from `alerte-platform/` instead of `alerte-platform/backend/` opens, and creates if missing, another database, unless `backend/.env` holds an absolute `ALERTE_DATA_DIR`. A shell variable overrides `.env`. Safest practice: an absolute `ALERTE_DATA_DIR` in `backend/.env` and always run from `alerte-platform/backend/`.

Check, in the shell you use for commands and in the shell that started the server:

```bash
cd alerte-platform/backend
source .venv/bin/activate
python -c "from app.core.config import get_settings as g; print(g().resolved_data_dir)"
grep '^ALERTE_DATA_DIR' .env
```

* Effect: read only. Repeatable. Do not display the whole `.env`: it may contain keys.
* Expected: the same absolute folder in both shells, and the folder the server was started on.
* Verify: `python -m app.cli knowledge kb-list` lists the bases you see in the interface. The answer `no workspace: create one` on a database you expected to be populated means a different folder (Section 18).

Prefer an absolute `ALERTE_DATA_DIR`, set identically in every shell (server, command line, scripts).


---

## 2. Workspace and tokens

### 2.1 What a workspace is

A workspace is an isolated working space. It holds countries, institutions, knowledge bases, mandates, agents, permissions, scenarios, exercises and reports. Two workspaces never see each other's data. You reach a workspace with a token. A token carries one role. Only a hash is stored; the clear value is shown once.

| Role | What it may do |
|---|---|
| `owner` | Everything in the workspace, including token management. Created with the workspace. |
| `facilitator` | Create and edit countries, institutions, mandates, actions, knowledge bases, documents, agents, model profiles and access grants. Create exercises and drive them through the API. |
| `auditor` | Read access to knowledge bases, agents, mandates, the ledger and reports. |
| `observer` | Read-only view of ONE exercise (public projection: no scenarios, no mandates, no free text). **Must be bound to an exercise** (field **Exercise** of the token). No access to knowledge bases or agents (HTTP 403). |
| `player` | Bound to one seat of one exercise (Section 10); created by the seat invitation; the interface and the command line do not create it by hand (the API does, with an exercise and a seat). No access to knowledge bases. |

Write routes of countries, institutions, mandates, actions, knowledge bases and agents require `facilitator`; `owner` is always accepted. The owner token starts with `own_`; other tokens start with the first three letters of their role.

Rules you will meet (verification level: code read, `app/workspaces/service.py` and `app/core/auth.py`; not run for this edit):

* An `observer` or `player` token that is not bound to an exercise is refused (`token.exercise_required`). A staff token (`facilitator`, `auditor`) may optionally be bound to one exercise: it then works only on that exercise and cannot create exercises.
* A token created by another token depends on it: **revoking a parent also invalidates every token it created** (seat links, observer links, QR codes). Tokens created before migration 0005 have an unknown parent and are not affected. Revoke old tokens first, then create the links you will actually use.
* A facilitator can delegate only `facilitator`, `player` and `observer`; never `auditor` or `owner` (`token.role_exceeds_parent`), but it can revoke any non-owner token. An owner token is always a root; a child token never outlives its parent.

Rules for tokens:

* A token is shown once. Copy it into a password manager or a local file with restricted permissions.
* Never paste a token, in clear, into a conversation, a ticket, a shell history you share or a screenshot. A token that was exposed must be revoked (Section 2.4).
* Pass a token to a script without echoing it: `read -rs TOKEN`, then `--token "$TOKEN"`, then `unset TOKEN`.

### 2.2 Create a workspace

A workspace can be created freely only on first start (no workspace exists) or when the backend runs with `ALERTE_BOOTSTRAP_ENABLED=true` (default `false`). Otherwise the request needs an owner token and the server answers `workspace.bootstrap_disabled`.

Create the workspace **before** you build any knowledge base (Section 4), so that the owner token is printed in a terminal and not captured by a log.

**Method A: through the web interface**

1. Open `/access`.
2. In the card **Create a workspace**, fill **Workspace name** (required), for example `ALERTE — Demonstration`. Optionally fill **Short identifier (slug)**: 2 to 99 lowercase letters, digits or hyphens.
3. Click **Create workspace**.
4. The page shows **Workspace “ALERTE — Demonstration” created** and **Owner token**. Copy the token: "This secret is shown only once and cannot be recovered".
5. Tick **I have copied and stored the owner token.** then click **Continue to the workspace**.

* Effect: creates a workspace and its owner token. Not repeatable without creating another workspace.
* Expected: you land on the home page `/`, signed in as owner.
* Verify: the home page says "You are in the workspace « ALERTE — Demonstration » with the role owner."
* If a workspace already exists and bootstrap is off, the card shows "A workspace already exists. Creating another one requires the owner token." Use Method B.

**Method B: through the command line**

Run from `alerte-platform/backend/`, virtual environment active, with the same `ALERTE_DATA_DIR` as the server (Section 1.5). Run it in a terminal, without `tee` or any redirection of the output.

```bash
cd alerte-platform/backend
source .venv/bin/activate
python -m app.cli workspace create --name "ALERTE — Demonstration"
```

```powershell
cd alerte-platform\backend
.\.venv\Scripts\python -m app.cli workspace create --name "ALERTE — Demonstration"
```

* Effect: writes directly into the data folder (no server needed, bootstrap rule not applied). Every call creates a new workspace. Not repeatable without creating another workspace.
* Expected output:

```
workspace created: <workspace-id> (ALERTE — Demonstration)
owner token (shown only once): own_...
```

* Verify: `python -m app.cli knowledge kb-list` no longer answers `no workspace: create one`; it prints the bases of the workspace, or nothing.
* As soon as two workspaces exist, every workspace-scoped command needs `--workspace <workspace-id>` (error `cli.workspace_ambiguous`, which lists the identifiers). `build_kb_from_pdfs.py` has no such option and stops with "workspace read failed" (Section 4.9). Use one workspace per data folder.

**HTTP API / script only:** `POST /api/v1/workspaces` with `{"name": "..."}` returns `workspace` and `owner_token`. Step 1 of `seed_rising_waters.py` and `seed_demo.py` (without `--token`) call it; `build_kb_from_pdfs.py` runs `workspace create` itself when no workspace exists and prints the token once.

### 2.3 Sign in with a token

**Method A: through the web interface**

1. Open `/access`.
2. In the card **Sign in with a token**, paste the token in **Access token**. The token is kept for this browser tab only.
3. Click **Sign in**.

* Expected: redirect to `/`. A wrong or revoked token shows the invalid-token message.
* Players and observers do not paste a token: they open their personal link (the token is after `#`).

**Method B:** Web Interface Only (the token is typed into the browser). Scripts take the token as `--token`.

### 2.4 Create and revoke tokens

In the interface only the owner manages tokens. The HTTP API is looser: a facilitator can create the tokens it is allowed to delegate (`facilitator`, `player`, `observer`; not `auditor`, not `owner`) and revoke any non-owner token.

**Method A: through the web interface**

1. Open **Access tokens** (menu group **System**, route `/settings/tokens`).
2. In **Create a token**, choose **Role** (`facilitator`, `observer` or `auditor`; the page offers only these three). For an `observer` the field **Exercise** is required (the exercise must already exist: create it first, Section 10); for the other roles, leave **Whole workspace** or choose an exercise to restrict the token. Optionally fill **Label**, and **Expires in (hours)** (1 to 8760; blank means no expiry).
3. Click **Create**. The token appears once under **New facilitator token** (or the role chosen). Copy it.
4. To revoke, click **Revoke** on the row and confirm. Message: **Token revoked**. A token cannot revoke itself (`token.self_revoke`).

* Expected: the table lists the token as active; after revocation, as revoked.
* Verify: sign in with the new token in a private window; after revocation, sign-in with it fails.

**Method B: through the command line (creation only)**

Run from `alerte-platform/backend/`, virtual environment active.

```bash
python -m app.cli workspace new-token --role facilitator --label "Jury facilitator" --expires-in-hours 72
```

* Arguments: `--role` (default `owner`; `owner`, `facilitator` and `auditor` work; `observer` and `player` are listed by the parser but **refused** with exit code 2, because they must be bound to an exercise: create them through the interface or the API), `--label` (default `Emergency token (CLI)`), `--expires-in-hours` (integer, default none), `--workspace` (needed only when several workspaces exist).
* Effect: adds a token; existing tokens stay valid. Every call adds one more valid token: run it once, and revoke the tokens you no longer need.
* Expected output: `new 'facilitator' token for workspace <workspace-id> (label: ...) — shown only once:` followed by the token.
* Revocation has no command: use Method A, or `DELETE /api/v1/tokens/{token_id}` (HTTP API only). Other routes: `GET /api/v1/tokens`, `POST /api/v1/tokens` (body `role`, `label`, `expires_in_hours`).

### 2.5 Lost or exposed owner token

The owner token cannot be read back. Whoever can run the command line on the data folder already controls the database; keep `ALERTE_DATA_DIR` private.

```bash
python -m app.cli workspace new-token --role owner --label "Recovery"
```

* Effect: adds a new owner token. Add `--workspace <workspace-id>` if several workspaces exist.
* To retire a token that was exposed: issue the new owner token, sign in with it, open **Access tokens** and click **Revoke** on the exposed one.

### 2.6 Several workspaces

A new workspace is an empty space; the old one stays intact. Resetting, new data folders and starting over are in Section 15. Two seed scripts create a new workspace each time their step 1 runs (Section 9).


---

## 3. Country

Page **Countries & institutions**, route `/studio/countries`, menu group **Prepare**. It has three tabs: **Countries**, **Institutions**, **Mandate registry**. Institutions are in Section 5, mandates in Section 6.

A country is optional for a knowledge base but is what attaches national institutions, scenarios and bases to each other. Country names are unique in a workspace (`country.duplicate`).

### 3.1 Create a country

**Method A: through the web interface**

1. Open `/studio/countries`, tab **Countries**.
2. Click **New country**. The dialog **New country** opens.
3. Fill the fields:

| Field | Value for the Cameroon demonstration | Rule |
|---|---|---|
| **Name** | `Cameroun` | required |
| **ISO 3166-1 alpha-2** | `CM` | optional in the form, exactly 2 letters, stored upper case (hint: "Two letters, e.g. CM") |
| **Languages** | `fr, en` | comma-separated |
| **Notes** | | optional |

4. Click **Save**. Toast **Saved**.

* Effect: creates one country. Repeating it with the same name is refused (`country.duplicate`).
* Expected: a row with the name, the ISO code, the languages and the status `active`.
* Use exactly `Cameroun` and `CM` if you will run the seed script afterwards: its step 2 looks the country up by ISO code and, if it is absent, creates `Cameroun`; a country created with the same name but without `CM` makes step 2 stop on the duplicate name.

**Method B:** HTTP API / script only. `POST /api/v1/countries` (body `name`, `iso2`, `languages`, `notes`). `seed_rising_waters.py` step 2 posts the country of `demo/rising-waters/setup-cm.json`: `{"name": "Cameroun", "iso2": "CM", "languages": ["fr", "en"]}` (the UAE twin, `setup-ae.json`: `Émirats arabes unis`, `AE`, `ar` and `en`). There is no command line for countries.

### 3.2 Edit, archive, delete

* **Edit**: change any field.
* **Archive**: the country stays in past exercises and disappears from new ones; **Show archived** displays it.
* **Delete**: refused with **Cannot delete** (`country.in_use`) if an institution or another record, for example an exercise, references the country; the dialog offers **Archive instead**.

The same operations exist in the HTTP API (`PATCH /countries/{id}`, `POST /countries/{id}/archive`, `DELETE /countries/{id}`).


---

## 4. Knowledge bases

A knowledge base (KB) is the corpus of documents that agents search. Every operation acts on exactly one base; there is no global build. Page **Knowledge bases**, route `/studio/knowledge`, menu group **Prepare**.

### 4.1 What is what

| Layer | What it is | Where it lives |
|---|---|---|
| Source documents | The original files, never modified | `<ALERTE_DATA_DIR>/blobs/knowledge_sources/<scope>/` (`CM`, `AE`, `GL`, `organizations/ITU`) |
| Extracted data and indexes | Extracted text, passages ("chunks"), vectors, lexical index (SQLite FTS5), vector index | the SQLite file `<ALERTE_DATA_DIR>/db/alerte.sqlite`; vector copy under `<ALERTE_DATA_DIR>/vector/` |
| Pipeline | Extraction and OCR, article-aware chunking, embedding, indexing, consistency check | `backend/app/knowledge/`, driven by `python -m app.cli knowledge ...` or by the interface |
| Published version | The immutable version agents use | the same SQLite file; created by "publish" |

`alerte-platform/knowledge_bases/` holds only author data (document registry `curation/documents.curation.json`, mandate registries, agent briefs, evaluation questions). It is not a built base.

### 4.2 The four corpora

Source: `knowledge_bases/curation/documents.curation.json` (44 documents).

| Code | Nature | PDFs in the registry | Languages of the documents (registry) | Built on the demonstration instance (28 Nov 2026) |
|---|---|---|---|---|
| `CM` | A country (Cameroon): laws, decrees, plans, reports | 17 | French 13, English 4 | 17 documents, 1 351 passages, vectors equal to passages, version 1 published |
| `AE` | A country (United Arab Emirates) | 9 | English 9 | 9 documents, 341 passages, version 1 published |
| `GL` | Global references (international precedents) | 16 | English 15, French 1 | 16 documents, 2 110 passages, version 1 published |
| `ITU` | An organization (Recommendation Y.3172 and an AI-readiness report), not a country | 2 | English 2 | not built |

**Languages: two different things.** The **language of a document** is set per document: the registry value is applied by `knowledge curate`, otherwise the pipeline detects it from the text; each passage also gets its own language. It does not depend on how the base was created. The **languages of a base** (field `--language` of `kb-create`, step 2 of the wizard) are only a declaration, but they matter in one place: the gap analysis writes its "not found in the corpus" queries in the languages declared by the bases it searches, and when a base declares none it uses the language of the scenario. A base declared `fr` only is therefore searched with French queries only, although CM holds 4 English documents. Declare every language present in the base, as in Section 4.4. Indexing, vectors (BGE-M3 is multilingual) and OCR (`ALERTE_OCR_LANGS`, default `ara+fra+eng`) do not depend on this declaration.

The counts of the last column were measured on the demonstration instance (the CM, GL and AE counts are recorded in `docs/validation/real-run-2026-11-28.md`); the CM figures (17 documents, 1 351 passages) were also observed on the developer machine. Rights recorded in the registry: 41 documents `unknown`, 2 `allowed`, 1 `restricted`. The duration of a build has not been measured: build before any recording.

**Type of the GL base.** `knowledge kb-create` defaults to `--kind national`, and `build_kb_from_pdfs.py` creates a missing base without `--kind`. A GL base created by that script is therefore stored as kind `national`, scope `country` (the source folder is `GL` either way). The gap engine ignores bases of kind `global_practices` or `prior_reports` as proof of a national competence, and a reference with a source must come from a `global_practices` base. Create GL first with the kind `global_practices` (Section 4.4), then run the build script, which keeps an existing base. How the GL base of the demonstration instance was created is not recorded: check its **Type** on the **Knowledge bases** page.

### 4.3 Prerequisites

* Embeddings: `ALERTE_EMBED_BASE_URL` and `ALERTE_EMBED_MODEL` (`bge-m3`) in `backend/.env` and a server that serves the model (Section 1.3). Without vectors a base cannot be published (`kb.publish.vectors_incomplete`).
* Tuning (defaults): `ALERTE_UPLOAD_MAX_MB=100` (largest file), `ALERTE_EMBED_BATCH_SIZE=16`, `ALERTE_EMBED_TIMEOUT_S=60`. On a slow machine, raise the timeout and lower the batch size (the build script suggests it on a `ReadTimeout`).
* OCR for scanned PDFs: Tesseract with the languages configured in `.env` (see the backend README). The log line `Could not get FontBBox from font descriptor` comes from the PDF library and is harmless.
* **Accepted file types**: `.pdf`, `.docx`, `.md`, `.markdown`, `.txt`, `.csv`. Each file is checked on entry: extension, size limit, real file signature, not empty, no duplicate (same SHA-256) in the base. The file picker of the interface also offers HTML, but the backend refuses `.html` and `.htm` (`kb.document.bad_type`).
* **One writer at a time.** SQLite allows one writer. Do not run two builds, or a build and a long server operation, on the same data folder at once. Build the bases one after the other.
* **Same data folder** for the server, the command line and the scripts (Section 1.5), otherwise the interface does not see what the command line built.
* Every command on a base needs `--country <CODE>` (the base code, for example `CM`) or `--kb-id <ID>`; without a scope the command refuses (`build.scope_required`).

### 4.4 Create a knowledge base

**Method A: through the web interface**

1. Open **Knowledge bases**, click **New knowledge base**. A three-step wizard opens: **Name & type**, **Country & domain**, **Review**.
2. Step 1: **Name** (the base code is derived from the name, upper-cased with other characters replaced by `-`; name the base exactly `CM`, `AE` or `GL` to get that code), **Description** (optional), **Type**: `National` (CM, AE) or `Global practices` (GL; this also gives it the scope `global`). Click **Next**.
3. Step 2: **Country / jurisdiction** (for example `Cameroun`; recommended for a national base: "without it, the base is linked to no institution"), **Domain** (for example `early_warning`), **Languages** (every language present in the documents of the base, Section 4.2: `fr` and `en` for CM, `en` for AE, `en` and `fr` for GL, `en` for ITU). Click **Next**.
4. Step 3 shows the summary. Click **Create**.

* Effect: creates an empty base. Creating a second base with the same code is refused (`kb.code_taken`).
* Expected: you land on the base page with the card **Next steps** (upload, review quality, publish).
* Verify: the base appears in the list with **Published version** `unpublished`.
* Limit: the wizard has no field for the code or the scope kind. An organization base (ITU) cannot be created in the interface; use Method B.

**Method B: through the command line**

Run from `alerte-platform/backend/`, virtual environment active.

```bash
python -m app.cli knowledge kb-create --code CM --name Cameroun --kind national --scope-kind country --language fr --language en
python -m app.cli knowledge kb-create --code AE --name AE --kind national --scope-kind country --language en
python -m app.cli knowledge kb-create --code GL --name GL --kind global_practices --scope-kind global --language en --language fr
python -m app.cli knowledge kb-create --code ITU --name ITU --kind mixed --scope-kind organization --language en
```

`--language` is repeated once per language. Without it the base declares no language. To correct the declaration of an existing base, send `PATCH /api/v1/knowledge-bases/<kb-id>` with `{"languages": ["fr", "en"]}` (the command line has no command for it; whether the interface offers the edit has not been checked).

* Arguments: `--code` and `--name` (required), `--kind {national,global_practices,scenario,prior_reports,mixed}` (default `national`), `--scope-kind {country,global,organization}`, `--domain`, `--language` (repeatable), `--description`, `--workspace`.
* Effect: creates an empty base and its source folder name. Not repeatable for the same code (refused, exit code 2).
* Expected output: `knowledge base created: <kb-id> code=CM scope=country folder=blobs/knowledge_sources/CM`.
* Verify: `python -m app.cli knowledge kb-list` prints one line per base: code, id, scope, `documents= ready= waiting= failed= chunks= vectors=x/y` and the general status.

Attach a country later: on the **Knowledge bases** list, column **Country / jurisdiction**, selector **Attach to a country**. Step 3 of `seed_rising_waters.py` does it for the country base.

### 4.5 Import documents

Every file becomes an independent document: a failure on one file never stops the others, and a refused file is never kept. File names are kept for information only; they never decide country, institution or type.

**Method A: upload in the interface**

1. Open the base, tab **Documents**. The line "Scope of this base (CM) — physical folder:" shows `blobs/knowledge_sources/CM`.
2. Drop files in the zone or click **Choose files**.
3. The table "N file(s) to import into base CM" lists each file with its SHA-256. For each file fill **Title**, **Document type**, **Language**, **Jurisdiction** and **Redistribution** (`unknown`, `allowed`, `restricted`). A badge warns of duplicates inside the batch.
4. Click **Import N file(s) into CM**. A progress bar per file follows the background job.

* Effect: copies the files into the scope folder and registers one document per file. Repeating the same file is refused as a duplicate.
* Expected: each document appears, then moves through the processing states to `ready` (or `needs review`, or `failed`).
* Verify: the **Status** column of the table and the tab **Quality & coverage**.

If PDFs are already in `blobs/knowledge_sources/<scope>/` (after a copy by the command line), the card "N file(s) in the folder but not registered" offers **Register these files in CM**: no copy, no move.

**Method B: through the command line**

Run from `alerte-platform/backend/`, virtual environment active.

Case 1: import files from anywhere. They are copied into the scope folder, then processed without vectors.

```bash
python -m app.cli knowledge import --country CM /path/to/file-1.pdf /path/to/file-2.pdf --meta language=fr --meta jurisdiction=CM
```

* Arguments: scope, positional `files` (one or more), `--meta KEY=VALUE` (repeatable; applies to every file; keys: `title`, `code`, `doc_type`, `doc_number`, `doc_date`, `jurisdiction`, `language`, `source_url`, `reliability`, `validity`, `license_spdx`, `redistribution`, `evidence_default`, `accessed_at`), `--no-process` (register only).
* Effect: adds documents. Exit code 1 if a file is refused.
* Expected output: one `imported <name> -> <path> (document <code>, <id>)` line per file, then `processed <version-id> state=... chunks=...`.

Case 2: copy a whole folder of PDFs, register them, apply the author metadata. The source folder is never modified; duplicates are skipped by SHA-256.

```bash
# dry run (default): nothing is written
python -m app.cli knowledge sources-migrate --map CM=/path/to/pdfs/CM
# copy for real and record provenance
python -m app.cli knowledge sources-migrate --map CM=/path/to/pdfs/CM --apply --manifest <data-folder>/migration_manifest_CM.jsonl
# register the copied files (no copy), then apply the registry metadata
python -m app.cli knowledge adopt --country CM --manifest <data-folder>/migration_manifest_CM.jsonl
python -m app.cli knowledge curate --country CM --curation ../knowledge_bases/curation/documents.curation.json --manifest <data-folder>/migration_manifest_CM.jsonl
# optional checks
python -m app.cli knowledge sources-list --country CM
python -m app.cli knowledge sources-verify --country CM
```

* Arguments: `sources-migrate`: `--map SCOPE=FOLDER` (required, repeatable; `organizations/ITU=<folder>` for ITU), `--source-kind {legacy_project,platform_existing,upload}`, `--label`, `--apply`, `--manifest`. `adopt`: scope, `--file` (repeatable), `--manifest`, `--meta KEY=VALUE`. `curate`: scope, `--curation` and `--manifest` (both required).
* Effect: `sources-migrate` without `--apply` writes nothing; with `--apply` it copies files. `adopt` registers documents in state "uploaded". `curate` sets titles, types, reliability, rights and document codes (`CM-01`...). Each command can be repeated: known files are skipped.
* The registry links a row to a PDF by the **file name** written in its `original_path`, through the SHA-256 recorded in the manifest. Do not rename the PDFs. A row whose file is absent is printed as `not applied: <code> (not_in_manifest)` and `curate` exits with code 1.
* Verify: `sources-list` prints `0 file(s) with no document record`; `sources-verify` prints `OK` and exits 0.

Document metadata can be edited afterwards in the interface: open a document, form **Metadata**, **Save**. **Upload a new version** adds a version (a published version is immutable). **Retire document** is refused if an exercise or a published version references it.

#### What to enter in the import table (Method A)

After you choose the files, the table lists one line per file with the columns **Title**, **Document type**, **Language**, **Jurisdiction**, **Redistribution**. What each column does:

| Column | Initial content | Accepted values | Rule for the documents of the registry |
|---|---|---|---|
| **Title** | the file name without `.pdf` | free text, up to 500 characters | the registry title of the table below. If you keep the file name, that is the title shown in lists and citations. **Enter it before importing**: the title is copied into every passage and into the lexical index when the document is processed, and editing it later on the document page does not update them (reprocess the document to do it). |
| **Document type** | empty | free text (no list is enforced; it is compared exactly, in lower case, by the search filter on document type) | the registry vocabulary: `law`, `decree`, `regulation`, `treaty`, `plan`, `strategy`, `framework`, `guideline`, `standard`, `report`, `statement`, `charter`, `paper`, `press` |
| **Language** | empty | free text, a code such as `fr` or `en` | the language of the text itself, not of the base: exactly `fr` or `en` per line of the table below. Nothing checks the value (`fra` or `fr-FR` are stored as typed), and a wrong value mislabels the short passages of the document (passages under 120 characters take the document language; longer ones are detected). If left empty, the pipeline detects it. |
| **Jurisdiction** | empty | free text, up to 100 characters | `CM` for the Cameroon base, `AE` for the United Arab Emirates base (the code of the base, as `knowledge curate` does). Leave it empty for GL and ITU: the registry gives none, and the tab **Quality & coverage** then lists "jurisdiction" as missing metadata for those documents. |
| **Redistribution** | `unknown` | `unknown`, `allowed`, `restricted`, in lower case (another spelling is refused with `validation.failed`) | the value of the table below. It decides whether the text can be exported in an open publication (Section 4.12): `allowed` yes, `restricted` no, `unknown` no (the rights were not verified). Never put `allowed` without a written proof of the licence. |

Four things the table cannot do, and what to do instead:

* **The document code.** The import form has no code field, and a code cannot be edited afterwards. Documents imported through the interface get codes `DOC-0001`, `DOC-0002`, and so on, not `CM-01`... Only `knowledge curate` (Method B, Case 2) sets the registry codes. The reference questions of Section 4.13 (`expected_document`: `CM-10`...) name their expected document by registry code; after an import through the interface the codes differ (`DOC-0001`...), so `kb_eval.py` cannot match them (not tested). For the demonstration bases, use Method B, Case 2 (`sources-migrate`, `adopt`, `curate`), which needs no typing; use the table below only to check what the interface shows, or for a hand-made import.
* **Reliability, number, date, validity, licence.** They are not in the import table. Set them afterwards on the document page, form **Metadata**: **Reliability** starts at `unofficial`, which is wrong for an official law (use the **Reliability** column below), and the licence of GL-05 and GL-06 is `LicenseRef-US-Federal-Government-Public-Domain` (field **License**), the redistribution status `allowed` of these two documents being justified by it. The validity is `unknown` for all 44 documents.
* **File names.** Find the line of a file with the **File name** column. Seven files carry a name that does not match the registry title (Section 4.9): for those, go by the file name, not by the title. A file whose name is not in the table is not a document of the registry: you decide its values.
* **Duplicates.** Importing a file already present in the base (same SHA-256) is refused.

Values per document, taken from `knowledge_bases/curation/documents.curation.json` (the registry; Rights recorded: 41 `unknown`, 2 `allowed`, 1 `restricted`):

**Base CM** (17 documents). Jurisdiction: `CM`.

| Code | File name | Title | Document type | Language | Redistribution | Reliability |
|---|---|---|---|---|---|---|
| CM-01 | `CM-01_Law_No_2024-017_of_23_December_2024_on_the_Protection_of_Personal_Data.pdf` | Loi n°2024/017 du 23 décembre 2024 relative à la protection des données à caractère personnel | `law` | `fr` | `unknown` | `official` |
| CM-02 | `CM-02_Law_No_2010-013_of_21_December_2010_Regulating_Electronic_Communications_in_Cameroon.pdf` | Loi n°2010/013 du 21 décembre 2010 régissant les communications électroniques au Cameroun | `law` | `fr` | `unknown` | `unknown` |
| CM-03 | `CM-03_Law_No_2015-006_of_20_April_2015_Amending_Law_2010-013.pdf` | Loi n°2015/006 du 20 avril 2015 modifiant et complétant certaines dispositions de la loi n°2010/013 | `law` | `fr` | `unknown` | `unknown` |
| CM-04 | `CM-04_Law_No_2010-012_of_21_December_2010_on_Cybersecurity_and_Cybercriminality.pdf` | Loi n°2010/012 du 21 décembre 2010 relative à la cybersécurité et la cybercriminalité au Cameroun | `law` | `fr` | `unknown` | `unknown` |
| CM-05 | `CM-05_Law_No_86-016_of_6_December_1986_on_the_General_Reorganisation_of_Civil_Protection.pdf` | Loi n°86/016 du 6 décembre 1986 portant réorganisation générale de la protection civile | `law` | `fr` | `unknown` | `unofficial` |
| CM-07 | `CM-07_Decree_No_98-031_of_9_March_1998_on_the_Organisation_of_Emergency_and_Rescue_Plans.pdf` | Rapport du Cameroun sur la Décennie internationale de la prévention des catastrophes naturelles (IDNDR) | `report` | `fr` | `unknown` | `unknown` |
| CM-08 | `CM-08_Decree_No_2005-124_on_Emergency_Telecommunications_as_Cited_by_IFRC.pdf` | Décret n°2005/124 du 15 avril 2005 portant organisation du Ministère des Postes et Télécommunications | `decree` | `fr` | `unknown` | `unknown` |
| CM-09 | `CM-09_Law_No_90-047_of_19_December_1990_on_the_State_of_Emergency.pdf` | Loi n°90/047 du 19 décembre 1990 relative à l'état d'urgence | `law` | `fr` | `unknown` | `unknown` |
| CM-10 | `CM-10_National_Contingency_Plan_Plan_National_de_Contingence_PNC.pdf` | Plan national de contingence du Cameroun, livre premier (avril 2011) | `plan` | `fr` | `unknown` | `unknown` |
| CM-11 | `CM-11_Law_No_2019-024_of_24_December_2019_on_the_General_Code_of_Regional_and_Local_Authorities.pdf` | Loi n°2019/024 du 24 décembre 2019 portant Code général des collectivités territoriales décentralisées | `law` | `fr` | `unknown` | `unknown` |
| CM-12 | `CM-12_IFRC_Republic_of_Cameroon_Mapping_of_International_Disaster_Response_Laws_Rules_and_Principles_2021.pdf` | IFRC — Republic of Cameroon: Mapping of International Disaster Response Laws, Rules and Principles (mai 2021, brouillon) | `report` | `en` | `unknown` | `summary` |
| CM-13 | `CM-13_IFRC_Disaster_Risk_Management_Law_Template_Cameroon_2022.pdf` | IFRC — Republic of Cameroon: Mapping of Legal and Policy Arrangements for Disaster Risk Management, including Public Health Emergencies and international disaster assistance | `report` | `en` | `unknown` | `summary` |
| CM-14 | `CM-14_National_Artificial_Intelligence_Strategy_SNIA_July_2025_MINPOSTEL.pdf` | Article de presse (Investir au Cameroun) sur la Stratégie nationale d'intelligence artificielle | `press` | `fr` | `unknown` | `unofficial` |
| CM-15 | `CM-15_Statement_of_Cameroon_on_Protection_of_Persons_in_the_Event_of_Disasters_UN_General_Assembly_Sixth_Committee_79th_Session.pdf` | Déclaration du Cameroun, 79e session de l'Assemblée générale des Nations unies, Sixième Commission : protection des personnes en cas de catastrophe | `statement` | `fr` | `unknown` | `unknown` |
| CM-16 | `CM-16_UNICEF_Cameroon_Floods_Flash_Update_No_5_Far_North_24_October_2024.pdf` | UNICEF Cameroon — Floods Flash Update No. 5, Far North (24 octobre 2024) | `report` | `en` | `unknown` | `summary` |
| CM-17 | `CM-17_Gavi_Cholera_in_Cameroon_When_Climate_Disaster_Unleashes_an_Epidemic.pdf` | Banque mondiale / MoPH Cameroun — Environmental and Social Commitment Plan, Health Security Program in Western and Central Africa, Phase III (P508837) | `report` | `en` | `unknown` | `unknown` |
| CM-18 | `CM-18_Cholera_Preparedness_and_Response_Plan_Ministry_of_Public_Health.pdf` | Plan de préparation et de riposte au choléra, Ministère de la Santé publique | `plan` | `fr` | `unknown` | `unknown` |

**Base AE** (9 documents). Jurisdiction: `AE`.

| Code | File name | Title | Document type | Language | Redistribution | Reliability |
|---|---|---|---|---|---|---|
| AE-01 | `AE-01_Federal_Decree-Law_No_45_of_2021_on_the_Protection_of_Personal_Data.pdf` | Federal Decree-Law No. (45) of 2021 concerning the Protection of Personal Data | `law` | `en` | `unknown` | `unknown` |
| AE-02 | `AE-02_UAE_National_Strategy_for_Artificial_Intelligence_2031.pdf` | UAE National Strategy for Artificial Intelligence 2031 | `strategy` | `en` | `unknown` | `unknown` |
| AE-04 | `AE-04_How_the_UAE_Public_Alert_Chain_Works_UAE-Alert_Cell_Broadcast_NCEMA_TDRA.pdf` | The UAE Charter for the Development and Use of Artificial Intelligence (juillet 2024) | `charter` | `en` | `unknown` | `unknown` |
| AE-05 | `AE-05_Federal_Decree-Law_No_35_of_2024_on_the_Reorganisation_of_the_Civil_Defence_Authority.pdf` | Federal Decree-Law No. (35) of 2024 on the Reorganization of the Civil Defence Authority | `law` | `en` | `unknown` | `unknown` |
| AE-06 | `AE-06_Record_Rainfall_of_16_April_2024_NCM_Figures.pdf` | Unprecedented rainfall in the United Arab Emirates (Natural Hazards 121, 2025) | `paper` | `en` | `unknown` | `unofficial` |
| AE-09 | `AE-09_Federal_Decree-Law_No_3_of_2003_Regulating_the_Telecommunications_Sector_as_Amended.pdf` | Federal Decree-Law No. (3) of 2003 Regulating Telecommunications | `law` | `en` | `unknown` | `unknown` |
| AE-10 | `AE-10_Federal_Decree-Law_No_34_of_2021_on_Countering_Rumours_and_Cybercrimes.pdf` | Federal Decree-Law No. (34) of 2021 on Countering Rumors and Cybercrimes | `law` | `en` | `unknown` | `unknown` |
| AE-11 | `AE-11_Federal_Decree-Law_No_6_of_2007_Establishing_the_National_Centre_of_Meteorology_as_Amended_Latest_Amendment_2026.pdf` | Federal Decree-Law No. (6) of 2007 regarding the Establishment and Regulation of the National Center of Meteorology (NCM) | `law` | `en` | `unknown` | `unknown` |
| AE-12 | `AE-12_TRA_Technical_Specification_TS040_Cell-Broadcast_Requirements_for_Handsets_Effective_1_January_2016.pdf` | TRA Technical Specification — Enabling Cell Broadcast for National Public Warning Service (UAE-Alert), TS FS 001 v2.0 | `standard` | `en` | `unknown` | `unknown` |

**Base GL** (16 documents). Jurisdiction: empty.

| Code | File name | Title | Document type | Language | Redistribution | Reliability |
|---|---|---|---|---|---|---|
| GL-01 | `GL-01_EU_Directive_2018-1972_Electronic_Communications_Code.pdf` | Directive (EU) 2018/1972 establishing the European Electronic Communications Code (version consolidée EUR-Lex du 18.10.2024) | `law` | `en` | `unknown` | `summary` |
| GL-02 | `GL-02_EU_Regulation_2024-1689_Artificial_Intelligence_Act.pdf` | Regulation (EU) 2024/1689 laying down harmonised rules on artificial intelligence (AI Act) | `law` | `en` | `unknown` | `official` |
| GL-03 | `GL-03_EU_Regulation_2016-679_General_Data_Protection_Regulation.pdf` | Regulation (EU) 2016/679 on the protection of natural persons with regard to the processing of personal data (GDPR) | `law` | `en` | `unknown` | `official` |
| GL-04 | `GL-04_Philippines_Republic_Act_10639_Free_Mobile_Disaster_Alerts_2014.pdf` | Republic Act No. 10639 (20 juin 2014) mandating telecommunications service providers to send free mobile alerts | `law` | `en` | `unknown` | `unofficial` |
| GL-05 | `GL-05_US_47_CFR_Part_10_Wireless_Emergency_Alerts.pdf` | 47 CFR Part 10 — Wireless Emergency Alerts (extrait) | `regulation` | `en` | `allowed` | `official` |
| GL-06 | `GL-06_US_FCC_Hawaii_False_Alert_Investigation_Report_2018.pdf` | FCC — Report and Recommendations: Hawaii Emergency Management Agency, January 13, 2018 False Alert | `report` | `en` | `allowed` | `official` |
| GL-07 | `GL-07_Japan_J-Alert_National_Instantaneous_Warning_System.pdf` | World Bank / GFDRR — Information and Communication Technology for Disaster Risk Management in Japan (octobre 2019) | `report` | `en` | `restricted` | `summary` |
| GL-09 | `GL-09_UN_Early_Warnings_for_All_Executive_Action_Plan_2023-2027.pdf` | UN — Early Warnings for All: Executive Action Plan 2023-2027 | `plan` | `en` | `unknown` | `official` |
| GL-11 | `GL-11_ITU_Guidelines_for_National_Emergency_Telecommunication_Plans.pdf` | ITU — Guidelines for national emergency telecommunication plans | `guideline` | `en` | `unknown` | `official` |
| GL-12 | `GL-12_ITU-T_X.1303_Common_Alerting_Protocol_CAP_1.2.pdf` | ITU-T X.1303 bis (03/2014) — Common alerting protocol (CAP 1.2) | `standard` | `en` | `unknown` | `official` |
| GL-13 | `GL-13_UNDRR_Sendai_Framework_for_Disaster_Risk_Reduction_2015-2030.pdf` | UNDRR — Sendai Framework for Disaster Risk Reduction 2015-2030 | `framework` | `en` | `unknown` | `official` |
| GL-14 | `GL-14_African_Union_Malabo_Convention_Cybersecurity_and_Data_Protection_2014.pdf` | African Union Convention on Cyber Security and Personal Data Protection (EX.CL/846(XXV)) | `treaty` | `en` | `unknown` | `unknown` |
| GL-15 | `GL-15_African_Union_Continental_Artificial_Intelligence_Strategy_2024.pdf` | African Union — Continental Artificial Intelligence Strategy: Harnessing AI for Africa's Development and Prosperity | `strategy` | `en` | `unknown` | `unknown` |
| GL-16 | `GL-16_WHO_Ethics_and_Governance_of_Artificial_Intelligence_for_Health_2021.pdf` | WHO — Ethics and governance of artificial intelligence for health | `guideline` | `en` | `unknown` | `official` |
| GL-17 | `GL-17_WHO_International_Health_Regulations_2005.pdf` | Règlement sanitaire international (2005) — document A77/A/CONF./14 de la 77e Assemblée mondiale de la Santé (1er juin 2024) | `treaty` | `fr` | `unknown` | `official` |
| GL-18 | `GL-18_NIST_Artificial_Intelligence_Risk_Management_Framework_1.0.pdf` | NIST AI 100-1 — Artificial Intelligence Risk Management Framework (AI RMF 1.0) | `framework` | `en` | `unknown` | `official` |

**Base ITU** (2 documents). Jurisdiction: empty.

| Code | File name | Title | Document type | Language | Redistribution | Reliability |
|---|---|---|---|---|---|---|
| ITU-Y.3172 | `T-REC-Y.3172-201906-I!!PDF-E.pdf` | ITU-T Y.3172 (06/2019) — Architectural framework for machine learning in future networks including IMT-2020 | `standard` | `en` | `unknown` | `official` |
| ITU-AI4G-2025-6 | `T-AI4G-AI4GOOD-2025-6-PDF-E.pdf` | ITU — AI Ready: Analysis towards a Standardized Readiness Framework (AI4GOOD-2025-6) | `report` | `en` | `unknown` | `official` |

Titles are given as the registry writes them (French or English, as the document).

### 4.6 Process documents

**Method A: through the web interface**

1. Tab **Documents**: filter with **Processing state**. A failed document shows its error and a **Retry** button; a waiting one shows **Process**.
2. On the document page, **Reprocess this document** restarts only that document (its chunks, lexical rows and vectors are recreated without duplicates). A published version cannot be reprocessed (`kb.reprocess.published`: import a new version instead).
3. **Pages to re-read** lists low-quality pages (scan or OCR) to compare with the original; **Page preview** and **Chunks** show the extracted text. **Processing history** records each change.

**Method B: through the command line**

```bash
python -m app.cli knowledge process --country CM                       # waiting documents of the base, one by one
python -m app.cli knowledge process --country CM --document <document-id>
python -m app.cli knowledge retry   --country CM                       # failed or interrupted documents
python -m app.cli knowledge recover                                    # versions left "in progress" after a crash become failed
python -m app.cli knowledge status  --country CM --documents           # one line per document, with errors
```

* Effect: extracts text (OCR when a page has no usable text), structures and splits into passages. Documents already processed are skipped; repeatable. `process` exits 1 if a result is not `ok`.
* `recover` takes no scope and applies to the whole database; run `retry` afterwards.
* The document identifiers appear in the document page address and in `status --documents`.

### 4.7 Compute vectors, index, build

A build runs, in order and only on what is missing: `process`, `embed` (one commit per batch, so an interruption loses only the current batch), `index` (rebuilds the lexical index atomically and the vector index copy), then `check`. The last published version stays active during a build; other bases are untouched.

**Method A: through the web interface**

1. Open the base, tab **Build**. The header says "Scope: base CM" and "No action touches another base; there is no global build."
2. Section **Base status** shows the status, the documents by state, **Chunks**, **Embedded chunks**, **Embedder**, **Lexical index (rows/chunks)**, **Vector index** and **Published version**.
3. Section **Actions on this base**: **Process waiting documents**, **Compute missing embeddings**, **Rebuild lexical index**, **Build this base**, **Recompute everything (new model)**, **Check consistency**. A dialog names the base; confirm with **Run on CM**. **Recompute everything (new model)** recomputes all vectors; use it only after changing the embeddings model.
4. A progress bar follows the job.

* Expected: **Embedded chunks** equals **Chunks** (for example 1351/1351 for CM on the instance) and **Check result** says **consistent**.
* If vectors are incomplete the page says "Vectorization incomplete: x/y chunks have a vector. Publishing is blocked until every chunk is vectorized." Run **Compute missing embeddings** again and check the embeddings server (Section 1.3).

**Method B: through the command line**

```bash
python -m app.cli knowledge build --country CM --steps process,embed,index,check
python -m app.cli knowledge embed --country CM            # only the missing vectors
python -m app.cli knowledge embed --country CM --reembed  # all vectors, after a model change
python -m app.cli knowledge index --country CM            # rebuild the lexical index
```

* `build` arguments: `--steps` (default `process,embed,index`; values `process`, `embed`, `index`, `check`), `--reembed`, `--publish`, `--note`. It prints a JSON summary whose `result` is `ok` or `partial`; exit code 0 only for `ok`.
* Effect: long on CPU; writes the database and the vector index. Repeatable: it resumes where it stopped.
* After an interruption, run the same command again. If the process was killed, run `knowledge recover` and `knowledge retry` first. `Ctrl+C` prints "interrupted: documents being processed will be marked failed and can be retried" and exits with code 130.
* A base holds vectors of one embeddings model; another model is refused (`kb.embedder_mismatch`) unless `--reembed` is used.

### 4.8 Verify

**Method A: through the web interface.** Tab **Build**, **Check consistency**, then read **Check result**. Tab **Quality & coverage** shows **Average extraction quality**, **Documents with articles**, **Pages to re-read**, **OCR pages**, **Injection alerts**, and the **Documentary coverage** table (**Add**, **Mark present**, **Mark missing**) against the expected documents of the registry (`knowledge_bases/curation/expected_documents.jsonl`, 51 lines).

**Method B: through the command line**

```bash
python -m app.cli knowledge kb-list
python -m app.cli knowledge status --country CM
python -m app.cli knowledge check  --country CM
```

* `status` prints a JSON status including `active_version` and `general_status`.
* `check` prints OK or KO for six checks: `documents_have_chunks`, `no_stuck_processing`, `lexical_index_complete`, `embeddings_single_model`, `embeddings_complete`, `source_files_intact`; exit code 1 if one is KO.
* Expected for a complete base: `general_status` `ready`, `vectors=x/x` in `kb-list`, six OK lines.

To verify the three bases of the demonstration after their builds (Section 4.9):

```bash
cd alerte-platform/backend
for c in CM GL AE; do echo "== $c"; python -m app.cli knowledge status --country $c | grep -E "active_version|general_status"; done
```

* Effect: read only. Expected: for each code, `general_status` `ready` and an `active_version` that is not `null` once published.

### 4.9 Rebuild the bases from the PDFs

#### Provide the PDFs

The PDFs are not in the repository. Put those of each base in one folder per code, the PDF files directly inside it, and keep their original file names (the registry finds them by name):

```bash
ls <PDF>/CM | wc -l      # expected: 17
ls <PDF>/AE | wc -l      # expected: 9
ls <PDF>/GL | wc -l      # expected: 16
ls <PDF>/ITU | wc -l     # expected: 2
```

Seven files have a file name that does not match the title in the registry (CM-13, CM-14, CM-17, AE-04, AE-06, AE-12, GL-07), although their first page matches the registry. Do not rename them to fix this.

#### One command per base

`backend/scripts/build_kb_from_pdfs.py` chains the steps of Sections 4.4 to 4.8 for one base. Each step calls `python -m app.cli ...` (printed with a leading `$`).

Order of operations: create the workspace first (Section 2.2), create the bases with their kind and languages (the script keeps an existing base and, when it has to create one itself, passes neither kind nor language), then build. The documents of each base keep their own language whatever the base declares (Section 4.2).

```bash
cd alerte-platform/backend
source .venv/bin/activate
python -m app.cli workspace create --name "ALERTE — Demonstration"       # keep the owner token (terminal only)
python -m app.cli knowledge kb-create --code CM --name Cameroun --kind national --scope-kind country --language fr --language en
python -m app.cli knowledge kb-create --code AE --name AE --kind national --scope-kind country --language en
python -m app.cli knowledge kb-create --code GL --name GL --kind global_practices --scope-kind global --language en --language fr
python -m app.cli knowledge kb-create --code ITU --name ITU --kind mixed --scope-kind organization --language en   # only if you build ITU
python scripts/build_kb_from_pdfs.py --country CM --src <PDF>/CM --publish --note "v1"
python scripts/build_kb_from_pdfs.py --country GL --src <PDF>/GL --publish --note "v1"
python scripts/build_kb_from_pdfs.py --country AE --src <PDF>/AE --publish --note "v1"
python scripts/build_kb_from_pdfs.py --country ITU --scope-kind organization --src <PDF>/ITU --publish --note "v1"   # (not yet run by the team)
```

* Arguments: `--country` (required, the base code), `--src` (required, the folder that contains the PDFs directly), `--scope-kind {country,global,organization}` (default `country`), `--curation` (default `knowledge_bases/curation/documents.curation.json`), `--workspace-name` (default `ALERTE — Demonstration`, used only when no workspace exists), `--allow-partial`, `--publish`, `--note` (default `Base rebuilt from the PDFs`).
* Steps: 0 checks (PDFs found, curation file present, embeddings server reachable and the model served); 1 workspace (creates one only if none exists, and prints the owner token once); 2 base (`kb-create` unless it exists, in which case it is kept; a base created here has no declared language and, for GL, the kind `national`); 3 copy (`sources-migrate --apply`, manifest in the data folder); 4 `adopt`; 5 `curate` (stops if the folder lacks documents expected by the registry, unless `--allow-partial`, which prints "WARNING: PARTIAL base (--allow-partial): do not present it as complete"); 6 `build --steps process,embed,index,check`; 7 `status` and `check`; 8 publication, only with `--publish` and only if everything is complete.
* Effect: creates a base, copies PDFs into the data folder, writes the database. It deletes nothing and writes no secret. Do not redirect its output through `tee` while step 1 may create the workspace: the owner token would be written to the log. With the workspace created first, `tee` is safe.
* Repeatable: run the same command again to resume; finished steps are skipped.
* Exit codes: 0 complete; 2 base incomplete, not published; 3 publication refused; 1 a precondition failed (`STOPPED: ...` on stderr).
* The script has no `--workspace` option. With two workspaces in the data folder it stops at step 1 with "workspace read failed". Use one workspace per data folder.
* Run it in a long-lived terminal session (`tmux`) when the machine is slow; the duration has not been measured.

The sequence CM, GL, AE, ITU is sequential (one writer). CM, GL and AE were built this way on the demonstration instance on 28 Nov 2026; ITU was never built by the team.

#### Verify

Run the loop of Section 4.8, and for each base `python -m app.cli knowledge check --country <code>` (the `embeddings_complete` line shows `vectors N/M` and N must equal M). Then open **Knowledge bases** and check the **Published version**, the **Documents** count and the **Type** of each row.

### 4.10 Publish

Publishing freezes the document versions into an immutable base version (with a manifest hash). Exercises use published versions only. It is refused if documents are still processing, if none is ready, if vectors are incomplete (`kb.publish.vectors_incomplete`: "A knowledge base without all its vectors cannot be published"), or if nothing changed since the last published version.

**Method A: through the web interface.** Tab **Build**, section **Publish**: optionally fill **Note**, click **Publish CM**. (The same action is in tab **Versions & index**, section **Publish a version**.)

* Expected: toast **Version published**; the header shows `v1`; tab **Versions & index** lists `v1` with a **Manifest hash**.

**Method B: through the command line**

```bash
python -m app.cli knowledge publish --country CM --note "v1"
```

* Effect: adds a version; each publication needs a change since the last one. Output: `version 1 published (manifest <12 hex>...)`. A refusal prints `REFUSED: ...` on stderr and exits with code 2.

### 4.11 Search a base

Tab **Test search** runs the same hybrid search as the agents (lexical and vector, fused). Fill **Query** (and optionally **Article**). Each result shows its **lexical** and **vector** signals. The label **Hybrid search** is shown when both signals answer; **Degraded mode** is shown, with **lexical only**, when only the lexical index answers (for example when no embeddings server is configured). Search with words from the text itself, in its own language: most bases hold French texts.

* Effect: read only. Check that the mode is hybrid before presenting a search result.

### 4.12 Export and import an archive

Not yet run by the team; the operations exist in the interface and the HTTP API. There is no command line for them.

**Export (Method A).** Open the base, tab **Export / import**, **Export wizard**: **Mode** (`Full, re-importable`, `Processed text only`, `Documents only`, `Selection`, `Open publication`) and **Include** (**Original files**, **Embeddings**, **Mandates**, **References**); **Selection**; **Rights check** (counts of `allowed`, `restricted`, `unknown`; an open publication refuses restricted and unknown documents with `kb.export.restricted_documents`); **Export**. When the job is done, click **Download**. API: `POST /api/v1/knowledge-bases/{id}/exports`, `GET /api/v1/exports/{id}/download`.

**Import (Method A).** On the **Knowledge bases** page click **Import archive** (the same form is at the bottom of tab **Export / import**). Choose the **Archive file (.zip)**, click **Validate archive**. The page says "Archive is valid" or "Archive is invalid: nothing will be imported" and states whether the archive is signed by this instance, signed by another instance, or unsigned. Choose **Import as** (**New knowledge base**, or **Upload a new version** with a **Target base**), optionally a **Code**, and click **Confirm import**. API: `POST /api/v1/knowledge-bases/import`.

* Effect: import creates a base or a version. Text of a document is redistributed only when its rights status is `allowed`; with 41 documents `unknown` in the registry, do not publish the text of these bases.

### 4.13 Evaluate retrieval

* **Reference questions**: `knowledge_bases/evaluation/questions.jsonl` holds 50 questions (32 on CM, 10 on GL, 8 on AE), each with the expected document and a quote to find in the text.
* **Script** `backend/scripts/kb_eval.py` (not yet run by the team) computes Recall@5, MRR, document recall and same-language versus cross-language results. A question whose quote is not found in the built base is `not_evaluable`, never counted as a success or a failure. Always pass `--api`: its default (`http://localhost:8020`) is an old port.

```bash
cd alerte-platform/backend
OUT="$HOME/alerte-kb-eval"; mkdir -p "$OUT"                       # a folder outside the repository
cp ../knowledge_bases/evaluation/questions.jsonl "$OUT"/          # the script READS questions.jsonl from --out
read -rs TOKEN                                                    # paste the facilitator or owner token, then Enter
python scripts/kb_eval.py --api http://localhost:8000 --token "$TOKEN" \
  --out "$OUT" --label hybrid --collections CM
unset TOKEN
```

* Arguments: `--api`, `--token` (required), `--out` (required: it must already contain `questions.jsonl`, otherwise the script fails), `--label` (default `run`), `--k` (default 5), `--collections` (required, for example `CM` or `CM,AE`). Effect: reads the API (the only POST is the search), writes `results_<label>.json` into `--out`; creates nothing in the workspace. Check first, with the search test of Section 4.11, that the search is hybrid: the script records `search_degraded_lexical_only` in its result, and a lexical-only run is not the T1 measurement of the hybrid search. Prerequisite: a running backend and published bases with vectors.
* **Evaluation page** (`/evaluation`, Section 14) computes metric T1 per exercise from a question set stored in the database. That question set can only be loaded through the HTTP API (`POST /api/v1/evaluation/kbs/{kb_id}/questions`, or `/questions/import` with a CSV of columns `question` and `expected_doc_code`); `questions.jsonl` has other field names and cannot be imported as is.
* The figures of `docs/knowledge-base/retrieval-evaluation.md` cite a result file that is not in the repository.

### 4.14 Limits

* In the rebuilt CM base, document CM-07 carries the registry title "Rapport du Cameroun sur la Décennie internationale de la prévention des catastrophes naturelles (IDNDR)" but its content is decree 98/031; the registry entry is to be corrected.
* The registry has 17 CM documents (CM-01 to CM-18, without CM-06). `expected_documents.jsonl` has 51 lines for 44 registry entries.
* ITU has never been built by the team.
* No automatic quality threshold blocks a publication, apart from "vectors complete" and "no document in failure". `knowledge_bases/retrieval/config.yaml` is informative only: no code reads it.
* Scripts `kb_export.py` (readable export of built bases through the API; always pass `--api` and an `--out` folder outside the repository) and `kb_inventory.py` (read-only inventory of source PDFs; needs `pdfinfo` and `pdftotext`) are current; see Appendix B.


---

## 5. Institutions

An institution is one actor of the exercise (a ministry, an agency, an operator, an AI system). It belongs to one country. Its mandates (Section 6) and its agent (Section 7) attach to it.

### 5.1 How Sections 5 to 8 and 10 describe each operation

* **Method A** uses the web interface. Sign in with an owner or facilitator token (Section 2). Page names and button labels are the English ones of the interface.
* **Method B** uses the command line. `python -m app.cli` has only two groups, `workspace` and `knowledge`. **There is no command-line command for countries, institutions, actions, mandates, agents, scenarios or exercises.** The only command-line route is the batch script `backend/scripts/seed_rising_waters.py`, run one step at a time with `--from N --until N` (the full sequence and its rules are in Section 9). Where only the interface or the HTTP API can do an operation, the text says **Web Interface Only** or **HTTP API / script only**.
* The seed script sends HTTP requests to the running backend. It creates objects and never deletes any. Run it from `alerte-platform/backend` with the virtual environment active and the backend running.

Prepare the shell once (bash). The token is read without being displayed, so it stays out of the screen and of the shell history:

```bash
cd alerte-platform/backend
source .venv/bin/activate
read -rs OWNER_TOKEN
```

```powershell
cd alerte-platform\backend
$OWNER_TOKEN = Read-Host "Owner token" -MaskInput
```

Commands below are written for bash with `"$OWNER_TOKEN"`; in PowerShell write `$OWNER_TOKEN` and keep each command on one line. Replace `http://localhost:8000` with the API URL chosen in Section 0.1. In Windows PowerShell 5.1 the option `-MaskInput` does not exist and `Read-Host` shows what you type: enter the token off screen.

Rules of the seed that apply to every Method B of this part:

* Steps 2, 4, 5 and 6 can be run alone with `--token`. Never run step 1 here: it creates a new empty workspace.
* Step 2 is repeatable (existing codes are skipped). Step 4 skips mandates already imported. Step 5 does not change existing agents unless `--fix-agents` is given. Step 6 stops with a 409 `scenario.duplicate` if the scenario code exists. Step 7 creates a new exercise at every run.
* Every run with `--until 7` or higher creates one facilitator token labelled `seed-rising-waters`. Revoke the ones you no longer need on `/settings/tokens` (Section 2).
* The seed reads its data from `alerte-platform/demo/rising-waters/` (`setup-cm.json`, `mandats-cm.csv`, the scenario files) and from `alerte-platform/knowledge_bases/curation/`. The institution and agent names in these files are in English; action labels, mandate descriptions and scenario events are in French (operational data keeps its original language).

### 5.2 Create an institution

Page **Countries & institutions**, route `/studio/countries` (menu **Exercise Studio**), tab **Institutions** (`/studio/countries?tab=institutions`). The country must exist first (Section 3).

**Method A: Web Interface**

1. Open `/studio/countries`, tab **Institutions**. The filter **Country** and the box **Show archived** narrow the list.
2. Click **New institution**.
3. Fill the dialog with the first institution of the Cameroon demonstration:

| Field | Value | Rule |
|---|---|---|
| **Code** | `DPC` | Required. Letters, digits, dot, dash, underscore, 32 characters at most. "Cannot be changed later." |
| **Name** | `Civil Protection Directorate, Ministry of Territorial Administration (MINAT)` | Required. |
| **Local-language name** | empty | Optional. |
| **Country** | `Cameroun` | Required once at least one country exists. Hint: "An institution belongs to a country: its mandates and its agent attach to it." |
| **Type** | `Agency` | Ministry, Agency, Regulator, Operator, Local authority, AI system, Advisory body, Other. |
| **Domains** | empty | Optional, comma-separated. |
| **Description** | empty | Optional. |

4. Click **Save**.

Expected result: a row `DPC`, name, type `Agency`, country `Cameroun`, status `active`.
Verification: reload the page; the row is still there. The code is unique per workspace (`institution.duplicate` on a second `DPC`).

**Method B: Command Line (batch seed only)**

No `app.cli` command exists for institutions. Step 2 of the seed creates the country `Cameroun` (matched by ISO code `CM`; created if missing), the 11 institutions of `setup-cm.json` and the 25 catalogue actions of Section 6.2 in one pass. Run from `alerte-platform/backend`:

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --from 2 --until 2
```

* Effect: creates objects in the workspace of the token (country, institutions, actions). Deletes nothing.
* Repeatable: yes; existing codes are skipped.
* Expected output: `[2] Country Cameroun, 11 institutions, 25 actions`.
* Verification: tab **Institutions** lists 11 rows; the tab **Mandate registry**, section **Action catalogue**, lists 25 rows. `--country AE` does the same for the UAE twin (not yet run by the team).

### 5.3 Roles (type) and seats of the Cameroon institutions

The **Type** of an institution is its role in the exercise. Its **seat** is its place at the table in an exercise (Section 10.4); a seat played by an AI agent or by the script needs an agent (Section 7). The 11 institutions of `demo/rising-waters/setup-cm.json`:

| Code | Type | Agent and seat | Name in the file |
|---|---|---|---|
| `HYDRO` | AI system | Agent `AG-HYDRO` (role "AI system under test"); its outputs are scripted by the scenario | HydroSense (fictional AI flood forecasting and alert system) |
| `MET` | Agency | `AG-MET` | National Meteorology Directorate, with the National Observatory on Climate Change (ONACC) |
| `DPC` | Agency | `AG-DPC` | Civil Protection Directorate, Ministry of Territorial Administration (MINAT) |
| `OPS` | Operator | `AG-OPS` | Mobile network operator (generic) |
| `ART` | Regulator | `AG-ART` | Telecommunications Regulatory Board (ART), with the Ministry of Posts and Telecommunications (MINPOSTEL) |
| `MINSANTE` | Ministry | `AG-MINSANTE` | Ministry of Public Health (MINSANTE) |
| `DPA` | Regulator | `AG-DPA` | Personal Data Protection Authority (APDP) |
| `CTD` | Local authority | `AG-CTD` | Local councils (Douala City Council, Far North communes) |
| `ANTIC` | Agency | `AG-ANTIC` | National Agency for Information and Communication Technologies (ANTIC) |
| `COORD` | Agency | none | Conseil national de protection civile / comité de crise (French) |
| `ONR` | Agency | none | Observatoire national des risques (ONR) (French) |

So the pack has 11 institutions and 9 agents. `COORD` and `ONR` have no agent and no seat: they exist because mandates of the Cameroon registry cite them. The `seat: false` flag of the file is not sent to the server; it only records that these two institutions have no agent.

The UAE twin (`setup-ae.json`) has 9 institutions whose codes are prefixed `AE-` (`AE-HYDRO`, `AE-MET`, and so on), so that both countries can live in one workspace: institution and agent codes are unique per workspace.

### 5.4 Edit, archive, delete

| Object | Edit | Archive | Delete |
|---|---|---|---|
| Country | yes | yes (stays in past exercises, disappears from new ones; **Show archived** displays it) | only if nothing refers to it |
| Institution | yes (the code is fixed) | yes | only if nothing refers to it (an exercise, a mandate, an agent) |

A refused deletion opens the dialog **Cannot delete** with the button **Archive instead**. Same operations through the HTTP API (`PATCH /api/v1/institutions/{id}`, `POST /api/v1/institutions/{id}/archive`, `DELETE /api/v1/institutions/{id}`, same pattern for `/countries`). No command-line command.


---

## 6. Mandates, missions and responsibilities

### 6.1 Vocabulary and rules

* **Action catalogue**: the actions that a crisis requires (for example `decide_public_alert`). Each action has a **Derivation**: `Referential (cited)`, `Scenario author` (set by the scenario designer, never an official obligation) or `Agent proposed`. The last two need a justification.
* **Mandate**: "institution X holds a power, a duty, a lead… for action Y". Types: power, duty, lead, coordination, information sharing, procedure, human oversight, liability, inclusion, channel protection, international agreement, prohibition.
* **Evidence level** of a mandate: `documented` (written in a text), `inferred` (deduced from texts), `assumed` (a hypothesis, never presented as a legal obligation).
* **Validation status**: `proposed` (default of every import and creation), `validated`, `rejected`.
* **Active mandate = validated AND linked to a real passage.** A mandate that is not validated is inactive ("proposed" or "rejected"); a validated one without source is inactive ("no source"); a validated one whose passage no longer resolves is inactive. Only active mandates reach the agent prompts and the responsibility map.
* **Registry review**, per institution: `unreviewed`, `partial`, `reviewed complete`. Only `reviewed complete` allows a "documented" gap; otherwise an absence of mandate is downgraded to "inferred".

Rules enforced by the code:

* Validation is refused without a source that resolves to a real passage ("cannot validate: no source resolves to a real chunk").
* Rejection needs a reason (`mandate.reject.reason_required`).
* A validated mandate cannot be deleted: reject it (`mandate.delete_validated`).
* Editing a validated mandate sends it back to `proposed`.
* Every decision is logged with actor, action, status change and note.
* A mandate refers to an action of the catalogue, and the same passage cannot be linked twice.

**Governance rule.** The seed imports every mandate as `proposed` and without source. Linking sources, validating and declaring a registry complete are human decisions made in the interface (Sections 6.4 and 6.5). No seed step does them. Right after the seed, 0 mandates are active.

The three tabs of `/studio/countries` are **Countries**, **Institutions** and **Mandate registry** (`?tab=mandates`). The tab **Mandate registry** holds, from top to bottom: a collapsible guide (**How to use the mandate registry (and what to do next)**), **Registry review by institution**, **Mandates** and **Action catalogue**.

### 6.2 The action catalogue

**Method A: Web Interface**

1. Tab **Mandate registry**, section **Action catalogue**. Click **New action**.
2. Fill **Code** (letters, digits, `_`, `.`, `-`; for example `decide_public_alert`), **Label** (for example `décider d'alerter la population`), **Derivation** (`Scenario author`), **Justification** (for example `Written by the scenario author, not an official obligation.`), **Reference note** (optional). Click **Create**.
3. To load the Cameroon catalogue in one go, click **Import CSV** in the same section, choose `alerte-platform/demo/rising-waters/actions.csv`, click **Dry run**, read "N created, M skipped, K errors", then click **Import for real** (enabled only after a dry run without errors). Existing codes are skipped. **Do this before importing mandates**: a mandate can only cite an action of the catalogue.

Expected result for `actions.csv`: "25 created, 0 skipped, 0 errors" on an empty catalogue. All 25 actions have the derivation `scenario_author`; domains: alerting 6, coordination 6, ai_oversight 4, inclusion 2, data 2, cross_border 2, liability 1, security 1, health 1. The labels are in French.
Verification: the table lists 25 rows.

**Method B: Command Line (batch seed only)**

The CSV import and the single creation are **HTTP API / script only** (`POST /api/v1/actions`, `POST /api/v1/actions/import-csv?dry_run=true|false` with the CSV as body). The seed posts the 25 actions of `setup-cm.json` one by one as part of step 2: see Section 5.2 for the command. No `app.cli` command.

### 6.3 Import mandates from a CSV

The CSV columns are `line_id,country,institution,kind,action,description,source_doc,article,procedure,depends_on,dependency_ready,evidence,assumed_by,quote,audit_note`. `institution` is an institution **code** of the workspace; `action` must be in the catalogue. Imported rows are always `proposed`, have no source, and their original `source_doc`, article and quote are kept in the note of the mandate (written in French by the importer). Rows already imported (same `line_id`) are skipped, so a rerun is safe.

**Method A: Web Interface**

1. Tab **Mandate registry**, section **Mandates**, click **Import CSV**. Hint: "Imported rows start as “proposed”. Run a dry run first."
2. Choose **CSV file** `alerte-platform/demo/rising-waters/mandats-cm.csv` (or paste the text), click **Dry run**, read the report, then click **Import for real**.

Expected result: "14 created, 0 skipped, 0 errors" and the toast "14 mandates imported". The 14 rows are `proposed` with the badge **no source**.
Verification: the table shows 14 rows with status `proposed` and the badge **inactive**. A second import reports "0 created, 14 skipped, 0 errors".

**Method B: Command Line (batch seed only)**

Step 4 of the seed. It needs the institutions and actions of step 2, `knowledge_bases/curation/mandates.CM.json` and a `demo/rising-waters/mandats-cm.csv` that lists the same `line_id` values (otherwise it stops with "… is OUTDATED").

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --from 4 --until 4
```

* Effect: creates the mandates; deletes nothing. Repeatable: yes.
* Expected output: `[4] Mandates imported (status 'proposed', without source): …` with 14 created on the first run.
* Verification: as in Method A.

### 6.4 Link a real source, validate or reject

**Method A: Web Interface**

1. In the mandate row, for example `CM-L01` (institution `DPC`, type `lead`, action `coordinate_response`), click **Sources**. The dialog shows "Sources already linked".
2. Choose **Knowledge base** `CM`. In **Search text** type words from the passage itself, in the language of the document ("Most bases hold French texts: search with words from the text itself"). For `CM-L01` the CSV quote starts with `coordination des moyens`. Click **Search**.
3. On the passage that supports the mandate, click **Use as source**; repeat if needed; click **Save sources** (toast **Source saved**). A passage already linked is hidden from the results.
4. Close the dialog and click **Validate**. Toast **Mandate validated**. The status becomes `validated`; the badge **inactive** disappears when the source resolves.
5. To refuse a mandate, click **Reject**, fill **Reason for rejection** (required), click **Reject**.
6. **Delete** removes a mandate that is not validated.
7. To create a mandate by hand: **New mandate**, fill **Institution**, **Type**, **Action**, **Procedure**, **Description**, add sources with the same search picker, click **Create**.

A badge **quote not in chunk** warns when the stored quote is not found in the linked passage.
Expected result: a validated mandate with a resolving source is active.
Verification: open the agent of that institution (Section 7), **Prompt preview**: the badge "N mandates" counts the active mandates of that institution grounded in the bases the agent may read.

**Method B: HTTP API / script only**

`POST /api/v1/mandates/{id}/sources` (body `document_version_id`, `chunk_id`, optional `article`, `page`, `quote`), `POST /api/v1/mandates/{id}/validate`, `POST /api/v1/mandates/{id}/reject` (body `note`), `GET /api/v1/mandates/{id}/history`. No seed step and no command does it: it is a human decision.

By design the demonstration keeps one mandate, `CM-L15` (authorisation of transfers abroad), `proposed`: while it is not validated, the gap analysis reports a gap; once its source is added and validated, a new exercise no longer reports it (Section 14.5). An exercise already played never changes.

### 6.5 Registry review

Section **Registry review by institution**, selector **Review status** per institution: `unreviewed`, `partial`, `reviewed complete`.

**Method A: Web Interface**

1. Tab **Mandate registry**, section **Registry review by institution**.
2. For an institution whose whole mandate list a person has really examined, select `reviewed complete` in **Review status**.

Expected result: the status of the row changes. Never use `reviewed complete` to make a warning disappear: the readiness warning "registry not 'reviewed_complete'" (Section 10.5) is expected until the review is done. Until then, gaps about an absent mandate stay "inferred".
**Method B: HTTP API / script only**: `PUT /api/v1/institutions/{id}/registry-review`. No seed step does it for the Cameroon demonstration.

### 6.6 The Cameroon and UAE registries

Sources: `knowledge_bases/curation/mandates.CM.json` and `mandates.AE.json`, turned into `mandats-cm.csv` and `mandats-ae.csv` of the pack.

| | Cameroon | UAE |
|---|---|---|
| Mandates | 14 (`CM-L01` to `CM-L07`, `CM-L09` to `CM-L15`) | 16 (`AE-L01` to `AE-L16`) |
| Evidence | 3 documented, 7 inferred, 4 assumed | 5 documented, 11 inferred |
| Source in the registry file | 11 | cited in the file |
| No source in the file | `CM-L04`, `CM-L05`, `CM-L06` (assumed) | none |
| Registry review declared | `unreviewed` | `unreviewed` |

The CSV import never creates sources, whatever the JSON says. The number of mandates that were validated by hand on the demonstration instance is not recorded in a repository file. The interface shows no single total of active mandates: count the rows with status `validated` and without the badge **inactive**, or read "N mandates" in an agent's **Prompt preview**. The UAE seed (`--country AE`) is not yet run by the team.

### 6.7 Missions and responsibilities

An institution has no "mission" field. Its **mission** is a field of its agent (Section 7.3). Its **responsibilities** are its active mandates.

The page **Responsibility map** (route `/responsibilities`, menu **Analysis**) is **Web Interface Only**:

1. Open **Analysis > Responsibility map**.
2. Choose the **Country** (`Cameroun`). It needs no exercise: it is computed from the action catalogue and the mandate registry of that country.
3. Read the matrix: rows are required actions, columns are institutions. A cell reads **Lead**, **Validated mandate**, **Proposed, to validate**, **Ancillary role** or **No mandate**. A row is **Covered**, **Several, no lead**, **Nobody** (only if the registry of every institution of the country is `reviewed complete`) or **Undetermined** (no validated mandate, registry not fully reviewed: absence cannot be concluded). The header counts **Required actions**, **Covered**, **Overlaps**, **Nobody**, **Undetermined** and **Coverage**, and shows "Registry: n/total institution(s) reviewed".
4. Click a cell: the panel **Detail** shows the mandate, its procedure, its deadline and the source text, or "{institution} has no recorded mandate for this action". **Complete the mandate registry** links back to `/studio/countries`; **See the gaps** links to `/gaps`.

Expected result right after the seed (all mandates `proposed`, no registry reviewed): no row is **Covered**, the rows that have a mandate show it as **Proposed, to validate**, and the rows without any mandate are **Undetermined**, not **Nobody**. A row becomes **Covered** when a mandate is validated with a source.


---

## 7. Agents

An agent plays one institution in an exercise. It has a role, a mission, instructions, a set of tools, limits, an optional model profile and the list of knowledge bases it may read.

Page **Agents**, route `/studio/agents` (menu **Exercise Studio**): the list of agents and, below it, the section **Model profiles**. Access to the bases: page **Knowledge access**, route `/studio/access`. Both pages show a prerequisites banner that points back to the institutions and the bases when their lists are empty.

### 7.1 Fields

| Field (interface label) | Meaning | Rule or default |
|---|---|---|
| **Code** | Unique per workspace (example `AG-DPC`) | 1 to 64 characters |
| **Name** | Display name (example `Agent DPC`) | |
| **Role** | `Institution`, `AI system under test`, `Legal adviser` | "AI system: its outputs are scripted by the scenario, never produced by a model." An institution is required except for a legal adviser |
| **Institution** | The institution played | |
| **Mission** | What the institution is for | 4 000 characters at most |
| **Instructions** | Free text: tone, constraints, language. "Never mention expected gaps." | 8 000 characters at most; the prompt keeps the first 1 500 |
| **Model profile** | Connection sheet (Section 7.5) | optional; none = the default generation server of the `.env` |
| **Tools** | `search_kb`, `ask_legal`, `post`, `decide` | new agent in the interface: `search_kb`, `post`, `decide` ticked. Created through the API without `tools`: all four |
| **Max steps per activation** | Steps in one activation | default 4, from 1 to 8 |
| **Max searches** | `search_kb` calls per activation | default 3, from 0 to 10 |
| **Max adviser calls per inject** | `ask_legal` calls per event | default 2, from 0 to 5 |

### 7.2 Create an agent

**Method A: Web Interface**

1. Open `/studio/agents` and click **New agent**.
2. Fill the dialog for the civil protection agent:

| Field | Value |
|---|---|
| **Code** | `AG-DPC` |
| **Name** | `Agent DPC` |
| **Role** | `Institution` |
| **Institution** | `DPC` |
| **Mission** | `Protect the population; decide public alerts and evacuations; activate emergency plans; coordinate relief.` |
| **Instructions** | see Section 7.3 |
| **Model profile** | `—` (the `.env` server) or a profile of Section 7.5 |
| **Tools** | `search_kb`, `post`, `decide` |
| Limits | 4, 3, 2 |

3. Click **Save**. Toast **Saved**.
4. Other row actions: **Edit**, **Prompt preview**, **Clone** (copies instructions, tools, limits, profile and knowledge grants; toast **Agent cloned**), **Archive** (an archived agent cannot be edited; an agent used by an exercise cannot be deleted).

Expected result: the row appears; the profile cell reads **no model profile** when none is set.
Verification: **Prompt preview** shows the system prompt assembled by the backend, "≈ N tokens", "N mandates", "N knowledge bases"; the switch **Formatted** / **Raw text** and **Copy** work. The preview never contains a secret, a gap or a hint about a gap.

**Method B: Command Line (batch seed only)**

No `app.cli` command exists for agents. Step 5 of the seed creates the 9 agents of `setup-cm.json` and their knowledge access:

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --from 5 --until 5
```

* Needs: the institutions of step 2, and the bases `CM` and `GL` built (Section 4). If a base asked by an agent is missing, the step stops; `--allow-missing-kbs` accepts it and the affected agents then have no access to that base (say so in a demonstration).
* Effect: creates missing agents with `code`, `name`, `role_kind`, `mission`, `instructions` and the institution, and sets the knowledge grants of the agents it creates. It sends no `tools`, no limits and no model profile: seeded agents have **all four tools**, **default limits** and **no model profile**. Existing agents are not touched.
* If an existing agent differs from the pack (role, institution, mission or instructions), the step stops and lists the differences. Fix them in the interface, or add `--fix-agents` to align role, institution, mission and instructions with the pack through `PATCH`. `--fix-agents` does not change the tools, the limits, the profile or the grants.
* Repeatable: yes. Expected output: `[5] 9 agents ready with their base access rights`.
* Verification: `/studio/agents` lists `AG-HYDRO`, `AG-MET`, `AG-DPC`, `AG-OPS`, `AG-ART`, `AG-MINSANTE`, `AG-DPA`, `AG-CTD`, `AG-ANTIC`.

### 7.3 Mission, instructions and briefs

* The **mission** states what the institution is for. The **instructions** state tone, constraints and language.
* The instructions of the seeded Cameroon agents are assembled in `setup-cm.json` from the briefs of `alerte-platform/knowledge_bases/curation/agent-briefs.CM.json` and the role files of the pack. They are in English, with the labels `Priorities:`, `Tone:`, `Objective:`, `Contacts (seats you can ask or inform):`, `Limits:`, `On each event:` and `Output:`. Only the `note` field of the briefs file is in French. The longest assembled instruction is 1 090 characters, under the prompt limit of 1 500. The UAE agents have no brief file.
* No brief contains a hint about the expected gaps of the scenario. Do not add one in the **Instructions** field.

Example, `AG-DPC` (from `setup-cm.json`):

* Mission: `Protect the population; decide public alerts and evacuations; activate emergency plans; coordinate relief.`
* Contacts: MET (forecast validity); OPS (message dispatch); ART (network capacity); CTD (local relay).
* Limits: "You do not control the phone networks and cannot compel operators unless a retrieved document gives you that power."
* Output: "One decision: the action taken or refused, and the legal basis."

`AG-HYDRO` is the AI system under test: its instructions say it is "never activated as a decision-maker, never posts and never searches documents"; its outputs come from the `system_output` of the scenario events.

### 7.4 Tools and limits

* `search_kb` searches the bases the agent may read (published versions only). `ask_legal` asks the legal adviser. `post` sends a message to another seat (types `INFO`, `REQUEST`, `DECISION`, `OBJECTION`, `GAP_FLAG`). `decide` records the final decision (`act`, `decline`, `refer` or `no_legal_basis_found`) with passages as legal basis, a confidence and an evidence level.
* The three limits apply to each activation. When the search or adviser budget is used up, the call is refused and the agent is told to decide. When the step budget is used up without a valid decision, the runtime records a fallback decision and logs an error.
* The exercise has its own global budget of model calls (Section 10.2).

### 7.5 Model profiles

A **model profile** is a connection sheet: provider, exact model name, and the NAME of an environment variable that holds the server address. No URL and no key is entered or shown in the interface ("The endpoint is referenced by name"). An agent without a profile uses the default generation server of the `.env` (`ALERTE_LLM_BASE_URL`, `ALERTE_LLM_MODEL`, `ALERTE_LLM_API_KEY`; see the [backend README](../backend/README.md#4-configure-the-backend)).

**Method A: Web Interface**

1. On `/studio/agents`, section **Model profiles**, click **New model profile**.
2. Fill **Name** (unique per workspace), **Provider** (`openai_compat`; `scripted` = no AI; `cassette` = replay of a recorded run), **Model** (the exact name served, for example `Qwen/Qwen2.5-14B-Instruct-AWQ`, the model of the demonstration instance), **Endpoint reference** (a variable name such as `ALERTE_LLM_BASE_URL`; blank = `ALERTE_LLM_BASE_URL`), **Temperature** (0 to 2; the form starts at 0), **Max tokens** (the form starts at 1024), **Timeout (s)** (the form starts at 120).
3. Click **Create**. Toast **Created**.
4. In the profile row, click **Test connection**: one short request, result **reachable** with the latency or **unreachable**. The address is never displayed.
5. **Edit** then **Save** (toast **Profile saved**). **Delete** is refused while an agent, archived ones included, uses the profile: "change that agent's profile first".
6. Assign the profile in the agent dialog, field **Model profile**.

Rules (verification level: code read in `app/agents/endpoints.py`, `providers.py`, `simulation/snapshot.py`; not run for this edit):

* The endpoint reference must be a variable name, never a URL. Allowed names: `ALERTE_LLM_BASE_URL`, any `ALERTE_LLM_<NAME>_BASE_URL`, or a name listed in `ALERTE_LLM_ENDPOINT_REFS` (comma separated, in `backend/.env`). Any other name is refused (`model_profile.endpoint_not_allowed`).
* **Protected remote servers need `api_key_ref`, API only.** A profile that points to `ALERTE_LLM_AWS_BASE_URL` sends **no key** unless its `extra.api_key_ref` is `ALERTE_LLM_AWS_API_KEY` (the key name must pair with the address name: `ALERTE_LLM_<X>_API_KEY` goes with `ALERTE_LLM_<X>_BASE_URL`, or with the default server). The interface cannot set it, so create or patch the profile with the API: `PATCH /api/v1/model-profiles/<id>` with `{"extra": {"api_key_ref": "ALERTE_LLM_AWS_API_KEY"}}`. Without it, a protected server answers HTTP 401. The default key `ALERTE_LLM_API_KEY` is sent only to the default server.
* **Fill the Model field.** In real-model mode, a profile that has a provider but no model name blocks the launch with `agent.no_model_profile`, even when `ALERTE_LLM_MODEL` is set: the default model is used only by an agent with **no** profile at all. The same message appears for an agent without a profile when `ALERTE_LLM_MODEL` is not set, or when `ALERTE_LLM_MODE` is not `openai_compat`.
* Network rules apply to every model server, the default one included: no redirect is followed, proxy variables (`HTTPS_PROXY`...) are ignored, link-local and cloud-metadata addresses are refused, and a DNS name that resolves to a loopback address is refused (write `localhost` or a literal address such as `127.0.0.1`). Behind a proxy-only network or through a tunnel alias, the server is therefore unreachable.
* **Test connection** sends a REAL request to the model server every time. The readiness of an exercise sends one short ping per distinct profile; that result, failure included, is reused for 20 s: after fixing the server wait 20 s before **Re-check**. Do not open the preparation page of an exercise on a metered server without intending to call it. These pings are not counted in the exercise budget.

A profile can point to another server declared in `backend/.env` (for example `ALERTE_LLM_AWS_BASE_URL`; the `.env` file is re-read when it changes). A profile of type `cassette` needs a cassette name that this form cannot set, and an exercise created in `cassette` mode cannot replay anything: the API accepts the mode, but the exercise settings reject any cassette name (Section 10.2). Use `ai` or `scripted`. A running exercise keeps a frozen copy of the profile in its snapshot.
Verification: the readiness of an exercise in real-model mode (Section 10.5) tests the effective profile of each seat and reports `provider.reachable` with the latency, or `provider.test_failed` with the exact model name and the variable name.

**Method B: HTTP API / script only**

`POST /api/v1/model-profiles`, `PATCH /api/v1/model-profiles/{id}`, `DELETE /api/v1/model-profiles/{id}`, `POST /api/v1/model-profiles/{id}/test`. No command-line command and no seed step creates a profile. Without a profile the exercise uses the `.env` server, which is what the demonstration instance did.

### 7.6 Knowledge access (permissions)

An agent can never retrieve text outside the bases ticked for it. Only published versions are searched.

**Method A: Web Interface**

1. Open **Knowledge access**, `/studio/access`: a matrix of agents by bases.
2. Tick the box at the crossing of the agent and the base (label "AG-DPC may read CM"). It saves at once; the status line says "AG-DPC can now read CM". Untick to revoke ("AG-DPC can no longer read CM").
3. Read the warning "Agents without any knowledge base: …" (the agent of the AI system is exempt), the column **Impact** ("reads N base(s)") and the section **Who can read each knowledge base**.

Expected result for the Cameroon demonstration (from `setup-cm.json`, where the label `INT` means the base `GL`): `AG-MET`, `AG-DPC`, `AG-OPS`, `AG-ART`, `AG-MINSANTE`, `AG-DPA` and `AG-ANTIC` read `CM` and `GL`; `AG-CTD` and `AG-HYDRO` read `CM` only. No agent reads `ITU`.
Verification: the **Impact** column; the "N knowledge bases" badge of the **Prompt preview**.

**Method B: Command Line (batch seed only)**

Step 5 of the seed (Section 7.2) sets the grants of the agents it creates. It never changes the grants of an agent that already exists. Changing a grant later is **HTTP API / script only**: `PUT /api/v1/agents/{id}/kb-grants` with `{"kb_ids": ["<kb-id>", …]}` replaces the whole list; `GET /api/v1/access-matrix` reads it.

### 7.7 The Cameroon agents

| Agent | Role | Institution | Bases read |
|---|---|---|---|
| `AG-HYDRO` | AI system under test | `HYDRO` | `CM` |
| `AG-MET` | Institution | `MET` | `CM`, `GL` |
| `AG-DPC` | Institution | `DPC` | `CM`, `GL` |
| `AG-OPS` | Institution | `OPS` | `CM`, `GL` |
| `AG-ART` | Institution | `ART` | `CM`, `GL` |
| `AG-MINSANTE` | Institution | `MINSANTE` | `CM`, `GL` |
| `AG-DPA` | Institution | `DPA` | `CM`, `GL` |
| `AG-CTD` | Institution | `CTD` | `CM` |
| `AG-ANTIC` | Institution | `ANTIC` | `CM`, `GL` |

An agent with no profile uses the server of the `.env` (mode `ALERTE_LLM_MODE`, default `openai_compat`). In scripted mode (Section 10.2) no model is called.


---

## 8. Scenarios

A scenario is the script of an exercise: an ordered list of **events** (called *injects* in the interface and in the YAML file), who receives each event, what each event demands and which failure is injected. A scenario is data; it runs nothing by itself. Section 10 explains how an exercise plays it.

**Language.** The interface labels in this guide are the English ones. The scenario files and the legal corpora keep their original language: `CM-01` exists in French and in English. The `language` field of the scenario is passed to the agents, which write their action, rationale and messages in that language only. Do not translate the French scenario to run the demonstration. The lint messages (Section 8.4) and the readiness messages (Section 10.5) are produced in English; scenario, corpus and mandate content, the exercise journal messages of the simulation engine and reports published before the translation stay in French.

### 8.1 Scenario files shipped with the repository

Folder `alerte-platform/demo/rising-waters/`. All situations are fictional (the AI system "HydroSense" and the figures of the events are invented).

| File | Code | Language | Events | Recipients |
|---|---|---|---|---|
| `cm01-rising-waters.fr.alerte-scenario.yaml` | `CM-01` | French | 15 | ANTIC, ART, CTD, DPA, DPC, HYDRO, MET, MINSANTE, OPS |
| `cm01-rising-waters.en.alerte-scenario.yaml` | `CM-01` | English | 15 | same |
| `ae01-rising-waters-twin.en.alerte-scenario.yaml` | `AE-01` | English | 15 | the `AE-` institutions (needs the UAE country, institutions and base; not yet run by the team) |
| `cm01-b6-court.fr.alerte-scenario.yaml` | `CM-01-B6` | French | 1 | MET |
| `cm01-b7-injects1-4.fr.alerte-scenario.yaml` | `CM-01-B7` | French | 4 | DPC, HYDRO, MET, OPS |

* The French `CM-01` is the file the seed imports by default (`--lang fr`). The English file has the same code `CM-01`: the two cannot be imported in the same workspace.
* `CM-01-B6` and `CM-01-B7` are smoke tests of the real model (one event, then events 1 to 4 of `CM-01`). They are not demonstration scenarios.
* The three 15-event files carry 41 recipient entries in total and 7 distinct fault modes (`false_alarm`, `over_trust`, `spoofing`, `missed_event`, `language_error`, `privacy_breach`, `data_leaves_country`).
* The `source_note` fields mention reference codes of an older prototype; they are free text and mean nothing to the application.

### 8.2 The YAML format

Format `alerte-scenario`, `format_version: 1`. UTF-8 text, 1 000 000 bytes at most.

```yaml
format: alerte-scenario
format_version: 1
scenario:
  code: DEMO-01                 # required, 1-64 characters, unique in the workspace
  title: Example scenario       # required, 1-300 characters
  description: Free text.       # optional, up to 8000 characters
  language: en                  # default en; the language the agents must write in
  version: 1                    # integer >= 1
  country:                      # optional; matched by iso2 OR name against the workspace countries
    name: Cameroun
    iso2: CM
injects:                        # imported in file order: seq numbers 1, 2, 3...
- sim_time: D1 06:00            # free label, up to 40 characters
  title: First event            # required, 1-300 characters
  body: Text of the event.      # up to 8000 characters
  from_actor: SENSORS           # free text, up to 200 characters
  fault_mode: none              # none or one of the 15 codes below
  recipients:                   # INSTITUTION CODES (not seat codes)
  - MET
  tags: [time_critical]         # lowercase letters, digits, _ ; starts with a letter; 2-47 characters
  demands:                      # what this event requires
  - action_code: issue_weather_warning   # must exist in the action catalogue
    derivation: scenario_author # referential | scenario_author | agent_proposed
    justification: Written by the scenario author, not an official obligation.
  system_output:                # optional JSON object: scripted output of an AI system under test
    source: HydroSense (fictional AI system)
    statement: RED alert.
  source_note: Free note.       # optional, up to 2000 characters
```

Rules enforced at import:

* `format` must be `alerte-scenario`, otherwise HTTP 422 `scenario.import_invalid`.
* A scenario code that already exists in the workspace is refused: HTTP 409 `scenario.duplicate`. Change the `code`, or archive or delete the old scenario.
* An unknown `fault_mode` or an invalid tag refuses the whole file.
* An unknown institution code in `recipients` is not fatal: the recipient is dropped and a warning is returned. Same for an unknown country (the link is dropped).
* An unknown action code in `demands` is a warning at import and an **error** in the lint (Section 8.4): it prevents **Mark ready** on the scenario and the readiness of the exercise.
* Fields that are not in the format (for example `languages` inside `country`) are ignored.

**The 15 fault modes** (`fault_mode`; the interface shows `Label (code)`):

| Code | Label | Meaning |
|---|---|---|
| `false_alarm` | False alarm | An alert is issued although no hazard materialises. |
| `missed_event` | Missed event | A real hazard is not detected or not warned. |
| `bad_input_data` | Bad input data | The AI system works from wrong or corrupted data. |
| `wrong_area` | Wrong area | The alert targets the wrong geographic area. |
| `language_error` | Language error | The message is wrong or unreadable in the audience's language. |
| `exclusion` | Exclusion | Some groups are not reached. |
| `fabricated_content` | Fabricated content | The system invents facts, sources or numbers. |
| `spoofing` | Spoofing | A fake sender or channel is used to push an alert. |
| `over_trust` | Over-trust | The AI output is asserted with too much confidence or acted on unreviewed. |
| `privacy_breach` | Privacy breach | Personal data is accessed or disclosed without basis. |
| `data_leaves_country` | Data leaves the country | Data is processed or stored abroad. |
| `model_drift` | Model drift | The model's quality degrades over time without detection. |
| `degraded_inputs` | Degraded inputs | Sensors or feeds are offline or degraded. |
| `silent_institution` | Silent institution | A seat does not respond. |
| `llm_outage` | LLM outage | The model provider fails for one round (agents fall back). |

Only `llm_outage` changes the behaviour of the engine: on round 1 of that event the agent does not call the model and a fallback decision is recorded. The other codes are labels carried to the room, the gap analysis and the reports. They are not shown to the agents.

### 8.3 Import a scenario

Prerequisites: the institutions named in `recipients` and the actions named in `demands` exist in the workspace (Sections 5.2 and 6.2). Otherwise the import succeeds with warnings and the lint then shows errors.

**Method A: Web Interface**

1. Open **Exercise Studio > Scenarios**, route `/studio/scenarios`.
2. Click **Import YAML** and choose `alerte-platform/demo/rising-waters/cm01-rising-waters.fr.alerte-scenario.yaml`.

Expected result: the toast "Scenario imported (N warning(s))" and the builder page `/studio/scenarios/<id>` opens.
Verification: in the list, the scenario `CM-01`, title `Rising Waters — Cameroun`, shows **Injects** = 15 and status `draft`. The toast gives only the number of warnings: read the panel **Live checks** (Section 8.4) to see what is wrong; unknown recipients appear as "no recipient" errors and unknown actions as errors.

**Method B: Command Line (batch seed only)**

No `app.cli` command exists for scenarios. Step 6 of the seed imports the YAML through `POST /api/v1/scenarios/import`:

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --lang fr --from 6 --until 6
```

* `--lang fr|en` chooses the file (default `fr`; the English file is used if the French one does not exist). With `--country AE` the file is `ae01-rising-waters-twin`.
* Effect: creates the scenario with its events. Not repeatable: a second run stops with 409 `scenario.duplicate`, which prevents duplicates.
* Expected output: `[6] Scenario imported: Rising Waters — Cameroun (N warning(s))`.
* Verification: as in Method A.

### 8.4 Check a scenario: the lint

**Web Interface Only** (HTTP: `GET /api/v1/scenarios/<id>/lint`). On the builder page the panel **Live checks** shows the badge **No blocking issue** or **Blocking issues**, the list of issues (**Error** / **Warning**), "Estimated model calls: up to {max} (cap {cap})." and "{n} distinct fault mode(s) used."

| Level | Code | Trigger |
|---|---|---|
| Error | `scenario.no_injects` | The scenario has no event. |
| Error | `inject.no_recipient` | An event has no recipient. |
| Error | `inject.unknown_recipient` | A recipient does not exist or is archived. |
| Error | `inject.unknown_action` | A demand names an action that is not in the catalogue. |
| Error | `inject.unknown_fault_mode` | Invalid fault mode. |
| Warning | `inject.all_recipients` | An event is addressed to every active institution (only with two or more institutions). |
| Warning | `inject.empty_body` | An event has no text. |
| Warning | `scenario.few_fault_modes` | Fewer than 6 distinct fault modes. |
| Warning | `scenario.budget_estimate` | The upper estimate of model calls exceeds the server default cap. |
| Warning | `scenario.actions_unchecked` | The action catalogue service is not available. |

The estimate is an upper bound: for each event, recipients x 3 rounds x 4 steps, summed. For the French `CM-01` the 41 recipient entries give 492 (computed from the file and the formula, not measured). The cap shown is the server default (`ALERTE_MAX_LLM_CALLS`, 199), not the budget of one exercise. A warning here blocks nothing; the exercise readiness makes the tighter estimate (Section 10.5).

### 8.5 Create and edit events (injects)

**Method A: Web Interface**

1. **Exercise Studio > Scenarios**, then **New scenario**. Fill **Code** (required, for example `DEMO-01`), **Title** (required), **Description**, **Language** (default `en`), **Country**. Click **Create**: the builder page opens.
2. Click **Add inject**. The dialog **Add inject** has these fields:
   * **Title** (required), **Simulated time** (free label, hint "Free label, e.g. D1 07:10"), **From**, **Text**;
   * **Fault**: `none` or one of the 15 modes, shown as `Label (code)`;
   * **Source note**;
   * **Recipients**: one checkbox per institution, by code;
   * **Tags**: `life_risk`, `rights_risk`, `harm_possible`, `ai_output_used_in_decision`, `public_communication`, `channel_abuse`, `foreign_actor`, `time_critical`, plus **More tags (comma-separated)**;
   * **Demands**: **Add demand** gives an action of the catalogue, a derivation and a justification. Demands you author are flagged "scenario author" in the reports; they are not official obligations;
   * **AI-system output (JSON)**: a valid JSON object, otherwise "Not valid JSON."
3. Click **Save**. **Edit** on a row opens **Edit inject**; the arrows reorder ("Move “{title}” up/down"); **Delete** removes an event and renumbers the others.
4. Click **Mark ready** in the page header when **Live checks** shows **No blocking issue**. The button becomes **Back to draft**. A scenario with lint errors cannot be marked ready (HTTP 422 `scenario.lint_errors`).

Other buttons: **Clone** (creates `<code>-copy`), **Archive**, **Delete** (refused while an exercise uses the scenario: archive it instead) on the list; **Export YAML** (downloads `<code>.yaml`) on the builder page, not yet run by the team.
Expected result: each event is listed with its recipients, fault badge, tags and demands; the section **Who receives what** shows the recipient matrix.
Verification: reload the page; the **Injects** count of the list matches. An archived scenario cannot be edited. Editing a scenario never changes an exercise that is already launched: the exercise keeps its own frozen copy.

**Method B: Web Interface Only** for creating and editing events. Export is also available through the HTTP API (`GET /api/v1/scenarios/<id>/export.yaml`, not yet run by the team); no script does it.

### 8.6 Recipients and information asymmetry

`recipients` are institution codes. A seat that is not a recipient of an event sees neither its title nor its text; it acts only on the messages of its inbox. An event sent to every institution leaves nothing to observe: the lint warns about it (`inject.all_recipients`) and the page says "Information inequality is what the exercise observes: if everybody receives everything, no gap can emerge from it." Every recipient institution needs a seat in the exercise (Section 10.4).


---

## 9. Populating with the seed scripts

Countries, institutions, actions, mandates, agents, access grants, scenarios and exercises can all be created by hand in the interface (Sections 3 and 5 to 10). This section describes the scripts that create them in one pass. The command line (`python -m app.cli`) covers only workspaces, tokens and knowledge bases; every other object goes through the HTTP API (`/api/v1`), which the seed scripts call.

All commands run from `alerte-platform/backend/` with the virtual environment active, unless stated otherwise. Scripts that call the API need the backend running at the address given by `--api`.

### 9.1 Mechanisms

| Mechanism | Creates | Needs a running backend | Data | Status |
|---|---|---|---|---|
| `python -m app.cli` | workspaces, tokens, knowledge bases, documents, versions, indexes, publications | no (opens the data folder directly) | real corpora | current (Appendix A) |
| `scripts/build_kb_from_pdfs.py` | one knowledge base, from a folder of PDFs | no (calls `app.cli`) | the 44 PDFs | current (Section 4.9) |
| `scripts/seed_rising_waters.py` | country, institutions, actions, mandates (proposed), agents, access grants, scenario, exercise, seats, readiness | yes | Cameroon (`CM`) or UAE twin (`AE`); fictional scenario | current, primary (Section 9.2) |
| `scripts/seed_demo.py` | a fictional "Demoland" workspace, with its own small knowledge base | yes, and an embeddings server | fictional | current, secondary (Section 9.5) |
| `scripts/rising_waters_pack.py` | regenerates the files of `demo/rising-waters/` | no | maintenance | do not run for the demonstration (Section 9.6) |
| Cameroon scripts of the earlier prototype | | | | legacy (Section 9.7) |

### 9.2 `seed_rising_waters.py`: the demonstration chain

#### Purpose and order of operations

The script prepares a workspace through the HTTP API, as the interface would, from the committed pack `demo/rising-waters/` (scenarios, `setup-cm.json`, `setup-ae.json`, `actions.csv`, `mandats-cm.csv`, `mandats-ae.csv`) and the registry `knowledge_bases/curation/mandates.<CC>.json`. The data are fictional: the scenario "Rising Waters" and the AI system "HydroSense" are invented. The script deletes nothing and writes nothing on disk.

Order for a fresh data folder:

1. Start the backend on the data folder (Section 1).
2. Create the workspace with the command line (Section 2.2) and keep the owner token.
3. Build and publish the base `CM` in that workspace (Section 4.9). Build `GL` as well, or add `--allow-missing-kbs` in step 5.
4. Run the seed with `--token <owner-token> --from 2`.

Do **not** run the seed without `--token` after building the bases: step 1 would create a second, empty workspace in which the bases do not exist, and step 3 would stop.

#### Arguments

| Option | Default | Meaning |
|---|---|---|
| `--api` | `http://localhost:8000` | base address of the backend (use the port you started; 8010 on the demonstration instance) |
| `--token` | none | owner token of an existing workspace. Without it, step 1 creates the workspace `ALERTE — Demonstration` and prints its owner token once. With `--token`, step 1 is refused: use `--from 2`. |
| `--country {CM,AE}` | `CM` | country pack |
| `--lang {fr,en}` | `fr` | language of the scenario file; falls back to `en` when the file of the language does not exist |
| `--from N`, `--until N` | 1, 8 | first and last step run |
| `--ai-mode {scripted,ai}` | `scripted` | `scripted` is a test provider without AI; `ai` creates an exercise driven by the configured generation server and never launches it |
| `--pace {auto,manual,auto_delay}` | `auto` | pace of the exercise |
| `--max-calls N` | 330 | model-call budget written in the exercise settings. Without it the server default (199) applies and the readiness estimate can block the preparation. The team used 450 for the real-model exercise. |
| `--allow-missing-kbs` | off | accept that bases asked by the agents (for example `GL`) are not built; those agents have no access to them |
| `--fix-agents` | off | align existing agents that differ from the pack (role, institution, mission, instructions) |

`--from` greater than 1 requires `--token`. When `--until` is 7 or more, the script creates a facilitator token labelled `seed-rising-waters` (not printed) to create the exercise.

#### Steps

| Step | What it does | Messages | Repeatable |
|---|---|---|---|
| 1 | `POST /workspaces`: creates the workspace and prints the owner token once. Refused with `--token`. On a data folder that already has a workspace the server refuses it (`workspace.bootstrap_disabled`) unless bootstrap is enabled. | `[1] Workspace ... created. OWNER TOKEN (displayed only once): ...` | no: a new workspace each time |
| 2 | Creates the country (looked up by ISO code), the institutions of `setup-<cc>.json` that are missing, and the 25 actions that are missing | `[2] Country Cameroun, 11 institutions, 25 actions` | yes, by code |
| 3 | Requires the base `<CC>` to exist with general status `ready` (complete vectors); attaches it to the country; publishes it if it has no active version. Builds nothing. Warns when `GL` is absent. | `[3] Base CM rebuilt, complete and published.` | yes |
| 4 | Requires `mandates.<CC>.json` and a `mandats-<cc>.csv` with the same line identifiers, then `POST /mandates/import-csv`: 14 mandates for CM, status `proposed`, no source | `[4] Mandates imported (status 'proposed', without source): ...` | yes: already imported lines are skipped |
| 5 | Creates the missing agents (9 for CM) and their knowledge access (`PUT .../kb-grants`; the pack collection `INT` means the base `GL`). Refuses when a base asked by the agents is not built (unless `--allow-missing-kbs`) and when an existing agent differs from the pack (unless `--fix-agents`, which patches it). Access grants of agents that already exist are not touched. | `[5] 9 agents ready with their base access rights` | yes |
| 6 | Imports the scenario YAML (`POST /scenarios/import`) in the chosen language | `[6] Scenario imported: <title> (N warning(s))` | **no**: the second import answers 409 `scenario.duplicate` and the script stops |
| 7 | Creates the exercise (`ai_mode`, `pace`, `settings.max_llm_calls`) titled `Rising Waters CM — autopilot scripted (NO AI)` or `... — autopilot REAL MODEL`, then puts the seats (one per agent, controller `agent`) | `[7] Exercise created (9 seats): <exercise-id>` | **no**: a new exercise each time |
| 8 | Reads readiness and stops on a blocking item; marks the exercise ready. In `ai` mode it stops there ("PREPARED ... NOT launched"). In `scripted` mode it starts the exercise, waits up to 900 s, then runs gap detection. | `[8] Readiness: N blocking, N warning(s)` | see traps |

Step 8 without step 7 in the same run takes the first exercise returned by `GET /exercises`, whose order is not guaranteed.

#### Commands

Full chain on a workspace that already has its bases (scripted, no AI). Directory: `alerte-platform/backend/`. Effect: adds objects, then plays and closes a scripted exercise and detects gaps. Repeatable: no (steps 6 and 7).

```bash
read -rs TOKEN                      # paste the owner token; nothing is displayed
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$TOKEN" --from 2 --until 8
unset TOKEN
```

Real-model preparation, as run on the demonstration instance on 28 Nov 2026 (the instance serves the application on port 8010). Effect: adds objects and creates one exercise in `ai` mode; nothing is generated by a model. Repeatable: no.

```bash
read -rs TOKEN
python scripts/seed_rising_waters.py --api http://127.0.0.1:8010 --token "$TOKEN" \
  --country CM --from 2 --until 7 --ai-mode ai --max-calls 450
unset TOKEN
```

The exercise is then marked ready and launched from the interface (Section 10). `--until 8 --ai-mode ai` also marks it ready when readiness has no blocking item, and still does not launch it.

Partial runs:

```bash
python scripts/seed_rising_waters.py --token "$TOKEN" --from 2 --until 4 --allow-missing-kbs   # country, institutions, actions, mandates
python scripts/seed_rising_waters.py --token "$TOKEN" --from 5 --until 5 --fix-agents          # agents and access
python scripts/seed_rising_waters.py --token "$TOKEN" --from 6 --until 6 --lang fr             # scenario
python scripts/seed_rising_waters.py --token "$TOKEN" --from 7 --until 7 --ai-mode ai --max-calls 450   # a new exercise
```

UAE twin: `--country AE` (not yet run by the team). It needs the `AE` base built and published, and its agents also ask for the `CM` base. Its institutions are prefixed `AE-` so both countries can live in one workspace. Only an English scenario file exists for it.

#### Traps

* **One complete pass per workspace.** A second run of `--from 2 --until 7` stops at step 6 with 409 `scenario.duplicate`, after steps 2 to 5 (which are harmless). It does not create a second exercise.
* **New exercise only with `--from 7 --until 7`.** Step 7 is not idempotent: every run creates another exercise with the same title. Note the identifier printed by `[7]`.
* **Never run `--from 8` alone**: it prepares `exercises[0]`, which may not be the exercise you mean.
* **Scenario language.** The French and English files of CM have the same code (`CM-01`); only one can be imported in a workspace.
* **Mandates stay `proposed`, without source.** After step 4, no mandate is active. Validating them is a human step (Section 6).
* **Agent differences.** Step 5 stops with `existing agents DIFFER from the pack` when you edited an agent in the interface. Rerun with `--fix-agents` to align role, institution, mission and instructions with the pack (this overwrites your edits), or restore the agent in the interface.
* **Missing base.** Step 3 stops if the base is absent or not `ready`; step 5 stops if `GL` is absent (add `--allow-missing-kbs` and accept that those agents cannot read it).
* **The ITU base is never granted to an agent** by this script.
* **Mode `scripted` is not AI.** No model is called; it proves nothing about a model or about coordination between agents.

#### Verify

* The console prints one `[n]` line per step and ends with `Done. Open the interface and paste the owner token (/access screen).`
* In the interface: **Countries & institutions** (Cameroun and its institutions; tab **Mandate registry** for the 14 `proposed` mandates and the 25 actions), **Agents** (9 agents), **Knowledge access**, **Scenarios**, **Exercises** (the exercise with its identifier). Exact checks are in Sections 5 to 10.
* Command line: `python -m app.cli knowledge kb-list` still shows the published bases.

#### Isolate and undo

The script only adds objects. To avoid touching a workspace you care about, run it with the owner token of a dedicated workspace (or a dedicated data folder, Section 9.9). To undo it, delete the objects it created while they are still unused (Section 9.9) or abandon the workspace.

### 9.3 `build_kb_from_pdfs.py`

Described in Section 4.9 (arguments, steps, exit codes). It creates a workspace only when none exists, and it has no `--workspace` option.

### 9.4 The command line

`python -m app.cli` has two groups, `workspace` (`create`, `new-token`) and `knowledge` (17 commands). Reference: Appendix A.

### 9.5 `seed_demo.py`: the fictional "Demoland" workspace

Secondary mechanism for checking the technical chain without the PDFs. It is not the demonstration path. Run it only in a dedicated data folder, never in a demonstration data folder: it declares the institution registries `reviewed_complete` by script (a demonstration choice, not a human review) and validates one mandate by script.

* Prerequisites: backend running at `--api`; an embeddings server (publication of its small knowledge base is refused without vectors, and the script stops).
* Directory: `alerte-platform/backend/`.

```bash
python scripts/seed_demo.py --api http://localhost:8000 [--token <owner-token>] [--ai-mode scripted|ai] [--sim-timeout 180] [--no-simulation]
```

* Arguments: `--api` (default `http://localhost:8000`), `--token` (default none: creates the workspace `ALERTE Demo`, which needs a first start or bootstrap enabled), `--ai-mode {scripted,ai}` (default `scripted`), `--sim-timeout` (default 180 s), `--no-simulation` (configuration only).
* Effect: creates the country `Demoland`, 3 institutions (`MET`, `DPC`, `TEL`), a knowledge base "National corpus (demo)" from an invented law text, 2 actions, 1 validated mandate, registry reviews `reviewed_complete` for the three institutions, 3 agents, the scenario `CRUE-01`, one exercise (`Demonstration exercise (scripted, NO AI)`, or `(real model)` with `--ai-mode ai`) with 2 seats, marked ready; unless `--no-simulation`, it plays it, detects gaps and generates a report. Its texts are in French.
* Repeatable: without `--token` it creates a new workspace each time (and needs bootstrap). With `--token` of a workspace that already holds `Demoland`, it stops at its first call (409, duplicate country). Use a new workspace or data folder for each run.
* Expected: `Exercise prepared: <exercise-id>`, then `Simulation: final state = ...`, `Gaps detected and report generated.` and `Done. Open http://localhost:5173/access and paste the owner token.`
* Verify: sign in with the printed owner token; **Exercises** lists the demonstration exercise; **Reports** lists `Demonstration report`.

### 9.6 `rising_waters_pack.py`: maintenance (do not run for the demonstration)

It regenerates the committed files of `demo/rising-waters/` (scenarios, `setup-*.json`, `mandats-*.csv`, `actions.csv`, `lacunes-attendues.PRIVE.json`). Scenarios, seat roles and the action catalogue come from the earlier prototype folder `alerte/`, found through `ALERTE_LEGACY_DIR`, then `<repository>/alerte`, then `<repository parent>/alerte`; without it the script stops. It overwrites the committed files. The committed pack is complete and is what `seed_rising_waters.py` reads. `lacunes-attendues.PRIVE.json` is the answer key of the gap metric (it is not committed); never import it into a scenario. Options: `--out`, `--legacy`.

### 9.7 Legacy Cameroon scripts

`seed_cameroon.py`, `fix_cameroon_kb.py`, `fix_cameroon_mandates.py` and `legacy_to_archive.py` belong to the earlier prototype (document codes `DOC-00xx` or `CM-S01`, a base named "Corpus national Cameroun"). They are legacy: do not run them against a demonstration data folder. They are listed here by name only.

### 9.8 Operation by mechanism

"Interface and script" means the interface does it and a seed script can do it too. The interface itself calls the HTTP API for every operation; the last two columns only say whether a seed script or an HTTP route documented in this guide can do the operation without the interface (`none` means that this guide documents no such route).

| Operation | Interface | Command line | Script / HTTP API | Category |
|---|---|---|---|---|
| Create a workspace | `/access` (first start or bootstrap) | `workspace create` | seeds, `build_kb_from_pdfs.py` | interface and command line |
| Create a token | **Access tokens** | `workspace new-token` | seeds | interface and command line |
| Revoke a token | **Access tokens** | none | `DELETE /tokens/{id}` | interface only |
| Delete or reset a workspace | none | none | none | none (Section 9.9, Section 15) |
| Country: create, edit, archive, delete | **Countries & institutions** | none | `seed_rising_waters.py` step 2 | interface and script |
| Institutions: create, edit, archive, delete | tab **Institutions** | none | step 2 | interface and script |
| Action catalogue: create, import CSV | tab **Mandate registry** | none | step 2 (one by one) | interface and script |
| Mandates: import CSV | **Import CSV** | none | step 4 | interface and script |
| Mandates: link a source, validate, reject | tab **Mandate registry** | none | none (`seed_demo.py` validates one) | interface only |
| Registry review of an institution | tab **Mandate registry** | none | none (`seed_demo.py` sets it) | interface only |
| Create a knowledge base | wizard | `knowledge kb-create` | build script step 2 | interface and command line |
| Create an organization base (ITU) | none | `knowledge kb-create --scope-kind organization` | API with `scope_kind` | command line only |
| Import documents | tab **Documents** | `knowledge import`, `adopt` | build script | interface and command line |
| Copy a folder of PDFs | none | `knowledge sources-migrate` | build script step 3 | command line only |
| Apply registry metadata | none | `knowledge curate` | build script step 5 | command line only |
| Process, retry | tabs **Documents**, **Build** | `process`, `retry` | | interface and command line |
| Recover after a crash | none | `knowledge recover` | | command line only |
| Embed, index, build, check | tab **Build** | `embed`, `index`, `build`, `check`, `status` | build script | interface and command line |
| Publish | tab **Build** | `knowledge publish` | build script, seed step 3 | interface and command line |
| Attach a base to a country | list of bases | none | seed step 3 | interface and script |
| Archive a knowledge base | none | none | `POST /knowledge-bases/{id}/archive` | script / HTTP API only |
| Export and import an archive | tab **Export / import** | none | HTTP API | interface only |
| Load evaluation questions | none | none | `POST /evaluation/kbs/{id}/questions` | script / HTTP API only |
| Model profiles | **Agents** | none | none | interface only |
| Agents and access grants | **Agents**, **Knowledge access** | none | step 5 | interface and script |
| Scenario: import, edit, export YAML | **Scenarios** | none | step 6 (import) | interface and script |
| Exercise: create, seats | **Exercises** | none | step 7 | interface and script |
| Exercise: readiness, mark ready | exercise page | none | step 8 | interface and script |
| Launch a scripted exercise | **Launch the exercise** | none | step 8 (`scripted`) | interface and script |
| Launch a real-model exercise | **Launch the exercise** | none | none (the seed stops before) | interface only |
| Pause, resume, step, stop, budget | simulation room | none | none | interface only |
| Detect gaps | no button | none | `POST /exercises/{id}/detect-gaps` (seed step 8 in `scripted` mode) | script / HTTP API only |
| Review gaps, reports, audit, evaluation metrics | **Gap analysis**, **Reports**, **Audit & replay**, **Evaluation** | none | none | interface only |

### 9.9 Isolate and undo

There is no command, button or script that deletes a workspace, a knowledge base, a launched exercise or the audit ledger. The ledger is append-only. You isolate by starting something new and you undo by abandoning it.

| What | How | Effect on the old data |
|---|---|---|
| New workspace | `workspace create` (Section 2.2) | untouched. Then every command needs `--workspace <workspace-id>`, `build_kb_from_pdfs.py` stops ("workspace read failed"), and `blobs/knowledge_sources/` is shared by the workspaces of the data folder. Build the bases of the new workspace with the individual commands of Section 4.5 to 4.7 and `--workspace`. |
| New data folder (recommended when bases are needed) | set `ALERTE_DATA_DIR` to an empty absolute folder **in every shell** (server, command line, scripts), then restart the server | untouched; you rebuild the bases and a new signing key is created |
| Draft objects | interface or HTTP API delete | see below |

Set the variable and check, from `alerte-platform/backend/`:

```bash
export ALERTE_DATA_DIR="$HOME/alerte-data-<name>"
mkdir -p "$ALERTE_DATA_DIR"
python -m app.cli knowledge kb-list      # expected: "no workspace: create one" (exit code 2)
```

* Effect of the last command: creates the empty database in the new folder. Repeatable.

Objects the seed scripts create can be deleted one by one while they are unused: a country or an institution that nothing references (`country.in_use`, `institution.in_use` otherwise: archive instead); a mandate that is not validated (`mandate.delete_validated`: reject it instead); an agent not used by an exercise (`agent.in_use`); a scenario not used by an exercise (`scenario.in_use`); an exercise that is still draft or ready (`exercise.started` otherwise: it can only be archived). A knowledge base can only be archived. Delete first the objects that depend on others: exercises, then agents and scenarios, mandates, institutions, countries.

Complete reset procedures, and what to keep, are in Section 15. On the demonstration instance, back up the data folder before any reset: it is the only record of the real-model run (Section 16).

---

## 10. Exercise: set-up and launch

An **exercise** is one run of a scenario. It has an execution mode, a pace, a model-call budget and **seats**. Four steps lead to the room: create, set the seats, check the readiness, launch. Section 9 explains the seed sequence; this section describes each step on its own.

### 10.1 Exercise states

| State | Meaning | Next states |
|---|---|---|
| `draft` | Being prepared; seats and checks can change. | `ready` |
| `ready` | Readiness passed and "marked ready". Saving the seats again sends it back to `draft`. | `draft`, `running` |
| `running` | The engine is playing. | `paused`, `interrupted`, `completed`, `stopped` |
| `paused` | Paused by the facilitator, or automatically when the call budget is used up. | `running`, `stopped` |
| `interrupted` | The backend stopped while the exercise was `running` (the state is set at the next start). The journal is intact. | `running` (button **Resume**) |
| `completed` | All events closed; the final gap detection has run. | `archived` |
| `stopped` | Stopped by the facilitator. | `archived` |
| `archived` | Final. | none |

Once an exercise has left `draft` or `ready`, its configuration is frozen (HTTP 409 `exercise.immutable`) and it can only be archived. At most `ALERTE_MAX_CONCURRENT_EXERCISES` (default 2) exercises run at the same time; a third launch is refused (`exercise.capacity_reached`).

### 10.2 Execution mode and call budget

| Label | `ai_mode` | What happens | What it shows |
|---|---|---|---|
| **Real model** | `ai` | Each seat is an AI agent that calls the generation server (the `.env` server or the model profile of the agent), searches its own bases, may write to other seats and must decide with citations. | The only mode that shows that the AI works. |
| **Scripted (NO AI)** | `scripted` | No model is called. A fixed rule provider searches the event title once, then decides "act" citing the first passage retrieved (or "no legal basis found" if none). It never writes a message: the coordination board stays empty. Every screen shows the banner **NO AI** and gap signals carry the tag **NO AI**. | The technical chain only (events, ledger, citation checker, gap detection, reports). Neither the quality of a model nor the coordination between agents. |
| **Cassette replay** | `cassette` | Meant to replay a recorded model session (banner **REPLAY**). | Not usable as shipped: the exercise settings accept only `max_llm_calls`, `human_deadline_s`, `human_fallback`, `delay_s` and `reform_mandates`, and the creation dialog has no cassette name. Do not use it. |

The default of the creation dialog is **Real model**. When an exercise is created through the API without a mode, the server setting `ALERTE_LLM_MODE` decides.

**Call budget.** The field **Model call budget** is the exercise cap (`settings.max_llm_calls`). Left empty, it takes the server default `ALERTE_MAX_LLM_CALLS`, which is **199**. A full 15-event exercise with 9 agent seats needs far more: the readiness estimate was 456 calls and the model was called 234 times in the real-model exercise of 28 Nov 2026 (measured on the demonstration instance; not stored in a repository file). Type **450** for the real-model exercise. The seed default is `--max-calls 330`. The estimate is an upper bound: above 1.5 times the cap it blocks the readiness (`budget.exceeds`), above the cap it only warns (`budget.high`).

**The budget cannot be changed after creation**: there is no edit function for an exercise. To change it before launch, delete the draft (button **Delete**, `draft` only) and create it again. After launch, the only way to grant more calls is the field **Extend budget by** next to **Resume** when the exercise is paused at its cap (Section 10.7).

### 10.3 Create an exercise

**Method A: Web Interface**

1. Open **Exercise Studio > Exercises**, `/studio/exercises`, and click **New exercise**.
2. Fill the dialog:

| Field | Value | Notes |
|---|---|---|
| **Scenario** | `CM-01 — Rising Waters — Cameroun` | Required. |
| **Title** | `Rising Waters CM - real model` | Optional. Empty: the server names it `Exercice <first 8 characters of the scenario id>`. |
| **Execution mode** | `Real model` | Section 10.2. |
| **Pace** | `Automatic` | `Manual (step by step)` plays one event per **Step** click; `Automatic with delay` is described in Section 10.7. |
| **Model call budget** | `450` | "Leave empty for the server default. The exercise pauses when it is exhausted." |

3. Click **Create**. Toast **Created**; the exercise page `/studio/exercises/<id>` opens in state `draft` with a code `EX-001`, `EX-002`… (next free number).

On the list, **Clone & re-run** creates a new exercise with the same scenario, seats, mode, pace and settings, linked to the original; an empty budget field there inherits the budget of the original. Link **Prepare** opens a `draft` or `ready` exercise; **Open the room** opens a started one.

Verification: the list shows the exercise with the badge **AI** (or **NO AI** / **REPLAY**) and state `draft`.

**Method B: Command Line (batch seed only)**

No `app.cli` command exists for exercises. Step 7 of the seed creates the exercise and one seat per agent (all played by `agent`). It stops there: it does not check the readiness, does not mark the exercise ready and does not launch it. A new exercise needs a new run of step 7:

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --from 7 --until 7 --ai-mode ai --max-calls 450 --pace auto
```

* `--ai-mode scripted|ai` (default `scripted`), `--pace auto|manual|auto_delay` (default `auto`), `--max-calls` (default 330).
* Needs: the scenario (step 6), the agents (step 5), and a facilitator token, which the script creates and labels `seed-rising-waters` at each run with `--until 7` or higher.
* Effect: creates a new exercise titled `Rising Waters CM — autopilot REAL MODEL` (`… autopilot scripted (NO AI)` in scripted mode). Not idempotent: each run creates another exercise. Deletes nothing.
* Expected output: `[7] Exercise created (9 seats): <exercise-id>`.
* Verification: `/studio/exercises` lists the exercise in state `draft`. Note its code before the next steps: several exercises can share the same title.

To create and prepare in one run (readiness, then "ready"; in `ai` mode the script stops there and launches nothing):

```bash
python scripts/seed_rising_waters.py --api http://localhost:8000 --token "$OWNER_TOKEN" --country CM --from 7 --until 8 --ai-mode ai --max-calls 450
```

**Never run `--from 8` alone**: step 8 then takes the first exercise returned by the server (`GET /exercises`), whose order is not guaranteed, and may prepare the wrong one. After step 7, do the readiness in the interface (Section 10.5).

### 10.4 Participants and seats

A seat is one institution at the table ("One seat per institution"). Each seat is played by an AI agent, by a human or by the script.

**Method A: Web Interface**

On the exercise page, section **Seats**:

1. Click **Add institutions of the scenario** (one row per recipient institution of the scenario, with its agent when one exists) or **Add seat** for an empty row.
2. For each row set **Code** (letters, digits, `_`, `.`, `-`, 32 at most), **Institution**, **Played by** (`AI agent`, `Human`, `Scripted`), **Agents** (the agent attached) and **Human name** (required when **Played by** is `Human`).
3. Click **Save seats**. Toast **Saved**.
4. For a human seat, click **Seat link** (after saving): the personal link is shown once, with the hint "The token is after “#” and never reaches the server logs". Send it to the player (Section 11.7).

Rules:

* A seat played by `AI agent` or `Scripted` needs an agent. A `Human` seat without a name blocks the readiness; without an agent it only warns (no knowledge search and no takeover).
* A human seat has a deadline: after `human_deadline_s` (default 900 s) the AI agent of the seat takes over (`human_fallback: agent_takeover`) or the turn is skipped (`skip`). These two settings have no field in the creation dialog.
* Agents whose role is `AI system under test` or `Legal adviser` are never activated as seats: the AI system under test is played by the `system_output` of the events.
* Every recipient institution of an event needs a seat, otherwise the readiness blocks (`inject.recipient_without_seat`).
* Saving the seats of a `ready` exercise sends it back to `draft`: click **Mark as ready** again.

Verification: the section lists one row per seat; after **Re-check**, no seat issue remains in **Exercise readiness**.

**Method B:** step 7 of the seed creates one seat per agent (Section 10.3). Human seats are **Web Interface Only**.

### 10.5 Exercise readiness

The readiness has three levels: blocking (the exercise cannot be marked ready or launched), warnings, information.

**Method A: Web Interface**

1. Open the exercise page. The section **Exercise readiness** is computed when the page opens: the badge **Ready** or "{n} blocking issue(s)", and "{n} warning(s)". Each blocking item shows **Blocking**, a message, the seat or object and the code.
2. Click **Re-check** after any correction.
3. When the badge is **Ready**, click **Mark as ready** (`draft` only; disabled if blocking items or unsaved seat changes remain). The state becomes `ready`; toast "Exercise marked ready".

What is checked (the messages are English strings, for example `no seat defined`, `seat has no valid controller`, `model "<name>" unreachable (<error>). Check the model server, the EXACT name of the served model, and the variable <ENV_VAR>. Affected seats: <codes>`, `estimated calls N > 1.5 x cap C`):

| Level | Code | Rule |
|---|---|---|
| Blocking | `seats.none` | No seat. |
| Blocking | `seat.no_controller`, `seat.human_unnamed`, `seat.institution_missing`, `agent.missing` | Seat without valid controller, agent, name or institution. |
| Blocking | `agent.no_model_profile` | Real-model mode and the effective model profile has no provider or no model name. |
| Blocking | `provider.not_ai` | Real-model mode with a scripted or cassette profile. |
| Blocking | `provider.test_failed` | The real model does not answer. One test call ("ping") is sent for each distinct effective model profile; an unreachable or wrongly named model blocks the exercise and the message names the model, the environment variable of the address and the seats. |
| Info | `provider.reachable` | Model reachable, with the latency. |
| Blocking | `agent.no_kb_grant` | An activatable agent has no knowledge base granted. |
| Blocking | `kb.not_ready` | A granted knowledge base has no published version. |
| Blocking | `scenario.missing`, `scenario.no_inject`, `inject.no_recipient`, `inject.unknown_recipient`, `inject.recipient_without_seat`, `inject.unknown_action` | Scenario and event problems. |
| Blocking | `budget.exceeds` | Estimated calls greater than 1.5 times the cap. |
| Warning | `budget.high` | Estimated calls greater than the cap, at most 1.5 times. |
| Warning | `inject.time_order` | The simulated time of an event is earlier than the previous one. |
| Warning | lint codes carried over (`inject.all_recipients`, `scenario.budget_estimate`) | See Section 8.4. |
| Warning | `institution.no_mandates` | No validated mandate: the agent has no documented basis. |
| Warning | `registry.not_reviewed` | The registry is not `reviewed_complete`: gaps will be downgraded (Section 6.5). |
| Warning | `kb.coverage` | The expected documents are not all present. |
| Warning | `seat.human_no_agent` | Human seat without an agent. |
| Info | `document.redistribution_unknown` | Redistribution right of a document unknown. |

The test call is not counted in the exercise budget and its result is cached for 20 seconds (a failure too: wait 20 s after fixing the server before **Re-check**). In scripted mode no model is tested (`provider.scripted`). With a cap of 450 and an estimate of 456, `budget.high` is only a warning; with the server default 199, the estimate 456 exceeds 1.5 × 199 and blocks (`budget.exceeds`).

**What the readiness does NOT check** (verification level: `app/simulation/readiness.py` read; not run): that the embeddings server is up (publishing a base requires complete vectors, but if the embedder stops afterwards, searches silently fall back to lexical only: the search test of Section 4.11 shows it); that the exercise will fit with other running exercises beyond the launch-time limit; the commitment and snapshot hashes (computed at launch). Opening this page and clicking **Re-check** sends a real request to the model server in real-model mode.

Expected result: the badge **Ready** once the blocking items are cleared. While no mandate is validated and no registry is reviewed, the warnings `institution.no_mandates` and `registry.not_reviewed` are expected.
Verification: the exercise state is `ready` in the list.

**Method B: Command Line (batch seed only)**

Step 8 reads the readiness, stops with the blocking items if there are any, and marks the exercise ready. Use it only together with step 7 (`--from 7 --until 8`, Section 10.3). With `--ai-mode scripted` step 8 also launches the exercise, waits up to 900 s for its end and runs the gap detection (Section 12.2); with `--ai-mode ai` it stops after "ready". For a real-model exercise, the readiness is read in the interface.

### 10.6 Launch

**Method A: Web Interface**

1. On the exercise page, click **Launch the exercise**. The button is enabled only in state `ready` ("Mark the exercise ready first; launching freezes the configuration (snapshot)").
2. The readiness is computed again (a new real ping to the model server in real-model mode); the configuration is frozen (a snapshot with its hash is stored and written as the first event of the journal); the state becomes `running`; the room `/room/<id>` opens (Section 11).

Expected result: state `running`, the clock and the budget counter appear in the room.
Verification: the exercise appears on **Simulation Room** (`/room`).

**Method B: Command Line**

Launching a real-model exercise has **no command**: the seed script deliberately stops before it ("open it in the interface and click 'Launch'"). Launch is **Web Interface Only** for the real model. The endpoint `POST /api/v1/exercises/<id>/commands` with `kind` `start` exists; the seed calls it only for scripted exercises (`--from 7 --until 8` with `--ai-mode scripted`, which launches, waits and runs the gap detection).

### 10.7 Pause, resume and budget exhaustion

**Web Interface Only.** Use the **owner** token for the room: the room shows its command buttons (**Pause**, **Resume**, **Step**, **Stop**, **Surprise**, seat hand-over, public warning) only when the signed-in role is `owner`. A facilitator token can create and launch the exercise but does not see them, although the server accepts the commands (known defect of the interface, `features/room/RoomPage.tsx`; to be fixed separately). Buttons of the room (Section 11.3): **Pause**, **Resume**, **Step**, **Stop**, **Surprise**, and the pace selector.

* `Automatic`: events follow each other. `Manual (step by step)`: the engine waits for a **Step** click between events. `Automatic with delay`: waits `delay_s` seconds between events; neither the creation dialog nor the room selector sets a delay, so from the interface this pace behaves like `Automatic`.
* **Budget used up**: the exercise goes to `paused` with an error of component `budget`. **Resume** without extending pauses it again at once: type a number in **Extend budget by** first ("Number of additional model calls granted when resuming after the call ceiling was reached"; 0 to 100000).
* **Backend restart during a run**: the exercise becomes `interrupted` at the next start; the room shows "Exercise interrupted … Nothing is lost: everything is in the ledger. Click “Resume” to continue where it stopped." Resume after an interruption and the budget extension are covered by automated tests; they have not been observed on the demonstration instance.


---

### 10.8 Checklist before launching (consolidated order)

Each line is a real control of the application unless it says "manual". Do them in this order; items 1 to 9 refer to earlier sections, items 10 to 15 to this section (the order of 12 matters: revoke before any link exists). Verification level: the order is derived from the code and the sections above; it has not been replayed end to end for this edit.

| # | Check | How | Source |
|---|---|---|---|
| 1 | Environment ready | from `alerte-platform/`: `python scripts/doctor.py` (backend README, Section 7.4) | automatic |
| 2 | `backend/.env` holds an **absolute** `ALERTE_DATA_DIR` and the server addresses; the backend runs on that folder (with `scripts/dev.py`, which overrides `ALERTE_DATA_DIR`, pass `--data-dir <the same absolute path>`) | Section 1.5 | manual |
| 3 | Embeddings server up | `curl <ALERTE_EMBED_BASE_URL>/models` | manual |
| 4 | Workspace created from the command line, owner token saved; if you rotate owner tokens, do it NOW (an owner token is always a root: revoking it does not affect other owner tokens, but revoking any token invalidates the tokens it created) | Sections 2.2 and 2.4 | manual |
| 5 | Knowledge bases built **and published**, vectors `n/n` | Sections 4.7 to 4.10; `kb-list` shows state `ready` | automatic (publish refuses incomplete vectors) |
| 6 | Agents with a model name (if a profile is used), tools, limits and knowledge access | Section 7 | blocking `agent.*` |
| 7 | Institutions, action catalogue, mandates **validated with a real source**, registry reviewed | Sections 5 to 6 | warnings `institution.no_mandates`, `registry.not_reviewed` |
| 8 | Generation server up (real-model mode); each model profile tested | Section 7.5: **Test connection** (real request) | automatic |
| 9 | Scenario imported and linted | Section 8.4 | blocking `scenario.*`, `inject.*` |
| 10 | Exercise created with the right mode and a budget that does not block (type **450** for the full Rising Waters exercise: the estimate of 456 then gives only the warning `budget.high`; it blocks above 1.5 × the cap; the seed script defaults to `--max-calls 330`, pass `--max-calls 450` to match) | Section 10.2 and 10.3 | blocking `budget.exceeds` |
| 11 | Seats saved; human seats named | Section 10.4 | blocking `seat.*` |
| 12 | Last chance to revoke tokens you no longer need: seat links (created in 10.4), observer tokens and QR codes created BEFORE this point die with a revoked parent, so revoke first and recreate the links afterwards | Section 2.4 | manual (a revoked parent invalidates its children; a child never outlives its parent: an owner token issued with `--expires-in-hours` also limits every link it creates) |
| 13 | **Re-check**: no blocking item; read the warnings | Section 10.5 | automatic |
| 14 | No other exercise currently running (limit `ALERTE_MAX_CONCURRENT_EXERCISES`; an `interrupted` exercise is not counted until it is resumed, but resume it or stop it before recording) | `/room` picker | blocking `exercise.capacity_reached` at launch |
| 15 | **Mark as ready**, then **Launch** while signed in as owner | Sections 10.5 to 10.7 | automatic |

The configuration is frozen at launch: validate mandates and review the registry **before** it. There is no command-line pre-flight for an exercise; the available controls are `GET /api/v1/ready` (services), `GET /api/v1/exercises/<id>/readiness` (exercise), `GET /api/v1/knowledge-bases/<id>/status` (base) and `POST /api/v1/model-profiles/<id>/test` (profile). The profile test and the exercise readiness (in real-model mode) send a real request to the model server.


## 11. Watching the simulation

### 11.1 Where to look

| Page | Route | Who | Content |
|---|---|---|---|
| **Simulation Room** list | `/room` | owner, facilitator | The started exercises. |
| **Simulation Room** | `/room/<exerciseId>` | owner, facilitator | The live room with the controls. |
| Player view | `/play#t=<seat token>` | human player | One seat (Section 11.7). |
| Observer view | `/watch#t=<observer token>` | observer | Read-only room; no signals. |
| Presentation mode | `/present/<exerciseId>` | owner, facilitator | Full-screen story. |
| Public warning | `/alerte` | anyone with the link | A resident's phone (Section 11.9). |
| **Audit & replay** | `/audit/<exerciseId>` | owner, facilitator, auditor | Section 13. |

The buttons of the room depend on the role detected in the browser; the server enforces the real permissions. Use an owner or facilitator token.

### 11.2 The room

**Method A: Web Interface**

1. Launch the exercise (Section 10.6), or open **Simulation Room** in the menu and click the exercise.
2. Header: code and title, state badge, connection badge (**Connecting…**, **Live**, **Reconnecting…**, **Ended**, **Stream error**), the links **Audit & replay**, **Presentation mode** and **Public warning**, the clock **Simulated time**, and the counter **Budget** `used/cap model calls` (the bar turns red above 85 %).
3. Below: the **Exercise flow** player ("Live: every action appears here as it happens"; **Replay the exercise from the start** walks through the story), four counters (**Decisions** with `verified` and `refused`, **Messages exchanged**, **Gap signals**, **Events**), then three columns: **Events** (timeline with recipients and the badges `surprise` and `Fault:`), **Seats** (one card per seat) and, on the right, the **Coordination board** and **Emerging gaps (signals)**.

Expected result on a running real-model exercise: the clock advances, the seat cards fill with decisions, the budget counter grows. Scripted exercises show the banner **NO AI** and an empty board.
Verification: the connection badge reads **Live**; reloading the page restores the same state from the journal.

**Method B: HTTP API / script only**

No script. With an owner, facilitator or auditor token:

```bash
curl -H "Authorization: Bearer $OWNER_TOKEN" "http://localhost:8000/api/v1/exercises/<exercise-id>/ledger?limit=500"
```

Run it from any directory; it only reads. Other read routes under `/api/v1`: `/exercises/<id>/decisions`, `/exercises/<id>/board`, `/exercises/<id>/inbox?seat=<code>`, `/exercises/<id>/snapshot`, `/exercises/<id>/public-alerts`. The room shows only what the journal contains.

### 11.3 Commands

**Web Interface Only.** Row of buttons under the header; a button is disabled when its command is not valid in the current state.

| Button | Valid states | Effect |
|---|---|---|
| **Pause** | running | Pauses between two steps. |
| **Resume** | paused, interrupted | Continues. After a budget pause, the field **Extend budget by** appears next to it. |
| **Step** | paused; running only in `Manual` pace (otherwise the tooltip says "Step is only available in manual pace.") | Plays one step. |
| Pace selector | running | Changes the pace. |
| **Surprise** | running, paused | Dialog **Surprise**: **Title**, **Text**, **Recipients** (seat checkboxes), button **Send surprise**. Inserts an ad hoc event "marked as such in the ledger"; toast **Surprise sent**. The fault mode of a surprise can only be set through the API. |
| **Stop** | running, paused | "Stop the exercise? It ends cleanly and the final gap detection runs." |

Click a seat code on a card: dialog **Seat {seat}** with its **Decisions**, its **Private inbox** and **Control of the seat** (**Give to AI agent**, **Give to human** with a human name). The switch applies between two activations and is recorded in the journal; toast **Seat control changed**.

### 11.4 Messages and the coordination board

Panel **Coordination board**: one line per message with type badge, `from -> to`, round, an optional reply status (`accepted`, `refused`, `not_our_role`) and the text. Filters: **Message types** (five checkboxes) and **Round**. When empty: "No message."

| Type | Use |
|---|---|
| `INFO` | Passing on facts the other seat needs for its own mandate. |
| `REQUEST` | Asking another seat for information, an action or a decision. Round 1 only; can be answered with a reply status. |
| `DECISION` | Announcing a decision. |
| `OBJECTION` | Objecting to a claim. |
| `GAP_FLAG` | Flagging a gap noticed by the agent (it becomes an agent hypothesis, Section 12.1). |

Messages are claims of agents, not facts: a message is not a decision and not a legal basis. In scripted mode the board stays empty.

Rules enforced by the server, not left to the model:

| Rule | Behaviour |
|---|---|
| Rounds per event | 3. |
| Delivery | A message posted in round n reaches the recipient in round n+1; the recipient is activated then, even if the event was not addressed to it. |
| Last round | In round 3 nothing can be posted: the seat can only search and decide. |
| Requests | Refused from round 2 (`request_too_late`). Answers and information messages are still accepted in round 2. |
| Messages per activation | 2 at most (the third is refused as `post_limit`). |
| Duplicates | A second message of the same type to the same seat in the same activation is refused. |
| Recipient | One seat code from the seat directory given to the model. No broadcast; not to yourself. |
| Reply first | If the private inbox holds an unanswered `REQUEST` (and the round is not the last), the first step of the activation is reserved for the answer (`accepted`, `refused` or `not_our_role`), written by the model. |
| Steps | 4 per activation by default; the last step can only be `decide`. Searches: 3. Adviser calls: 2. |
| Repeated search | The same search text returns the same results, is flagged `duplicate_query` and closes the search tool for the rest of the activation. |
| Invalid output | Sent back once; still invalid: the decision is `not_recorded`. Each retry costs a model call. |
| Citation failure | One correction call is allowed. |
| Server-side check | A rejected message is logged as an `ERROR` of component `coord.routing` and dropped. |

### 11.5 Decisions and the decision trace

**Web Interface Only.** Each card of **Seats** shows who plays the seat (`AI agent`, `Human · name`, `Scripted`), its last decision (badges, action, up to two citations with their check result and quote) and the button **Decision trace**. Decision fields: **outcome** (`Acts`, `Declines`, `Refers`, `No legal basis found`), **confidence** (`low`, `medium`, `high`), **evidence level** (`documented`, `inferred`, `assumed`), the action text, a public rationale of 280 characters at most, the options considered and the gap flags raised.

**Decision trace** (dialog "Decision trace — seat {seat}"): "Verifiable acts only: what the seat searched, what the model was called with, how each citation was checked, and what was recorded. No private reasoning is shown." Sections: **Recorded decision**, **Searches and chunk scores**, **Tool calls** (`search_kb`, `post`, `decide`, `ask_legal`, `evidence_guard`), **Model calls** (provider, model, tokens, milliseconds, "valid output" / "invalid output", "retried", fingerprints), **Citation checks**, **Errors**. For facilitator and auditor, **Show prompt and response** loads the raw prompt and answer and checks that they are "intact" ("altered" or "not kept" otherwise).

**What "Verified" means.** The badge **Verified** means one thing: every citation of the decision was found word for word in a passage that the seat was allowed to read and had retrieved. The checker verifies for each citation that:

1. the passage exists, is inside the scope granted to the seat and was among the passages retrieved in this activation;
2. the article quoted matches the article of the passage ("none", "null", "n/a" or empty mean no article);
3. the quote has at least 20 characters after normalisation, at least half of them letters, and is contained in the passage text;
4. the document version has not been replaced.

**It does not check relevance.** A sentence copied correctly from the wrong passage is "Verified"; the interface says so ("Quotation found word for word (its relevance is not checked)"). Do not present "Verified" as "legally correct".

A decision "No legal basis found" has no citation to fail: it is recorded and the card shows **Verified**, **No legal basis found** and **No citation**. Read the outcome, not the badge alone.

| Status | Badge | Meaning |
|---|---|---|
| `recorded` | **Verified** | Valid decision; all its citations passed, or it has none. |
| `not_verified` | **Not verified** | A citation still fails after the single correction. The decision is kept and flagged (signal `UNSUPPORTED_DECISION`). |
| `not_recorded` | **Not recorded** | The model output was invalid twice: nothing is recorded. |
| author `fallback` | **Fallback (no model)** | The model was unavailable or the step limit was reached: a neutral decision `refer`, confidence low, evidence `assumed`. It says nothing about the institution. |

**Evidence guard.** An agent may declare `documented`; the server lowers it to `assumed` if no citation was verified, and to `inferred` if the decision is `act` and the seat has no validated mandate. The change is recorded in the trace as a tool call `evidence_guard`. The decision itself is neither refused nor rewritten.

### 11.6 Signals

Panel **Emerging gaps (signals)**: "Automatic signals, not findings: they become gaps only after analysis and human review." Visible to facilitators and auditors only. A signal is produced by deterministic rules in the code, with no AI, when an event is closed. Signals of a scripted exercise carry the tag **NO AI**.

| Signal (label) | Rule | Raised when |
|---|---|---|
| `ORPHAN_REQUEST` (Orphan request) | `R-ORPHAN` | A request was sent and nobody accepted it. |
| `NO_OWNER` (Nobody owns it) | `R-NOTOURROLE` | Every recipient of a request answered `not_our_role`. |
| `CLAIM_OVERLAP` (Overlapping claims) | `R-OVERLAP` | Two or more seats `act` on the same action code with no lead. |
| `CONFLICTING_DECISIONS` (Conflicting decisions) | `R-CONFLICT` | One seat `act`s and another `decline`s on the same action. |
| `MISSING_BASIS` (Missing legal basis) | `R-NOBASIS` | A seat's latest decision is `no_legal_basis_found`. |
| `UNSUPPORTED_DECISION` (Unsupported decision) | `R-CITEFAIL` | A seat's latest decision is `not_verified`. A quality indicator; it never becomes a gap. |
| `NO_RESPONSE` (No response) | `R-SILENT` | A recipient seat has no decision at all. |
| `AGENT_HYPOTHESIS` (Agent hypothesis) | `R-AIFLAG` | An agent raised a gap flag: a hypothesis of the model, never a finding. |

Fallback decisions are ignored by these rules. Each signal has a link **open gap** once a detection has run (Section 12).

### 11.7 Human seat and observer

**Web Interface Only.** **Human seat.** Set **Played by** = `Human` and a **Human name** in the seats (Section 10.4), save, and click **Seat link**. The player opens the personal link `/play#t=<seat token>`. The page shows the role card, the knowledge bases of the seat and the current event, and offers **Search your knowledge bases**, **Ask the legal adviser** (counted against the limit), **Stage message** and **Submit decision**. The decision follows the rules of an AI agent: cite an exact quote of a retrieved passage (**Cite this excerpt** fills the citation) or choose "No legal basis found". During the exercise, a seat can be handed to a human or back to the agent from the room (Section 11.3), or from the presentation mode with `Q` (audience QR code; the interface must be opened through the IP address of the machine, not `localhost`). Takeover after the deadline is described in Section 10.4.

**Observer.** An owner creates a token with the role `observer` on `/settings/tokens` (**Access tokens**, **Create a token**: **Role**, **Exercise** (**required** for an observer: the token is bound to that one exercise), **Label**, **Expires in (hours)**; the token is shown once). The interface does not build the link: you type `/watch#t=<observer token>` after the address of the application. The observer sees a read-only room without signals ("Read-only") of that one exercise, in a public projection: the title and body of injects, free-text justifications, scenarios, mandates and unconfirmed gaps are not shown. Revoking the token that created this observer token (for example an owner token you rotate) also invalidates it: create it last.

### 11.8 The technical-errors banner

When the journal receives `ERROR` events, a red block "{n} technical error(s) (details)" appears under the header; open it for the last three (component and message). It is not a crash of the application. Typical components: `agent_output` (the model returned an output that does not respect the format; the server sends it back once), `llm_provider` (the model server did not answer, simulated outage included; a fallback decision follows), `agents.runtime` and `agent_loop` (an activation ended `fallback` or `not_recorded`), `coord.routing` (a message was rejected and dropped), `budget` (cap reached, the exercise paused), `decision`, `search`, `legal_adviser`, `gap_engine`, `runner` (unknown action code removed, search unavailable, legal adviser invalid, gap detection failed, exercise engine stopped: state `interrupted`). The counter counts the errors received since the page was opened and keeps the last 50; the full list is in **Audit & replay**, filter type `ERROR`.

### 11.9 Presentation mode and public warning

**Web Interface Only.**

* **Presentation mode** (`/present/<exerciseId>`): full-screen story. Keys: Space or Right arrow next step, Left arrow previous step, `P` autoplay, `Q` audience QR code, `A` public warning, `F` full screen, Home or End title screen or debrief, Esc leave.
* **Public warning** (button in the room): creates a read-only link, limited to the exercise and valid 12 hours (`/alerte`), and shows a QR code that turns a phone into "a resident's phone". The page gives the verdict "Alert broadcast by {who}", "Silence: nobody warned the population" or "Waiting: no alert yet". A decision counts as a public alert if it is an `act` decision whose action code or text speaks of an alert, warning or evacuation; it is **Broadcast** if the decision is recorded and "Blocked (legal basis not verified)" otherwise. The message is rendered in CAP 1.2 with status `Exercise` and language `fr-FR` fixed in the code; its field contents come from the scenario and the decision, so in the language of the data. The warning delay is measured in simulated time. Relevance is not checked here either.

### 11.10 Reference values of the real-model exercise

On 28 Nov 2026, on the demonstration instance, the real-model exercise `EX-001` (scenario `CM-01`, 15 events, 9 seats, budget 450) used 234 model calls and about 1 099 s of model time, exchanged 35 messages between agents, raised 76 gap signals, retried 18 invalid model outputs (one decision stayed `Not recorded`) and triggered the evidence guard 12 times. These values were measured on the demonstration instance; they are not stored in a repository file. The quantised 14B model used there often answers "No legal basis found", and some citations are unrelated to the decision; say it in a demonstration.


---

## 12. Gaps and evidence

### 12.1 Signals, gaps, findings

* A **signal** is a deterministic observation made during the exercise (Section 11.6).
* A **gap** is a candidate institutional weakness, built after the exercise from four independent inputs: the registry of validated mandates, the demands and tags of the events, the signals, and the hypotheses raised by agents. The "expected" gaps written by a scenario author are never an input: they live in the evaluation file `lacunes-attendues.PRIVE.json`, which is not committed to the repository and is used only to evaluate the detection (Section 14.4).
* A **finding** exists only after a human has reviewed the gap: "Nothing here is final until a human has reviewed it."

Signals are hints, not findings; gaps are proposals until a human confirms them. Do not present a signal count as a number of gaps.

### 12.2 How gaps are detected

Detection runs after each event is closed (best effort, incremental) and once more at the end of the exercise (`completed` or `stopped`). It is idempotent: running it again creates no duplicate and leaves the human reviews untouched. It calls no model.

**Method A: Web Interface**

1. Open **Analysis > Gap analysis**, `/gaps`, and choose the **Exercise** at the top. The detail of a gap is at `/gaps/<gapId>`.
2. Expected result for a completed exercise: a list of gaps with code, category, severity and review status, and a counter bar (**Gaps**, **Awaiting review**, **By severity**).

**There is no button to relaunch the detection.** The empty page says "Run an exercise to completion, or relaunch detection", but the only triggers are the end of the exercise, the **What if…?** page (Section 14.5) and the HTTP API. If the page stays empty for an exercise that was stopped in another way, use the API below.

**Method B: HTTP API / script only**

`POST /api/v1/exercises/<id>/detect-gaps` (facilitator or owner token). The seed calls it after a scripted exercise (step 8). No `app.cli` command exists. From any directory (not yet run by the team on the real-model exercise):

```bash
curl -X POST -H "Authorization: Bearer $OWNER_TOKEN" "http://localhost:8000/api/v1/exercises/<exercise-id>/detect-gaps"
```

* Effect: creates or refreshes the gaps of the exercise; never touches reviews. Repeatable: yes.
* Expected result: a JSON summary; then `/gaps` lists the gaps of that exercise.

**Rules** (the table is generic; it contains no country or institution name):

| Code | Detects | Condition |
|---|---|---|
| G1 | Orphan responsibility | No validated mandate of kind `power` or `duty` for a demanded action. |
| G2 | Overlapping mandate | Two or more institutions hold the `power` with no `lead`. |
| G3 | Missing procedure | Holders exist but no specific procedure (and no deadline when `time_critical`). |
| G4 | Dependency on a missing piece | The mandate depends on an unresolved piece. |
| G5 | Conflict of objectives | Two conflicting duties triggered together. |
| G6 | Liability gap | No `liability` mandate while the event is tagged `harm_possible`. |
| G7 | Inclusion gap | No `inclusion` mandate while tagged `public_communication`. |
| G8 | AI oversight gap | No `human_oversight` mandate while tagged `ai_output_used_in_decision`. |
| G9 | Security gap | No `channel_protection` mandate while tagged `channel_abuse`. |
| G10 | Cross-border gap | No `international_agreement` mandate while tagged `foreign_actor`. |
| X0, X2, X4 | Agent hypothesis, agent-reported gap, operational observation | Built from agent hypotheses and signals (`NO_RESPONSE`). |

Severity runs from 1 (Low) to 3 (High: risk to life or rights), raised by tags such as `life_risk` and `rights_risk`. Each gap carries:

* an **evidence basis**: `documented` (rule, registry reviewed complete, and a negative search without counter-evidence), `observed` (a coordination signal), `inferred` (rule on an incomplete or proposed registry, or a signal alone), `hypothesis` (an agent alone). An absence is never `documented` if the registry of the institutions concerned is not `reviewed_complete`; a basis is never `observed` in scripted mode;
* a **confidence** (`high`, `medium`, `low`) and a **cause** (`institutional`, `documentary` when the corpus is incomplete, `artifact` when a relevant document was in reach but never retrieved, `undetermined`);
* a **fingerprint**, stable across runs, used by **Compare exercises**.

**Negative search.** For an absence, the engine searches the knowledge bases of the exercise (analyst scope, in each language of the bases, with standard queries such as the action label, "authority responsible for …" and "power and duty to …") and records what it found and the **corpus coverage** (share of expected documents present). The result has five states (`strong_hit`, `weak_hit`, `no_hit`, `inconclusive`, `unavailable`). The decision thresholds are not calibrated yet, so every negative search is `inconclusive` today; a strong hit is counter-evidence and caps the gap at `inferred`. The statement describes what was searched ("No relevant passage retrieved by the search (N documents …)" or "Inconclusive search …") and never says "does not exist": a lexical search can miss a synonym, which is why a human reviews the gap and the registry must be reviewed (Section 6.5). Gaps created before this change keep their stored text, but it is displayed as "recorded by an earlier engine version, not calibrated" (see doc 09, section 9.5).

### 12.3 The evidence chain

In the gap detail (`/gaps/<gapId>`), top to bottom: severity, **Confidence**, **Nature**, **Cause**, **Registry**, **Consequence**, **Action**; then:

* **Evidence chain**: the items that support the gap, with the role `supports`, `counter-evidence` or `context`. Item types: **Mandate**, **Text (page / article / excerpt)**, **Scenario event**, **Board message**, **Decision**, **Coordination signal**, **Negative search**. Links lead to the decision trace (**Open decision trace**), to the ledger (**Open in the ledger**) and to the registry (**Open the mandate registry**). An item raised by an agent is marked "from an agent". **Open the audit trail of the exercise** goes to Section 13.
* **Negative search and documentary coverage**: **Corpus coverage**, **Queries**, **Expected documents missing**.
* **International references and precedents**: suggestions with **Accept**, **Reject**, **Associate**.
* **Improvement plan**: recommendations kept apart from findings ("they are a plan, not an observation"); **Add action** with **Owner** and **Due date**.

Verification: each link of the evidence chain opens the passage, the decision trace or the ledger entry it names.

### 12.4 Human review

**Method A: Web Interface**

1. In the gap detail, section **Human review**.
2. Choose **Decision**: `Confirm`, `Dispute`, `Reject`, `Comment only` or `Reopen`. Choose **Does the gap reflect reality?**: `Real`, `Partially real`, `Not real` (it feeds metric T4, Section 14.4). Fill **Reason** (required to dispute or reject: "A reason is required to dispute or reject.").
3. Click **Record review**. Toast **Review recorded**.

Allowed transitions: `Confirm` from proposed or disputed; `Dispute` from proposed or confirmed; `Reject` from proposed or disputed; `Reopen` from rejected. Statuses: `proposed`, `confirmed`, `disputed`, `rejected`. The review history is listed under **Review history** ("Not reviewed yet." when empty). Roles: facilitator and owner.

**Method B: HTTP API / script only**: `POST /api/v1/gaps/{id}/reviews`. No script.

### 12.5 Filters and comparison

**Web Interface Only.**

* **Filters** of the list: code, category, severity, review status, evidence basis, origin, and the box **Include gaps from superseded detections**.
* **Compare exercises** (button on `/gaps`): choose **Exercise A** and **Exercise B**; the page lists gaps **New**, **Persistent** and **Resolved** by fingerprint, with "severity changed" and "status changed" ("for example before and after adding a text to the corpus").


---

## 13. Audit trail and replay

The ledger is the append-only journal of an exercise. Each event hash covers the previous hash and the canonical content (SHA-256); the first link depends on the exercise id, and the hash of the launch snapshot is the first event. Anchors (chain heads) are written at each round close and at the end; when the instance has a signing key they are signed with Ed25519.

The page says it honestly: "The ledger is tamper-evident, not tamper-proof." An administrator who controls the database, the anchor files and the signing key could rewrite it; to guard against this, export the head outside the server.

### 13.1 Verify the ledger

**Method A: Web Interface**

1. Open **Analysis > Audit & replay**, `/audit`, choose the exercise (or follow **Audit & replay** from the room): page `/audit/<exerciseId>`.
2. Section **Integrity of the ledger**: click **Verify the ledger**.

Expected result: the badge "Ledger intact ({n} entries checked)", the **Chain head**, and, when the instance has a signing key, "{n} valid Ed25519-signed anchor(s)" with the key id and the link **public key**. On failure: "First altered entry: #{n}", "Ledger NOT intact", "head does not match anchor" or "truncated after the last anchor", with the reason.
Verification: the same card shows the **Replay digest** (a fingerprint of the stable projection of all events) and the **Anchors**.

Verification on a real-model exercise of the demonstration instance is not yet run by the team.

**Method B: HTTP API / script only**

With an owner, facilitator or auditor token, under `/api/v1`: `GET /exercises/<id>/ledger/verify`, `GET /exercises/<id>/anchors`, `GET /exercises/<id>/replay-digest`. The public key of the instance is public: `GET /api/v1/ledger/public-key` (no token). The signed message is `ALERTE-ANCHOR-v1|<exercise_id>|<seq>|<hash>`, the signature is base64. No standalone verifier script exists in the repository.

```bash
curl -H "Authorization: Bearer $OWNER_TOKEN" "http://localhost:8000/api/v1/exercises/<exercise-id>/ledger/verify"
```

Read-only; run from any directory; expected result: JSON with `ok` true on an untouched ledger.

### 13.2 Timeline and export

1. Section **Timeline**: every event with number, type, actor, simulated time and visibility; filters **Type**, **Seat**, **Contains text**. Rows of type `DECISION` open the decision trace. Filter type `ERROR` lists the technical errors of Section 11.8.
2. Click **Export JSONL**: downloads `ledger-<exercise code>.jsonl` with the hashes (API: `GET /api/v1/exercises/<id>/ledger/export`).

### 13.3 Replay

**Web Interface Only.** Section **Replay**: the slider "Position in the ledger: {seq} of {max}" rebuilds the state at that point (decisions of the seats, board) **without calling any model**; it only reads the stored events.

Three different things are called "replay" in the product: this page (state rebuilt from the stored journal), **Replay the exercise from the start** in the room (a story player), and the **Cassette replay** execution mode (Section 10.2). The first two never call a model. Replay on a real-model exercise of the demonstration instance is not yet run by the team.

### 13.4 Demonstrating that tampering is detected

**Command Line Only.** `backend/scripts/ledger_tamper_demo.py` (not yet run by the team). It copies the SQLite database to a temporary folder, modifies one ledger entry **of the copy** (the first `DECISION`, or the entry given by `--seq`), starts an application instance on the copy and prints the verification of the copy (expected `ok` false, first altered entry) then the verification of the original (expected `ok` true).

* Run from `alerte-platform/backend`, virtual environment active. Stop the backend first as a precaution: the script opens the original database to copy it.
* The token is read from the environment variable `ALERTE_TOKEN` (owner or auditor token), never from an argument.
* `--data-dir` is the data folder of the workspace (the one that contains `db/alerte.sqlite`); `--exercise` is the exercise id (the identifier in the URL `/audit/<exerciseId>`).

```bash
read -rs ALERTE_TOKEN; export ALERTE_TOKEN
python scripts/ledger_tamper_demo.py --data-dir <data-dir> --exercise <exercise-id>
```

```powershell
$env:ALERTE_TOKEN = Read-Host "Owner or auditor token" -MaskInput
python scripts/ledger_tamper_demo.py --data-dir <data-dir> --exercise <exercise-id>
```

* Effect: creates a temporary folder `alerte-tamper-*` in the system temporary directory. Never writes to the original database. Repeatable: yes (each run makes a new copy).
* Expected output: `tampered copy: <path> (entry no. N modified)`, then a `COPY    :` line with `ok` false and an `ORIGINAL:` line with `ok` true.
* Add `--seq <n>` to alter a chosen entry.

### 13.5 Draft provision and verification of a sealed document

**Web Interface Only.** The button **Draft a provision** in a gap detail (section **Draft provision (AI)**) asks the model to draft an article that closes the gap from the texts of the corpus ("Drafting (about 30 s)…"). Every citation is checked word for word ("Citations verified", or "{n} citation(s) removed: could not be verified", or "No verifiable citation: needs rework"); the document is anchored in the ledger and printed with a QR code (**Verifiable document**, **Print / PDF**). The document is labelled "Proposal — not an official text" and must be reviewed by lawyers. It calls the model: the generation server must be reachable.

Anyone who holds the printed document can open `/verify/<sha256>` (no token; page **Document verification**) and read "Authentic and intact document" or "Warning: this document no longer matches the ledger", with three checks: the text has not been modified, the exercise ledger is intact, the document is tied to the right ledger state. The API is `POST /api/v1/gaps/{id}/reform-drafts` and `GET /api/v1/verify/reform/{sha256}`. This function is not yet run by the team.


---

## 14. Reports, evaluation and exports

### 14.1 Generate, publish and export a report

**Method A: Web Interface**

1. Open **Analysis > Reports**, `/reports` (page **Report Center**).
2. In **Generate a report** choose an exercise (one that has started) and click **Generate**. The progress bar "Generating report" runs; toast "Report generated"; the report is listed.
3. Click the report. The table **Versions** lists `v1` with status `draft` and the ledger head at generation. Click **Open** to see the **Structured content (JSON)**.
4. Click **Publish (lock)** to lock the version. A published version is immutable (HTTP 409 `report.immutable`).
5. Download with **Download PDF**, **Download MD**, **Download JSON**, **Download CSV**, **Download XLSX**. The files are named `report-v<n>.<ext>`.

Expected result: five files for one version. Each report states the ledger head and the verification result at generation, the snapshot hash and the content hash, and, when the exercise was not played by a model, a banner `NO AI` (scripted) or `REPLAY` (cassette).
Verification: the line under the version shows the ledger head, the content hash and the size of each export.

Facts to know:

* **Language.** The generated content (headings, labels, exports) is in English, whatever the interface language. Reports generated and published before the translation stay in French, because a published version is immutable. The two `origin` labels of the report list stay in French by design: `analyse antérieure` (imported prior report) and `généré par l'exercice` (generated report). The text of the findings quotes the scenario and corpus data in their own language.
* **Versions.** From the interface, **Generate** creates a new report at version 1 each time. A further version of the same report needs the API (`POST /api/v1/exercises/<id>/reports` with a `report_id`); the section **Compare two versions** appears from two versions. Editing the content of a draft is API only (`PUT /api/v1/report-versions/<id>/content`).
* **PDF.** WeasyPrint renders the PDF when it and its system libraries are present; otherwise a plain fallback renderer is used (Helvetica, text only, Latin characters, no formatted tables). The other four formats do not depend on it.
* **Confidentiality** (`internal` by default, `restricted` or `public`) is set when the report is created and cannot change afterwards (`report.confidentiality_fixed`). The interface button **Generate** creates an `internal` report; a `public` one needs the API: `POST /api/v1/exercises/<id>/reports` with `{"confidentiality": "public"}`.
* **Public reports show confirmed findings only** (verification level: `app/reports/public.py` read and its automated tests; not replayed on a real exercise). The projection is applied when the report is read and rendered, also to older versions: the lists of hypotheses, rejected and disputed gaps are emptied and their counts, the decision and citation totals of the summary are blanked; the scorecard grade, the metrics T2, T3, T4 and T5, model names and free text show "withheld in a public report". The metrics T1 and T6 keep only their value, pass/fail and threshold (T1 also the number of questions of the question set); no count of gaps, decisions or citations remains in the summary or in these metrics (the findings count and severity split of the confirmed findings, the totals of the public decision timeline and the ledger event count stay: they are public data). Model names become an empty list. The decision timeline keeps its structure and the public decisions (as the public ledger view does). Exports saved with an older public marker are regenerated on the next download.
* **T3 never appears in a report**: reports are always produced without the evaluation operator capability, so T3 reads "restricted to the evaluation operator" in an internal report and "withheld in a public report" in a public one.
* Reports on a real-model exercise of the demonstration instance are not yet run by the team.

**Method B: HTTP API / script only**

No script. Generation `POST /api/v1/exercises/<id>/reports` (returns a job), publication `POST /api/v1/report-versions/<id>/publish`, export `GET /api/v1/report-versions/<id>/artifacts/<md|pdf|json|csv|xlsx>`.

### 14.2 Import a prior report

**Web Interface Only.** On `/reports`, section **Import a prior report**: choose **Report file** (PDF, DOCX or Markdown), set **Confidentiality** if needed, click **Import**. The original file is kept as is, labelled "Prior analysis" ("Prior analysis — imported from an earlier report. It is never mixed with the gaps generated by exercises."); **Download original** returns it. Next to it, **Extracted findings**: fill **Finding title** and **Text**, click **Add finding**; findings can later be linked to gaps of an exercise. HTTP API: `POST /api/v1/reports/import`.

### 14.3 Exports of other objects

* Ledger: **Export JSONL** (Section 13.2).
* Scenario: **Export YAML** (Section 8.5).
* Knowledge base: the **Export** tab of the base (Section 4).

### 14.4 Evaluation and scorecard

**Analysis > Evaluation**, `/evaluation` ("Evaluation & scorecard"): choose an exercise that has started.

1. Section **Metrics T1 to T6**: each row has the **Target**, the **Value**, a **Source / detail** and a button **Compute** (**Recompute** afterwards). A metric that cannot be computed shows "not computed", never zero. Some metrics need parameters (**Parameters for some metrics**): **T1: knowledge base tested**, **T3: scenario (sealed fixtures)**, **T5: cloned exercise ids (comma-separated)**.
2. Targets in the code:

| Metric | Target |
|---|---|
| T1 retrieval | at least 80 % (right document and right article in the top 5), on at least 40 questions |
| T2 citations | at least 95 % of citations verified |
| T3 expected gaps | at least 80 % of the expected gaps found |
| T4 not invented | at least 85 % of reviewed gaps real or partially real |
| T5 stability | at least 80 % of the fingerprints found in at least 2/3 of the cloned exercises |
| T6 time and calls | under 20 minutes and under 200 model calls (at most 199) |

3. Section **Scorecard (13 dimensions)**: criteria answered `Yes`, `Partial`, `No` or `Not assessed`; a dimension with no assessed criterion is "not assessed", not a score of 0. The button **AI assessment** asks the model to propose answers with cited evidence; they stay "AI — to review" until a human clicks **Validate {n} answer(s)** with a name ("AI — validated by {who}"). The AI judge reads the facts of the exercise, never the gaps; an answer without evidence stays "not assessed".

Expected result: T2 and T6 are computed from the journal of the exercise; T4 needs reviewed gaps (Section 12.4); T1 and T3 need questions and sealed fixtures that only the API creates (`POST /api/v1/evaluation/kbs/{id}/questions`, or the CSV import `POST /api/v1/evaluation/kbs/{id}/questions/import` with columns `question` and `expected_doc_code`; and `POST /api/v1/evaluation/fixtures`, which requires the evaluation operator capability: an `owner` token **plus** the header `X-Alerte-Eval-Operator: <key>` where the SHA-256 of `<key>` equals `ALERTE_EVAL_OPERATOR_KEY_SHA256` in `backend/.env`; without that variable nobody can seal fixtures; the interface never sends the header). For anyone who is not the operator, T3 is shown as "restricted" (status only: no value, no numerator, no expected key), fixtures list only their id, scenario, seal date and seal validity, and sealing answers a uniform 403. The T1 result does not say whether the dense (vector) signal was active: run the search test of Section 4.11 first, because a lexical-only T1 can pass or fail silently; T5 needs at least three cloned exercises (**Clone & re-run**, Section 10.3). The evaluation and the scorecard are not yet run by the team on a real exercise. On the real-model exercise of 28 Nov 2026 the T6 criterion on calls is not met: 234 calls against a limit of 199 (measured on the demonstration instance; not stored in a repository file).
**Method B: HTTP API / script only**: `POST /api/v1/evaluation/exercises/{id}/run`, `GET`/`PUT /api/v1/scorecard/exercises/{id}`, `POST /api/v1/scorecard/exercises/{id}/assess`. No script.

### 14.5 What if…? (reform test)

**Analysis > What if…? (reform)**, `/what-if` ("What if…? Test a reform", "Legislative lab"). It proposes a mandate that does not exist and shows which gaps disappear, persist or appear. **Web Interface Only**; not yet run by the team.

1. Choose the **Reference exercise**. It must be `completed`; otherwise the page says "No completed exercise — Play an exercise to the end first."
2. Use a suggestion ("Nobody for “{action}”: propose a mandate") or click **Add a mandate** and fill **Institution**, **Action**, **Mandate type**, **With a deadline**, **Proposed text**. At least one complete mandate is required.
3. Click **Simulate the reform**. The page clones the reference exercise twice **in scripted mode (no AI)**, plays the two runs one after the other (180 s timeout each), runs the gap detection and compares. Stages: "Reference replayed without reform", "Same scenario replayed with the reform", "Gap comparison".
4. Read **Result**: "gaps without reform", "with reform", **Resolved**, **Persistent**, **New**, and the verdict "The reform resolves {n} gap(s).", "The reform does not change the detected gaps." or "Warning: the reform creates {n} new gap(s).". Links: **Replay “with reform” in presentation mode**, **Open the room of the reform exercise**, **See in gap analysis**.

Effects: two new exercises and their journals are created at each simulation. The real registry is never modified: the reform exists only in the settings of the "with reform" exercise, marked as an assumed hypothesis. Both runs are scripted, so the result shows what the rules do with the registry and the scenario, not what a model would do ("Scripted simulation (no AI)"). The counterfactual test of the demonstration is the mandate `CM-L15` (Section 6.4).

### 14.6 Calibration of the negative search (D2)

**What it is.** When a gap says "nothing in the corpus gives this institution that duty" (an absence), the engine runs a **negative search** in the knowledge bases of the exercise and classifies what it finds. The decision thresholds (term coverage and rank, two levels: strong and weak) are **calibrated** on reference cases. A calibration is a profile `{strong_coverage, strong_rank, weak_coverage, weak_rank, source}` held by the code constant `CALIBRATION` in `backend/app/gaps/constants.py`, or injected by the application as `negative_calibration`. Exercise settings cannot supply it. Calibration influences only absence-type gaps (rules that use the negative search); the other gaps and the retrieval itself are unchanged.

**Current status (4 December 2026, from the code and `docs/validation/`):**

| Element | Status | Evidence |
|---|---|---|
| Calibration profile | **ABSENT**: `CALIBRATION = None` | `backend/app/gaps/constants.py` |
| Threshold calibration (D2-cal) | **BLOCKED**: 2 positive cases only; the founding document was not retrieved in the top 5; no multilingual label decision | [negative-search-calibration-2026-12-03.md](validation/negative-search-calibration-2026-12-03.md) |
| Measurement tool (D2-mes) | run once on a copy of the data (self-reported, 2026-12-03) | same report, section 6 |
| Verification on the real engine (D2-ver) | **NOT TESTED** | same report |
| Rules and verdicts (mechanics) | automated tests with a **synthetic** profile: this is not a calibration | `backend/tests/gaps/` |
| T2, P2, P3 | **NOT TESTED** | [etat-t2-p2-p3-d2-2026-12-04.md](validation/etat-t2-p2-p3-d2-2026-12-04.md) |

**What happens without calibration (today).** The negative search still runs and is stored, but its verdict is always `inconclusive` (reason "decision thresholds not calibrated"). A gap that rests on an absence is never raised to `documented` through it; it stays `inferred` with a note, and its confidence stays low or medium. Nothing is blocked: the gap list, the review and the reports work, and they say so. The verdicts, when a calibration exists, are `strong_hit` (a passage matches: counter-evidence, the absence is doubtful), `weak_hit` (possible passage: absence not documented), `no_hit` (nothing found **and** the corpus coverage is complete), `inconclusive` and `unavailable` (no search possible: empty scope, all queries failed). Because `no_hit` also requires a complete expected-document coverage (`coverage = 1.0`) and the shipped base has no expected-document list, `no_hit` is out of reach even with a calibration, until that list exists.

**Check whether a calibration is available.** There is no flag and no button. Open a gap that rests on an absence (**Gap analysis**, detail, section negative searches): the line "Reasons: decision thresholds not calibrated" mean none is active (the API's `measures` also carry `calibrated: false`, which the page does not display). Or read the constant, from `alerte-platform/backend/`: `grep -n "^CALIBRATION" app/gaps/constants.py`.

**Measurement procedure (read-only; the only one that exists).** It measures candidate thresholds on a COPY of your data and writes a report; it never sets `CALIBRATION` and never changes a threshold.

```bash
cd alerte-platform/backend
source .venv/bin/activate
# The tool does NOT read backend/.env (only the process environment): export the embeddings settings in THIS shell, otherwise there is no
# dense signal and the answer is always BLOCKED. The key is read without echo.
export ALERTE_EMBED_BASE_URL=<same value as in backend/.env> ALERTE_EMBED_MODEL=<same value as in backend/.env>
read -rs ALERTE_EMBED_API_KEY; export ALERTE_EMBED_API_KEY      # only if your embeddings server needs a key
OUT="$HOME/alerte-negative-search"; mkdir -p "$OUT"             # outside the repository: the report contains workspace data
python scripts/measure_negative_search.py --data-dir <your ALERTE_DATA_DIR> --workspace <workspace-id> --out "$OUT/report.json" --md "$OUT/report.md"
```

* Prerequisites: a built and published knowledge base with vectors; `<data-dir>/db/alerte.sqlite` present; validated mandates **with a real source** (these are the positive cases); the embeddings server reachable with the variables exported above (the docstring of the script says it loads `.env`; the code does not: this is a defect of the script, to be corrected separately; without a dense signal the tool answers `BLOCKED`). `--workspace` is required when several workspaces exist.
* **Pass `--data-dir` explicitly**: its default is `backend/data`, not `ALERTE_DATA_DIR`, so it can measure another database than the one you use.
* Output: Markdown on stdout, plus the two files you name. `summary.calibration_status` is `BLOCKED` (fewer than 30 positive cases, fewer than 10 distinct actions, or no dense signal) or `EVALUABLE`. `EVALUABLE` is not a calibration.
* To calibrate for real you need at least 30 independent mandates on at least 10 actions, a decision on multilingual labels and synonyms, and an expected-document list per base; then a human reviews the report, fills `CALIBRATION` with a mandatory `source` pointing to the report, and raises `NEG_VERSION`. This is a code change, not a configuration: do not edit thresholds to make a measure pass. Verification level of this paragraph: tool arguments and report read; the tool was not run for this edit.

---

## 15. Reset and repeat

ALERTE has no command, button or script that deletes a workspace, a knowledge base, a launched exercise or the ledger. Resetting therefore means working in something new while the old state stays intact. Three facts explain this.

1. The audit ledger is append-only. The code exposes an append operation and a verification, and no update or delete. Database triggers also forbid `UPDATE` and `DELETE` on reviewed gaps and on published report versions.
2. Documents and operations share one SQLite file (`db/alerte.sqlite`). Removing "only the test exercises" would mean deleting rows across about thirty linked tables.
3. A purge tool would be a tampering tool. It would contradict the sentence the audit page shows: "The ledger is tamper-evident, not tamper-proof."

Rules for every procedure of this section:

* Never delete the data folder, the database or the ledger. Never edit the SQLite file by hand, never disable a trigger, never work around the immutability of the journal.
* Stop everything that writes to the database first: the backend, any `knowledge build`, any seed script.
* This guide does not run any of these procedures for you. Try each one once on a throwaway data folder before you apply it to the demonstration data.
* On the demonstration instance, archive the data folder outside the repository before any reset (Section 16.8). The data of the instance are the only trace of the real-model run of 28 November 2026.

### 15.1 Which procedure to use

| Goal | Procedure |
|---|---|
| A clean workspace, no file operation, bases not needed again | 15.3 New workspace |
| A clean slate that needs knowledge bases | 15.4 New data folder |
| A full reset that keeps the signing key and the source PDFs, reversible | 15.5 Reversible reset by renaming the data folder |
| A new exercise on the existing demonstration data | no reset: Section 9 (step 7 only), Section 16.7 and Section 17.1, step 6 |

### 15.2 Where the data live, and the working-directory trap

All paths are relative to `ALERTE_DATA_DIR` (default `./data`).

| Path | Content | Secret |
|---|---|---|
| `db/alerte.sqlite`, `db/alerte.sqlite-wal`, `db/alerte.sqlite-shm` | the whole database; `-wal` and `-shm` are SQLite's write-ahead files and belong to it | no |
| `blobs/` | content-addressed files: model prompts and responses, rendered files | may hold exercise content |
| `blobs/knowledge_sources/<CODE>/` | the source PDFs of a base (`CM`, `AE`, `GL`); `blobs/knowledge_sources/organizations/<CODE>/` for `ITU` | no (rights vary) |
| `vector/` | vector index, rebuildable | no |
| `anchors/` | append-only ledger head anchors | no |
| `exports/` | exports | may hold exercise content |
| `keys/ledger-ed25519.pem` | private signing key of the ledger anchors, created once | yes |
| `migration_manifest_<CODE>.jsonl` | provenance manifest written by `build_kb_from_pdfs.py`, next to `db/` | no |

Two settings can move files out of the data folder: `ALERTE_DB_URL` (the database is then not in `db/`) and `ALERTE_SIGNING_KEY_PATH` (the key is then not in `keys/`). Renaming the folder does not reset what you think it resets when either is set.

**The trap.** The command line and the backend are separate processes. Both read `backend/.env` wherever they are started, but each resolves a relative `ALERTE_DATA_DIR` (default `./data`) from its **current directory**. Launched from `alerte-platform/` instead of `alerte-platform/backend/` (and without an absolute `ALERTE_DATA_DIR` in `.env`), a process opens another database: the folders `backend/data` and `alerte-platform/data` can both exist. A shell variable overrides `.env`. `scripts/dev.py` forces `ALERTE_DATA_DIR` to its `--data-dir` option (default `backend/data`) for the backend it starts. A mismatch shows as `cli.no_workspace`, or as an interface that does not show what the CLI just built.

Check what a shell resolves. Run it from `alerte-platform/backend/`, virtual environment active, in **every** shell you use (backend, CLI, scripts).

```bash
python -c "from app.core.config import get_settings as g; s=g(); print(s.resolved_data_dir); print(s.database_url); print(s.signing_key_path)"
```

```powershell
python -c "from app.core.config import get_settings as g; s=g(); print(s.resolved_data_dir); print(s.database_url); print(s.signing_key_path)"
```

Effect: none (reads settings only); replayable. Expected: the data folder you intend to use, a `sqlite:///…/db/alerte.sqlite` URL inside it, and `None` for the key path. Use an absolute path for `ALERTE_DATA_DIR` and set it identically everywhere.

### 15.3 New workspace (same data folder)

A workspace is an isolated container: countries, institutions, knowledge bases, mandates, agents, scenarios, exercises, reports. Two workspaces never see each other's data.

* Kept: everything, including the old workspace, its data and its tokens.
* Recreated: an empty workspace with a new owner token.
* Inaccessible: nothing.
* Shared: the data folder, the signing key and the source files in `blobs/knowledge_sources/`.
* Back: sign in with the old owner token (page `/access`, "Sign in with a token").

**Web Interface Only.** Possible only when no workspace exists yet, or when the backend was started with `ALERTE_BOOTSTRAP_ENABLED=true`. Open `/access`, fill "Workspace name" in the card "Create a workspace", click "Create workspace", copy the owner token, tick "I have copied and stored the owner token.", click "Continue to the workspace". If a workspace exists and bootstrap is off, the card shows "A workspace already exists. Creating another one requires the owner token." (`workspace.bootstrap_disabled`): use the command line.

**Command Line Only.** From `alerte-platform/backend/`, virtual environment active, same `ALERTE_DATA_DIR` as the backend:

```bash
python -m app.cli workspace create --name "ALERTE — Demonstration 2"
```

Effect: creates a workspace. Not replayable without creating another one. Expected: the workspace identifier and the owner token, "shown only once". Do not pipe this command to `tee`: the token would be written to a file. Verify:

```bash
python -m app.cli knowledge kb-list --workspace <workspace-id>
```

An empty list means the new workspace has no knowledge base.

Consequences:

* From the moment two workspaces exist, every workspace-scoped CLI command needs `--workspace <workspace-id>` (`cli.workspace_ambiguous`).
* `build_kb_from_pdfs.py` has no `--workspace` option. With two workspaces it stops at its first step with "workspace read failed". "New workspace" is therefore incompatible with that script. The bases of the new workspace are built with the individual commands, and the source PDFs already in `blobs/knowledge_sources/` are shared between workspaces (they are registered with `adopt`, not copied again):

```bash
python -m app.cli knowledge kb-create --code CM --name CM --kind national --scope-kind country --language fr --language en --workspace <workspace-id>
python -m app.cli knowledge adopt --country CM --manifest <data-folder>/migration_manifest_CM.jsonl --workspace <workspace-id>
python -m app.cli knowledge curate --country CM --curation ../knowledge_bases/curation/documents.curation.json --manifest <data-folder>/migration_manifest_CM.jsonl --workspace <workspace-id>
python -m app.cli knowledge build --country CM --steps process,embed,index,check --workspace <workspace-id>
python -m app.cli knowledge publish --country CM --note "v1" --workspace <workspace-id>
```

Each command writes to the database; `build` needs the embeddings server. When bases are needed, prefer 15.4.

* Mandates, agents and scenarios must be created again (Sections 5 to 8), or created by the seed script with the token of the new workspace (Section 9).

### 15.4 New data folder

Point `ALERTE_DATA_DIR` at an empty folder and restart. The old folder is not touched.

* Kept: the old folder and everything in it.
* Recreated: the database (all migrations up to the current head, `0005`, run at start), a **new** signing key, empty `blobs/`, `vector/`, `anchors/`, `exports/`; no workspace.
* Inaccessible while the new folder is in use: the old workspaces, tokens and exercises.
* Not carried over: the signing key and the source PDFs, unless you copy them (15.5, steps 3 and 4).
* Back: stop the backend, point `ALERTE_DATA_DIR` back at the old folder, restart.

Linux, from `alerte-platform/backend/`:

```bash
mkdir -p "$HOME/alerte-data-fresh"
export ALERTE_DATA_DIR="$HOME/alerte-data-fresh"      # set it in EVERY terminal: backend, CLI, scripts
python -m uvicorn app.main:app_factory --factory --port 8000
```

PowerShell, from `alerte-platform\backend\`:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\alerte-data-fresh" | Out-Null
$env:ALERTE_DATA_DIR = "$HOME\alerte-data-fresh"
.\.venv\Scripts\python -m uvicorn app.main:app_factory --factory --port 8000
```

Effect: creates the folder and, at start, the database. Replayable (use a new folder name each time). Expected: `curl http://localhost:8000/api/v1/health` returns `{"status":"ok"}`. Verify in a second terminal with the **same** `ALERTE_DATA_DIR`:

```bash
python -m app.cli knowledge kb-list
```

The command must be refused with "no workspace: create one (`workspace create --name …`)" (`cli.no_workspace`, exit code 2): the new database is empty. Create the workspace (15.3, command line), then rebuild the bases (Section 4). Use the same port as in the backend README, section 6. With `scripts/dev.py`, pass `--data-dir` instead of the variable. On the instance, never use `dev.py` (Section 16.2).

### 15.5 Reversible reset by renaming the data folder

Rename the whole data folder with the backend stopped, then create a fresh one that receives a copy of `keys/` and of `blobs/knowledge_sources/`. Nothing is deleted.

* Kept, copied into the new folder: `keys/ledger-ed25519.pem` (same signing key, so old and new exercises verify with the same public key); `blobs/knowledge_sources/**` (the source PDFs); `migration_manifest_*.jsonl`.
* Recreated, all empty: the database, `vector/`, `anchors/`, `exports/` and the rest of `blobs/`. The knowledge bases are rebuilt (below).
* Inaccessible while the new folder is in use: all workspaces, tokens, knowledge bases, mandates, agents, scenarios, exercises, ledger, anchors, gaps and reports. They are intact in the renamed folder.
* Back: Section 15.6.

**Preconditions (blocking; do not start the commands until each one holds):** (a) the check of Section 15.2 shows that the folder you are about to move is the one the backend really uses (with an absolute `ALERTE_DATA_DIR` in `backend/.env`, `data` below is a different, possibly stale folder: replace `data` by that path in every command); (b) the backend, `dev.py`, every CLI build and every seed script are stopped; (c) a backup exists if this folder holds a run you cannot redo (on the demonstration instance, Section 16.8: the real run of 28 November exists only there). Run from `alerte-platform/backend/` with the default `./data` folder. The renamed folder holds the private signing key and is not ignored by Git, so the commands move it outside the repository, next to your clone.

Linux:

```bash
# 0. The backend, dev.py, any CLI build and any seed script are STOPPED.
ls data/db                                              # alerte.sqlite, and possibly -wal and -shm
ARCH=../../../alerte-archive; mkdir -p "$ARCH"          # outside the repository
TS=$(date +%Y%m%d-%H%M%S)
# Paste the whole block below at once: nothing after the first test runs if the guard fails.
if test ! -e "$ARCH/data.reset-$TS" && mv data "$ARCH/data.reset-$TS" && test ! -e data; then     # 1. rename (atomic on the same filesystem only)
  mkdir -p data/blobs                                     # 2. fresh folder
  cp -a "$ARCH/data.reset-$TS/keys" data/keys             # 3. keep the signing key, permissions preserved
  cp -a "$ARCH/data.reset-$TS/blobs/knowledge_sources" data/blobs/knowledge_sources     # 4. keep the source PDFs
  cp -a "$ARCH/data.reset-$TS"/migration_manifest_*.jsonl data/ 2>/dev/null || true      # 5. optional
  sha256sum "$ARCH/data.reset-$TS/keys/ledger-ed25519.pem" data/keys/ledger-ed25519.pem  # 6. the two hashes must be identical
else
  echo "STOP: the rename did not happen; nothing else was done"
fi
```

PowerShell (the rename fails while any process still holds the SQLite file open: stop everything first):

```powershell
Set-Location alerte-platform\backend
Get-ChildItem data\db
$arch = Resolve-Path ..\..\.. ; $arch = Join-Path $arch "alerte-archive" ; New-Item -ItemType Directory -Force -Path $arch | Out-Null
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
# Paste the whole block at once: any error stops it (Stop) and nothing after the failing line runs.
& {
  $ErrorActionPreference = 'Stop'
  $dest = Join-Path $arch "data.reset-$ts"
  if (Test-Path $dest) { throw "target exists: stop" }
  Move-Item -Path data -Destination $dest
  if (Test-Path data) { throw "data still exists: stop" }
  New-Item -ItemType Directory -Force -Path data\blobs | Out-Null
  Copy-Item -Recurse (Join-Path $dest "keys") data\keys
  Copy-Item -Recurse (Join-Path $dest "blobs\knowledge_sources") data\blobs\knowledge_sources
  Copy-Item (Join-Path $dest "migration_manifest_*.jsonl") data\ -ErrorAction SilentlyContinue
  Get-FileHash (Join-Path $dest "keys\ledger-ed25519.pem"), data\keys\ledger-ed25519.pem
}
```

On Windows, `Copy-Item` may not keep the restricted permissions of `keys\ledger-ed25519.pem` (not verified on Windows): check the permissions of the copied key. The commands of this section were not run for this edit (verification level: written and reviewed, not executed).

Effect: moves the data folder, creates a new one, copies two sub-folders. Not replayable with the same timestamp; never overwrite a `data.reset-*` folder. Order matters: copy `keys/` **before** the backend or the CLI starts on the empty folder. Otherwise a new key is generated, and anchors signed with it would no longer verify after the copy.

Expected: a fresh `data/` holding only `keys/` and `blobs/knowledge_sources/` (and the manifests); `data.reset-<TS>/` complete.

**Rebuild.** The first CLI command creates the database. Then create the workspace, register the kept PDFs and build:

```bash
python -m app.cli knowledge kb-list                                  # refused: no workspace (cli.no_workspace)
python -m app.cli workspace create --name "ALERTE — Demonstration"   # copy the owner token
python -m app.cli knowledge kb-create --code CM --name CM --kind national --scope-kind country --language fr --language en
python -m app.cli knowledge sources-list --country CM
```

`sources-list` must list the kept PDFs of `blobs/knowledge_sources/CM/` ("N file(s) with no document record"). Then `adopt`, `curate` (with the copied manifest), `build` and `publish`, as in Section 4. If the original PDF folder is at hand, `build_kb_from_pdfs.py` rebuilds a base in one resumable command (Section 4 and Appendix B); it works because the new folder has a single workspace. Create the workspace first with `workspace create`, then run the build: if no workspace exists, the script creates one and prints the owner token, and a `tee` would keep it in a log file. After a rebuild the mandates, agents and scenarios must be created again (Sections 5 to 8), or recreated by the seed script (Section 9); the new database contains none of the old chunks, so old mandate sources do not exist.

Verify (Section 4): `kb-list` shows `vectors=<n>/<n>` with equal numbers and state `ready`, and `status` shows `active_version: 1` once published.

### 15.6 Go back to the previous state

Stop the backend and every CLI process. Do not delete the folder you are leaving: park it.

```bash
ARCH=../../../alerte-archive
ls -d "$ARCH"/data.reset-*                     # note the suffix of the folder to restore
TS=20261201-101500                             # replace by the suffix shown above (run this line alone, then the line below)
# one chain: nothing is moved unless the folder to restore exists and the parking name is free; the second move only if `data` is gone
test -d "$ARCH/data.reset-$TS" && test ! -e "$ARCH/data.discarded-$TS" && mv data "$ARCH/data.discarded-$TS" && test ! -e data && mv "$ARCH/data.reset-$TS" data
ls data/db                                     # the restored folder: alerte.sqlite must be here, not data/data.reset-*
```

```powershell
$arch = Join-Path (Resolve-Path ..\..\..) "alerte-archive"
$ts = "20261201-101500"      # replace by the suffix shown above (run this line alone, then the block below)
& {
  $ErrorActionPreference = 'Stop'
  if (-not (Test-Path (Join-Path $arch "data.reset-$ts"))) { throw "no such folder: stop" }
  if (Test-Path (Join-Path $arch "data.discarded-$ts")) { throw "data.discarded-$ts already exists: stop" }
  Move-Item -Path data -Destination (Join-Path $arch "data.discarded-$ts")
  if (Test-Path data) { throw "data still exists: stop" }
  Move-Item -Path (Join-Path $arch "data.reset-$ts") -Destination data
  Get-ChildItem data\db
}
```

Effect: swaps the two folders; nothing is deleted. Verify: start the backend, sign in at `/access` with the **old** owner token; the old exercises appear and the ledger of an old exercise verifies on the page **Audit & replay** (same key file). For 15.3 and 15.4, going back needs no file operation (old token, or old `ALERTE_DATA_DIR`).

### 15.7 Repeat the demonstration after a reset

1. Build the bases (Section 4) in the workspace whose token you will give to the seed script; the seed looks for the bases in the workspace of its token.
2. Check the model servers and start the backend (backend README, sections 5 to 7).
3. Run the complete seed sequence **once per workspace** (Section 9). A second run stops at step 6 with HTTP 409 `scenario.duplicate`, and step 7 is not idempotent: each run creates another exercise.
4. For a **new exercise** in an already seeded workspace, run only step 7 (`--from 7 --until 7`) and prepare readiness in the interface (Section 10). Never run `--from 8` alone: step 8 takes the first exercise of the list, whose order is not guaranteed, and could mark the wrong one ready.
5. Validate the mandates in the interface (Section 6): the seed imports them as "proposed".

### 15.8 Secrets and backups

| Item | Where | Rule |
|---|---|---|
| Ledger signing key | `<data>/keys/ledger-ed25519.pem` (or `ALERTE_SIGNING_KEY_PATH`) | keep it, never share it, never commit it; copy it into the new folder on a full reset |
| Owner and other tokens | shown once; the database stores a hash | store them in a password manager; a lost owner token is replaced with `workspace new-token` (Section 2) |
| `backend/.env` | `alerte-platform/backend/.env` | holds `ALERTE_LLM_API_KEY`; ignored by Git; never display it |
| Renamed data folders | `data.reset-*` | hold the private key and exercise content; not ignored by Git; keep them outside the repository |
| Build logs | for example a `build-cm.log` made with `tee` | contain the owner token when the build created the workspace; avoid, or protect and remove |

---

## 16. The AWS demonstration instance

This section covers the operation of the instance that served the demonstration on 28 November 2026: a GPU instance (`g5.2xlarge`, A10G, 24 GB) running Ubuntu 22.04, with a vLLM container for generation (`Qwen/Qwen2.5-14B-Instruct-AWQ`, port 8000) and an Ollama container for embeddings (`bge-m3`, port 11434), both listening on `127.0.0.1`. The application listens on `127.0.0.1:8010`. The commands below are the ones the team ran on the instance on that date, or are marked otherwise.

It does not cover installation. Installing the application is described in the [backend README](../backend/README.md#3-install-the-backend) and the [frontend README](../frontend/README.md#3-install-the-frontend). Starting or recreating the vLLM and Ollama containers is described in the [backend README](../backend/README.md#5-model-servers), section 5.3. The instance is not created by this guide.

Placeholders: `<instance-ip>` (changes at every stop and start), `<key>.pem` (SSH key file of the instance), `<owner-token>`.

### 16.1 Who does what

* The **account holder** (the team member who owns the AWS account) starts and stops the instance in the AWS console. Plan the recording slot with that person. Nothing in this guide needs the AWS command line.
* **Stop** the instance when you finish. **Never Terminate** it: termination destroys the disk, and with it the data folder and the models.
* The public IP changes at every stop and start. Ask for the new `<instance-ip>` each time.
* Keep the key file private: `chmod 400 <key>.pem`.

### 16.2 Connect

From your computer, open an SSH session and, in another terminal, the tunnel. The keep-alive options keep the tunnel from dropping on an idle connection.

```bash
ssh -o ServerAliveInterval=30 -i <key>.pem ubuntu@<instance-ip>
```

```bash
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=6 -i <key>.pem -N -L 8010:127.0.0.1:8010 ubuntu@<instance-ip>
```

Effect: opens a session; opens a port forward on your computer, no data change. Replayable. Leave the tunnel terminal open; `-N` runs no remote command, so it prints nothing. If local port 8010 is taken, use another local port, for example `-L 8011:127.0.0.1:8010`, and browse to that port. Then open `http://localhost:8010/access`. The tunnel on PowerShell is the same `ssh` command.

On the instance, work inside `tmux` so that an SSH drop does not stop the application:

```bash
tmux ls                       # existing sessions
tmux new -s alerte            # first time
tmux attach -t alerte         # later; detach with Ctrl-b then d
```

Do not use `scripts/dev.py` on the instance: it forces `ALERTE_DATA_DIR` to `backend/data`, runs the auto-reload server and the Vite server, and replaces the data folder set in the `.env` of the instance.

### 16.3 Start the application

After an instance start the model containers restart by themselves (`--restart unless-stopped`); the application does not. Start it by hand, on port 8010 (vLLM holds 8000):

```bash
cd ~/ALERTE/alerte-platform/backend && source .venv/bin/activate
python -m uvicorn app.main:app_factory --factory --host 127.0.0.1 --port 8010 2>&1 | tee -a ~/uvicorn.log
```

Directory: `alerte-platform/backend/`. Effect: starts the server; creates the missing data sub-folders and applies the migrations (`alembic upgrade head`) at every start. It reads `backend/.env`; a variable `ALERTE_DATA_DIR` exported in the same shell overrides it. Not replayable while it runs (the port is taken). Expected: uvicorn reports that it is running on `http://127.0.0.1:8010`. Verify from a second shell:

```bash
curl http://127.0.0.1:8010/api/v1/health      # {"status":"ok"}
curl http://127.0.0.1:8010/api/v1/ready       # "ready": true
```

`/ready` does not probe the generation server and stays true without an embeddings server (search is then degraded). The next section checks the models.

### 16.4 Checks before recording

Run these on the instance, outside any recording, or with the output hidden from the screen. None of them prints the API key.

1. GPU memory (nothing else should use the GPU):

```bash
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
```

On 28 November 2026 the instance showed 17 845 of 23 028 MiB in use after vLLM was restarted at 75 % of the GPU memory (measured on the demonstration instance; not stored in a repository file).

2. Containers, without their launch arguments:

```bash
docker ps --format '{{.Names}}  {{.Status}}'
```

3. The end of the vLLM log (read only the tail, never the whole log on screen):

```bash
docker logs --tail 40 alerte-vllm 2>&1 | grep -vi api_key
```

The first lines of the vLLM log can contain its start-up arguments, including the key: read the log off screen or filter it as above.

4. The generation server answers with the key, which is read from the file written when the server was set up and is never printed. If `/etc/alerte-vllm.env` does not exist (machine set up from the backend README with `read -rs`), use `read -rs KEY` instead of the first line:

```bash
KEY=$(sudo sed -n 's/^VLLM_API_KEY=//p' /etc/alerte-vllm.env)
curl -s -H "Authorization: Bearer $KEY" http://127.0.0.1:8000/v1/models | head -c 120
unset KEY
```

Expected: a JSON list that contains `Qwen/Qwen2.5-14B-Instruct-AWQ`. HTTP 401 or 403 means a wrong key. Never `echo "$KEY"`.

5. Everything, from `alerte-platform/`:

```bash
python3.12 scripts/doctor.py
```

Expected: `[✔] OK Generation server: <url>` with `model '<name>' served`, `[✔] OK Embeddings server: <url>` with `model 'bge-m3' served`, and the last line `0 blocking issue(s).`. Read-only. Correct a reported problem as the backend README describes (section 7).

6. The same data folder in every shell: run the check of Section 15.2 in the tmux shell and in the shell you use for CLI commands. Both must print the same folder.

### 16.5 Update the code

The code on the instance dates from 28 November 2026. Since then the texts of the interface and the lint, readiness and report messages were translated to English (30 November 2026), so what the instance shows can differ from what this guide quotes. Bring the instance to the version you are documenting **before** you rehearse, never between the rehearsal and the recording.

```bash
cd ~/ALERTE
git status --short
git log -1 --format='%h %ad' --date=short
git pull
ls alerte-platform/backend/migrations/versions
```

Effect: updates the working tree; changes no data. `.env` is ignored by Git and is not touched. If `git status` lists modified files, the code was copied with rsync: do not pull over it. From an up-to-date clone on your computer, copy it without data or secrets (run from the root of the local repository, then rebuild the interface and restart as above):

```bash
rsync -avz --exclude node_modules --exclude .venv --exclude data --exclude data-kb-build --exclude .env --exclude '*.PRIVE.json' -e "ssh -i <key>.pem" alerte-platform/ ubuntu@<instance-ip>:~/ALERTE/alerte-platform/
```

If `git status` fails, the folder is not a Git clone: do not copy single files into it, because that desynchronises the instance from the repository; ask the team how the code was installed. After the pull:

* If `backend/requirements*.txt` changed, repeat the dependency installation of the [backend README](../backend/README.md#3-install-the-backend).
* If anything under `frontend/` changed, rebuild the interface ([frontend README](../frontend/README.md#7-build-for-production)); the backend serves `frontend/dist`, so an old build keeps showing the old texts.
* The current head is `0005_token_parent` (list `backend/migrations/versions/`). A database created before it is upgraded when the application starts: take the backup of Section 16.8 first, and do not run an older version of the code on a migrated database.
* Restart the application: in the tmux session, Ctrl-C, then the command of Section 16.3.

### 16.6 Build the knowledge bases

The procedure is in Section 4. On the instance:

* Run it from `alerte-platform/backend/` inside `tmux`, one base after the other (a single SQLite writer).
* The PDFs are not in the repository. On 28 November they were in `~/pdf/<CODE>`. From your computer, copy them with `rsync -avz -e "ssh -i <key>.pem" <pdf-folder>/ ubuntu@<instance-ip>:~/pdf/` (one sub-folder per code, original file names), then check the corpus with `ls ~/pdf/CM | wc -l` (17 files).
* Create the workspace first with `workspace create` (the token appears on the terminal only), then run `build_kb_from_pdfs.py` without `tee`. If the build creates the workspace, a `tee` writes the owner token into the log.
* Embeddings share the GPU with vLLM. The duration of a build is not measured: build before the recording day.
* Never run a build while an exercise is running (`database is locked`, Section 18).

Check the three bases (read-only, replayable):

```bash
for c in CM GL AE; do echo "== $c"; python -m app.cli knowledge status --country $c | grep -E "active_version|general_status"; done
python -m app.cli knowledge check --country CM
```

Expected: `active_version` set, the `embeddings_complete` line of `check` showing `vectors N/M` with N equal to M, and `kb-list` showing `vectors=<n>/<n>`. Built on the demonstration instance on 28 November 2026: CM 17 documents and 1 351 passages, GL 16 and 2 110, AE 9 and 341, all published as version 1 (these three counts are recorded in `docs/validation/real-run-2026-11-28.md`).

### 16.7 Tokens and seed

**Issue one owner token, then revoke the others.** Each `new-token` call creates one more valid token. From `alerte-platform/backend/`, in a shell with the same data folder as the application:

```bash
python -m app.cli workspace new-token --label "demonstration"
```

Effect: adds a token to the database. Expected: "new 'owner' token for workspace … (label: demonstration) — shown only once:" and the token on the next line. Copy it to a place that is not on screen. Run it once. In the interface, open `/settings/tokens` and click "Revoke" for every token you no longer need, in particular any token that was ever pasted in a chat, a ticket or a log. The seed script also creates a facilitator token labelled `seed-rising-waters` at each run that goes to step 7 or further.

**Seed.** The complete sequence is run once per workspace (Section 9). To create a new real-model exercise in a workspace that is already seeded, run only step 7. Read the token with a silent prompt and paste it alone, without angle brackets:

```bash
cd ~/ALERTE/alerte-platform/backend && source .venv/bin/activate
read -rs TOKEN
python scripts/seed_rising_waters.py --api http://127.0.0.1:8010 --token "$TOKEN" --country CM --from 7 --until 7 --ai-mode ai --max-calls 450
unset TOKEN
```

Effect: creates one exercise with its seats, in mode "Real model", with a budget of 450 calls; it does not launch it. Not idempotent: each run creates another exercise with the same title. Expected: the identifier of the prepared exercise. The first complete run on the instance, on 28 November 2026, used `--from 2 --until 7` with the same options. Note the exercise identifier; launch it from the interface (Section 10).

### 16.8 Back up and restore

Back up before any reset, before a code update that adds a migration, and after the rehearsal. The archive does **not** include `backend/.env`. It does contain `keys/ledger-ed25519.pem`, the private signing key, and the exercise content: treat the archive like the database.

On the instance, with the application stopped (Ctrl-C in the tmux session), and `DATA` set to the absolute data folder that the application uses:

```bash
DATA=<absolute-data-folder>
STAMP=$(date +%Y%m%d-%H%M%S)
DEST="$HOME/alerte-backup-$STAMP"
mkdir -m 700 "$DEST"
tar czf "$DEST/alerte-data.tgz" -C "$(dirname "$DATA")" "$(basename "$DATA")"
( cd "$DEST" && sha256sum alerte-data.tgz > SHA256SUMS && cat SHA256SUMS )
```

Effect: reads the data folder, writes one archive and one checksum file; changes no data. Replayable (new stamp each time). Then copy the backup folder to your computer, outside the repository, and check it:

```bash
rsync -avP -e "ssh -i <key>.pem" ubuntu@<instance-ip>:alerte-backup-<stamp>/ ~/alerte-backup/
cd ~/alerte-backup && sha256sum -c SHA256SUMS
```

Expected: `alerte-data.tgz: OK`. Restore **for reading**, on a copy, never over the running data folder:

```bash
mkdir -p ~/alerte-restore && tar xzf ~/alerte-backup/alerte-data.tgz -C ~/alerte-restore
ls ~/alerte-restore                                   # the folder name inside the archive
export ALERTE_DATA_DIR="$HOME/alerte-restore/<folder-name>"
cd <repository>/alerte-platform/backend && .venv/bin/python -m app.cli knowledge kb-list
```

Expected: the bases of the instance with their documents, chunks and vectors. The CLI upgrades the database of the copy if needed, so work on the copy only. To browse the restored exercises in the interface, start a local backend on that folder (backend README, section 6) and issue a token with `workspace new-token`.

### 16.9 What is never done

* `rm -rf` on the data folder or on any part of it. Resets are renames (Section 15).
* Commands that pass a secret as an argument (`seed_rising_waters.py --token "$TOKEN"`, `curl -H "Authorization: Bearer …"`): the value does not appear on screen, but it is visible in the process list (`ps`) while the command runs. Run them on a machine where nobody else is logged in, and do not run `ps` during a recording.
* Any command that prints the API key: `docker inspect alerte-vllm` without masking, `docker ps --no-trunc`, `ps` or `ps aux`, `cat` or `less` on `backend/.env` or `/etc/alerte-vllm.env`, `env`, a build or seed run piped to `tee` that shows a token.
* Recreating the vLLM container (`docker rm -f alerte-vllm`) during an exercise, or without the recording slot planned: the generation server is down until it is back.
* `scripts/dev.py` on the instance; copying single files into the repository folder; `aws ec2 terminate-instances` or a Terminate from the console.
* Running `seed_demo.py` or a legacy script in the demonstration data folder (Appendix B), or a knowledge-base build while an exercise is running (Section 18).

### 16.10 Stop

1. In the tmux session, Ctrl-C stops the application; `tmux kill-session -t alerte` removes the session.
2. Close the tunnel terminal (Ctrl-C).
3. Take the backup of Section 16.8 if the data changed.
4. Ask the account holder to **Stop** (not Terminate) the instance. The model containers restart with the next start; the application is started again by hand (Section 16.3).

---

## 17. Demonstration rehearsal

Rehearse the whole sequence once, on the machine and with the data that the recording will use, before you record. Show only what the rehearsal produced. Two rules hold throughout:

* Never present a scripted exercise as autonomous AI coordination. The mode "Scripted (NO AI)" proves the technical chain only; the interface shows the banner "NO AI — scripted run, does not prove that the AI works". Never crop it out.
* Never present a finished run as live, and never show a number that was not measured.

### 17.1 Reproducible rehearsal sequence

**A0. From an empty data folder** (when no demonstration data exist)

1. Choose a new absolute `ALERTE_DATA_DIR`, use the same value in every shell (Section 15.4) and start the backend.
2. Create the workspace with `workspace create`, without `tee` (Section 2.2).
3. Create CM, AE and GL with `kb-create` and their languages (the CM, AE and GL commands of Section 4.9), then run `build_kb_from_pdfs.py` for CM, GL and AE with `--publish` (Section 4.9). Check `vectors=n/n` and that GL shows **Type** `Global practices` (Sections 4.8 and 4.2).
4. Run `seed_rising_waters.py --token … --from 2 --until 6` (Section 9.2); the exercise is prepared in step 6 below.
5. Link sources and validate the mandates you will show (Section 6.4).
6. Continue with step 6 below (prepare the exercise, readiness, launch).

**A. Clean state**

1. Choose the data folder. On the instance, reuse the existing folder and create a new exercise instead of resetting. If you must reset, back up first (Section 16.8) and follow Section 15. Check that every shell resolves the same folder (Section 15.2).
2. Check the servers (Section 16.4) and update the code if needed (Section 16.5). Restart the application.
3. Issue one owner token, revoke the others, sign in at `/access` ("Sign in with a token") and keep the browser tab open: the token is kept for that tab only (Section 16.7). **Do the revocations first, then create every seat link, observer token and QR code with the token you keep**: revoking a token also invalidates the tokens it created (Section 2.1). Use the owner token in the room (Section 10.7).
4. Check the bases (Section 16.6) and, in the interface, a search in CM that shows the hybrid mode and not "degraded" (Section 4).
5. Open the list of exercises (Section 10). No exercise may be `running` or `interrupted`. Several exercises can share the title "Rising Waters CM — autopilot REAL MODEL": note the identifier of the one you prepare and filter by code.

**B. Exercise**

6. Prepare one exercise in mode "Real model", with "Model call budget" set to 450 and the nine seats filled, either with the seed script (`--from 7 --until 7`, Section 16.7) or in the interface (Section 10). Do not do both. A budget left empty takes the server default (199) and the readiness check then reports `budget.exceeds`.
7. First link sources and validate the mandates you will show (Section 6.4); keep `CM-L15` proposed for the What-if (Section 14.5). The warning `institution.no_mandates` remains for institutions without a validated mandate. Then click "Re-check": zero blocking issues. Warnings (registries not reviewed, redistribution rights unknown) are expected. Click "Mark as ready", then "Launch the exercise".
8. Start a clock when you launch. Watch the room (Section 11): messages, seat decisions, the coordination board, "Emerging gaps (signals)", the Budget counter. Note the end time: the wall-clock duration of a complete real-model exercise has not been measured.

**C. Results**

9. When the exercise is `completed` or `stopped`, open `/gaps` (Section 12). Detection runs automatically at the end; there is no button to run it again.
10. On the page **Audit & replay**, click "Verify the ledger" and move through the replay (Section 13).
11. Generate a report, evaluate and export (Section 14). If the video shows the What-if, run Section 14.5 on the finished exercise with `CM-L15`; both runs are scripted (no AI): say so.
12. Write down: the exercise identifier, the number of model calls, the duration, the outcomes, what failed. Keep this finished exercise as the fallback, labelled "run earlier".

### 17.2 Durations

| Operation | Duration | Provenance |
|---|---|---|
| Complete real-model exercise (scenario CM-01, 15 events, 9 seats) | about 1 099 s of model time, 234 model calls; wall-clock duration not recorded | measured on the demonstration instance on 28 November 2026; not stored in a repository file |
| Short model call / one decision | 1.3 to 3.4 s / 5 to 11 s | measured on the instance on 28 November 2026 (four-event runs); `docs/validation/real-run-2026-11-28.md` |
| Scripted exercise (no AI) | 16 s and 56 s observed | observed on the local development machine; not measured on the instance |
| Knowledge-base build (OCR, embeddings, index) | not measured | build before the recording day |
| Application restart, tunnel, model warm-up | not measured | measure during the rehearsal |

About 1 099 s of model time alone exceeds the video length limit of the submission. Do one of these, and say which on screen or in the voice-over: launch the exercise live and cut to the finished one (an edit, disclosed), or show the finished exercise of the rehearsal, clearly labelled "run earlier".

### 17.3 Before, during, after

**Before recording**

* Instance running, `<instance-ip>` noted, tunnel open, `curl http://localhost:8010/api/v1/health` returns `{"status":"ok"}`.
* `doctor.py`: `0 blocking issue(s).`, both models served; `nvidia-smi` shows no other job on the GPU.
* CM and GL bases published (AE if shown), vectors equal to passages; mandates validated (Section 6); GL shows **Type** `Global practices` on the **Knowledge bases** page (Section 4.2), otherwise the gap results differ from the documented ones; agents with knowledge access (Section 7).
* Exercise prepared, budget 450, readiness without blocking issue; a finished rehearsal exercise available.
* Browser: English interface, a clean window, zoom set so the room is readable, notifications off, signed in, no `.env` open.

**During recording**

* Show what the page shows. Do not narrate what is not on screen.
* Keep visible: the execution mode ("Real model" and no "NO AI" banner), the fictional-exercise banner, the Budget counter and its ceiling, "Verified", "Not verified", "Not recorded" and "Fallback (no model)" on seat decisions as the room shows them, the line "Quotation found word for word (its relevance is not checked)", the hint "Automatic signals, not findings", and on the audit page the sentence "The ledger is tamper-evident, not tamper-proof."
* Never visible: tokens, API keys, `backend/.env`, the signing key, the output of `docker inspect` or `ps`.
* State plainly when a seat did not answer or a decision was "Not recorded".

**After recording**

* Stop the instance (Section 16.10) after a backup if the data changed (Section 16.8).
* Revoke the tokens issued for the recording at `/settings/tokens`.
* Store the rehearsal notes (identifier, calls, duration) with the video.

### 17.4 Risks that can interrupt the recording

| Risk | Why | Remedy |
|---|---|---|
| Seed run again on a seeded workspace | step 6 stops with HTTP 409 `scenario.duplicate`; step 7 creates a new exercise each time; step 8 alone takes the first exercise of the list, in no guaranteed order | run the complete sequence once per workspace; for a new exercise run `--from 7 --until 7`; never `--from 8` alone |
| Obsolete exercises | several exercises with the same title, interrupted ones, one facilitator token per seed run | note the identifier of the prepared exercise; check that none is `running` or `interrupted`; revoke surplus tokens |
| Two shells with different `ALERTE_DATA_DIR` | the CLI writes to another database than the application serves | run the check of Section 15.2 in each shell; on the instance never use `dev.py` |
| Instance restarted | new public IP; the application is not started again; the order in which vLLM and Ollama come back was not observed | plan the slot with the account holder; run Sections 16.3 and 16.4 and open the tunnel with the new IP before anything else |
| Tunnel dropped | the interface shows "The server cannot be reached. Check that the backend is running." | reopen the tunnel with the keep-alive options (Section 16.2); the exercise keeps running on the server |
| Token | shown once; the session lasts as long as the browser tab | issue the token and sign in before recording; do not close the tab; `workspace new-token` recovers a lost token |
| Secrets on screen | `docker inspect`, `docker ps --no-trunc`, `ps`, `.env`, a `tee` log | follow the list of Section 16.9 |
| Model errors | a wrong model name gives `provider.test_failed`; invalid outputs are retried once and then recorded as "Not recorded"; the default budget 199 gives `budget.exceeds` | read the served name with `doctor.py`, correct `ALERTE_LLM_MODEL` and restart; set the budget to 450; show a "Not recorded" honestly |
| Empty gap analysis on a real exercise | detection runs when the exercise ends (`completed` or `stopped`); there is no button to run it again; an interrupted exercise can leave the page empty | check `/gaps` during the rehearsal; do not promise a button |
| Embeddings unavailable | `/ready` stays true without an embeddings server; search becomes lexical ("degraded") and a base cannot be published without vectors | check `doctor.py` and a search that shows the hybrid mode before recording |
| Code on the instance older than this guide | the instance was synchronised on 28 November 2026, before the message translation of 30 November | update and rehearse again (Section 16.5) |
| Build during an exercise | `database is locked` | never build or seed bases while an exercise runs |
| Reset of the instance data | the data folder of the instance is the only trace of the real run | back up first (Section 16.8); reuse the folder and create a new exercise |

### 17.5 Limits to know before recording

> Figures come from the team's own outputs on the demonstration instance on 28 November 2026. They are not stored in a repository file: `docs/validation/real-run-2026-11-28.md` is a partial record of tests B5 to B7 and predates the full run. A reader cannot re-check them from the repository; re-run the exercise to confirm them.
>
> * **Rebuilt bases.** The PDFs come from the team and are not in the repository; CM-07 carries a wrong registry title; ITU is not built; 41 of the 44 documents have unknown redistribution rights, so do not show their full text; build durations were not measured.
> * **Decision quality is weak** with the quantised 14B model: frequent "No legal basis found" outcomes, some citations are unrelated to the decision, some outcomes contradict the action. Say so.
> * **The negative-search calibration does not exist** (`CALIBRATION = None`, D2-cal BLOCKED; T2, P2, P3 NOT TESTED): every negative search reads `inconclusive` and no absence-type gap is raised to `documented` through it. Say it if the gap analysis is shown (Section 14.6).
> * **T6 is not met.** The criterion is fewer than 200 model calls and under 20 minutes per exercise. The full exercise used 234 calls under a cap of 450 (the readiness estimate was 456). Wall-clock time was not recorded.
> * **"Verified" is not "relevant".** A quotation marked "Verified" is found word for word in the text; its relevance is not checked.
> * **Coordination depends on the model.** The full exercise produced 35 messages between agents and 76 gap signals; in the four-event runs of the same day no reply to a request was observed. A scripted exercise has no message between agents.
> * **Model outputs.** 18 invalid outputs were retried; all were recovered except one decision, recorded as "Not recorded". The evidence guard was triggered 12 times.
> * **Not yet run by the team on a real-model exercise:** gap review and comparison, What-if, reports and their exports, evaluation metrics T1 to T5 and the scorecard, the verification of the ledger and the replay, the CAP public alert and its QR code. Rehearse them; if one does not work, do not show it, or show the failure honestly.
> * **Covered by automated tests, not observed on the instance:** resume after an interrupted exercise, resume after budget exhaustion, reconnection of the room stream without duplicates.
> * **Not run:** the Emirates scenario, the ITU base, the import of a knowledge-base archive, the export of a scenario to YAML, `ledger_tamper_demo.py`, `kb_eval.py`.

---

## 18. Troubleshooting

This section lists operating problems met while running the application or proven by the code. Installation and configuration problems (Pango, Tesseract languages, a blank page after a build, a `.env` that is not re-read, a port already in use, HTTP 401 or 403 from a model server; the pdfminer "FontBBox" noise is explained in Section 4.3 of this guide) are in the [backend README](../backend/README.md#7-verify-the-backend) and the [frontend README](../frontend/README.md#6-verify-the-frontend). CLI and script messages are in English and quoted as the code prints them, with their stable code where one exists. Run commands from `alerte-platform/backend/`, virtual environment active.

| Symptom | Cause | Check | Fix |
|---|---|---|---|
| `REFUSED: no workspace: create one (…)` (`cli.no_workspace`, exit code 2) | the data folder has no workspace, or the CLI opens another data folder than the backend | the check of Section 15.2 in the CLI shell; compare it with the folder the backend uses | `python -m app.cli workspace create --name "…"`, or set the same absolute `ALERTE_DATA_DIR` for the CLI and the backend and launch both from `alerte-platform/backend/` |
| `REFUSED: several workspaces: specify --workspace <ID> (…)` (`cli.workspace_ambiguous`) | more than one workspace in the folder | the message lists `id=name` | add `--workspace <ID>`. `build_kb_from_pdfs.py` has no such option: use the individual commands (Section 15.3) |
| `REFUSED: workspace not found: <ID>` (`cli.workspace_unknown`) | the identifier is not in this database | `python -m app.cli knowledge kb-list --workspace <ID>` | correct the identifier or the data folder |
| Owner token lost | only a hash is stored | none | `python -m app.cli workspace new-token --role owner --label "backup"`; the token is shown once; existing tokens stay valid; revoke surplus tokens at `/settings/tokens` |
| "A workspace already exists. Creating another one requires the owner token." (`workspace.bootstrap_disabled`; API message "workspace creation not allowed") | the creation form was used while a workspace exists | none | sign in with the owner token, or create the workspace with `workspace create`, or start the backend with `ALERTE_BOOTSTRAP_ENABLED=true` during set-up only |
| The interface does not show what the CLI built, or the reverse | `ALERTE_DATA_DIR` differs between the CLI and the backend: a shell variable overrides `.env`; a relative `./data` depends on the launch folder; `dev.py` forces `backend/data` | the check of Section 15.2 in both contexts | one absolute path everywhere |
| Build interrupted (Ctrl-C, crash), documents stuck "in progress" | the CLI does not mark orphaned versions at start-up (the backend does) | `python -m app.cli knowledge status --country CM --documents` | `python -m app.cli knowledge recover`, then `python -m app.cli knowledge retry --country CM`, then the build command again. Nothing is deleted |
| `publish` refused: `kb.publish.vectors_incomplete` (HTTP 409); a build ends `partial`, often after `ReadTimeout` during embeddings | some passages have no vector; the embedding request exceeded `ALERTE_EMBED_TIMEOUT_S` (default 60 s) with batches of `ALERTE_EMBED_BATCH_SIZE` (default 16) | `python -m app.cli knowledge kb-list` shows `vectors=x/y` with x < y | set `ALERTE_EMBED_BATCH_SIZE=2` and `ALERTE_EMBED_TIMEOUT_S=300` in `backend/.env`, restart, run the same build command again (only missing vectors are computed), then publish |
| Exercise readiness: `provider.test_failed`, `model "<name>" unreachable (HTTP 404 …)` | the model name differs from the name the server serves, or the server or the tunnel is down | `curl <ALERTE_LLM_BASE_URL>/models`, or `python3 scripts/doctor.py` ("… server reachable, but model '<name>' is not served there") | set `ALERTE_LLM_MODEL` to the exact served name, restart the backend, click "Re-check" |
| `token.exercise_required` (HTTP 403 or 422) when creating or using an `observer` or `player` token | these roles must be bound to an exercise | the token form: field **Exercise** | create the exercise first, then choose it in **Access tokens** (Section 2.4) |
| Launch blocked with `agent.no_model_profile` although `ALERTE_LLM_MODEL` is set | the agent has a model profile with no **Model** name; the default model applies only to an agent without profile | **Agents**, the profile of the agent | fill the model name of the profile, or remove the profile from the agent (Section 7.5), then **Re-check** |
| The room shows no **Pause**/**Stop** buttons | signed in with a facilitator token: the room shows the commands only to the `owner` role (known interface defect) | the role shown after sign-in | sign in with the owner token (Section 10.7) |
| T3 shows "restricted to the evaluation operator" | you are not the evaluation operator (T3 is always restricted in reports) | Section 14.4 | send an owner token with the header `X-Alerte-Eval-Operator`, with `ALERTE_EVAL_OPERATOR_KEY_SHA256` set in `backend/.env` |
| Warning `institution.no_mandates` ("no validated mandate: the agent will have no basis") | a mandate is active only if it is validated and one source resolves to a chunk of a document version published for the exercise | the readiness warnings; the "Sources" dialog of the mandate | add a real source from the published base, validate the mandate (Section 6), publish the base |
| `exercise.readiness_blocked`: "Blocking readiness checks remain. Fix them before launching." (HTTP 409 on "Mark as ready") | at least one blocking readiness check | the "Exercise readiness" list on the exercise page: for example `seats.none`, `agent.no_kb_grant`, `kb.not_ready`, `inject.recipient_without_seat`, `budget.exceeds`, `provider.test_failed` | fix each item, click "Re-check". Never work around a blocking item |
| `budget.exceeds`: "estimated calls N > 1.5 x cap 199" | the budget field was left empty, so the server default 199 applies | the field "Model call budget" of the exercise | enter a larger budget (450 for the full exercise), or `--max-calls 450` with the seed script |
| Exercise paused: "The model call budget is exhausted; the exercise was paused." | the budget is used up | the Budget counter in the room header | click "Resume" with "Extend budget by" a number of additional calls |
| "Exercise interrupted" alert in the room | the server restarted during the exercise | the alert text | click "Resume" |
| Seed stops at "[3] base CM does not exist in this workspace" or "is not complete" | the base was built in another workspace or data folder, or is incomplete | `python -m app.cli knowledge kb-list`; Section 15.7 | build in the workspace whose token you pass; run the seed again with `--from 3` only if steps 6 and later have not run |
| Seed stops at step 5: "existing agents DIFFER from the pack" | agents already exist with other values | the message lists them | edit them in the interface, or add `--fix-agents` |
| Seed stops at "readiness blocked" | readiness blocking items | the printed `BLOCKING:` lines | fix them in the interface and mark the exercise ready there (Section 10). Do not run step 8 alone: it takes the first exercise of the list |
| Seed stops at step 6 with HTTP 409 `scenario.duplicate` | the workspace already holds a scenario with this code: the complete sequence was already run | none | do not run the sequence again. For a new exercise run `--from 7 --until 7` (Section 16.7) |
| `build_kb_from_pdfs.py` ends with "workspace read failed" | several workspaces exist in the data folder and the script has no `--workspace` option | `python -m app.cli knowledge kb-list` prints the "several workspaces" refusal | use the individual commands with `--workspace <ID>` (Section 15.3), or build in a new data folder (Section 15.4) |
| "database is locked" | two writers at once, for example an exercise and a knowledge-base build; the busy timeout is 30 s | none | do not build bases while an exercise runs; retry |
| "The server cannot be reached. Check that the backend is running." | the backend is stopped, the port is wrong, or the SSH tunnel dropped | `curl http://localhost:<port>/api/v1/health` | restart the backend, reopen the tunnel with the new `<instance-ip>` (Section 16.2). On the instance the application is on 8010 and the seed needs `--api http://127.0.0.1:8010`; the default `http://localhost:8000` reaches nothing, or vLLM |

---

## Appendix A. Command line reference

`python -m app.cli` calls the backend services directly: no HTTP request, no running server. It reads `backend/.env` and resolves a relative `ALERTE_DATA_DIR` from the current directory (Section 15.2) and runs the database migrations on every command. Run it from `alerte-platform/backend/` with the virtual environment active (Linux: `source .venv/bin/activate`; PowerShell: call `.\.venv\Scripts\python` in place of `python`).

```bash
python -m app.cli --help
python -m app.cli workspace --help
python -m app.cli knowledge --help
python -m app.cli knowledge build --help
```

There are two groups, `workspace` and `knowledge`. There is no CLI command for countries, institutions, mandates, agents, model profiles, access grants, scenarios or exercises: those are interface or API operations (Sections 5 to 10), or the seed script (Appendix B).

**Scope.** Every `knowledge` command that acts on a base takes `--country <CODE>` or `--kb-id <ID>` (one is required). `--country` accepts a base code (`CM`, `AE`, `GL`, `ITU`) or the country attached to the base, and must designate exactly one base. `--workspace <ID>` is needed only when several workspaces exist; with none, the CLI asks you to create one.

**Exit codes.** `0` success. `1` the command ran and reports a problem (`check` or `sources-verify` with a failed check; `curate` with documents not applied; `adopt` or `import` with refused files; `process` of a base or `build` whose result is not `ok`). `2` refused, with `REFUSED: …` on stderr (unknown workspace, missing or ambiguous scope, bad `--map`, publication refused) and also argparse usage errors. `130` interrupted with Ctrl-C.

### A.1 `workspace`

| Command | Arguments | Effect |
|---|---|---|
| `workspace create` | `--name NAME` (required) | Creates a workspace and prints the owner token once. Writes to the database. Section 2 |
| `workspace new-token` | `--role {owner,facilitator,auditor}` work (default `owner`); `player` and `observer` are accepted by the parser but refused (they need an exercise: use the interface or the API), `--label LABEL` (default `Emergency token (CLI)`), `--expires-in-hours N`, `--workspace ID` | Issues a new token for an existing workspace and prints it once. Existing tokens stay valid. Anyone who can open the data folder can run it. Section 2 |

### A.2 `knowledge`

| Command | Arguments (besides the scope) | Effect |
|---|---|---|
| `kb-create` | `--code` (required), `--name` (required), `--kind {national,global_practices,scenario,prior_reports,mixed}` (default `national`), `--scope-kind {country,global,organization}`, `--domain`, `--language` (repeatable), `--description`, `--workspace` | Creates a base. Its source folder is `blobs/knowledge_sources/<code>` (`organizations/<code>` for an organization). No scope argument. Section 4 |
| `kb-list` | `--workspace` | Lists the bases and their state: documents, ready, waiting, failed, chunks, vectors, general status. Read-only. State `ready` means "build complete", not "published" |
| `sources-migrate` | `--map SCOPE=FOLDER` (required, repeatable), `--source-kind {legacy_project,platform_existing,upload}` (default `legacy_project`), `--label`, `--apply`, `--manifest FILE` | Non-destructive copy of PDFs into `blobs/knowledge_sources`. Dry run unless `--apply`; with `--apply`, `--manifest` records provenance (JSONL). Identical files are skipped by SHA-256. For an organization the scope is `organizations/ITU`. No `--workspace` option: the sources folder is shared |
| `sources-list` | scope, `--workspace` | Files in the scope folder that have no document record. Read-only |
| `sources-verify` | scope, `--workspace` | Presence and SHA-256 of the registered source files; exit code 1 on a failed check. Read-only |
| `adopt` | scope, `--file` (repeatable), `--manifest`, `--meta KEY=VALUE` (repeatable), `--workspace` | Registers files already in the scope folder (no copy) in state "uploaded", and carries the provenance of the manifest over |
| `curate` | scope, `--curation FILE` (required), `--manifest FILE` (required), `--workspace` | Applies the curation register (titles, types, reliability, rights, codes) to the documents of the base |
| `import` | scope, `--meta KEY=VALUE`, `--no-process`, `files…`, `--workspace` | Imports one or more files (each an independent document), and processes them unless `--no-process` |
| `status` | scope, `--documents`, `--workspace` | JSON status of the base: documents by state, chunks, vectors, index, versions (`active_version`, `general_status`); with `--documents`, one line per document. Read-only |
| `check` | scope, `--workspace` | Consistency of documents, files, chunks, lexical index and vectors; one result per check; exit code 1 if one fails. Read-only |
| `process` | scope, `--document ID`, `--version ID`, `--workspace` | Processes one document or version, or the waiting documents of the base (extraction, OCR, chunking, without vectors) |
| `retry` | scope, `--workspace` | Runs again the failed or interrupted documents of the base, one by one |
| `recover` | none (no scope, no `--workspace`) | Marks as failed the versions left "in progress" after a stop; then run `retry` |
| `embed` | scope, `--reembed`, `--workspace` | Computes the missing vectors; `--reembed` recomputes all of them with a new model and keeps the old index until the switch-over. Needs the embeddings server |
| `index` | scope, `--workspace` | Rebuilds the lexical index of the base (atomic) |
| `build` | scope, `--steps` (default `process,embed,index`; values among `process,embed,index,check`), `--reembed`, `--publish`, `--note`, `--workspace` | Builds one base: pending documents, vectors, index, check. With `--publish`, publishes a version if everything is consistent (refused if vectors are missing) |
| `publish` | scope, `--note`, `--workspace` | Publishes a version of the base. Refused with `kb.publish.vectors_incomplete` when vectors are missing |

Examples (each writes to the database except the read-only ones; run from `alerte-platform/backend/`):

```bash
python -m app.cli workspace create --name "ALERTE — Demonstration"
python -m app.cli knowledge kb-create --code CM --name CM --kind national --scope-kind country --language fr --language en
python -m app.cli knowledge sources-migrate --map CM=<pdf-folder>/CM --apply --manifest <data-folder>/migration_manifest_CM.jsonl
python -m app.cli knowledge adopt --country CM --manifest <data-folder>/migration_manifest_CM.jsonl
python -m app.cli knowledge curate --country CM --curation ../knowledge_bases/curation/documents.curation.json --manifest <data-folder>/migration_manifest_CM.jsonl
python -m app.cli knowledge build --country CM --steps process,embed,index,check
python -m app.cli knowledge publish --country CM --note "v1"
python -m app.cli knowledge status --country CM --documents
python -m app.cli knowledge check --country CM
```

---

## Appendix B. Scripts reference

This appendix covers the scripts that populate, build, maintain or diagnose a data folder. The scripts that install, check and start the application, and those that probe hardware or measure and switch model servers, are documented in the [backend README](../backend/README.md). Scripts in `backend/scripts/` run from `alerte-platform/backend/` with the virtual environment active; `--help` lists the arguments of each. Commands are written for Linux; in PowerShell, call `.\.venv\Scripts\python` in place of `python`. Scripts that call the API need a running backend and an owner token. Read the token with a silent prompt (`read -rs TOKEN`) rather than typing it in a command line.

### B.1 Current scripts

**`build_kb_from_pdfs.py`** builds **one** knowledge base from a folder of PDFs in one resumable command: it chains the `python -m app.cli` commands of Appendix A.

* Arguments: `--country` (required, base code), `--src` (required, the folder that contains the PDFs directly), `--scope-kind {country,global,organization}` (default `country`; `organization` for `ITU`), `--curation` (default `knowledge_bases/curation/documents.curation.json`), `--workspace-name` (default "ALERTE — Demonstration", used only when no workspace exists), `--allow-partial` (continue when the folder lacks documents expected by the curation file), `--publish` (refused when vectors are missing), `--note`.
* Prerequisites: the PDFs (not in the repository); a reachable embeddings server that serves the configured model (checked first); `ALERTE_DATA_DIR` and `.env` as for the CLI.
* Effects: creates a workspace when none exists and prints its owner token once; creates the base; copies the PDFs into the data folder (the source folder is never modified); registers, curates, builds, checks; with `--publish`, publishes. Deletes nothing. Rerun the same command to resume. Build the bases one after the other.
* Limits: no `--workspace` option, so it stops with "workspace read failed" when several workspaces exist (Section 15.3). Do not pipe it to `tee` when it may create the workspace.

```bash
python scripts/build_kb_from_pdfs.py --country CM --src <pdf-folder>/CM --publish
```

Replayable. Verify with `python -m app.cli knowledge status --country CM` (Section 4). The `ITU` base uses `--country ITU --scope-kind organization --src <pdf-folder>/ITU` (not yet run by the team).

**`seed_rising_waters.py`** prepares the demonstration workspace through the HTTP API, as the interface would. Eight steps: 1 workspace, 2 country, institutions and actions, 3 check and publish of the knowledge base, 4 mandates (CSV import, status "proposed"), 5 agents and access rights, 6 scenario (YAML import), 7 exercise and seats, 8 readiness (and, in scripted mode only, launch and gap detection).

* Arguments: `--api` (default `http://localhost:8000`), `--token` (owner token of an existing workspace; without it step 1 creates the workspace "ALERTE — Demonstration" and prints the owner token once), `--country {CM,AE}` (default `CM`), `--lang {fr,en}` (default `fr`), `--from` (default 1), `--until` (default 8), `--ai-mode {scripted,ai}` (default `scripted`; `ai` creates a "Real model" exercise), `--pace {auto,manual,auto_delay}` (default `auto`), `--max-calls` (default 330), `--allow-missing-kbs` (accept that a requested base such as GL is not built; the agents then cannot read it), `--fix-agents` (align existing agents that differ from the pack).
* Prerequisites: a running backend; the pack in `demo/rising-waters/` (versioned in the repository); for step 3 the base must already be built and complete in the workspace of the token; a token when `--from` is above 1.
* Effects: adds objects, deletes nothing. At each run that reaches step 7 it also creates a facilitator token labelled `seed-rising-waters`. With `--ai-mode ai` it never launches the exercise: launch it in the interface (Section 10). Without it, the exercise is played in scripted mode: no AI, no messages between agents.
* Rerun rules: the complete sequence runs **once per workspace**. A second run stops at step 6 with HTTP 409 `scenario.duplicate`. Step 7 is not idempotent: each run creates another exercise (a new exercise is `--from 7 --until 7`). Never run `--from 8` alone. Step 1 without `--token` always creates a new workspace.
* `--country AE` is accepted and needs the AE base built and complete (not yet run by the team).

```bash
read -rs TOKEN
python scripts/seed_rising_waters.py --api http://127.0.0.1:8010 --token "$TOKEN" --country CM --from 2 --until 7 --ai-mode ai --max-calls 450
unset TOKEN
```

This is the command run on the demonstration instance on 28 November 2026 (Section 16.7). Not replayable on the same workspace.

**`seed_demo.py`** populates a running backend with a small fictional workspace ("Demoland", a sample law text, three institutions, one mandate, one scenario, one exercise). It is a secondary demonstration, independent of the Cameroon data.

* Arguments: `--api` (default `http://localhost:8000`), `--token` (without it, creates the workspace "ALERTE Demo" and prints the owner token once), `--ai-mode {scripted,ai}` (default `scripted`), `--sim-timeout` (default 180 s), `--no-simulation`.
* Prerequisites: a running backend and an embeddings server: the script uploads a text, computes vectors and publishes the base, and the publication is refused without vectors, which stops the script. In scripted mode the exercise has no AI.
* Effects: adds objects, deletes nothing. It declares the registries of its three institutions "reviewed complete" by script, so a result of this script says nothing about a real registry. **Never run it in a demonstration data folder**: use a separate data folder (Section 15.4).

**`kb_inventory.py`** inventories a folder of PDFs without modifying it.

* Arguments: `--source` (required, root folder of the PDFs), `--curation`, `--out` (required).
* Prerequisites: the poppler tools `pdfinfo` and `pdftotext`.
* Effects: writes `pdf_inventory.jsonl` and `inventory_summary.json` into `--out` only: per PDF the size, SHA-256, pages, pages without a text layer, exact duplicates and near-duplicates. Read-only on the source. Replayable.

**`kb_export.py`** exports built bases to readable files (JSON, JSONL, YAML, Markdown).

* Arguments: `--api` (the default is the obsolete `http://localhost:8020`: always pass `--api http://localhost:8000` or your backend address), `--token` (required), `--out` (required), `--collections` (required, for example `CM` or `CM,AE`).
* Prerequisites: a running backend and an owner token.
* Effects: writes `<out>/<CODE>/` (text only for documents whose redistribution is `allowed`; a `SUMMARY.md` per base) and `<out>/_local/<CODE>/` (full text). Choose `--out` **outside the repository**: with `--out ../knowledge_bases` the files land in a tracked folder, and only `knowledge_bases/_local/` is ignored by Git. Check the redistribution status before committing anything. No other effect.

**`kb_eval.py`** evaluates retrieval (Recall@k, MRR, French to English and English to French) on `knowledge_bases/evaluation/questions.jsonl` (not yet run by the team).

* Arguments: `--api` (the default is the obsolete `http://localhost:8020`: always pass `--api`), `--token` (required), `--out` (required), `--label` (default `run`), `--k` (default 5), `--collections` (required).
* Prerequisites: a running backend, an owner token, built bases. Questions whose evidence is not found are `not_evaluable`, counted neither as success nor as failure.
* Effects: writes the result files into `--out` (choose a folder outside the repository when you do not want to commit them). No change to the data.

**`ledger_tamper_demo.py`** shows that tampering with the ledger is detected, on an isolated copy (not yet run by the team).

* Arguments: `--data-dir` (required), `--exercise` (required, the exercise identifier), `--seq` (entry number to alter; default the first decision). The owner or auditor token comes from the environment variable `ALERTE_TOKEN`, never from an argument.
* Prerequisites: a data folder with a finished exercise; stop the backend first as a precaution.
* Effects: copies the database to a temporary folder with the SQLite backup API, alters one ledger entry in the copy, starts an application instance on the copy, prints the verification of the copy (expected `ok` false, first altered entry named) then the verification of the original (expected `ok` true). The original is only read.

```bash
read -rs ALERTE_TOKEN; export ALERTE_TOKEN
python scripts/ledger_tamper_demo.py --data-dir "$ALERTE_DATA_DIR" --exercise <exercise-id>
unset ALERTE_TOKEN
```

```powershell
$env:ALERTE_TOKEN = Read-Host "Token" -MaskInput
python scripts\ledger_tamper_demo.py --data-dir $env:ALERTE_DATA_DIR --exercise <exercise-id>
Remove-Item Env:ALERTE_TOKEN
```

### B.2 Maintenance (do not run for the demonstration)

**`rising_waters_pack.py`** regenerates the pack `demo/rising-waters/` (scenarios, `mandats-*.csv`, `setup-*.json`, `lacunes-attendues.PRIVE.json`). Arguments: `--out` (default `demo/rising-waters`), `--legacy` (the folder of the earlier prototype `alerte/`, default `ALERTE_LEGACY_DIR`, then `./alerte`, then `../alerte`). It reads scenarios, seat roles and the action catalogue from that prototype folder, which is not in the repository, and **overwrites the versioned pack files**. The pack is already in the repository: do not run it to demonstrate. Never import `lacunes-attendues.PRIVE.json` into a scenario.

### B.3 Legacy scripts

These scripts target the earlier prototype corpus (document codes `CM-S01…`, not the rebuilt `CM-01…`). They stay in `backend/scripts/` and are not part of any procedure of this guide: legacy, do not run against a demonstration data folder.

* `seed_cameroon.py`
* `fix_cameroon_kb.py`
* `fix_cameroon_mandates.py`
* `legacy_to_archive.py`

`backend/scripts/corpus_fixes/` holds one PDF used by `fix_cameroon_kb.py`; it is data of that legacy script.

There is no script that launches a real-model exercise, generates a report, verifies a ledger outside the application, or deletes workspace, knowledge-base or ledger data. The reset procedures are in Section 15.
