# ALERTE — two 5:40 films (Remotion + FFmpeg)

| Film | Composition | Output |
|---|---|---|
| 1 · Cameroon flood crisis (EX-020) | `Film1` | `render/ALERTE-film1-cameroon-flood.mp4` |
| 2 · BLACKOUT UAE (EX-027) | `Film2` | `render/ALERTE-film2-blackout-uae.mp4` |

1920×1080, 30 fps, H.264 + AAC, English voice-over (local Piper TTS, `en_US-ryan-high`), burned-in English subtitles
plus a separate `.srt`, locally synthesized ambient music ducked under the voice.

Structure (seconds): opening 35 · crisis 40 · coordination 40 · ALERTE 45 · demo 100 · results & limits 50 · conclusion 30 = 340 s.

## Layout

```
src/shared/        theme, fonts, banner, subtitles, the 7 scene components (scenes.tsx), Film.tsx (assembly)
src/film1|film2/   Opening.tsx, spec.tsx (all film data), narration.json (the script), cues.json + captures.json (generated)
film1-…/ film2-…/  narration.md, subtitles.en.srt, audio/ (voice lines, music)
public/captures/   REAL app captures, one folder per film (see below)
build.py           voice → captures → music → render → mix
```

## Real app captures (demo section)

Until real captures exist, the demo shows clearly labelled placeholders. Put screenshots (PNG/JPG, ≥1440 px wide)
or short screen recordings (MP4) in `public/captures/film1/` and `public/captures/film2/`, named:

| File | Screen |
|---|---|
| `studio` | Studio: institutions / knowledge base |
| `scenario` | Scenario builder for the film's scenario |
| `launch` | Exercise cockpit (seats, readiness, launch) |
| `room` | Simulation room, flow view |
| `replay` | Film 1: guided story / debrief · Film 2: coordination board or gaps page |

The "decision" step is drawn from the real ledger record (no capture needed). Then:

```
python3 build.py film1 captures && python3 build.py film1 render && python3 build.py film1 mix
```

## Changing the script

Edit `src/filmN/narration.json` (`at` = start in seconds, `text` = subtitle, optional `say` = pronunciation),
then `python3 build.py filmN voice` (it reports any line that runs into the next), render and mix again.

## Ground rules

Fictional-scenario banner on every frame; only figures produced by the platform (EX-020: 13 decisions, 12 with
a quote found word for word, 18 proposed gaps; EX-027: 25, 25, 35); gaps shown as proposed and pending human review;
Film 2 states that ALERTE does not detect, block or stop cyberattacks.
