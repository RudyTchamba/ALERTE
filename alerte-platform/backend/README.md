# ALERTE Backend

Install, configure, start and verify the ALERTE backend from a fresh clone. The backend is one FastAPI process (REST and SSE API) with SQLite as the source of truth; it also serves the built web interface when `frontend/dist` exists. Module contracts are in [`CONTRACTS.md`](CONTRACTS.md). To test the installed application (workspace, knowledge bases, exercises), use the [testing guide](../docs/ALERTE_TESTING_GUIDE.md). The web interface has its own [frontend README](../frontend/README.md).

## 1. Supported platforms

ALERTE has been run on Ubuntu (developer machine) and Ubuntu 22.04 (demonstration instance). The macOS and Windows steps follow each tool's documentation and the Windows handling in `scripts/setup.py` and `scripts/dev.py`; they have not been run by the team.

Python 3.12 is the version used everywhere; 3.11 is the declared minimum (`requires-python` in `pyproject.toml`), but only 3.12 has been used. vLLM (section 5.3) requires Linux with an NVIDIA GPU. The other components are published for Linux, macOS and Windows; the team has run them on Ubuntu only.

## 2. Prerequisites

| Item | Version | Required | Why |
|---|---|---|---|
| Python | 3.12 (3.11 minimum) with `venv` and `pip` | Yes | Runs the backend. |
| SQLite with FTS5 | Any official Python build | Yes | The knowledge module refuses to start without FTS5. |
| Git | Any | Yes | Gets the code. |
| Node.js and npm | Node 22 (22.12 or later; `scripts/doctor.py` also accepts 20.19+, but `frontend/package.json` requires `>=22` and CI uses 22) | To build or develop the interface | `scripts/setup.py` runs `npm ci` when `npm` is found. Install it as described in the [frontend README, section 2](../frontend/README.md#2-prerequisites) before running `setup.py`, or pass `--skip-frontend`. |
| Tesseract 5 with `ara`, `fra`, `eng` | System package | Optional | OCR of scanned PDFs. Without it, text PDFs are still ingested and scanned pages are flagged "to review". |
| Pango (`libpango-1.0-0`, `libpangoft2-1.0-0`) | System package | Optional | Full layout of PDF reports (WeasyPrint). Without it a pure-Python fallback renders PDFs with less layout. |
| Docker with the NVIDIA container toolkit | Any recent | Only for model servers in Docker (section 5.3) | Not needed to run the backend. |
| Embeddings server | OpenAI-compatible (Ollama or vLLM) | Yes, to publish a knowledge base | Section 5.1. |
| Generation server | OpenAI-compatible (Ollama or vLLM) | Only for real-model (`ai` mode) exercises | Section 5.2. |

Application machine: the application itself is light (one process, SQLite); no sizing figure has been measured for it. Do not size the machine that hosts the models from a table: measure it (section 5.4). `scripts/doctor.py` warns when the data folder has less than 5 GB free.

### 2.1 Ubuntu and Debian

1. Install the system packages. `python3-venv` is required on Debian and Ubuntu to create virtual environments.

   ```bash
   sudo apt update
   sudo apt install git python3-venv tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng tesseract-ocr-ara libpango-1.0-0 libpangoft2-1.0-0
   ```

2. Check the versions.

   ```bash
   python3 --version        # 3.11 or later
   tesseract --list-langs   # must list ara, eng and fra
   ```

3. Ubuntu 22.04 ships Python 3.10, which is too old. On the demonstration instance Python 3.12 was added from the `deadsnakes` package source, then called explicitly as `python3.12`:

   ```bash
   sudo add-apt-repository -y ppa:deadsnakes/ppa
   sudo apt-get update
   sudo apt-get install -y python3.12 python3.12-venv python3-pip
   python3.12 --version
   ```

4. Never use `sudo` with `pip` or `npm`. Next: section 3.1 (get the code), then install Node (frontend README, section 2), then section 3.2.

### 2.2 macOS (Homebrew)

1. Install Homebrew from <https://brew.sh> if it is missing, then:

   ```bash
   brew install git python@3.12 tesseract tesseract-lang pango
   ```

2. Check the versions.

   ```bash
   python3.12 --version
   tesseract --list-langs   # must list ara, eng and fra
   ```

3. Call `python3.12` explicitly in the next sections so that the virtual environment uses 3.12. Next: section 3.1 (get the code), then install Node (frontend README, section 2), then section 3.2.

### 2.3 Windows (installers and PowerShell)

1. Install Git for Windows from <https://git-scm.com/download/win>.
2. Install Python 3.12 from <https://www.python.org/downloads/windows/> with "Add Python to PATH" ticked. Check in a new PowerShell window:

   ```powershell
   python --version
   ```

3. Optional OCR: install Tesseract with the UB Mannheim installer (<https://github.com/UB-Mannheim/tesseract/wiki>) with the French and Arabic languages ticked, then add its folder to `PATH`. Check:

   ```powershell
   tesseract --list-langs   # must list ara, eng and fra
   ```

   If the language data live elsewhere, set `ALERTE_TESSDATA_DIR` (section 4) to an absolute path written with forward slashes, for example `C:/Program Files/Tesseract-OCR/tessdata`.
4. Optional Pango: without it PDF reports use the fallback renderer. For the full layout, install GTK/Pango through MSYS2 as described in the WeasyPrint documentation (<https://doc.courtbouillon.org/weasyprint/stable/first_steps.html>).
5. After getting the code (section 3.1), install Node as described in the frontend README, section 2.
6. Call the virtual environment's interpreter directly (`.\.venv\Scripts\python`) instead of activating it: this avoids PowerShell script-execution-policy problems with `Activate.ps1`. Use `curl.exe`, not the PowerShell alias `curl`, for the checks in section 7.

Next: section 3.

## 3. Install the backend

### 3.1 Get the code

```bash
git clone --branch Rudy <repository-url> ALERTE
cd ALERTE/alerte-platform
```

The code described here is on branch `Rudy` until it is merged into `main`; after the merge, drop `--branch Rudy`. All commands below run from `alerte-platform/` unless stated otherwise.

### 3.2 Install with `scripts/setup.py` (recommended)

Run from `alerte-platform/`. The script uses the Python standard library only and is the same on the three systems.

```bash
python3 scripts/setup.py                       # Linux
python3.12 scripts/setup.py                    # macOS, and Ubuntu 22.04 with python3.12 added
python3.12 scripts/setup.py --skip-frontend    # backend only (demonstration instance: the interface is built separately)
```

```powershell
python scripts\setup.py                        # Windows (PowerShell)
```

| Option | Effect |
|---|---|
| `--python <path>` | Interpreter used to create the virtual environment (default: the interpreter running the script). Must be 3.11 or later; otherwise the script prints a message and exits with status 2. |
| `--skip-frontend` | Skip `npm ci`. |
| `--prod` | Install `requirements.txt` instead of `requirements-dev.txt` (no pytest, no ruff). |

`setup.py` has no `--dev` option: development dependencies are the default and `--prod` removes them.

What it does, in order:

1. Creates `backend/.venv` if absent (never a global install, never `sudo`).
2. Runs `pip install --upgrade pip`, then `pip install -r requirements-dev.txt` (or `requirements.txt` with `--prod`) inside that environment. `requirements.txt` pins the direct dependencies listed in `requirements.in`; do not edit it by hand.
3. Copies `.env.example` to `backend/.env` only if `backend/.env` does not exist. It never overwrites an existing file.
4. Runs `npm ci` in `frontend/` with the active Node. If `npm` is not found it prints a message and continues: the script still exits with status 0, so check that `frontend/node_modules` exists when you need the interface.

Expected result: the last lines are `Installation complete. To check it: python scripts/doctor.py` and `Start in development mode: python scripts/dev.py`.

Check:

```bash
ls backend/.venv backend/.env frontend/node_modules   # Windows: dir backend\.venv, backend\.env, frontend\node_modules
python3 scripts/doctor.py                             # Windows: python scripts\doctor.py
```

`doctor.py` ends with `0 blocking issue(s).` once the environment is correct (section 7.4). Next: section 4.

### 3.3 Manual equivalent

Use this instead of `setup.py` when you want control of each step.

```bash
cd alerte-platform/backend
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt     # requirements.txt for a runtime-only install
cp -n ../.env.example .env                                  # -n: never overwrites an existing .env
```

```powershell
cd alerte-platform\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item ..\.env.example .env }
```

Calling `.venv/bin/python` (Windows: `.venv\Scripts\python`) is equivalent to activating the environment. Install the interface dependencies separately (frontend README, section 3).

### 3.4 Database and data folder

There is no manual database step. At start-up the backend creates the data folder and its sub-folders (`db/`, `blobs/`, `vector/`, `anchors/`, `exports/`, `blobs/knowledge_sources/`), then applies the Alembic migrations (`alembic upgrade head`; the revisions are in `migrations/versions/`) to the SQLite file `<data dir>/db/alerte.sqlite`. The ledger signing key is created in `<data dir>/keys/ledger-ed25519.pem` the first time it is needed.

To apply the migrations without starting the server, run from `backend/`:

```bash
.venv/bin/python -m alembic upgrade head
```

**Before upgrading an existing installation, copy `<data dir>/db/alerte.sqlite` (and its `-wal` / `-shm` files, with the server stopped).** Revision `0005_token_parent` adds one nullable column, `access_token.parent_token_id`, which records which token created which (revoking a parent then revokes all its descendants; tokens created before the revision have an unknown parent and keep working as roots). The migration is additive and runs automatically at the next start; code older than this revision cannot run on a database that has been migrated, so restore the copy if you go back.

The installation does not provide knowledge bases (the source PDFs are not in the repository) and does not install any model.

## 4. Configure the backend

### 4.1 How `.env` is read

- The file is `backend/.env`, created by `setup.py` from `.env.example`. Never commit it: Git ignores `.env` and `.env.*`.
- The backend and the command line (`python -m app.cli`) always read `backend/.env`: its path is resolved from the location of the code (`default_env_file()` in `app/core/config.py`), not from the folder you are in. Setting `ALERTE_ENV_FILE` points them to another file. Paths **inside** the file are still relative to the current working directory: `ALERTE_DATA_DIR` defaults to `./data`, so started from `alerte-platform/` the backend would open `alerte-platform/data` instead of `backend/data` (both folders can exist) while still reading `backend/.env`. Run them from `alerte-platform/backend/` and put an absolute path in `ALERTE_DATA_DIR`. `scripts/dev.py` changes into `backend/` itself. (Verification level: code read and `tests/test_env_file_path.py`; not re-run for this edit.)
- A variable already set in the shell takes precedence over the file.
- The file is read once at start-up: restart the backend after any edit. The exception is the names that a model profile points to (for example `ALERTE_LLM_AWS_BASE_URL`), which are looked up again when the file changes.
- Unknown keys are ignored.
- Do not set a variable to an empty value to mean "unset": comment the line out (`# ALERTE_X=`). An empty value may be read as an empty string and can break numeric or path settings.
- `scripts/dev.py` always sets `ALERTE_DATA_DIR` from its `--data-dir` option (default `backend/data`), so a value in `.env` is ignored when you start with `dev.py`.
- Secrets (API keys) belong only in `backend/.env` or the shell environment. Logs mask bearer tokens and API keys.

### 4.2 Variables read from `backend/.env` or the environment

All are read by `app/core/config.py` and prefixed `ALERTE_`. Defaults are the values in the code.

**Data**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_DATA_DIR` | `./data` (relative to the working directory) | Root of all data: database, blobs, vectors, anchors, exports, keys. Prefer an absolute path outside the repository. | No |
| `ALERTE_DB_URL` | SQLite file `<data dir>/db/alerte.sqlite` | SQLAlchemy URL. The code is written for SQLite; no other database is supported or tested. Leave unset. | No |
| `ALERTE_UPLOAD_MAX_MB` | `100` | Maximum size of an imported file, in MB. | No |

**Generation server**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_LLM_MODE` | `openai_compat` | Default provider: `openai_compat` (real model), `scripted` (deterministic rules, no AI) or `cassette` (replay of recorded answers; the application cannot record one, so this mode is not usable in practice). Also the provider of agents that have no model profile. | No |
| `ALERTE_LLM_BASE_URL` | none | Base URL of the generation server, ending in `/v1`. | Yes, for `ai` mode |
| `ALERTE_LLM_MODEL` | none | Exact name of the served model. Ollama: `name:tag` as printed by `ollama list`. vLLM: the `--served-model-name`. | Yes, for `ai` mode |
| `ALERTE_LLM_API_KEY` | none | Key of the generation server. Secret. | Only if the server requires one |
| `ALERTE_LLM_TIMEOUT_S` | `120.0` | Time limit of one model call, in seconds. | No |
| `ALERTE_MAX_LLM_CALLS` | `199` | Default model-call budget per exercise. The budget set in the exercise form takes precedence. | No |

**Embeddings server**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_EMBED_BASE_URL` | none | Base URL of the embeddings server, ending in `/v1`. | Yes, to publish a knowledge base |
| `ALERTE_EMBED_MODEL` | none | Embeddings model name, for example `bge-m3`. | Yes, with the URL |
| `ALERTE_EMBED_API_KEY` | none | Key of the embeddings server. Secret. | Only if the server requires one |
| `ALERTE_EMBED_PROVIDER` | `openai_compat` | `openai_compat` (real) or `fixture` (fake vectors, for tests only; never for a real base). | No |
| `ALERTE_EMBED_BATCH_SIZE` | `16` | Passages per request. Use 1 to 4 on a slow machine. | No |
| `ALERTE_EMBED_TIMEOUT_S` | `60.0` | Time limit of one embeddings request, in seconds. Raise it on a CPU-only machine with long passages (the example file suggests 300). | No |

**OCR**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_TESSDATA_DIR` | none (system Tesseract) | Folder holding `ara.traineddata`, `fra.traineddata`, `eng.traineddata`. Use an absolute path; a relative path depends on the launch folder (`doctor.py` warns about it). | No |
| `ALERTE_OCR_LANGS` | `ara+fra+eng` | OCR languages joined by `+`. | No |

**Execution**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_MAX_CONCURRENT_EXERCISES` | `2` | Exercises running at the same time. | No |
| `ALERTE_JOB_WORKERS` | `2` | Background job threads (ingestion, embeddings, exports). | No |
| `ALERTE_LOG_LEVEL` | `INFO` | Log level. | No |
| `ALERTE_LOG_JSON` | `true` | JSON logs; `false` gives readable text. | No |

**Security**

| Name | Default | Role | Required |
|---|---|---|---|
| `ALERTE_CORS_ORIGINS` | `http://localhost:5173` | Allowed browser origins, comma separated. Matters only when the browser origin differs from the backend's (not when the backend serves the built interface). | No |
| `ALERTE_BOOTSTRAP_ENABLED` | `false` | Allows creating a workspace without an owner token even when one already exists. The first workspace is always allowed. | No |
| `ALERTE_SIGNING_KEY_PATH` | none; `<data dir>/keys/ledger-ed25519.pem` is created if absent | Ed25519 key (PEM) that signs the ledger anchors. Secret. | No |
| `ALERTE_EVAL_OPERATOR_KEY_SHA256` | none | SHA-256 fingerprint (64 hex characters) of the evaluation operator key. Without it nobody can seal T3 fixtures or read T3 details (fails closed). The operator is an `owner` token sending the header `X-Alerte-Eval-Operator: <key>`; the interface never sends it, so this is API only. Generate without leaving the key in the shell history: `read -rs K; printf '%s' "$K" \| sha256sum; unset K` (macOS: `shasum -a 256`). See the [testing guide, section 14.4](../docs/ALERTE_TESTING_GUIDE.md). | Only to use T3 |
| `ALERTE_LLM_ENDPOINT_REFS` | none | Extra names a model profile may use as `endpoint_ref` (comma separated). Allowed without it: `ALERTE_LLM_BASE_URL` and any `ALERTE_LLM_<NAME>_BASE_URL`. The value of a name is a URL; a profile stores the name, never a URL. Read from the environment or from `.env`. | No |

### 4.3 Variables read only from the process environment

Four variables are read directly from the process environment and have **no effect in `backend/.env`**. Export them in the shell that starts the backend:

| Name | Default | Role |
|---|---|---|
| `ALERTE_EMBED_REVISION` | empty | Embedder fingerprint field. |
| `ALERTE_EMBED_RUNTIME` | empty (`openai-compat` is used) | Embedder fingerprint field (runtime label). |
| `ALERTE_EMBED_QUANTIZATION` | empty | Embedder fingerprint field (quantisation label). |
| `ALERTE_AUTHORITY_SPREAD` | `0.0` | Strength of the source-authority weight in search ranking (0 is neutral, 1 is full). Read once at import. |

```bash
export ALERTE_EMBED_REVISION=<value>        # PowerShell: $env:ALERTE_EMBED_REVISION="<value>"
```

Changing any of the first three changes the embedder fingerprint: existing vectors are refused (`kb.embedder_mismatch`) and the knowledge base must be vectorised again in full. `backend/scripts/build_kb_from_pdfs.py` copies `backend/.env` into its own environment, so a build run through that script could see these variables while the server does not; if you ever set them, set them in the shell for both.

### 4.4 Variables of tools and scripts

| Name | Read by | Role |
|---|---|---|
| `ALERTE_LLM_LOCAL_BASE_URL`, `_MODEL`, `_API_KEY`; `ALERTE_LLM_AWS_BASE_URL`, `_MODEL`, `_API_KEY` | `scripts/llm_target.py`, model profiles | Presets written by `llm_target.py` (section 5.4). Do not write them by hand. A model profile may use as address only `ALERTE_LLM_BASE_URL`, an `ALERTE_LLM_<NAME>_BASE_URL` or a name listed in `ALERTE_LLM_ENDPOINT_REFS` (section 4.2); a key name must be `ALERTE_LLM_*API_KEY` and pair with the address (testing guide, section 7.5). |
| `ALERTE_ENV_FILE` | backend (`app/core/config.py`), `scripts/llm_target.py` | Alternative `.env` file for the backend and its model-name lookups; `llm_target.py` also writes it (default `backend/.env`). `scripts/doctor.py` ignores it and always reads `backend/.env`. |
| `ALERTE_TOKEN` | `backend/scripts/ledger_tamper_demo.py` | API token for that script. Pass it by environment, never as an argument. |
| `ALERTE_LEGACY_DIR` | legacy scripts under `backend/scripts` | Folder of the old prototype. Not used by the rebuilt application. |
| `NVM_DIR` | `scripts/doctor.py` | Where to find Node versions installed with nvm (default `~/.nvm`). |
| `PYTHONUTF8` | set to `1` by `scripts/dev.py` | None to do. |
| `ALERTE_API_URL`, `VITE_API_BASE` | frontend | Read by the Vite dev server and build, not by the backend. See the [frontend README, section 4](../frontend/README.md#4-configure-the-frontend) and section 6.1 below (trap of `dev.py --port`). |

### 4.5 Minimal `.env`

Embeddings are required to publish any knowledge base; generation is needed only for `ai` mode. With one local Ollama serving both (wiring test only):

```ini
ALERTE_DATA_DIR=<absolute-data-folder>
ALERTE_EMBED_BASE_URL=http://localhost:11434/v1
ALERTE_EMBED_MODEL=bge-m3
ALERTE_LLM_BASE_URL=http://localhost:11434/v1
ALERTE_LLM_MODEL=<exact name from `ollama list`>
```

For the demonstration instance (vLLM on port 8000 with a key, Ollama on port 11434, data folder outside the repository; the folder path is an example):

```ini
ALERTE_DATA_DIR=/home/ubuntu/alerte-data
ALERTE_LLM_MODE=openai_compat
ALERTE_LLM_BASE_URL=http://127.0.0.1:8000/v1
ALERTE_LLM_MODEL=Qwen/Qwen2.5-14B-Instruct-AWQ
ALERTE_LLM_API_KEY=<api-key>
ALERTE_EMBED_BASE_URL=http://127.0.0.1:11434/v1
ALERTE_EMBED_MODEL=bge-m3
```

Edit the file in a text editor on a private screen; do not print it during a shared session. Restart the backend, then run `python3 scripts/doctor.py` (section 7.4).

## 5. Model servers

The backend never installs or stores a model: it calls OpenAI-compatible servers by URL. Two roles exist and one Ollama can fill both:

- The embeddings server is required to publish any knowledge base, and therefore to run any exercise, scripted or not.
- The generation server is required only for real-model (`ai` mode) exercises. At exercise preparation, an unreachable or misnamed generation model blocks the launch.

### 5.1 Embeddings server (required to publish a knowledge base)

Without `ALERTE_EMBED_BASE_URL` and `ALERTE_EMBED_MODEL`, search is lexical only (reported as degraded) and publishing a base is refused while vectors are incomplete. `/ready` stays `true` without an embeddings server (section 7.2), so a green `/ready` does not prove it. Keep the same embeddings model and settings that built a knowledge base; a different fingerprint is refused (`kb.embedder_mismatch`) and forces a full re-vectorisation.

The reference model is `bge-m3`, served by Ollama.

1. Install Ollama from <https://ollama.com/download>, which gives the current installer or command for Linux, macOS and Windows. Its FAQ (<https://docs.ollama.com/faq>) covers how to set server variables on each system.
2. Download the model and read its exact name:

   ```bash
   ollama pull bge-m3
   ollama list
   ```

3. Set `ALERTE_EMBED_BASE_URL=http://localhost:11434/v1` and `ALERTE_EMBED_MODEL=bge-m3` in `backend/.env` (section 4.5), then restart the backend.
4. Check that the server answers and serves the model (on Windows use `curl.exe`):

   ```bash
   curl http://localhost:11434/v1/models
   python3 scripts/doctor.py
   ```

   Expected: a JSON list that includes `bge-m3`; `doctor.py` reports the embeddings server as reachable with the model served.

A CPU is enough for queries; building a base on CPU is slow (not measured). On a slow machine lower `ALERTE_EMBED_BATCH_SIZE` and raise `ALERTE_EMBED_TIMEOUT_S`.

### 5.2 Generation server (real-model exercises)

`scripted` mode needs no generation server. For `ai` mode:

1. Serve a model with Ollama (as in section 5.1) or with vLLM (section 5.3). Real decision quality needs an NVIDIA GPU whose memory exceeds the weights of the chosen model plus the context cache plus a margin; determine the margin by measurement (section 5.4), not by the model's name.
2. Give the server a context of at least 8 192 tokens. Agent prompts are about 3 000 to 4 000 tokens plus output; Ollama defaults to 4 096 tokens on a machine without a large GPU (<https://docs.ollama.com/context-length>), which truncates the prompts and makes the JSON output invalid. Set `OLLAMA_CONTEXT_LENGTH=8192` in the Ollama server's environment; how to do that on each system is in the Ollama FAQ. This applies only when Ollama serves generation: the embeddings model works with the default.
3. Download the model and copy its exact name (`name:tag`):

   ```bash
   ollama pull <model>
   ollama list
   ```

   A small model such as `qwen2.5:1.5b-instruct` checks the technical chain only, never decision quality. In earlier local tests on a 4-core machine without a GPU it took about 15 to 33 seconds per call.
4. Set `ALERTE_LLM_BASE_URL` (ending in `/v1`) and `ALERTE_LLM_MODEL` (the exact name), plus `ALERTE_LLM_API_KEY` if the server requires a key. Restart the backend.
5. Check:

   ```bash
   curl http://localhost:11434/v1/models        # vLLM with a key: add -H "Authorization: Bearer <api-key>"
   python3 scripts/doctor.py
   ```

   A reachable server that does not serve the model named in `ALERTE_LLM_MODEL` is reported as BLOCKING by `doctor.py`; an unreachable server is only a warning. The interface can also test a model profile (Agents page, **Test connection**).

Ollama has no authentication. Keep it on localhost and reach it from another machine through an SSH tunnel; exposing it with `OLLAMA_HOST=0.0.0.0:11434` leaves it open to the network.

### 5.3 Remote GPU model server on Linux/Docker (as run on the demonstration instance)

The demonstration instance was an AWS `g5.2xlarge` (NVIDIA A10G 24 GB GPU, 8 vCPU, about 31 GB RAM, Ubuntu 22.04, region `eu-central-1`). The `docker run` options below are the ones used on it on 28 Nov 2026; here the key is typed with `read -rs` (on 28 Nov it was read from a root-only file on the instance). vLLM and Ollama run in Docker on the same GPU, each bound to `127.0.0.1`; the application runs on the same machine (section 6.3) and talks to them over localhost. Starting and stopping the instance, the SSH tunnel and the operation of the demonstration are in the [testing guide](../docs/ALERTE_TESTING_GUIDE.md), section 16.

Prerequisites on the instance: an NVIDIA driver, Docker and the NVIDIA container toolkit (the image used for the demonstration, a Deep Learning Base OSS Nvidia Driver GPU AMI, provides all three), and tens of gigabytes of free disk for the weights (the repository's AWS script checked for 35 GB). Check the GPU:

```bash
nvidia-smi
```

Choose an API key for vLLM and keep it in a root-only file; do not display it. On the demonstration instance the key was stored as a line `VLLM_API_KEY=<key>` in the root-only file `/etc/alerte-vllm.env` and loaded with `KEY=$(sudo sed -n 's/^VLLM_API_KEY=//p' /etc/alerte-vllm.env)` (as on 28 Nov 2026); on a new machine, type it with `read -rs` as below. Then, on the instance:

**vLLM (generation)**

```bash
read -rs VLLM_API_KEY; export VLLM_API_KEY     # type or paste the key; nothing is echoed
docker run -d --name alerte-vllm --restart unless-stopped --gpus all --ipc=host \
  -p 127.0.0.1:8000:8000 -v /opt/hf-cache:/root/.cache/huggingface \
  vllm/vllm-openai:v0.8.5 \
  --model Qwen/Qwen2.5-14B-Instruct-AWQ --served-model-name Qwen/Qwen2.5-14B-Instruct-AWQ \
  --max-model-len 8192 --gpu-memory-utilization 0.75 --api-key "$VLLM_API_KEY"
```

Create or replace: this starts a new container named `alerte-vllm`; if one already exists, `docker rm -f alerte-vllm` stops it first, which stops the generation server. Do not do that during an exercise. The first start downloads the weights into `/opt/hf-cache` (duration not measured). Wait for the server, then check it without printing the key:

```bash
docker logs -f alerte-vllm 2>&1 | grep -m1 -E "startup complete|Error|error"
docker logs --tail 40 alerte-vllm 2>&1 | grep -vi api_key   # on failure; the first lines of the log can contain the start-up arguments, including the key
curl -s -H "Authorization: Bearer $VLLM_API_KEY" http://127.0.0.1:8000/v1/models | head -c 120
unset VLLM_API_KEY
```

Expected: a JSON list naming `Qwen/Qwen2.5-14B-Instruct-AWQ`. vLLM was given 75 % of the GPU (`--gpu-memory-utilization 0.75`) to leave about 5 GB for Ollama on the same card. After the relaunch, `nvidia-smi --query-gpu=memory.used,memory.total --format=csv` reported 17 845 of 23 028 MiB in use (measured on the demonstration instance on 28 Nov 2026; not stored in a repository file).

Warning: the key is an argument of the container, so `docker inspect alerte-vllm`, `docker ps --no-trunc` and `ps` display it. Never run them on a screen that others can see, nor during an exercise or a recording. The repository's `scripts/aws/setup_vllm.sh` is not what was run on the instance and is not recommended: it prints the key in clear text, fixes the GPU share at 0.92 and defaults to a 32B model.

**Ollama (embeddings)**

```bash
docker run -d --name ollama --restart unless-stopped --gpus all \
  -p 127.0.0.1:11434:11434 -v ollama:/root/.ollama ollama/ollama
docker exec ollama ollama pull bge-m3
curl -s http://127.0.0.1:11434/v1/models | head -c 200
```

Expected: a JSON list naming `bge-m3`. No context setting is needed for embeddings.

**Application on the instance.** Get the code with `git clone <repository-url>` (or `git pull` in an existing clone), run `python3.12 scripts/setup.py --skip-frontend`, install Node 22 with nvm (frontend README, section 2), then in `frontend/` run `npm ci` and `npm run build` (frontend README, sections 3 and 7), write the `.env` of section 4.5 by hand, and start the backend on port 8010 (section 6.3).

The containers carry `--restart unless-stopped`, so they restart with the instance; the application does not (no service unit is provided) and must be started again by hand. `deploy/compose.models.yml` and `deploy/compose.models.gpu.yml` are alternative Compose files for the same servers; they were not used on the instance and have not been run by the team. In `compose.models.yml`, set `VLLM_MODEL` explicitly: the served model name has no default.

### 5.4 Measuring a model server

Three scripts help to choose and check a model machine. All run from `alerte-platform/` and use the standard library only.

**`scripts/hardware_probe.py`** reports facts (system, CPU, RAM, GPU, VRAM, disk, tools); it measures no performance.

```bash
python3 scripts/hardware_probe.py --label <short-label> --out <output-folder>   # --no-write: print only
```

It writes `alerte-hardware-<label>.txt` and `.json` in the output folder (default: current folder). The report contains no machine name, user name, IP address or secret by design; read it before sharing it. Its only network access is a local GET on `http://localhost:11434` that lists Ollama model names.

**`scripts/llm_bench.py`** measures the latency of a generation server with a load like an agent activation:

```bash
python3 scripts/llm_bench.py --url <base-url>/v1 --model <exact-served-name> --calls 5 --parallel 2
```

Options: `--key` (API key; it is never printed or written, but it stays in your shell history), `--calls` (default 3), `--parallel` (default 1), `--prompt-tokens` (default 3500), `--max-tokens` (default 300), `--timeout` (default 600), `--out <file.json>` (report without URL or key). It prints median latency, tokens and throughput, and warns when the server appears to have truncated the prompt (for Ollama: `OLLAMA_CONTEXT_LENGTH` too low). It measures speed, not answer quality.

**`scripts/llm_target.py`** switches the generation server between a "local" and an "aws" preset stored in `backend/.env`. It is optional: on the demonstration instance `backend/.env` was edited by hand.

```bash
python3 scripts/llm_target.py status
python3 scripts/llm_target.py init-aws --url <base-url>/v1 --model <exact-name> --key <api-key>
python3 scripts/llm_target.py aws [--force]
python3 scripts/llm_target.py local
```

`init-aws` writes the `ALERTE_LLM_AWS_*` preset; `aws` and `local` copy a preset into the active `ALERTE_LLM_BASE_URL`, `ALERTE_LLM_MODEL`, `ALERTE_LLM_API_KEY` (`aws` refuses a server that does not answer unless `--force`). Embeddings never change. Restart the backend after any switch.

Warning: this script writes `backend/.env`, even for `status`.

- On first use every sub-command copies the active generation settings into the `ALERTE_LLM_LOCAL_*` preset if it is empty, after taking a backup. If the active `ALERTE_LLM_BASE_URL` is itself empty, the preset stays empty and each run creates one more backup.
- Each change creates a full copy `backend/.env.bak-<date>-<time>-<microseconds>` (permissions 600). These copies contain every key that was in `backend/.env`; nothing purges them. Never share or archive them, and delete old ones yourself.
- `--key` appears in the shell history and in the process list.
- The script exits with an error if `backend/.env` does not exist.

## 6. Start the backend

Section 7 verifies the start. Before starting, check that `scripts/doctor.py` reports no blocking issue, that `backend/.env` is edited, and that the ports are free (8000 for the API, 5173 for the Vite dev server).

### 6.1 Backend and frontend together (development)

Run from `alerte-platform/`:

```bash
python3 scripts/dev.py                          # Linux, macOS (python3.12 if needed)
python3 scripts/dev.py --no-frontend            # backend only
python3 scripts/dev.py --port 8010 --data-dir <absolute-data-folder>
python3 scripts/dev.py --host                   # also expose the interface on the local network
```

```powershell
python scripts\dev.py                           # Windows (PowerShell)
```

| Option | Default | Effect |
|---|---|---|
| `--port` | `8000` | Backend port. |
| `--no-frontend` | off | Do not start Vite. |
| `--host` | off | Starts Vite with `--host` so other devices on the local network can open the interface. The backend stays on localhost, reached through the Vite proxy. |
| `--data-dir` | `backend/data` | Sets `ALERTE_DATA_DIR` for the backend; overrides `.env`. |

`dev.py` runs `python -m uvicorn app.main:app_factory --factory --reload --timeout-graceful-shutdown 3 --port <port>` from `backend/` with the backend virtual environment, and `npm run dev` from `frontend/`. If `backend/.venv` is missing it exits with status 2 and asks you to run `setup.py`. If `npm` is not found it prints a message and starts the backend alone.

Expected result: `API: http://localhost:8000/api/v1/docs   |   Frontend: http://localhost:5173`. With `--host` it also prints the local-network address.

Trap: `dev.py` does not pass `--port` to the Vite proxy, which targets `http://localhost:8000` unless `ALERTE_API_URL` is set. With any other port, export the variable in the shell before `dev.py`:

```bash
export ALERTE_API_URL=http://localhost:8010          # PowerShell: $env:ALERTE_API_URL="http://localhost:8010"
python3 scripts/dev.py --port 8010
```

Do not use `dev.py` on the demonstration instance (auto-reload is for development).

### 6.2 Backend alone

Run from `alerte-platform/backend/`. The application is started through its factory; `app.main:app` does not exist, whatever the docstring at the top of `app/main.py` says.

```bash
cd alerte-platform/backend
.venv/bin/python -m uvicorn app.main:app_factory --factory --reload --timeout-graceful-shutdown 3 --port 8000    # development
.venv/bin/python -m uvicorn app.main:app_factory --factory --host 127.0.0.1 --port 8000                         # no reload
```

```powershell
cd alerte-platform\backend
.\.venv\Scripts\python -m uvicorn app.main:app_factory --factory --host 127.0.0.1 --port 8000
```

The working directory matters (section 4.1): `backend/.env` is always read, but a relative `ALERTE_DATA_DIR` (the default `./data`) is resolved from the folder where the server starts. Started from `alerte-platform/`, it uses `alerte-platform/data`, another database. Use an absolute `ALERTE_DATA_DIR`.

To serve the interface and the API from this one process, build the interface first (frontend README, section 7). The backend serves `frontend/dist` at `/` only if the folder exists when the process starts: restart after every new build. `--host 0.0.0.0` exposes the port to the network without TLS; prefer `127.0.0.1` behind an SSH tunnel or a TLS proxy.

### 6.3 Start on the demonstration instance

vLLM occupies port 8000 on the instance, so the application uses port 8010. Run inside `tmux` so that an SSH disconnection does not stop it:

```bash
tmux new -s alerte
cd ~/ALERTE/alerte-platform/backend && source .venv/bin/activate
python -m uvicorn app.main:app_factory --factory --host 127.0.0.1 --port 8010 2>&1 | tee -a ~/uvicorn.log
```

Detach with `Ctrl+B` then `D`; reattach with `tmux attach -t alerte`. The log masks bearer tokens and API keys. Check with `curl http://127.0.0.1:8010/api/v1/health`.

## 7. Verify the backend

Use the port you started (8000 by default, 8010 on the instance). On Windows use `curl.exe`.

### 7.1 Process alive

```bash
curl http://localhost:8000/api/v1/health
```

Expected: `{"status":"ok"}`.

### 7.2 Ready

```bash
curl http://localhost:8000/api/v1/ready
```

Expected: HTTP 200 with `{"ready": true, "checks": {...}}`; HTTP 503 if a check fails. It reports `database`, `data_dir` and the knowledge module (`fts5`, `chunks`, `fts_rows`, and `embedder` with `configured` true or false). If `fts_rows` differs from `chunks`, `ready` is false and the message asks for a re-index. It is not a model health check: it stays true without an embeddings server and never probes the generation server.

After a first start the data folder contains `db/`, `blobs/`, `vector/`, `anchors/`, `exports/` (and `keys/` once the signing key exists).

### 7.3 API documentation

Open `http://localhost:8000/api/v1/docs` (Swagger UI). The schema is at `/api/v1/openapi.json`. If the interface is served by this process, `<url>/access` opens the page to create a workspace or sign in with a token.

### 7.4 `scripts/doctor.py`

Run from `alerte-platform/`:

```bash
python3 scripts/doctor.py                  # full check (Windows: python scripts\doctor.py)
python3 scripts/doctor.py --backend-only   # skip the Node check
python3 scripts/doctor.py --strict         # warnings also make the exit status 1
```

Each line is `[symbol] LEVEL  title`, with an indented hint when there is one. `OK` passed; `INFO` is information; `WARNING` means a feature is degraded or unconfigured and startup is still possible; `BLOCKING` must be fixed. The last line is `N blocking issue(s).`; the exit status is 0 without blocking issues and 1 otherwise (with `--strict`, warnings count too).

It checks Python (at least 3.11) and the backend virtual environment (imports `fastapi`, `sqlalchemy`, `chromadb`); Node and `frontend/node_modules` (unless `--backend-only`); Tesseract and its `fra`, `ara`, `eng` languages; WeasyPrint; the generation server (only when `ALERTE_LLM_MODE` is `openai_compat`) and the embeddings server, including whether the exact model name is served; the data folder (writable, at least 5 GB free); and Docker or Podman. A served-model mismatch on a reachable generation server is blocking; an unreachable server is a warning. It reads `backend/.env` into its own process without overriding variables already set, never prints keys, and creates the data folder if missing (it writes then deletes a `.doctor` probe file in it). With the relative default `./data` of `.env.example`, `doctor.py` (run from `alerte-platform/`) checks and creates `alerte-platform/data`, not `backend/data`: set an absolute `ALERTE_DATA_DIR`.

Expected: `0 blocking issue(s).` and exit status 0 (`echo $?`).

### 7.5 Common problems

| Symptom | Cause and fix |
|---|---|
| Port already in use at start | Another process holds the port. Find it (section 8) or start on another port; with `dev.py` also set `ALERTE_API_URL` (section 6.1). |
| An `.env` change has no effect | `.env` is read once at start-up: restart the backend. |
| Empty data or a different database than expected | A relative `ALERTE_DATA_DIR` (the default `./data`) was resolved from another folder (section 4.1). Put an absolute path in `backend/.env` and start from `alerte-platform/backend/`. |
| The log line `Could not get FontBBox from font descriptor` while reading PDFs | Harmless noise of the PDF library (`pdfminer`); the text is extracted anyway. |
| `doctor.py` warns that Tesseract languages are missing | Install the `fra`, `ara`, `eng` packs or set an absolute `ALERTE_TESSDATA_DIR`. Without OCR, scanned pages are flagged "to review". |
| `doctor.py` warns that WeasyPrint is unavailable | Pango is missing (section 2). PDF reports use the fallback renderer. |
| Model server check shows HTTP 401 or 403 | Missing or wrong API key: set `ALERTE_LLM_API_KEY` or `ALERTE_EMBED_API_KEY`. |
| Blank page after a frontend build | See the [frontend README, section 7](../frontend/README.md#7-build-for-production). |
| `localhost refused to connect` through an SSH tunnel to the instance | The tunnel dropped; reopen it (testing guide, section 16). |

**Next step.** The backend answers: continue with the [testing guide](../docs/ALERTE_TESTING_GUIDE.md) (workspace and tokens, knowledge bases, agents, scenario, exercise). Before launching an exercise, follow its [checklist, section 10.8](../docs/ALERTE_TESTING_GUIDE.md#108-checklist-before-launching-consolidated-order).

## 8. Stop the backend

- Started with `dev.py`: press `Ctrl+C` in its terminal; it stops both processes.
- Started in a terminal or `tmux` session: press `Ctrl+C` there.
- Started elsewhere: find and stop the process.

  ```bash
  ss -ltnp | grep -E ':(8000|5173) '       # Linux: shows the process id
  kill <pid>
  ```

  ```powershell
  Get-NetTCPConnection -LocalPort 8000     # Windows: shows OwningProcess
  Stop-Process -Id <pid>
  ```

  On macOS, `lsof -i :8000` shows the process id.

Jobs that were running when the process stopped are marked `interrupted` at the next start. Stopping the application does not stop the model servers: stop a container with `docker stop alerte-vllm` or `docker stop ollama`, and only when nothing else uses it. The `unless-stopped` restart policy keeps a container that you stopped by hand stopped.

## 9. Prepare for offline use

A fully offline installation has not been validated: no run was made on a machine without Internet. What follows is the mechanism and the preparation it implies.

- The backend downloads no model and is configured with only two outside destinations: the generation server (`ALERTE_LLM_*`) and the embeddings server (`ALERTE_EMBED_*`). `ALERTE_EMBED_BASE_URL` is the single entry point of the embeddings client. The frontend loads no external font, script or CDN.
- Both servers can run on the same machine (`http://localhost:...`); with the weights already on disk they need no Internet.
- `scripted` mode calls no generation model, but it still needs published knowledge bases, and publication requires complete vectors: an embeddings server must be available when a base is built.

Download these on a connected machine first:

1. The software: `scripts/setup.py` dependencies, the interface build, the system packages of section 2, and the Docker images you use (`ollama/ollama`, `vllm/vllm-openai:v0.8.5`).
2. The embeddings model (`ollama pull bge-m3`, or `docker exec ollama ollama pull bge-m3`).
3. The generation model (`ollama pull <exact-tag>`, or the first start of the vLLM container, which downloads the weights).
4. The knowledge bases, built while the embeddings server is up, so that vectors are complete before publication.
5. For vLLM, Hugging Face's `HF_HUB_OFFLINE=1` prevents online look-ups at start-up. No script of this repository sets it and it has not been tested.

Where the weights are stored (the application never stores them):

| Server | Storage |
|---|---|
| vLLM on the demonstration instance | Host folder `/opt/hf-cache`, mounted at `/root/.cache/huggingface` in the container |
| Ollama in Docker on the instance | Docker named volume `ollama`, mounted at `/root/.ollama` |
| Ollama installed natively | Ollama's own folder; `OLLAMA_MODELS` moves it (see the Ollama FAQ) |

Check what is installed and served:

```bash
ollama list                                                      # exact model names and short digests
docker exec ollama ollama list                                   # same, Ollama in Docker
curl http://127.0.0.1:11434/v1/models                            # models served by Ollama
du -sh /opt/hf-cache                                             # size of the vLLM weight cache on the instance
docker image inspect vllm/vllm-openai:v0.8.5 --format '{{.Id}}'  # vLLM image identifier
```

To check integrity after copying to an offline machine, record the identifiers above (and `sha256sum <file>` of the weight files) on the connected machine and compare them on the other. The repository has no script that downloads, verifies or loads weights offline. Copy the weight folders and Docker images by your own means, then start the servers on the offline machine.

## 10. Automated tests

Run from `alerte-platform/backend/` with the virtual environment's interpreter (Windows: `.\.venv\Scripts\python`). The tests build their own data folder in a temporary directory and do not touch `backend/data`.

```bash
.venv/bin/python -m pytest                                 # whole suite
.venv/bin/python -m pytest -m "not model and not gpu" -q   # without real model servers
.venv/bin/python -m pytest tests/knowledge -q              # one module
.venv/bin/python -m ruff check app tests                   # lint
```

Markers: `model` (needs real generation or embeddings servers, set through `ALERTE_LLM_BASE_URL` and `ALERTE_EMBED_BASE_URL`), `gpu`, `ocr` (needs Tesseract and its languages), `slow`. Each test has a 300 s time limit. The tests use scripted providers and fixture embeddings: they check integration, not model quality. For the interface tests, see the [frontend README, section 9](../frontend/README.md#9-automated-tests).

`alerte-platform/.github/workflows/ci.yml` defines the same checks. GitHub runs only workflows located in `.github/workflows` at the repository root, so this file is not run automatically.

## 11. Docker

`deploy/` contains Docker files for the application that have not been built by the team; they are not a supported installation method. Docker for the model servers, as used on the instance, is in section 5.3.
