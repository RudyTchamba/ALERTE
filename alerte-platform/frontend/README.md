# ALERTE Frontend

Web interface of ALERTE (React, TypeScript, Vite). This document installs, configures, starts and verifies the frontend from a fresh clone. To test the application itself, follow the [ALERTE Testing Guide](../docs/ALERTE_TESTING_GUIDE.md). To install the backend, follow the [backend README](../backend/README.md).

## 1. Supported platforms

ALERTE has been run on Ubuntu (developer machine) and Ubuntu 22.04 (demonstration instance). The macOS and Windows steps follow each tool's documentation and the Windows handling in `scripts/setup.py` and `scripts/dev.py`; they have not been run by the team.

## 2. Prerequisites

| Tool | Version | Why |
|---|---|---|
| Node.js | 22.12 or later (`.nvmrc` in `alerte-platform/` and in `frontend/` contains `22`) | Vite and the test runner require it. `engines` in `package.json` says `>=22`, which also admits 22.0 to 22.11; those versions are too old. |
| npm | the one shipped with Node.js | installs the locked dependencies |
| git | any | gets the code |

Install Node.js with a version manager, then check it.

**Linux and macOS: nvm.** Install nvm first by following its README (<https://github.com/nvm-sh/nvm#installing-and-updating>), then open a new terminal. `nvm` is a shell function; in a non-interactive shell run `. ~/.nvm/nvm.sh` first.

```bash
nvm install 22
nvm use 22
node --version
```

After cloning (backend README, section 3.1), `nvm install` and `nvm use` run from `alerte-platform/` read the version from `.nvmrc`.

**Windows (PowerShell): nvm-windows or fnm.** Name the version explicitly.

```powershell
# nvm-windows (https://github.com/coreybutler/nvm-windows)
nvm install 22.12.0
nvm use 22.12.0
# or fnm (https://github.com/Schniz/fnm)
fnm install 22
fnm use 22
node --version
```

Expected result: `node --version` prints `v22.12.0` or later (`v22.x`). Never use `sudo` with `npm`. Next step: Section 3.

## 3. Install the frontend

If you followed the backend README, the code is already cloned and `scripts/setup.py` already ran `npm ci`: check that `frontend/node_modules/` exists and go to Section 4. Otherwise, get the code as described in the [backend README, section 3.1](../backend/README.md#31-get-the-code), then install the locked dependencies. `npm ci` installs exactly the versions in `package-lock.json` and replaces `node_modules/`; do not use `npm install`.

```bash
cd alerte-platform/frontend
npm ci
```

Expected result: `npm ci` ends without error and creates `frontend/node_modules/`. Next step: Section 4.

`python scripts/setup.py` (from `alerte-platform/`) also runs `npm ci` in `frontend/` after it installs the backend. It prints a message and still exits successfully if `npm` is not found, so check that `frontend/node_modules/` exists. See the [backend README, Section 3](../backend/README.md#3-install-the-backend).

## 4. Configure the frontend

The frontend has no configuration file. Two variables exist; both are optional.

| Variable | Read by | Default | Set it |
|---|---|---|---|
| `ALERTE_API_URL` | `vite.config.ts`, development server only | `http://localhost:8000` | in the shell, before `npm run dev` |
| `VITE_API_BASE` | `src/api/client.ts`, at build time | `/api/v1` | in the shell, before `npm run build` |

Neither variable belongs in `backend/.env`; the backend does not read them.

**`ALERTE_API_URL`: where the development proxy sends `/api`.** The development server on port 5173 forwards `/api` to the backend. Set the variable when the backend does not listen on `http://localhost:8000`, for example on another port or another machine.

```bash
export ALERTE_API_URL=http://localhost:8010
```

```powershell
$env:ALERTE_API_URL = "http://localhost:8010"
```

`scripts/dev.py --port <port>` starts the backend on that port but does not pass it to the frontend. With any port other than 8000, export `ALERTE_API_URL=http://localhost:<port>` in the shell before you run `dev.py` or `npm run dev`; otherwise the interface reports that the server cannot be reached.

**`VITE_API_BASE`: where the built interface calls the API.** The default `/api/v1` is a path on the same origin as the page. That is correct for the development proxy and for the production build served by the backend (Section 7). Set `VITE_API_BASE` only to build an interface that is hosted separately from the backend, for example `VITE_API_BASE=https://<api-host>/api/v1 npm run build`. The backend must then allow the interface's origin in `ALERTE_CORS_ORIGINS` (see the [backend README, Section 4](../backend/README.md#4-configure-the-backend)). One link on the audit page uses the fixed path `/api/v1/ledger/public-key` and ignores `VITE_API_BASE`.

**Interface language.** The interface starts in the language saved in the browser (`localStorage` key `alerte.lang`, set by the language switch). If none is saved, it starts in English; the browser language is not used. English and French are available. Operational data and corpus text stay in their original language.

Next step: Section 5.

## 5. Start the frontend

The backend must run for the interface to be useful (see the [backend README, Section 6](../backend/README.md#6-start-the-backend)). The frontend starts without it, but every call to `/api` fails.

**Option A: `npm run dev`.** Starts the Vite development server with hot reload on port 5173 and the `/api` proxy. Start the backend first, in another terminal.

```bash
cd alerte-platform/frontend
npm run dev
```

Expected result: Vite prints the local URL `http://localhost:5173/`.

**Option B: `scripts/dev.py`.** Starts the backend with `--reload` and the frontend together, and stops both on `Ctrl+C`. Run it from `alerte-platform/`. It requires the backend virtual environment (`backend/.venv`) created by `scripts/setup.py`, and `npm` on the `PATH` (otherwise it starts only the backend and prints a message).

```bash
cd alerte-platform
python3 scripts/dev.py
```

```powershell
python scripts\dev.py
```

| Option | Default | Effect |
|---|---|---|
| `--port` | `8000` | backend port; set `ALERTE_API_URL` as described in Section 4 |
| `--no-frontend` | off | start the backend only |
| `--host` | off | also expose the frontend on the local network, so phones can open it |
| `--data-dir` | `backend/data` | folder passed to the backend as `ALERTE_DATA_DIR`; it overrides a value in `backend/.env` |

Expected result: `dev.py` prints `API: http://localhost:<port>/api/v1/docs   |   Frontend: http://localhost:5173`. Next step: Section 6.

## 6. Verify the frontend

1. Open `http://localhost:5173/access` in a browser. The access page loads, with the options to create a workspace and to sign in with a token. This confirms that the frontend is served.
2. Check the proxy. With the backend running:

```bash
curl http://localhost:5173/api/v1/health
```

```powershell
curl.exe http://localhost:5173/api/v1/health
```

Expected result: `{"status":"ok"}`, the same answer as `http://localhost:8000/api/v1/health` from the backend. If the call fails, the backend is not running or `ALERTE_API_URL` points to the wrong address (Section 4).

Use `curl.exe`, not the PowerShell alias `curl`. To test the application, continue with the [ALERTE Testing Guide](../docs/ALERTE_TESTING_GUIDE.md).

## 7. Build for production

The production build is a set of static files that the backend serves itself, so one process serves both the interface (at `/`) and the API (at `/api/v1`). No Node.js process runs in production.

```bash
cd alerte-platform/frontend
npm run build
```

`npm run build` runs `tsc -b && vite build` and writes `frontend/dist/`. `dist/` is ignored by Git, so a fresh clone has none.

Expected result: `frontend/dist/index.html` and `frontend/dist/assets/` exist. Verify:

```bash
ls dist/index.html dist/assets
```

The backend decides at start-up whether to serve `frontend/dist`: it serves it only if the folder exists when the backend starts. Start or restart the backend after every build (see the [backend README, Section 6](../backend/README.md#6-start-the-backend)), then open `http://localhost:<backend-port>/access`. A blank page or an old interface after a build means the backend was not restarted.

## 8. Stop the frontend

- `npm run dev`: press `Ctrl+C` in its terminal.
- `scripts/dev.py`: press `Ctrl+C`; it stops the backend and the frontend.
- Production: nothing to stop; the backend serves the files. See the [backend README, Section 8](../backend/README.md#8-stop-the-backend).

If a process stays alive, find it and end it:

```bash
ss -ltnp | grep -E ':(8000|5173) '
kill <pid>
```

On Windows, find the process with `netstat -ano | findstr :5173` and end it with `taskkill /PID <pid>`. Verify that `http://localhost:5173` no longer answers.

## 9. Automated tests

Run these from `alerte-platform/frontend/`. They need no backend: the tests simulate `fetch` and `EventSource`. Each command exits with status 0 on success.

```bash
npm run typecheck    # TypeScript check, no output files
npm run lint         # oxlint on src/
npm test             # vitest run (jsdom)
npm run build        # type check and production build (Section 7)
```

For the backend tests, see the [backend README, Section 10](../backend/README.md#10-automated-tests).

## 10. Docker

`deploy/` contains Docker files for the application that have not been built by the team; they are not a supported installation method for the frontend. For Docker, see the [backend README, Section 11](../backend/README.md#11-docker).
