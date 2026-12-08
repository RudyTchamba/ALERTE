#!/usr/bin/env python3
"""Captures réelles de l'application pour la partie démonstration des films.
Le jeton est lu depuis ../alerte-platform/.envjeton (jamais affiché ni écrit ailleurs)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
TOKEN = (ROOT.parent / "alerte-platform" / ".envjeton").read_text().strip().split("=")[-1].strip()
BASE = "http://localhost:5173"
FILMS = {
    "film1": {"scenario": "01M81XDMY7PXKMF52D9YNQMVFX", "exercise": "01M83JQB606160N644EY9HEVHQ", "replay": "debrief"},
    "film2": {"scenario": "01M965YA3G0DFJM7D4BC829PN8", "exercise": "01M9663H8XFBAEGZT5Q6EGMN7V", "replay": "gaps"},
}

def shots(film: str) -> None:
    f = FILMS[film]; out = ROOT / "public" / "captures" / film; out.mkdir(parents=True, exist_ok=True)
    pages = {
        "studio": "/studio/knowledge",
        "scenario": f"/studio/scenarios/{f['scenario']}",
        "launch": f"/studio/exercises/{f['exercise']}",
        "room": f"/room/{f['exercise']}",
        "replay": f"/room/{f['exercise']}" if f["replay"] == "debrief" else f"/gaps?exercise={f['exercise']}",
    }
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctx = b.new_context(viewport={"width": 1600, "height": 820}, device_scale_factor=1.25, color_scheme="dark")
        ctx.add_init_script(f"""try {{ sessionStorage.setItem('alerte.token', {TOKEN!r}); sessionStorage.setItem('alerte.role', 'facilitator');
          localStorage.setItem('alerte.welcomed', '1'); localStorage.setItem('alerte.theme', 'dark') }} catch (e) {{}}""")
        pg = ctx.new_page()
        for key, path in pages.items():
            pg.goto(BASE + path, wait_until="networkidle"); pg.wait_for_timeout(2500)
            if key == "room":  # amener la vue « flux » à l'écran
                el = pg.locator("svg").filter(has=pg.locator("circle")).first
                try: el.scroll_into_view_if_needed(timeout=3000); pg.mouse.wheel(0, -120); pg.wait_for_timeout(1200)
                except Exception: pass
            if key == "replay" and f["replay"] == "debrief":
                pg.mouse.wheel(0, 0)
            pg.screenshot(path=str(out / f"{key}.png"))
            print(film, key, pg.url.replace(BASE, ""))
        b.close()

if __name__ == "__main__":
    for film in sys.argv[1:] or FILMS:
        shots(film)
