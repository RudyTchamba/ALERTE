#!/usr/bin/env python3
"""Latency measurement of an OpenAI-compatible generation server (Ollama, vLLM…) with a load resembling an ALERTE agent activation.

Sert au DIMENSIONNEMENT : combien de secondes par appel sur CETTE machine, avec CE modèle ? Aucune dépendance (bibliothèque standard).

    python scripts/llm_bench.py --url http://localhost:11434/v1 --model qwen2.5:1.5b-instruct                  # 3 appels, prompt ~3 500 jetons
    python scripts/llm_bench.py --url http://localhost:8001/v1 --model <nom> --key <clé> --calls 5 --parallel 2   # 2 requêtes simultanées

Ce qui est mesuré : durée de chaque appel, jetons d'entrée/sortie rapportés par le serveur (`usage`), débit de génération approximatif.
Ce qui NE l'est PAS : la qualité des réponses (voir le protocole d'évaluation) ni l'effet d'un contexte tronqué par le serveur : si
`prompt_tokens` est très inférieur à la cible, le serveur a coupé le prompt (Ollama : OLLAMA_CONTEXT_LENGTH trop bas).
La clé d'API, si fournie, n'est jamais affichée ni écrite. Le rapport (--out) ne contient ni URL ni clé.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

FILLER = ("Article {n}. L'autorité compétente coordonne l'information du public, transmet les alertes validées aux opérateurs et rend compte "
          "de ses décisions au comité de crise ; les communes relaient localement les consignes et ouvrent des abris. ")


def build_prompt(target_tokens: int) -> str:
    # ~4 caractères par jeton en français : approximation, la valeur réelle est lue dans `usage.prompt_tokens`
    out, n = [], 0
    while sum(map(len, out)) < target_tokens * 4:
        n += 1
        out.append(FILLER.format(n=n))
    return "".join(out)


def one_call(url: str, model: str, key: str, prompt: str, max_tokens: int, timeout: float) -> dict:
    body = {"model": model, "temperature": 0.0, "stream": False, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": "You are an institutional agent. Reply with one JSON object."},
                         {"role": "user", "content": prompt + "\n\nGive your next action as one flat JSON object with the fields \"action\" and \"rationale\". "
                                                          "The rationale must be a detailed justification of about 200 words (a real decision is 200 to 400 tokens long)."}]}
    req = urllib.request.Request(url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - URL fournie par l'utilisateur
            data = json.load(r)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}", "s": time.monotonic() - t0}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": e.__class__.__name__, "s": time.monotonic() - t0}
    u = data.get("usage") or {}
    return {"ok": True, "s": time.monotonic() - t0, "in": int(u.get("prompt_tokens") or 0), "out": int(u.get("completion_tokens") or 0)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", required=True, help="base URL ending in /v1")
    ap.add_argument("--model", required=True, help="EXACT name of the served model")
    ap.add_argument("--key", default="", help="API key (never displayed)")
    ap.add_argument("--calls", type=int, default=3)
    ap.add_argument("--parallel", type=int, default=1, help="simultaneous requests (the ALERTE engine sends 1 per running exercise, 2 exercises at most)")
    ap.add_argument("--prompt-tokens", type=int, default=3500, help="target prompt size (an ALERTE agent prompt ≈ 3,000 to 4,000 tokens)")
    ap.add_argument("--max-tokens", type=int, default=300, help="maximum generated tokens (a decision ≈ 200 to 400)")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--out", default="", help="write the JSON report (without URL or key)")
    a = ap.parse_args()
    prompt = build_prompt(a.prompt_tokens)
    print(f"Measurement: {a.calls} calls, {a.parallel} in parallel, prompt ≈ {a.prompt_tokens} tokens, ≤ {a.max_tokens} generated tokens")
    print("Warm-up call (model loading, excluded from the statistics)…", flush=True)
    warm = one_call(a.url, a.model, a.key, "ping", 8, a.timeout)
    if not warm["ok"]:
        print(f"FAILED at warm-up: {warm['error']} (model missing? exact name: see `ollama list` or GET /v1/models)")
        return 1
    print(f"  warm-up: {warm['s']:.1f} s")
    results: list[dict] = []
    lock = threading.Lock()
    todo = list(range(a.calls))

    def worker() -> None:
        while True:
            with lock:
                if not todo:
                    return
                todo.pop()
            r = one_call(a.url, a.model, a.key, prompt, a.max_tokens, a.timeout)
            with lock:
                results.append(r)
                print(f"  call {len(results)}/{a.calls}: {r['s']:.1f} s" + ("" if r["ok"] else f" FAILED {r['error']}"), flush=True)

    t0 = time.monotonic()
    threads = [threading.Thread(target=worker) for _ in range(max(1, a.parallel))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    wall = time.monotonic() - t0
    ok = [r for r in results if r["ok"]]
    if not ok:
        print("No call succeeded.")
        return 1
    secs = sorted(r["s"] for r in ok)
    rep = {"calls_ok": len(ok), "calls_failed": len(results) - len(ok), "parallel": a.parallel, "wall_s": round(wall, 1),
           "median_s": round(statistics.median(secs), 1), "max_s": round(secs[-1], 1),
           "prompt_tokens_median": int(statistics.median(r["in"] for r in ok)), "completion_tokens_median": int(statistics.median(r["out"] for r in ok)),
           "throughput_calls_per_min": round(len(ok) / wall * 60, 2)}
    print("\nResult:")
    for k, v in rep.items():
        print(f"  {k}: {v}")
    if rep["prompt_tokens_median"] < a.prompt_tokens * 0.6:
        print(f"\nWARNING: the server counted only {rep['prompt_tokens_median']} input tokens for ≈ {a.prompt_tokens} sent: "
              "the prompt was probably TRUNCATED (context too small: Ollama → OLLAMA_CONTEXT_LENGTH=8192).")
    est = rep["median_s"]
    print(f"\nOrder of magnitude (no parallelism): a 150-call exercise ≈ {150 * est / 60:.0f} min; a 300-call exercise ≈ {300 * est / 60:.0f} min.")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"model": a.model, **rep}, f, indent=2)
        print(f"Report written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
