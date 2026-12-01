#!/usr/bin/env python3
"""Teardown · pre-delivery check.

Usage:  python3 tools/check.py --item <ID> [--quick]
Matrix: (http + file) × (1280 + 390) × (light + dark) × (home, about, item) = 24 page loads.
Each load: no console errors, no horizontal scroll, page renders; full-page screenshot to shots/.
Interactions (http, both widths, light): every interactive part of the item and of the home page.
Also: file:// navigation home → item, and every download link resolves.
Needs a server on :8765 at the site root. --quick: item only, http, light, 1280.
"""
import sys, pathlib, shutil, json, urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
args = sys.argv[1:]; ID = args[args.index("--item") + 1]; QUICK = "--quick" in args
HTTP = "http://localhost:8765/"; FILE = ROOT.as_uri() + "/"
PAGES = {"home": "index.html", "about": "about.html", "item": f"items/{ID}/index.html"}
fails, oks = [], []

def ok(cond, msg):
    (oks if cond else fails).append(msg)
    if not cond: print("  FAIL", msg)

def load(pg, url):
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="networkidle"); pg.wait_for_timeout(300)
    H = pg.evaluate("document.body.scrollHeight")
    for y in range(0, H, 700): pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(25)
    pg.wait_for_timeout(500); pg.evaluate("window.scrollTo(0,0)")
    return errs

def hscroll(pg):
    return pg.evaluate("""() => { const w = document.documentElement.clientWidth; const bad = [];
      if (document.documentElement.scrollWidth > w + 1) document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect(); if (r.right > w + 1 && r.width > 0 && getComputedStyle(e).position !== 'fixed') bad.push(e.className || e.tagName); });
      return bad.slice(0, 5); }""")

def item_interactions(pg, tag):
    t = lambda sel: pg.locator(sel).first
    # term popup
    t(".term").click(); pg.wait_for_timeout(150); ok(pg.locator(".term-pop, [role=dialog]").count() > 0, f"{tag}: glossary popup opens"); pg.keyboard.press("Escape")
    # v2 chrome: case file index, ticker, exhibit headers, hooks, how-to
    ok(pg.locator(".cf-index a").count() >= 9, f"{tag}: case file indexes the stations")
    ok(pg.locator(".ticker .tk").count() >= 8, f"{tag}: ticker strip renders")
    ok(pg.locator(".st-no").count() >= 10 and pg.locator(".hook").count() >= 8, f"{tag}: exhibit headers and hooks between stations")
    pg.locator(".hook").first.click(); pg.wait_for_timeout(600)
    ok(pg.evaluate("location.hash") == "#company", f"{tag}: first hook leads to the company card")
    t("details.howto summary").click(); ok(pg.locator("details.howto[open]").count() == 1, f"{tag}: how-to box opens")
    ok(pg.locator(".exh").count() == 4, f"{tag}: four exhibits, one under the other")
    ok(pg.locator(".hl.on").count() >= 1 and pg.locator(".rd").count() >= 1, f"{tag}: highlighter and redaction markup render")
    # follow the dollar (persistent DOM, tweened)
    before = t(".flow").inner_text(); pg.locator(".dollar .seg button").nth(2).click(); pg.wait_for_timeout(900)
    ok(t(".flow").inner_text() != before and pg.locator(".fl-up.on").count() == 1, f"{tag}: follow-the-dollar switches mode (studio: paid upfront)")
    ok("$0" in t(".fl-o.c").inner_text() and "$100" in t(".fl-o.p").inner_text(), f"{tag}: studio mode routes all $100 to the streamer")
    pg.locator(".dollar .seg button").nth(0).click(); pg.wait_for_timeout(900)
    ok("$55" in t(".fl-o.c").inner_text(), f"{tag}: long-form: creator gets $55")
    ok("15.8%" in t(".ch-cap").inner_text(), f"{tag}: share chart caption shows the latest point")
    # guided canvas
    ok("1 / 9" in t(".lc-card").inner_text(), f"{tag}: canvas starts at step 1/9")
    pg.locator(".lc-nav .btn.primary").click(); pg.wait_for_timeout(100)
    ok("2 / 9" in t(".lc-card").inner_text() and "לקוחות" in t(".lc-card h3").inner_text(), f"{tag}: next goes to customer segments")
    pg.locator(".lc-cell.a-co").click(); pg.wait_for_timeout(100)
    ok("עלויות" in t(".lc-card h3").inner_text() and pg.locator(".lc-flag").count() == 1, f"{tag}: map jumps to costs, flagged as a big difference")
    pg.locator(".lc-more .btn").click(); ok(pg.locator(".lc-full:not([hidden]) .lc-fb").count() == 9, f"{tag}: full canvas shows all nine parts")
    # unit economics: Dana's receipt
    rc = lambda: t(".receipt").inner_text()
    ok("$133" in rc() and "16.7" in rc(), f"{tag}: YouTube preset: Dana LTV $133, ×16.7")
    ok("חודש 3" in t(".ue-chart").inner_html(), f"{tag}: YouTube preset break-even at month 3 marked")
    pg.locator(".presets .chip").nth(3).click(); pg.wait_for_timeout(150)
    ok("0.6" in rc() and "אין נקודת איזון" in t(".ue-chart").inner_html(), f"{tag}: 'broken' preset: ×0.6, no break-even")
    ok("bad" in t(".verdict").get_attribute("class"), f"{tag}: verdict turns red for a losing customer")
    pg.locator(".presets .chip").nth(2).click(); pg.wait_for_timeout(150)
    ok("חודש 60" in t(".ue-chart").inner_html(), f"{tag}: young streamer preset breaks even at month 60")
    b = rc(); s = pg.locator(".ue-sl input[type=range]").nth(3); s.fill("120"); s.dispatch_event("input"); pg.wait_for_timeout(100)
    ok(rc() != b and "ערכים שלכם" in t(".preset-note").inner_text(), f"{tag}: CAC slider reprints the receipt and clears the preset")
    # stress test
    st = t(".re-stats").inner_text(); ok("43%" in st and "0%" in st, f"{tag}: stress test default: studio 43%, platform 0%")
    pg.wait_for_timeout(800); ok("43%" in t(".ring.studio").inner_text(), f"{tag}: studio ring shows 43%")
    tally = t(".tally").inner_text(); t(".play").click(); pg.wait_for_timeout(200)
    ok(t(".tally").inner_text() != tally, f"{tag}: play next season changes the slate")
    ex = pg.locator(".re-sl input[type=range]").nth(3); ex.fill("5"); ex.dispatch_event("input"); pg.wait_for_timeout(150)
    ok("53%" in t(".re-stats").inner_text(), f"{tag}: exclusivity $5m → platform loses in 53% of seasons")
    ex.fill("0"); ex.dispatch_event("input")
    # moat: evidence board
    ok(pg.locator(".wheel .string:not(.cut)").count() == 6, f"{tag}: flywheel: six intact strings")
    pg.locator(".threats .chip").nth(0).click(); pg.wait_for_timeout(150)
    ok(pg.locator(".wheel .string.cut").count() == 2 and pg.locator(".wheel .string:not(.cut)").count() == 5, f"{tag}: threat cuts one string")
    pg.locator(".wheel .node").nth(2).click(); pg.wait_for_timeout(100)
    ok("המלצות" in t(".wheel-panel").inner_text(), f"{tag}: flywheel node opens its panel")
    pg.locator(".mb-h .seg button").nth(1).click(); pg.wait_for_timeout(100)
    ok(pg.locator(".moat .delta").count() >= 3, f"{tag}: moat board shows after-fightback deltas")
    t(".m-top").click(); ok(pg.locator(".m-body:not([hidden])").count() == 1, f"{tag}: moat card expands with its test")
    # breakpoints: investigation board
    ok(pg.locator(".rnote").count() == 6, f"{tag}: six risk notes pinned on the board")
    pg.locator(".rk-bar .seg button").nth(2).click(); pg.wait_for_timeout(100)
    ok(pg.locator(".rnote").count() == 2, f"{tag}: filter 'analysis' leaves 2 notes")
    pg.locator(".rk-bar .seg button").nth(0).click(); pg.wait_for_timeout(100)
    n = pg.locator(".rnote").nth(3); title = n.get_attribute("aria-label"); n.click(); pg.wait_for_timeout(100)
    ok(t(".rdetail h3").inner_text() == title and pg.locator(".rnote.on").count() == 1, f"{tag}: clicking a note opens its detail")
    ok("הסימן" in t(".rdetail").inner_text() and "מתקן" in t(".rdetail").inner_text(), f"{tag}: detail shows signal and fix")
    # funnel
    v0 = t(".fn-v").inner_text(); f = pg.locator(".funnel input[type=range]").nth(1); f.fill("0.3"); f.dispatch_event("input"); pg.wait_for_timeout(100)
    ok(t(".fn-v").inner_text() != v0 and "מתחת" in t(".fn-v").inner_text(), f"{tag}: funnel drops below the go/no-go line")
    pg.locator(".fq summary").first.click(); ok(pg.locator(".fq[open]").count() == 1, f"{tag}: FAQ opens")
    # rebuild
    pg.locator(".rb-card").first.click(); ok(pg.locator(".rb-a:not([hidden])").count() == 1, f"{tag}: rebuild card reveals")
    pg.locator(".quiz > .q").first.locator(".q-o").nth(1).click(); ok(pg.locator(".q-o.right").count() >= 1, f"{tag}: quiz marks the right answer")
    ok(pg.locator(".bottomline .stamp").count() == 1, f"{tag}: bottom line stamped")
    pg.locator("details.tech summary").first.click(); ok(pg.locator("details.tech[open]").count() == 1, f"{tag}: formula details open")
    th = pg.evaluate("document.documentElement.dataset.theme"); t(".theme-toggle").click()
    ok(pg.evaluate("document.documentElement.dataset.theme") != th, f"{tag}: theme toggle switches")

def home_interactions(pg, tag):
    ok(pg.locator(".icard").count() >= 1, f"{tag}: gallery shows items")
    ok(pg.locator(".cmd").count() == 0, f"{tag}: no stray command line")
    ok(pg.locator(".ticker .tk").count() >= 4, f"{tag}: home ticker built from the index")
    ok(pg.locator(".test").count() == 6, f"{tag}: six tests with animations")
    pg.locator(".test").first.click(); ok(pg.locator(".t-more:not([hidden])").count() == 1, f"{tag}: test card expands")
    ok(pg.locator(".protocol.in li").count() == 4, f"{tag}: protocol draws in")
    pg.locator(".search").fill("zzzz"); pg.wait_for_timeout(100); ok(pg.locator(".empty").count() == 1, f"{tag}: search with no match shows empty state")
    pg.locator(".search").fill("יוטיוב"); pg.wait_for_timeout(100); ok(pg.locator(".icard").count() == 1, f"{tag}: search finds the item")
    pg.locator(".filters .group").first.locator(".chip").nth(1).click(); ok(pg.locator(".icard").count() == 1, f"{tag}: domain filter keeps the item")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else p.chromium.launch()
    combos = [("http", 1280, "light", "item")] if QUICK else [(pr, w, th, pgk) for pr in ("http", "file") for w in (1280, 390) for th in ("light", "dark") for pgk in PAGES]
    for pr, w, th, pgk in combos:
        ctx = b.new_context(viewport={"width": w, "height": 900}, color_scheme=th)
        pg = ctx.new_page(); url = (HTTP if pr == "http" else FILE) + PAGES[pgk]
        errs = load(pg, url); tag = f"{pr} {w} {th} {pgk}"
        errs = [e for e in errs if "goatcounter" not in e.lower()]
        ok(not errs, f"{tag}: console clean {errs[:2] if errs else ''}")
        bad = hscroll(pg); ok(not bad, f"{tag}: no horizontal scroll {bad if bad else ''}")
        ok(pg.evaluate("document.documentElement.dataset.theme") == th, f"{tag}: theme follows system ({th})")
        if pgk == "item": ok(pg.locator(".sec").count() >= 10, f"{tag}: all stations render")
        pg.screenshot(path=str(SHOTS / f"{pgk}-{pr}-{w}-{th}.png"), full_page=True)
        if pr == "http" and th == "light":
            if pgk == "item": item_interactions(pg, tag)
            if pgk == "home": home_interactions(pg, tag)
        ctx.close()
    if not QUICK:
        ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
        pg.goto(FILE + "index.html"); pg.locator(".icard").first.click(); pg.wait_for_load_state("networkidle")
        ok(pg.locator(".sec").count() >= 10, "file:// navigation home → item works"); ctx.close()
        d = json.loads((ROOT / "items" / ID / "item.json").read_text(encoding="utf-8"))
        for x in d["docs"] + d["template"]["files"] + [{"href": "docs/cover-he.png"}]:
            u = HTTP + f"items/{ID}/" + x["href"]
            try: code = urllib.request.urlopen(urllib.request.Request(u, method="HEAD")).status
            except Exception as e: code = str(e)
            ok(code == 200, f"download {x['href']} → {code}")
        for f in ("assets/og.png", f"items/{ID}/og.png", "README.md", ".nojekyll", ".gitignore", "COMMIT.txt"):
            ok((ROOT / f).exists(), f"file {f} exists")
    b.close()

print(f"\n{len(oks)} passed, {len(fails)} failed")
for f in fails: print("  -", f)
sys.exit(1 if fails else 0)
