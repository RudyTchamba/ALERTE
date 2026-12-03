#!/usr/bin/env python3
"""ALERTE hardware probe: Linux, Windows, macOS. Standard library only (Python 3.9+), no installation.

Sert à décider QUELLE machine hébergera les modèles d'IA (génération, embeddings), avant de choisir un modèle ou une
instance AWS. Elle ne mesure aucune performance : elle relève des FAITS (système, CPU, RAM, GPU, VRAM, disque, outils).

    python scripts/hardware_probe.py                      # affiche le rapport et écrit alerte-hardware-<OS>.txt/.json
    python scripts/hardware_probe.py --out C:\\temp        # choisir le dossier de sortie
    python scripts/hardware_probe.py --label linux-rudy    # étiquette libre (sans donnée personnelle) dans le nom de fichier

Confidentialité : le rapport ne contient NI nom de machine, NI nom d'utilisateur, NI adresse IP/MAC, NI chemin personnel,
NI variable d'environnement, NI clé. Relisez-le avant de le partager. Aucune connexion réseau n'est ouverte, sauf un GET
local sur http://localhost:11434 (Ollama) pour lister les NOMS des modèles installés. La sonde ne modifie rien.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

OS = platform.system()  # Linux | Darwin | Windows
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(cmd: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                           creationflags=NO_WINDOW)
        return p.returncode, (p.stdout + ("\n" + p.stderr if p.returncode else "")).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def powershell(script: str) -> tuple[int, str]:
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return 1, "PowerShell not found"
    return run([exe, "-NoProfile", "-NonInteractive", "-Command", script], timeout=40)


# ------------------------------------------------------------------ CPU / RAM / disque

def cpu_info() -> dict:
    info: dict = {"model": platform.processor() or "unknown", "logical_cores": None, "physical_cores": None}
    try:
        import os
        info["logical_cores"] = os.cpu_count()
    except Exception:  # noqa: BLE001
        pass
    if OS == "Linux":
        try:
            txt = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^model name\s*:\s*(.+)$", txt, re.M)
            if m:
                info["model"] = m.group(1).strip()
            ids = set(re.findall(r"^physical id\s*:\s*(\d+)$", txt, re.M))
            cores = re.findall(r"^cpu cores\s*:\s*(\d+)$", txt, re.M)
            if cores:
                info["physical_cores"] = int(cores[0]) * max(1, len(ids))
        except OSError:
            pass
    elif OS == "Darwin":
        c, out = run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if c == 0 and out:
            info["model"] = out
        c, out = run(["sysctl", "-n", "hw.physicalcpu"])
        if c == 0 and out.isdigit():
            info["physical_cores"] = int(out)
    elif OS == "Windows":
        c, out = powershell("Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores | ConvertTo-Json -Compress")
        if c == 0:
            try:
                d = json.loads(out)
                info["model"] = str(d.get("Name", info["model"])).strip()
                info["physical_cores"] = d.get("NumberOfCores")
            except ValueError:
                pass
    return info


def ram_info() -> dict:
    total = avail = None
    if OS == "Linux":
        try:
            txt = Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace")
            t = re.search(r"^MemTotal:\s+(\d+) kB", txt, re.M)
            a = re.search(r"^MemAvailable:\s+(\d+) kB", txt, re.M)
            total = int(t.group(1)) * 1024 if t else None
            avail = int(a.group(1)) * 1024 if a else None
        except OSError:
            pass
    elif OS == "Darwin":
        c, out = run(["sysctl", "-n", "hw.memsize"])
        if c == 0 and out.isdigit():
            total = int(out)
    elif OS == "Windows":
        c, out = powershell("$o=Get-CimInstance Win32_OperatingSystem; "
                            "@{t=[int64]$o.TotalVisibleMemorySize*1024; a=[int64]$o.FreePhysicalMemory*1024} | ConvertTo-Json -Compress")
        if c == 0:
            try:
                d = json.loads(out)
                total, avail = int(d["t"]), int(d["a"])
            except (ValueError, KeyError, TypeError):
                pass
    gb = lambda v: round(v / 2**30, 1) if v else None  # noqa: E731
    return {"total_gb": gb(total), "available_now_gb": gb(avail)}


def disk_info() -> dict:
    here = Path.cwd()
    try:
        u = shutil.disk_usage(here)
        return {"checked_volume_free_gb": round(u.free / 2**30, 1), "checked_volume_total_gb": round(u.total / 2**30, 1),
                "note": "volume of the current folder; the models and the vector base need free space on the data volume"}
    except OSError as exc:
        return {"error": str(exc)}


# ------------------------------------------------------------------ GPU

def gpu_info() -> dict:
    out: dict = {"nvidia": [], "other": [], "notes": []}
    smi = shutil.which("nvidia-smi")
    if smi:
        c, txt = run([smi, "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv,noheader,nounits"])
        if c == 0:
            for line in txt.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4 and parts[1].isdigit():
                    out["nvidia"].append({"name": parts[0], "vram_total_mib": int(parts[1]),
                                          "vram_free_mib": int(parts[2]) if parts[2].isdigit() else None, "driver": parts[3]})
        else:
            out["notes"].append("nvidia-smi present but failing: " + txt.splitlines()[0][:160])
        c, txt = run([smi])
        m = re.search(r"CUDA Version:\s*([\d.]+)", txt)
        if m:
            out["cuda_version_supported_by_driver"] = m.group(1)
    else:
        out["notes"].append("nvidia-smi absent: no usable NVIDIA GPU detected (or drivers not installed)")
    if OS == "Linux":
        if shutil.which("rocm-smi"):
            out["other"].append({"name": "AMD ROCm detected (rocm-smi present)", "detail": "VRAM: run `rocm-smi --showmeminfo vram`"})
        if shutil.which("lspci"):
            c, txt = run(["lspci"])
            for ln in txt.splitlines():
                if re.search(r"VGA|3D controller|Display controller", ln):
                    out["other"].append({"name": re.sub(r"^\S+\s+", "", ln)[:140]})
    elif OS == "Windows":
        c, txt = powershell("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress")
        if c == 0:
            try:
                data = json.loads(txt)
                for d in data if isinstance(data, list) else [data]:
                    ram = d.get("AdapterRAM")
                    out["other"].append({"name": d.get("Name"), "adapter_ram_gb_unreliable": round(ram / 2**30, 1) if ram else None,
                                         "note": "AdapterRAM is capped at 4 GB (32-bit limit): rely on nvidia-smi for the real VRAM"})
            except ValueError:
                pass
    elif OS == "Darwin":
        c, txt = run(["system_profiler", "SPDisplaysDataType"], timeout=40)
        for ln in txt.splitlines():
            if re.search(r"Chipset Model|VRAM|Metal", ln):
                out["other"].append({"name": ln.strip()[:140]})
        out["notes"].append("Apple Silicon: memory is UNIFIED (shared CPU/GPU); see the total RAM")
    return out


# ------------------------------------------------------------------ outils

def tool_version(cmd: list[str]) -> str | None:
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    c, out = run([exe] + cmd[1:])
    return out.splitlines()[0][:160] if out else ("present" if c == 0 else "present (version unreadable)")


def tools_info() -> dict:
    t: dict = {
        "docker": tool_version(["docker", "--version"]),
        "docker_compose": None,
        "podman": tool_version(["podman", "--version"]),
        "ollama": tool_version(["ollama", "--version"]),
        "git": tool_version(["git", "--version"]),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "node": tool_version(["node", "--version"]),
        "tesseract": tool_version(["tesseract", "--version"]),
    }
    if t["docker"]:
        c, out = run(["docker", "compose", "version"])
        t["docker_compose"] = out.splitlines()[0][:100] if c == 0 and out else None
        c, out = run(["docker", "info", "--format", "{{json .Runtimes}}"], timeout=30)
        try:
            names = sorted(json.loads(out)) if c == 0 else None
        except ValueError:
            names = None
        t["docker_runtimes"] = ", ".join(names) if names else "docker info failing (daemon stopped? permissions?)"
        t["docker_nvidia_runtime"] = ("yes" if "nvidia" in names else "no") if names else "unknown"
    if OS == "Windows":
        c, out = run(["wsl", "--status"])
        t["wsl"] = "present" if c == 0 else "absent or not enabled"
        if c == 0:
            c2, out2 = run(["wsl", "--list", "--verbose"])
            t["wsl_distributions"] = [re.sub(r"\s+", " ", ln.replace("\x00", "")).strip()
                                      for ln in out2.replace("\x00", "").splitlines()[1:] if ln.strip()][:6]
    if OS == "Linux":
        t["running_in_wsl"] = "yes" if "microsoft" in platform.release().lower() else "no"
    return t


def ollama_models() -> dict:
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3) as r:  # noqa: S310 - local
            data = json.loads(r.read().decode("utf-8"))
        return {"reachable": True, "models": [{"name": m.get("name"), "size_gb": round(m.get("size", 0) / 2**30, 1)}
                                                for m in data.get("models", [])]}
    except Exception:  # noqa: BLE001
        return {"reachable": False, "models": []}


# ------------------------------------------------------------------ lecture indicative

def assess(report: dict) -> list[str]:
    """Indicative findings. These are NOT performance measurements: see backend/README.md, section 5.4."""
    notes: list[str] = []
    g = report["gpu"]["nvidia"]
    if g:
        total = sum(x["vram_total_mib"] for x in g) / 1024
        best = max(x["vram_total_mib"] for x in g) / 1024
        notes.append(f"NVIDIA GPU: {len(g)} card(s), largest VRAM {best:.0f} GB (total {total:.0f} GB).")
        notes.append("The weights of a 4-bit quantized model take very roughly 0.55 GB per billion parameters, "
                     "about 1.05 in 8-bit, about 2 in 16-bit; the context cache and a margin must be ADDED "
                     "(several GB). Indicative estimate, to be confirmed by a trial.")
        if best < 12:
            notes.append("VRAM < 12 GB: only small models (≈ 7-8 B in 4-bit) are feasible; limited context.")
    else:
        notes.append("No NVIDIA GPU detected: CPU inference is possible but very slow with prompts of several thousand "
                     "tokens (measured on a 4-core machine: 15 to 33 s for a 1.5 B model); reserve it for wiring tests.")
    ram = report["ram"]["total_gb"]
    if ram is not None and ram < 16:
        notes.append(f"RAM {ram} GB: tight for hosting the application AND a model; separate the two machines if possible.")
    if OS == "Windows":
        notes.append("Windows: native Ollama is the simplest route; vLLM generally requires WSL2/Linux (to be confirmed in the "
                     "official documentation of the version used).")
    return notes


def collect() -> dict:
    rep = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "probe_version": 1,
        "os": {"system": OS, "release": platform.release(), "version": platform.version()[:120], "machine": platform.machine()},
        "cpu": cpu_info(), "ram": ram_info(), "disk": disk_info(), "gpu": gpu_info(), "tools": tools_info(),
        "ollama": ollama_models(),
    }
    rep["indicative_notes"] = assess(rep)
    return rep


def to_text(r: dict) -> str:
    L: list[str] = ["ALERTE — hardware report (probe v1) — " + r["generated_utc"] + " UTC", "=" * 64]
    L.append(f"System       : {r['os']['system']} {r['os']['release']} ({r['os']['machine']})")
    L.append(f"Processor    : {r['cpu']['model']} — {r['cpu']['physical_cores']} physical cores / {r['cpu']['logical_cores']} logical")
    L.append(f"RAM          : {r['ram']['total_gb']} GB total, {r['ram']['available_now_gb']} GB available now")
    d = r["disk"]
    L.append(f"Disk         : {d.get('checked_volume_free_gb')} GB free of {d.get('checked_volume_total_gb')} GB (volume of the current folder)")
    L.append("NVIDIA GPU   : " + ("none" if not r["gpu"]["nvidia"] else ""))
    for x in r["gpu"]["nvidia"]:
        L.append(f"   - {x['name']} : {x['vram_total_mib']} MiB of VRAM ({x['vram_free_mib']} MiB free), driver {x['driver']}")
    if r["gpu"].get("cuda_version_supported_by_driver"):
        L.append(f"   Maximum CUDA supported by the driver: {r['gpu']['cuda_version_supported_by_driver']}")
    for x in r["gpu"]["other"]:
        L.append("   other: " + "; ".join(f"{k}={v}" for k, v in x.items() if v))
    for n in r["gpu"]["notes"]:
        L.append("   note : " + n)
    L.append("Tools        :")
    for k, v in r["tools"].items():
        L.append(f"   - {k}: {v if v not in (None, '', []) else 'absent'}")
    o = r["ollama"]
    L.append("Ollama (localhost:11434): " + ("reachable" if o["reachable"] else "unreachable or absent"))
    for m in o["models"]:
        L.append(f"   - {m['name']} ({m['size_gb']} GB)")
    L.append("Indicative reading (NOT a performance measurement):")
    for n in r["indicative_notes"]:
        L.append("   * " + n)
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=".", help="folder to write the report to (default: current folder)")
    ap.add_argument("--label", default="", help="free label without personal data (e.g. linux-gpu, windows-gpu, aws-g5)")
    ap.add_argument("--no-write", action="store_true", help="display only, without writing a file")
    a = ap.parse_args()
    rep = collect()
    text = to_text(rep)
    print(text)
    if not a.no_write:
        label = re.sub(r"[^A-Za-z0-9_-]", "", a.label) or OS.lower()
        out = Path(a.out).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        (out / f"alerte-hardware-{label}.txt").write_text(text, encoding="utf-8")
        (out / f"alerte-hardware-{label}.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Reports written: {out / ('alerte-hardware-' + label + '.txt')} and .json — review them before sharing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
