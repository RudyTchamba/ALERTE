#!/usr/bin/env python3
"""Enregistrements d'écran RÉELS de l'application ALERTE (navigateur piloté, flux d'images CDP haute qualité).

  .venv/bin/python record.py film1 [segment…]      → public/captures/film1/<segment>.mp4

Le jeton est lu depuis ../alerte-platform/.envjeton ; il n'est jamais affiché ni écrit ailleurs.
"""
import base64, json, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
_lines = [l.split("=")[-1].strip() for l in (ROOT.parent / "alerte-platform" / ".envjeton").read_text().splitlines() if l.strip()]
TOKEN = next((l for l in _lines if l.startswith("fac_")), _lines[0])  # jeton animateur de préférence
BASE = "http://localhost:5173"
VW, VH = 1600, 900
FILMS = {
    "film1": {"scenario": "01M81XDMY7PXKMF52D9YNQMVFX", "exercise": "01M83JQB606160N644EY9HEVHQ", "country": "Cameroon", "replay": "story", "code": "EX-020"},
    "film2": {"scenario": "01M965YA3G0DFJM7D4BC829PN8", "exercise": "01M9663H8XFBAEGZT5Q6EGMN7V", "country": "United Arab Emirates", "replay": "gaps", "code": "EX-027"},
}


def smooth_scroll(pg, dy, steps=40, pause=0.04):
    # défilement fluide côté page (requestAnimationFrame), en laissant Playwright recevoir les images
    ms = int(steps * pause * 1000)
    pg.evaluate('''([dy, ms]) => new Promise(r => { const s = window.scrollY, t0 = performance.now();
      const f = (t) => { const k = Math.min(1, (t - t0) / ms), e = k < .5 ? 2*k*k : 1 - Math.pow(-2*k + 2, 2) / 2;
        window.scrollTo(0, s + dy * e); k < 1 ? requestAnimationFrame(f) : r() }; requestAnimationFrame(f) })''', [dy, ms])


def click_text(pg, text, timeout=4000):
    try:
        pg.get_by_text(text, exact=False).first.click(timeout=timeout); return True
    except Exception:
        return False


def segment(f, key):
    """Chaque segment : (url, scénario d'actions). Durée cible ≈ 17 s."""
    ex, sc = f["exercise"], f["scenario"]
    if key == "studio":
        def act(pg):
            pg.wait_for_timeout(2000); click_text(pg, f["country"]); pg.wait_for_timeout(3000); smooth_scroll(pg, 700, 60); pg.wait_for_timeout(2000)
            pg.goto(BASE + "/studio/knowledge", wait_until="networkidle"); pg.wait_for_timeout(3000); smooth_scroll(pg, 500, 50); pg.wait_for_timeout(3000)
        return "/studio/countries", act
    if key == "scenario":
        def act(pg):
            pg.wait_for_timeout(3000); smooth_scroll(pg, 900, 90, 0.06); pg.wait_for_timeout(2000); smooth_scroll(pg, 900, 90, 0.06); pg.wait_for_timeout(3000)
        return f"/studio/scenarios/{sc}", act
    if key == "launch":
        def act(pg):
            pg.wait_for_timeout(3000); smooth_scroll(pg, 800, 80, 0.06); pg.wait_for_timeout(3000); smooth_scroll(pg, 800, 80, 0.06); pg.wait_for_timeout(3000)
        return f"/studio/exercises/{ex}", act
    if key == "room":
        def act(pg):
            pg.wait_for_timeout(2000)
            try: pg.get_by_text("Exercise flow").first.scroll_into_view_if_needed(timeout=4000)
            except Exception: smooth_scroll(pg, 900, 60)
            pg.wait_for_timeout(600); smooth_scroll(pg, 330, 20); pg.wait_for_timeout(600)
            try: pg.get_by_role("button", name="Replay the exercise from the start").first.click(timeout=4000)
            except Exception:
                try: pg.get_by_role("button", name="Play").first.click(timeout=3000)
                except Exception: print("   (room: replay button not found)")
            pg.wait_for_timeout(14000)
        return f"/room/{ex}", act
    if key == "replay" and f["replay"] == "story":
        def act(pg):
            pg.wait_for_timeout(1500)
            if click_text(pg, "Tell the story"):
                pg.wait_for_timeout(3000)
                for _ in range(5): pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(2400)
            else:
                smooth_scroll(pg, 1500, 100, 0.08); pg.wait_for_timeout(4000)
        return f"/room/{ex}", act
    if key == "replay":
        def act(pg):
            val = pg.evaluate("(c) => { for (const o of document.querySelectorAll('select option')) if (o.textContent.includes(c)) return [o.parentElement.name || '', o.value]; return null }", f["code"])
            if val:
                pg.locator("select").filter(has=pg.locator(f"option[value='{val[1]}']")).first.select_option(val[1]); pg.wait_for_timeout(2500)
            else: print("   (gaps: exercise selector not found)")
            pg.wait_for_timeout(1500); smooth_scroll(pg, 500, 50); pg.wait_for_timeout(2000)
            try: pg.locator("tbody tr, [role=row]").first.click(timeout=4000)
            except Exception: pass
            pg.wait_for_timeout(3000); smooth_scroll(pg, 900, 90, 0.06); pg.wait_for_timeout(4000)
        return "/gaps", act
    raise KeyError(key)


def record(film, keys):
    f = FILMS[film]; out = ROOT / "public" / "captures" / film; out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.25, color_scheme="dark")  # interface zoomée à 125 % : lisible dans le film
        ctx.add_init_script(f"""try {{ sessionStorage.setItem('alerte.token', {TOKEN!r}); sessionStorage.setItem('alerte.role', 'facilitator');
          localStorage.setItem('alerte.welcomed', '1'); localStorage.setItem('alerte.theme', 'dark'); localStorage.setItem('i18nextLng', 'en') }} catch (e) {{}}""")
        for key in keys:
            path, act = segment(f, key)
            pg = ctx.new_page()
            pg.goto(BASE + path, wait_until="networkidle")
            if "not found" in pg.content():
                print(f"!! {film}/{key}: page says 'not found' (token workspace?)"); pg.close(); continue
            tmp = Path(tempfile.mkdtemp(prefix="rec-", dir=str(ROOT / "render")))
            frames = []
            cdp = ctx.new_cdp_session(pg)
            def on_frame(ev):
                n = len(frames); (tmp / f"{n:05}.jpg").write_bytes(base64.b64decode(ev["data"]))
                frames.append(ev["metadata"]["timestamp"]); cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            cdp.on("Page.screencastFrame", on_frame)
            cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": VW, "maxHeight": VH, "everyNthFrame": 1})
            t0 = time.time(); act(pg); cdp.send("Page.stopScreencast"); pg.wait_for_timeout(300)
            # Assemble at real timing (frames only arrive when the page changes)
            lines = []
            for i, ts in enumerate(frames):
                d = (frames[i + 1] - ts) if i + 1 < len(frames) else max(0.5, t0 + (time.time() - t0) - ts)
                lines += [f"file '{tmp / f'{i:05}.jpg'}'", f"duration {max(0.001, d):.4f}"]
            if frames: lines.append(f"file '{tmp / f'{len(frames) - 1:05}.jpg'}'")
            (tmp / "list.txt").write_text("\n".join(lines))
            mp4 = out / f"{key}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-vf", f"fps=30,scale={VW}:{VH}:force_original_aspect_ratio=decrease,pad={VW}:{VH}:(ow-iw)/2:(oh-ih)/2",
                            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(mp4)], check=True)
            shutil.rmtree(tmp); pg.close()
            print(f"{film}/{key}: {len(frames)} frames → {mp4.name}")
        b.close()


if __name__ == "__main__":
    film = sys.argv[1]
    record(film, sys.argv[2:] or ["studio", "scenario", "launch", "room", "replay"])
