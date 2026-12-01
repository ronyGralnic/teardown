#!/usr/bin/env python3
"""Teardown · Open Graph images (1200×630) from assets/og-template.html.

Usage:  python3 tools/og.py [<ID> ...]      (always writes assets/og.png; each ID → items/<ID>/og.png)
Needs a local server on :8765 serving the site root (python3 -m http.server 8765).
"""
import sys, json, pathlib, shutil, re
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "http://localhost:8765/assets/og-template.html"
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

def plain(s): return re.sub(r"\[\[[a-z0-9\-]+\|?([^\]]*)\]\]", r"\1", s).replace("**", "")

def shoot(pg, data, out):
    pg.goto(URL, wait_until="networkidle")
    pg.evaluate("d => window.fill(d)", data); pg.wait_for_timeout(400)
    # shrink the title if it wraps past 3 lines
    pg.evaluate("""() => { const t = document.getElementById('title'); let s = 100;
      while (t.scrollHeight > 3 * s * 1.05 && s > 48) { s -= 4; t.style.fontSize = s + 'px'; } }""")
    pg.screenshot(path=str(out)); print("wrote", out.relative_to(ROOT))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 630})
    tape = []
    for item in sys.argv[1:]:
        tape += json.loads((ROOT / "items" / item / "item.json").read_text(encoding="utf-8")).get("ticker", [])
    shoot(pg, {"site": "TEARDOWN · CASE FILES", "badge": "BUSINESS TEARDOWNS", "title": "כל חברה מספרת סיפור. המספרים לא.",
               "sub": "תיקי חקירה על מודלים עסקיים מהחדשות: מי משלם, מי סופג את ההפסד, ומה יפיל את זה.", "metric": "6", "left": "בדיקות קבועות בכל תיק",
               "right": "ronygralnic.github.io/teardown", "tape": tape}, ROOT / "assets" / "og.png")
    for item in sys.argv[1:]:
        d = json.loads((ROOT / "items" / item / "item.json").read_text(encoding="utf-8"))
        shoot(pg, {"site": f"CASE FILE · TD/{d['id']}", "yt": "youtube" in d.get("company", {}).get("short", "").lower(), "tape": d.get("ticker", []), "badge": d.get("company", {}).get("short", "").upper() or "TEARDOWN", "title": d["title"],
                   "sub": re.sub(r"==|\|\|", "", plain(d["subtitle"])), "metric": d["keyMetric"]["value"], "left": d["keyMetric"]["label"],
                   "right": "ronygralnic.github.io/teardown"}, ROOT / "items" / item / "og.png")
    b.close()
