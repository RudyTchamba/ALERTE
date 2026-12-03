#!/usr/bin/env python3
"""Builds ONE knowledge base from a folder of PDFs, from scratch, in a single resumable command.

    cd alerte-platform/backend && source .venv/bin/activate          # Windows : .\\.venv\\Scripts\\Activate.ps1
    python scripts/build_kb_from_pdfs.py --country CM --src <dossier contenant les PDF du Cameroun>
    python scripts/build_kb_from_pdfs.py --country CM --src <dossier> --publish      # publie si, et seulement si, tout est complet
    python scripts/build_kb_from_pdfs.py --country GL --src <PDF>/GL                  # précédents mondiaux (16 PDF) ; AE : --country AE --src <PDF>/AE
    python scripts/build_kb_from_pdfs.py --country ITU --scope-kind organization --src <PDF>/ITU   # organisation (Y.3172, AI Readiness)

Ce que fait le script, dans l'ordre (chaque étape appelle `python -m app.cli …`, que vous pouvez lancer à la main) :
  0. contrôles préalables : dossier de PDF, fichier de curation, serveur d'embeddings joignable ET modèle servi ;
  1. espace de travail : crée « ALERTE — Demonstration » s'il n'y en a aucun (le JETON PROPRIÉTAIRE est affiché UNE FOIS : copiez-le) ;
  2. base : `knowledge kb-create` si la base n'existe pas ;
  3. copie des PDF dans le stockage (`sources-migrate --apply`, la source n'est jamais modifiée ; doublons ignorés par SHA-256) ;
  4. enregistrement des documents (`adopt`) ;
  5. métadonnées d'auteur (`curate`, titres, types, fiabilité) ;
  6. construction : extraction/OCR, découpage, VECTEURS, index lexical, contrôle de cohérence (`build --steps process,embed,index,check`) ;
  7. état final (`status`, `check`) ; avec --publish : publication (REFUSÉE si des vecteurs manquent).

Reprise : relancez la MÊME commande ; les étapes déjà faites sont ignorées ou reprises (documents déjà traités, vecteurs déjà calculés).
Le script n'écrit aucun secret sur disque et ne supprime rien. Les PDF ne sont PAS dans le dépôt git (droits non confirmés) : l'équipe les fournit.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
CURATION = BACKEND.parent / "knowledge_bases" / "curation" / "documents.curation.json"


def load_env_file() -> None:
    """Lit backend/.env sans écraser l'environnement (comme le backend) pour les contrôles préalables."""
    f = BACKEND / ".env"
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.split(" #")[0].strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def cli(*args: str, capture: bool = False) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-m", "app.cli", *args]
    print("   $ python -m app.cli " + " ".join(a if " " not in a else f'"{a}"' for a in args), flush=True)
    return subprocess.run(cmd, cwd=BACKEND, text=True, encoding="utf-8", errors="replace",
                          capture_output=capture, stdin=subprocess.DEVNULL)


def step(n: int, total: int, title: str) -> None:
    print(f"\n[{n}/{total}] {title}", flush=True)


def die(msg: str, code: int = 1) -> None:
    print(f"\nSTOPPED: {msg}", file=sys.stderr)
    sys.exit(code)


def check_embedder() -> None:
    url, model = os.environ.get("ALERTE_EMBED_BASE_URL"), os.environ.get("ALERTE_EMBED_MODEL")
    if not url or not model:
        die("embeddings server not configured: set ALERTE_EMBED_BASE_URL and ALERTE_EMBED_MODEL in backend/.env "
            "(e.g. http://localhost:11434/v1 and bge-m3; Ollama: `ollama pull bge-m3`). Without vectors the base cannot be published.")
    try:
        req = urllib.request.Request(url.rstrip("/") + "/models")
        with urllib.request.urlopen(req, timeout=8) as r:  # noqa: S310 - URL configurée par l'utilisateur
            served = [str(m.get("id")) for m in json.load(r).get("data", [])]
    except (urllib.error.URLError, OSError, ValueError) as exc:
        die(f"embeddings server unreachable ({url}): {exc.__class__.__name__}. Start Ollama (or the configured server), "
            f"then test: curl {url.rstrip('/')}/models")
    if model not in served and f"{model}:latest" not in served:
        die(f"the embeddings model '{model}' is not served by {url} (served: {', '.join(served) or 'none'}). "
            "Ollama: `ollama pull bge-m3`; check the exact name with `ollama list`.")
    print(f"   embeddings: {url} — model '{model}' served: OK")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", required=True, help="base code (e.g. CM)")
    ap.add_argument("--src", required=True, help="folder containing the PDFs of this base DIRECTLY (e.g. …/alerte/data/docs/CM)")
    ap.add_argument("--scope-kind", default="country", choices=["country", "global", "organization"],
                    help="base type: country (CM, AE, GL: default); organization for ITU (stored under blobs/knowledge_sources/organizations/ITU)")
    ap.add_argument("--curation", default=str(CURATION), help="author metadata file (default: knowledge_bases/curation/documents.curation.json)")
    ap.add_argument("--workspace-name", default="ALERTE — Demonstration", help="name of the workspace created if none exists")
    ap.add_argument("--allow-partial", action="store_true",
                    help="continue even if the folder does not contain ALL the documents expected by the curation file (trial on a sample)")
    ap.add_argument("--publish", action="store_true", help="publish the base at the end (refused if vectors are missing)")
    ap.add_argument("--note", default="Base rebuilt from the PDFs", help="publication note")
    a = ap.parse_args()
    cc = a.country.upper()
    total = 8
    load_env_file()
    data_dir = Path(os.environ.get("ALERTE_DATA_DIR", "./data"))
    manifest = (data_dir if data_dir.is_absolute() else BACKEND / data_dir) / f"migration_manifest_{cc}.jsonl"
    manifest.parent.mkdir(parents=True, exist_ok=True)

    step(0, total, "Preliminary checks")
    src = Path(a.src).expanduser().resolve()
    pdfs = sorted(src.glob("*.pdf")) if src.is_dir() else []
    if not pdfs:
        die(f"no PDF found directly in {src}. The folder must contain the .pdf files of base {cc} "
            "(they are not in the git repository: ask the team for the `alerte/data/docs` folder).")
    cur = Path(a.curation)
    print(f"   {len(pdfs)} PDF(s) in {src}")
    if not cur.is_file():
        die(f"curation file not found: {cur}")
    check_embedder()

    step(1, total, "Workspace")
    r = cli("knowledge", "kb-list", capture=True)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0 and ("no workspace" in out or "cli.no_workspace" in out):
        c = cli("workspace", "create", "--name", a.workspace_name, capture=True)
        print(c.stdout, end="")
        if c.returncode != 0:
            die("workspace creation failed: " + (c.stderr or "").strip()[-300:])
        print("\n   >>> COPY the owner token above: it will NOT be displayed again (you need it to log in to the interface, /access screen).")
        r = cli("knowledge", "kb-list", capture=True)
        out = (r.stdout or "") + (r.stderr or "")
    elif r.returncode != 0:
        die("workspace read failed: " + out.strip()[-400:])
    else:
        print("   a workspace already exists (its token is not displayed again: it is the one noted at creation).")

    step(2, total, f"Base '{cc}'")
    if re.search(rf"^{re.escape(cc)}\s", out, re.M):
        print(f"   base {cc} already exists: kept.")
    else:
        if cli("knowledge", "kb-create", "--code", cc, "--name", cc, "--scope-kind", a.scope_kind).returncode != 0:
            die(f"creation of base {cc} failed.")

    step(3, total, "Copying the PDFs into storage (the source stays intact)")
    scope_dir = f"organizations/{cc}" if a.scope_kind == "organization" else cc
    if cli("knowledge", "sources-migrate", "--map", f"{scope_dir}={src}", "--apply", "--manifest", str(manifest)).returncode != 0:
        die("copying the PDFs failed.")

    step(4, total, "Registering the documents")
    if cli("knowledge", "adopt", "--country", cc, "--manifest", str(manifest)).returncode != 0:
        die("registering the documents failed.")

    step(5, total, "Author metadata (titles, types, reliability)")
    cu = cli("knowledge", "curate", "--country", cc, "--curation", str(cur), "--manifest", str(manifest))
    if cu.returncode != 0:
        if not a.allow_partial:
            die("documents expected by the curation file are MISSING from the source folder ('not applied … not_in_manifest' lines "
                "above): the base would be incomplete. Complete the folder with ALL the PDFs provided by the team, or, for a simple trial "
                "on a sample, add --allow-partial. (Documents already copied are kept; rerunning is safe.)")
        print("   WARNING: PARTIAL base (--allow-partial): do not present it as complete.")

    step(6, total, "Build: extraction/OCR, chunking, vectors, index, consistency (long: several minutes to several hours on CPU)")
    b = cli("knowledge", "build", "--country", cc, "--steps", "process,embed,index,check")
    if b.returncode != 0:
        print("\n   The build stopped before the end. Rerun the SAME command: it resumes where it stopped "
              "(`ReadTimeout`: increase ALERTE_EMBED_TIMEOUT_S and lower ALERTE_EMBED_BATCH_SIZE in backend/.env).")

    step(7, total, "Final state")
    cli("knowledge", "status", "--country", cc)
    ck = cli("knowledge", "check", "--country", cc)

    step(8, total, "Publication")
    if b.returncode != 0 or ck.returncode != 0:
        print("   NOT published: the base is not complete (see above). Fix, then rerun.")
        return 2
    if a.publish:
        if cli("knowledge", "publish", "--country", cc, "--note", a.note).returncode != 0:
            print("   Publication REFUSED (incomplete vectors or failed documents): see the message above.")
            return 3
        print(f"\nBase {cc} built, verified and published.")
    else:
        print(f"   Base complete and verified. To publish it: python -m app.cli knowledge publish --country {cc} --note \"v1\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
