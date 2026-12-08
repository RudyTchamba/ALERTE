# ALERTE — Two 5-minute films (AI for Good Sandbox Hackathon 2026, team RAGnarok)

Status: **both films produced** (see README.md). Voice: local Piper TTS. Music: locally synthesized. Demo captures: placeholders until real screenshots are added.

Note: the scripts below are the first draft. The voiced scripts, adjusted to the real exercise data (7 institutions in EX-020, 9 in EX-027), are in `src/film*/narration.json` and `film*/narration.md`.

## 1. Tools check (2026-12-06)

| Tool | Status |
|---|---|
| ffmpeg / ffprobe 6.1.1 (libx264, aac) | OK |
| Node 22 / npm 10 | OK |
| Google Chrome (Remotion can use `browserExecutable: /usr/bin/google-chrome`) | OK |
| Remotion | not installed yet (≈300 MB) |
| Text-to-speech voice | **none installed**: decision needed (see §6) |
| Music | none: to be chosen (royalty-free) or a synthesized ambient pad |
| Disk | **1.7 GB free**: too little for two full 1080p renders. Free ≥ 6 GB first (e.g. `~/.cache/google-chrome` 1.8 GB, `~/.cache/microsoft-edge` 0.6 GB, `~/.cache/pip` 0.4 GB) |

## 2. Architecture

```
video/
  PLAN.md                     this file
  shared/                     common visual identity (Remotion components)
    theme.ts                  palette (navy #0b1220, brand #6d8cff, accent #ff8257, ok, danger), fonts, timings
    components/               TitleCard, LowerThird, FictionBanner (permanent "FICTIONAL SCENARIO"),
                              MapFocus, InstitutionGraph, AppCapture (frame around a real screenshot/screen recording),
                              Subtitles (reads .srt), CounterStat, ChapterMarker
    fonts/                    Plus Jakarta Sans + IBM Plex Mono (copied locally, no network at render)
  film1-cameroon-flood/
    narration.md              voice-over script (English)
    subtitles.en.srt          generated from narration timings
    storyboard.md             scene by scene
    captures/                 REAL app screenshots / screen recordings (placeholders until captured)
    audio/                    voice.wav, music.wav
    src/Film.tsx              7 sequences, 9000 frames @ 30 fps
  film2-blackout-uae/         same structure
  render/                     outputs (git-ignored)
  package.json                remotion, @remotion/cli, react, react-dom, typescript
```

Pipeline: Remotion renders each sequence (`npx remotion render`) → FFmpeg concatenates, mixes voice (−3 dB), music (−22 dB, ducked under voice), burns or attaches subtitles, exports H.264 1920×1080 30 fps + AAC.

Real captures: recorded from the running app with Playwright (already set up in this session): home, exercise cockpit, scenario builder, room flow (constellation + guided story), debrief, gap case file with evidence chain, article hover preview, responsibility map.

## 3. Ground rules (enforced in scripts)

- Every film opens and stays with a **"Fictional scenario — real institutions and texts, invented events"** banner.
- Numbers shown are **only** those actually produced by the platform: EX-020 (13 decisions, 12 with verified citations, 18 gap findings proposed) and EX-027 (25 decisions with verified citations, 35 gap findings proposed). Gaps are "proposed, pending human review", never "legal failures".
- ALERTE is a **coordination-exercise simulator**. It does **not** detect, block or neutralise cyberattacks; Film 2 says so explicitly.
- Citation check = "quote found word for word in the official text"; its legal relevance is **not** asserted.

## 4. Scripts (English narration)

### Film 1 — Cameroon flood crisis (≈ 5:05)

**1. Opening (0:00–0:35)** — *Night. Rain on a dark map. The Logone river glows.*
> This is a fictional scenario. The institutions are real. Their laws are real. The flood is not — yet.
> In Cameroon's Far North, rivers rise fast. When they do, a dozen institutions must act together, in hours, under laws written years apart.

**2. The crisis (0:35–1:15)** — *Map zooms to the Far North; event cards appear.*
> Day one, six a.m. Heavy rains push the Logone over its banks. Dykes near Kousseri are under pressure. By ten, villages are flooded and thousands of people need shelter. By afternoon, a false alert goes viral. On day three, the first cholera cases are reported in the camps.

**3. The coordination problem (1:15–1:55)** — *Institution nodes appear; arrows cross, some point nowhere.*
> Civil protection, the governor, health, telecoms, local councils. Each has a mandate. But who must warn the population? Who answers a false alert? Who coordinates health in the camps? When responsibilities overlap — or nobody holds them — people pay the price. Today, these gaps are usually discovered during the real crisis.

**4. Introducing ALERTE (1:55–2:40)** — *Logo reveal; three illustrated steps.*
> ALERTE lets governments rehearse before it happens. Each institution is played by an AI agent that only knows its own mandate and its official texts. Every decision must cite an article — and ALERTE checks the quote, word for word, against the law. Then it looks for what is missing.

**5. Live demonstration (2:40–4:20)** — *Real screen recordings.*
> We load Cameroon's institutions and their legal texts. We write the scenario: four events over three days. We assign each seat to an AI agent, check readiness, and launch.
> In the simulation room, the network comes alive. Civil protection searches its own documents, finds its legal basis, and decides to coordinate protection of the dykes. The citation is verified against the text.
> Every step is written to a tamper-evident ledger, and can be replayed as a story.

**6. Results, limits, potential gaps (4:20–5:10)** — *Debrief screen, gap case file.*
> In this run, thirteen decisions were taken; twelve cited a passage found word for word in the official texts. ALERTE proposed eighteen potential gaps, each with its chain of evidence.
> These are hypotheses, not verdicts. The corpus is incomplete, the agents can be wrong, and a citation found is not a citation proven relevant. Every gap stays proposed until a human expert reviews it.

**7. Conclusion & team (5:10–5:40)**
> Find the gaps in the exercise — not in the disaster. ALERTE, by team RAGnarok, for the AI for Good Sandbox Hackathon 2026.

### Film 2 — BLACKOUT UAE (≈ 5:05)

**1. Opening (0:00–0:35)** — *Dark city skyline of light points; a payment network flickers out.*
> This is a fictional scenario. The institutions and laws of the United Arab Emirates are real. The attack is invented.
> Seven forty a.m. Card payments stop. ATMs go dark. A country's money stops moving.

**2. The crisis (0:35–1:15)**
> The Central Bank's security team detects ransomware spreading through the systems that settle payments between banks. By nine thirty, cards and ATMs fail across several banks. At noon, customer records appear on a leak site. In the afternoon, rumours of a bank collapse spread on social media, and liquidity comes under strain.

**3. The coordination problem (1:15–1:55)** — *Federal level, financial regulators, free zones (DIFC, ADGM).*
> The Central Bank, the commercial banks, the national cybersecurity authority, the financial free-zone regulators, the data protection office, the media regulator. Federal law, free-zone law, sector rules. Who orders what? Who notifies whom about the data breach? Who speaks to the public? Who supervises firms inside the free zones?

**4. Introducing ALERTE (1:55–2:40)**
> ALERTE does not detect or stop cyberattacks. It rehearses the institutional response. Each institution is an AI agent bound to its real mandate and texts. Every decision must cite the law — and the citation is checked against the official text.

**5. Live demonstration (2:40–4:20)**
> Fourteen institutions, their legal corpus, six events. In the room, the Central Bank searches its mandate during cyber incidents, cites the article, and decides to initiate emergency response protocols and coordinate with relevant authorities. The citation is verified. The coordination board fills; the gap detector watches for orphan requests and overlaps.

**6. Results, limits, potential gaps (4:20–5:10)**
> Twenty-five decisions, each citing a passage found word for word in the texts. Thirty-five potential gaps proposed for review.
> Mandates in this exercise were proposed from the texts and must be validated by people. Several legal texts were not yet in the corpus. These findings are starting points for experts — not conclusions.

**7. Conclusion & team (5:10–5:40)**
> Rehearse the response before the attack. ALERTE — team RAGnarok — AI for Good Sandbox Hackathon 2026.

## 5. Storyboard (shared grammar, both films)

| # | Duration | Visual | Motion | Text on screen |
|---|---|---|---|---|
| 1a | 0–8 s | Black → fine dot grid, "FICTIONAL SCENARIO" banner fades in | slow push-in | Fictional scenario · Real institutions · Real laws |
| 1b | 8–22 s | Stylised map (flood: Far North + Logone line; UAE: coastline + 7 emirates dots) | rain particles / network pulses; river line draws | Place + coordinates (mono) |
| 1c | 22–35 s | Title card | letter-spacing settle, light sweep | Film title + "ALERTE" |
| 2 | 35–75 s | Timeline of the scenario events (from the real scenario) | cards slide in on a time rail, sim-clock ticks | D1 07:40 etc. |
| 3 | 75–115 s | Institution constellation; some links dashed red / missing | nodes pop, crossing arrows, question marks | Institution codes, "Who acts?" |
| 4 | 115–160 s | Logo + three illustrated steps (Prepare / Play / Analyse — app illustrations) | staggered rise | 3 key promises |
| 5 | 160–260 s | **Real captures** in a device frame: cockpit → launch → room flow → decision + article hover → ledger/story | Ken Burns on stills, real-time screen recording; callout highlights | Lower thirds naming each feature |
| 6 | 260–310 s | Debrief numbers (real) → gap case file → evidence chain → "pending human review" stamp | counters, chain draws | Limits listed plainly |
| 7 | 310–340 s | Team card, hackathon, logo | fade to black | RAGnarok · AI for Good 2026 |

## 6. Decisions needed before the first 30-second sequence

1. **Voice**: (a) your own recorded voice (best credibility), (b) local open-source TTS (Piper, offline, decent), or (c) a cloud TTS (better quality, sends the script text to an external service).
2. **Music**: royalty-free track you provide, or a discreet synthesized ambient pad generated locally.
3. **Disk**: free ≥ 6 GB before full renders.
4. Validate scripts and storyboard above (art direction: dark navy, brand blue + orange accent, Plus Jakarta Sans).

Next step after validation: install Remotion in `video/`, capture the real app screens, and render the first 30-second sequence (Film 1 opening).
