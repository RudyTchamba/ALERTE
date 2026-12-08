#!/usr/bin/env python3
"""Chaîne de production d'un film ALERTE.

  python3 build.py film1 voice    # synthèse vocale (Kokoro, local), nouveau minutage serré, contrôle des chevauchements, cues.json, .srt, narration.md
  python3 build.py film1 music    # nappe sonore générée localement (FFmpeg)
  python3 build.py film1 render   # rendu Remotion (vidéo muette, sous-titres incrustés)
  python3 build.py film1 mix      # mixage voix + musique (atténuée sous la voix) → render/<film>.mp4
  python3 build.py film1 all
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILMS = {
    "film1": {"dir": "film1-cameroon-flood", "comp": "Film1", "out": "ALERTE-film1-cameroon-flood"},
    "film2": {"dir": "film2-blackout-uae", "comp": "Film2", "out": "ALERTE-film2-blackout-uae"},
}
DURATION = 340.0
NODE = 'export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh" >/dev/null 2>&1; nvm use 22 >/dev/null; '


def sh(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True, executable="/bin/bash").stdout


def duration(p: Path) -> float:
    return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{p}"').strip())


def ts(t: float) -> str:
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3_600_000); m, ms = divmod(ms, 60_000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def split_cue(text: str, start: float, end: float, limit: int = 110) -> list[dict]:
    """Coupe une réplique longue en sous-titres lisibles, au prorata du nombre de caractères."""
    parts, cur = [], ""
    pieces = []
    for sent in re.split(r"(?<=[.?!:])\s+", text):  # phrase trop longue : on coupe aussi aux virgules
        pieces += re.split(r"(?<=,)\s+", sent) if len(sent) > limit else [sent]
    for sent in pieces:
        if cur and len(cur) + 1 + len(sent) > limit:
            parts.append(cur); cur = sent
        else:
            cur = f"{cur} {sent}".strip()
    parts.append(cur)
    total = sum(len(p) for p in parts); out, t = [], start
    for p in parts:
        d = (end - start) * len(p) / total
        out.append({"from": round(t, 2), "to": round(t + d, 2), "text": p}); t += d
    return out


PARTS = [0, 35, 75, 115, 160, 260, 310]  # débuts des 7 parties (temps d'origine, s)
KOKORO = ("af_heart", 1.0)  # voix et vitesse


def tts(text: str, wav: Path) -> None:
    import soundfile as sf
    from kokoro_onnx import Kokoro
    global _K
    if "_K" not in globals():
        _K = Kokoro(str(ROOT / "voices/kokoro-v1.0.fp16.onnx"), str(ROOT / "voices/voices-v1.0.bin"))
    samples, sr = _K.create(text, voice=KOKORO[0], speed=KOKORO[1], lang="en-us")
    sf.write(str(wav), samples, sr)
    sh(f'ffmpeg -y -loglevel error -i "{wav}" -af "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" "{wav}.tmp.wav" && mv "{wav}.tmp.wav" "{wav}"')


def retime(lines: list[dict], durs: list[float]) -> tuple[list[float], list[float]]:
    """Nouveau minutage : chaque réplique suit la précédente après un court souffle ; les blancs d'image sont resserrés.
    Renvoie les nouveaux départs et, image par image, le temps d'origine à afficher (courbe lissée, toujours croissante)."""
    olds = [ln["at"] for ln in lines] + [DURATION]
    part = lambda t: max(i for i, p in enumerate(PARTS) if p <= t)
    new, knots = [lines[0]["at"]], [(0.0, 0.0), (lines[0]["at"], lines[0]["at"])]
    for i, d in enumerate(durs):
        a, b = olds[i], olds[i + 1]; I = b - a
        last = i == len(durs) - 1
        if last:
            N = max(d + 1.5, I / 1.5)  # conclusion + générique : on garde le temps de lire
        else:
            breath = 0.9 if part(b) != part(a) else 0.4
            ratio = 1.5 if part(a) == 4 else 2.4  # démonstration : enregistrements réels, accélération modérée
            N = max(d + breath, I / ratio)
        n0 = new[-1]
        if d < min(I, N) - 0.05:
            knots.append((a + d, n0 + d))
        knots.append((b, n0 + N)); new.append(n0 + N)
    total = round(new[-1] * FPS) / FPS
    # temps d'origine pour chaque image du nouveau film (interpolation linéaire puis lissage ~0,6 s)
    import bisect
    ns = [k[1] for k in knots]; os_ = [k[0] for k in knots]
    def warp(t):
        j = min(max(bisect.bisect_right(ns, t) - 1, 0), len(ns) - 2)
        u = (t - ns[j]) / max(ns[j + 1] - ns[j], 1e-9)
        return os_[j] + u * (os_[j + 1] - os_[j])
    raw = [warp(f / FPS) for f in range(int(total * FPS))]
    W = 9; sm = []
    for f in range(len(raw)):
        lo, hi = max(0, f - W), min(len(raw), f + W + 1)
        sm.append(sum(raw[lo:hi]) / (hi - lo))
    return new[:-1], [round(x * FPS, 2) for x in sm]


FPS = 30


def voice(film: str) -> None:
    f = FILMS[film]; src = ROOT / "src" / film; fdir = ROOT / f["dir"]
    lines = json.loads((src / "narration.json").read_text())
    ld = fdir / "audio" / "lines"; ld.mkdir(parents=True, exist_ok=True)
    durs = []
    for i, ln in enumerate(lines):
        wav = ld / f"{i:02}.wav"
        tts(ln.get("say", ln["text"]).replace("—", ","), wav)
        durs.append(duration(wav))
    starts, frames = retime(lines, durs)
    total = len(frames) / FPS
    (src / "timing.json").write_text(json.dumps({"total": len(frames), "warp": frames}))
    cues, placed = [], []
    for i, ln in enumerate(lines):
        placed.append({"file": f"{i:02}.wav", "at": round(starts[i], 3), "dur": round(durs[i], 2)})
        cues += split_cue(ln["text"], starts[i], starts[i] + durs[i])
    (src / "cues.json").write_text(json.dumps(cues, indent=1, ensure_ascii=False))
    (ld / "placement.json").write_text(json.dumps({"total": total, "lines": placed}, indent=1))
    srt = "\n".join(f"{k + 1}\n{ts(c['from'])} --> {ts(c['to'])}\n{c['text']}\n" for k, c in enumerate(cues))
    (fdir / "subtitles.en.srt").write_text(srt)
    md = [f"# {film} — narration (English, as voiced)\n", "| Time | Line |", "|---|---|"]
    md += [f"| {int(t // 60)}:{t % 60:04.1f} | {ln['text']} |" for t, ln in zip(starts, lines)]
    (fdir / "narration.md").write_text("\n".join(md) + "\n")
    print(f"{film}: {len(lines)} lines, {len(cues)} subtitles, new length {int(total // 60)}:{total % 60:04.1f} (was 5:40)")


def total_of(film: str) -> float:
    pl = ROOT / FILMS[film]["dir"] / "audio" / "lines" / "placement.json"
    return json.loads(pl.read_text())["total"]


def captures(film: str) -> None:
    """Manifeste des captures réelles présentes (public/captures/<film>/…) pour la composition."""
    d = ROOT / "public" / "captures" / film; d.mkdir(parents=True, exist_ok=True)
    files = sorted(p.name for p in d.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".mp4", ".webm"})
    (ROOT / "src" / film / "captures.json").write_text(json.dumps(files, indent=1))
    print(f"{film}: {len(files)} real capture(s) found")


def music(film: str) -> None:
    out = ROOT / FILMS[film]["dir"] / "audio" / "music.wav"; D = total_of(film)
    if film == "film1":  # bourdon grave en la mineur + pluie
        srcs = ["sine=f=55", "sine=f=82.41", "sine=f=130.81", "anoisesrc=c=pink:a=0.3"]
        fx = ("[0]volume=0.5,tremolo=f=0.12:d=0.5[a];[1]volume=0.3,tremolo=f=0.1:d=0.6[b];[2]volume=0.09,tremolo=f=0.23:d=0.8[c];"
              "[3]highpass=f=900,lowpass=f=5200,volume=0.42[r];[a][b][c][r]amix=inputs=4:normalize=0")
    else:  # bourdon froid + pulsation sourde (rythme cardiaque du réseau)
        srcs = ["sine=f=49", "sine=f=73.42", "sine=f=146.83", "aevalsrc=0.6*sin(2*PI*45*t)*exp(-9*mod(t\\,1.2)):s=48000"]
        fx = ("[0]volume=0.5,tremolo=f=0.1:d=0.5[a];[1]volume=0.28,tremolo=f=0.13:d=0.6[b];[2]volume=0.07,tremolo=f=0.3:d=0.9[c];"
              "[3]lowpass=f=160,volume=0.55[p];[a][b][c][p]amix=inputs=4:normalize=0")
    inputs = " ".join(f'-f lavfi -i "{s}:d={D}"' if "aevalsrc" not in s else f'-f lavfi -i "{s}:d={D}"' for s in srcs)
    sh(f'ffmpeg -y -loglevel error {inputs} -filter_complex "{fx},lowpass=f=4200,afade=t=in:d=4,afade=t=out:st={D - 6}:d=6,volume=0.55[out]" '
       f'-map "[out]" -ac 2 -ar 48000 "{out}"')
    print(f"{film}: music {out.name} ({duration(out):.0f}s)")


def render(film: str) -> None:
    f = FILMS[film]; (ROOT / "render").mkdir(exist_ok=True)
    out = ROOT / "render" / f"{f['out']}-video.mp4"
    subprocess.run(NODE + f'cd "{ROOT}" && npx remotion render src/index.ts {f["comp"]} "{out}" --browser-executable=/usr/bin/google-chrome '
                   f'--frames=0-{int(round(total_of(film) * FPS)) - 1} --codec=h264 --crf=20 --concurrency={os.environ.get("CONC","4")} --log=error', shell=True, check=True, executable="/bin/bash")
    print(f"{film}: rendered {out.name}")


def mix(film: str) -> None:
    f = FILMS[film]; fdir = ROOT / f["dir"]; ld = fdir / "audio" / "lines"
    pl = json.loads((ld / "placement.json").read_text()); placed, D = pl["lines"], pl["total"]
    video = ROOT / "render" / f"{f['out']}-video.mp4"; out = ROOT / "render" / f"{f['out']}.mp4"
    ins = f'-i "{video}" -i "{fdir / "audio" / "music.wav"}" ' + " ".join(f'-i "{ld / p["file"]}"' for p in placed)
    legs = ";".join(f"[{k + 2}]aresample=48000,adelay={int(p['at'] * 1000)}:all=1[v{k}]" for k, p in enumerate(placed))
    vmix = "".join(f"[v{k}]" for k in range(len(placed))) + f"amix=inputs={len(placed)}:normalize=0,apad=whole_dur={D},volume=1.6[voice]"
    duck = "[voice]asplit=2[vo][sc];[1][sc]sidechaincompress=threshold=0.03:ratio=8:attack=80:release=900[bed];[vo][bed]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]"
    sh(f'ffmpeg -y -loglevel error {ins} -filter_complex "{legs};{vmix};{duck}" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ac 2 '
       f'-t {D} -movflags +faststart "{out}"')
    video.unlink()
    print(f"{film}: final {out.name} ({duration(out):.1f}s)")


if __name__ == "__main__":
    film, step = sys.argv[1], sys.argv[2]
    steps = ["voice", "captures", "music", "render", "mix"] if step == "all" else [step]
    for s in steps:
        globals()[s](film)
