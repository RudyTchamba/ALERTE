#!/usr/bin/env python3
"""Vérifie l'environnement (stdlib uniquement, Linux / Windows / macOS) et explique comment corriger.

Usage : python scripts/doctor.py [--backend-only] [--strict]
Code de sortie : 0 si aucun point BLOQUANT ; 1 sinon (avec --strict, les avertissements bloquent aussi).
"""
from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
OS = platform.system()  # Linux | Darwin | Windows
results: list[tuple[str, str, str]] = []  # (niveau, titre, détail)


def add(level: str, title: str, detail: str = "") -> None:
    results.append((level, title, detail))


def load_dotenv() -> None:
    """Lit `backend/.env` (clé=valeur, commentaires ignorés) SANS écraser l'environnement existant, comme le fait le backend."""
    f = BACKEND / ".env"
    if not f.is_file():
        return
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.split(" #")[0].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def venv_python() -> Path:
    return BACKEND / ".venv" / ("Scripts/python.exe" if OS == "Windows" else "bin/python")


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 30) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def hint(linux: str, mac: str, win: str) -> str:
    return {"Linux": linux, "Darwin": mac, "Windows": win}.get(OS, linux)


def check_python() -> None:
    v = sys.version_info
    if v < (3, 11):
        add("BLOCKING", f"Python {v.major}.{v.minor} is too old", "Python 3.11+ required (3.12 recommended).")
    else:
        add("OK", f"Python {v.major}.{v.minor}.{v.micro}")
    vp = venv_python()
    if vp.exists():
        code, out = run([str(vp), "-c", "import fastapi, sqlalchemy, chromadb; print('ok')"])
        add("OK" if code == 0 else "BLOCKING", "Backend virtual environment backend/.venv" + ("" if code == 0 else " incomplete"),
            "" if code == 0 else "Rerun: python scripts/setup.py")
    else:
        add("BLOCKING", "Virtual environment missing (backend/.venv)", "Create it: python scripts/setup.py")


def check_node() -> None:
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node or not npm:
        nvm_dir = Path(os.environ.get("NVM_DIR", Path.home() / ".nvm")) / "versions" / "node"
        found = sorted(nvm_dir.glob("v*")) if nvm_dir.is_dir() else []
        if found:
            add("WARNING", "Node.js installed via nvm but not activated in this shell",
                f"versions found: {', '.join(p.name for p in found)}. Activate it: `nvm use` (in frontend/, reads .nvmrc).")
        else:
            add("WARNING", "Node.js/npm not found in PATH",
                "Install/activate Node 22 with nvm: `nvm install && nvm use` (the .nvmrc file pins the version). "
                + hint("", "", "Windows: nvm-windows or fnm."))
        return
    code, out = run([node, "--version"])
    ver = out.lstrip("v").split(".")
    ok = code == 0 and ((int(ver[0]) == 22 and int(ver[1]) >= 12) or int(ver[0]) >= 23 or (int(ver[0]) == 20 and int(ver[1]) >= 19))
    add("OK" if ok else "BLOCKING", f"Node {out}", "" if ok else "Vite 8 requires Node ≥ 20.19 or ≥ 22.12: `nvm use`.")
    if (FRONTEND / "package.json").exists() and not (FRONTEND / "node_modules").exists():
        add("WARNING", "Frontend dependencies not installed", "cd frontend && npm ci")


def check_tesseract() -> None:
    exe = shutil.which("tesseract")
    if not exe:
        add("WARNING", "Tesseract OCR not found (OCR of scanned PDFs disabled)",
            hint("sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara", "brew install tesseract tesseract-lang",
                 "UB Mannheim installer, then add it to PATH and set TESSDATA_PREFIX"))
        return
    tess = os.environ.get("ALERTE_TESSDATA_DIR")
    if tess and not Path(tess).is_absolute():
        cands = [Path.cwd() / tess, BACKEND / tess, ROOT / tess, ROOT.parent / tess]
        found = next((c for c in cands if c.is_dir()), None)
        add("WARNING", f"ALERTE_TESSDATA_DIR is a RELATIVE path ({tess}): it depends on the launch folder",
            (f"It only exists from {'the current folder' if found == cands[0] else 'another folder'} ({found}). " if found else "Not found from this folder. ")
            + "Use an ABSOLUTE path (the backend is launched from backend/).")
        tess = str(found) if found else tess
    cmd = [exe, "--list-langs"] + (["--tessdata-dir", tess] if tess else [])
    code, out = run(cmd)
    langs = {ln.strip() for ln in out.splitlines() if re.fullmatch(r"[A-Za-z_]{2,12}", ln.strip())} if code == 0 else set()
    missing = {"fra", "ara", "eng"} - langs
    if missing:
        add("WARNING", f"Tesseract: missing languages {sorted(missing)}",
            "Install the language packs or point ALERTE_TESSDATA_DIR to a tessdata folder (ara, fra, eng).")
    else:
        add("OK", "Tesseract available", f"languages: {sorted(langs)}" + (f" (tessdata: {tess})" if tess else ""))


def check_pdf() -> None:
    vp = venv_python()
    if not vp.exists():
        return
    code, out = run([str(vp), "-c", "import weasyprint; print(weasyprint.__version__)"])
    if code == 0:
        add("OK", f"WeasyPrint {out}")
    else:
        add("WARNING", "WeasyPrint unavailable (Pango library missing?)",
            hint("sudo apt install libpango-1.0-0 libpangoft2-1.0-0", "brew install pango",
                 "Install GTK/Pango via MSYS2 (see backend/README.md, section 2) — or use the fallback rendering"))


def _served_models(url: str, key: str = "") -> tuple[bool, list[str], str]:
    """GET <url>/models : (joignable, identifiants des modèles servis, détail d'erreur). Ollama et vLLM répondent tous deux ainsi."""
    import json
    req = urllib.request.Request(url.rstrip("/") + "/models", headers={"Authorization": f"Bearer {key}"} if key else {})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:  # noqa: S310 - URL d'administration configurée par l'utilisateur
            data = json.load(r)
        return True, [str(m.get("id")) for m in data.get("data", [])], ""
    except urllib.error.HTTPError as exc:
        return exc.code < 500 and exc.code not in (401, 403), [], f"HTTP {exc.code}" + (": missing or invalid API key?" if exc.code in (401, 403) else "")
    except Exception as exc:  # noqa: BLE001
        return False, [], exc.__class__.__name__


def _check_one_model_server(label: str, url_var: str, model_var: str, key_var: str, needed_for: str) -> None:
    url, model = os.environ.get(url_var), os.environ.get(model_var)
    if not url:
        add("WARNING", f"{label.capitalize()} server not configured ({url_var})",
            f"Required for {needed_for}. Example: {url_var}=http://localhost:11434/v1 (Ollama) — see .env.example.")
        return
    if not model:
        add("WARNING", f"{label.capitalize()} model not configured ({model_var})", f"Required for {needed_for}. EXACT name of the served model (see `ollama list`).")
    up, served, err = _served_models(url, os.environ.get(key_var, ""))
    if not up:
        add("WARNING", f"{label.capitalize()} server unreachable: {url}", f"{err}. Check the address, the port, the firewall / SSH tunnel. Test: curl {url.rstrip('/')}/models")
    elif model and served and model not in served and f"{model}:latest" not in served:  # Ollama : « bge-m3 » = « bge-m3:latest »
        add("BLOCKING" if label == "generation" else "WARNING", f"{label.capitalize()} server reachable, but model '{model}' is not served there",
            f"Served models: {', '.join(served) or '(none)'}. Fix {model_var} (exact name, Ollama: 'name:tag') or install the model.")
    else:
        add("OK", f"{label.capitalize()} server: {url}", f"model '{model}' served" if model and served else (err or "reachable"))


def check_model_servers() -> None:
    mode = os.environ.get("ALERTE_LLM_MODE", "openai_compat")
    if mode == "openai_compat":
        _check_one_model_server("generation", "ALERTE_LLM_BASE_URL", "ALERTE_LLM_MODEL", "ALERTE_LLM_API_KEY", "a 'Real model' exercise")
    else:
        add("INFO", f"ALERTE_LLM_MODE={mode}: NO AI exercises; no generation server is checked")
    _check_one_model_server("embeddings", "ALERTE_EMBED_BASE_URL", "ALERTE_EMBED_MODEL", "ALERTE_EMBED_API_KEY",
                            "building a base with vectors and hybrid search")
    cap = os.environ.get("ALERTE_MAX_LLM_CALLS", "199")
    add("INFO", f"Default call cap: {cap} (the exercise budget, set in the form, takes precedence)")


def check_data_dir() -> None:
    d = Path(os.environ.get("ALERTE_DATA_DIR", BACKEND / "data")).expanduser()
    try:
        d.mkdir(parents=True, exist_ok=True)
        probe = d / ".doctor"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        free = shutil.disk_usage(d).free // (1 << 30)
        add("OK" if free >= 5 else "WARNING", f"Data folder {d} writable, {free} GB free")
    except OSError as exc:
        add("BLOCKING", f"Data folder {d} not writable", str(exc))


def check_containers() -> None:
    eng = shutil.which("docker") or shutil.which("podman")
    add("OK" if eng else "INFO", f"Docker/Podman: {'present (' + Path(eng).name + ')' if eng else 'absent (optional)'}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend-only", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    load_dotenv()
    add("INFO", f"System: {OS} {platform.release()} — {platform.machine()}")
    check_python()
    if not args.backend_only:
        check_node()
    check_tesseract()
    check_pdf()
    check_model_servers()
    check_data_dir()
    check_containers()
    icons = {"OK": "✔", "INFO": "·", "WARNING": "!", "BLOCKING": "✘"}
    for level, title, detail in results:
        print(f"[{icons[level]}] {level:<13} {title}" + (f"\n      → {detail}" if detail else ""))
    blockers = [r for r in results if r[0] == "BLOCKING" or (args.strict and r[0] == "WARNING")]
    print(f"\n{len(blockers)} blocking issue(s).")
    return 1 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
