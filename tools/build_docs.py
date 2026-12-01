#!/usr/bin/env python3
"""Teardown · one-pager memo + annexes, he/en, PDF (Chrome) + DOCX (python-docx).

Usage:  python3 tools/build_docs.py <ID>
Needs: a local server on :8765 at the site root, google-chrome (playwright), pdfinfo/pdftotext/pdftoppm.
Reads items/<ID>/item.json (Hebrew) and items/<ID>/doc-en.json (English). Every computed number comes
from tools/econ.py, the same maths the page runs, with the same seed.
Writes items/<ID>/docs/teardown-<ID>-{he,en}.{pdf,docx} and docs/cover-he.png.
Page 1 is the memo itself and must stay one page (the script fails if it overflows).
"""
import json, re, sys, pathlib, subprocess, shutil, html as H
from playwright.sync_api import sync_playwright
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import econ, charts

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / ".docbuild"
SERVER = "http://localhost:8765/"
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
HEB = re.compile(r"[֐-׿]")
CANVAS = ["problem", "solution", "uvp", "unfair", "segments", "metrics", "channels", "costs", "revenue"]
CANVAS_HE = {"problem": "בעיה", "solution": "פתרון", "uvp": "הצעת ערך ייחודית", "unfair": "יתרון לא הוגן", "segments": "פלחי לקוחות",
             "metrics": "מדדי מפתח", "channels": "ערוצים", "costs": "מבנה עלויות", "revenue": "זרמי הכנסה"}

L = {
 "he": dict(dir="rtl", kind="מזכר עמוד אחד", to="אל", frm="מאת", date="תאריך", re="בנושא", cls="סיווג", ver="גרסה",
   bottom="שורה תחתונה", snap="כרטיס החברה", thesis="התזה", unit="כלכלה ליחידה (המחשה)", risk="מנוע הסיכון", moat="חפיר", breaks="נקודות שבירה",
   build="מה הייתי בונה", brk_note="סבירות×השפעה", verdict="פסק דין", watch="על מה להסתכל", annexes="נספחים", ctrl="בקרת מסמך", annex="נספח", page="עמוד",
   ue_h=["תרחיש", "LTV", "LTV : CAC", "החזר", "איזון"], months="ח׳", never="אין",
   strong="מגן", weak="רק נראה כמו הגנה", studio_loses="הסטודיו מפסיד ב-{s} מהעונות; הפלטפורמה ב-{p}. עם בלעדיות של $5m למופע: {x}.",
   A=["כרטיס החברה ועקוב אחרי הדולר", "Lean Canvas", "כלכלה ליחידה", "מנוע הסיכון", "החפיר", "נקודות שבירה", "PR/FAQ: מה הייתי בונה", "לקחים, שיטה והנחות", "מילון ומקורות"],
   fig="איור", src="מקור", inputs="נתונים", formula="הנוסחאות", sens="רגישות: הסיכוי לעונה מפסידה", hit="שיעור להיטים",
   params=["פרמטר", "ערך", "מקור"], reg=["#", "סיכון", "מקור", "ס׳", "ה׳", "סימן אזהרה", "תיקון"], rep="דיווח", ana="ניתוח",
   moat_h=["חפיר", "לפני", "אחרי", "המבחן"], diffs_h=["בלוק", "YouTube", "סטודיו־סטרימר קלאסי"], gl_h=["מונח", "English", "הגדרה"],
   ctrl_h=["גרסה", "תאריך", "סיווג", "מחבר", "סטטוס"], status="סופי", lessons="לקחים", method="שיטה", assum="הנחות", openq="שאלות פתוחות",
   refs="מקורות", kpi_src="מקור", threats="איומים על הגלגל", faq="שאלות ותשובות", kill="מתי הייתי מוותר", why_now="למה עכשיו",
   sim_cap="התפלגות הרווח לעונה של 20 מופעים, 400 עונות, זרע 47", sim_cap5="אותה סימולציה, כשהפלטפורמה משלמת $5m למופע על בלעדיות",
   ue_cap="רווח מצטבר צפוי ממנוי אחד, לפי תרחיש. הנקודה: חודש האיזון", share_cap="נתח מזמן הצפייה בטלוויזיה בארה״ב (נבנה מחדש)",
   fly_cap="גלגל התנופה; ✕ = חוליות שהאיומים פוגעים בהן", mx_cap="מטריצת סיכון: סבירות מול השפעה (1–3)", xlab="רווח או הפסד לעונה",
   axes=("סבירות", "השפעה"), st=["רווח ממוצע לעונה", "סיכוי לעונה מפסידה", "העונה הגרועה (5%)", "שיעור להיטים לאיזון"],
   p_names=["מופעים בעונה", "עונות", "זרע", "הכנסה ממוצעת ללהיט", "הכנסה ממוצעת לפלופ", "שיעור להיטים", "תקציב סטודיו למופע", "החלק של הפלטפורמה"],
   p_src=["מודל", "מודל", "mulberry32", "הנחה", "הנחה", "הנחה", "הנחה", "דיווח: 45–55%"], dollar="עקבו אחרי 100 דולר", ytn="יוטיוב", nfn="נטפליקס"),
 "en": dict(dir="ltr", kind="ONE-PAGER MEMO", to="To", frm="From", date="Date", re="Re", cls="Classification", ver="Version",
   bottom="Bottom line", snap="Company card", thesis="Thesis", unit="Unit economics (illustrative)", risk="Risk engine", moat="Moat", breaks="Breakpoints",
   build="What I'd build", brk_note="likelihood×impact", verdict="Verdict", watch="What to watch", annexes="Annexes", ctrl="Document control", annex="Annex", page="Page",
   ue_h=["Scenario", "LTV", "LTV : CAC", "Payback", "Break-even"], months="mo", never="none",
   strong="Protects", weak="Only looks like protection", studio_loses="The studio loses in {s} of seasons; the platform in {p}. With $5m-per-show exclusivity: {x}.",
   A=["Company card and follow the dollar", "Lean Canvas", "Unit economics", "Risk engine", "Moat", "Breakpoints", "PR/FAQ: what I'd build", "Lessons, method and assumptions", "Glossary and references"],
   fig="Figure", src="Source", inputs="Inputs", formula="Formulas", sens="Sensitivity: chance of a losing season", hit="Hit rate",
   params=["Parameter", "Value", "Source"], reg=["#", "Risk", "Source", "L", "I", "Warning signal", "Fix"], rep="report", ana="analysis",
   moat_h=["Moat", "Before", "After", "Test"], diffs_h=["Block", "YouTube", "Classic studio-streamer"], gl_h=["Term", "", "Definition"],
   ctrl_h=["Version", "Date", "Classification", "Author", "Status"], status="Final", lessons="Lessons", method="Method", assum="Assumptions", openq="Open questions",
   refs="References", kpi_src="Source", threats="Threats to the wheel", faq="FAQ", kill="When I would quit", why_now="Why now",
   sim_cap="Profit per season of 20 shows, 400 seasons, seed 47", sim_cap5="Same simulation, with the platform paying $5m per show for exclusivity",
   ue_cap="Expected cumulative profit from one subscriber, by scenario. Dot: break-even month", share_cap="Share of US TV viewing time (rebuilt)",
   fly_cap="The flywheel; ✕ = links the threats hit", mx_cap="Risk matrix: likelihood vs impact (1–3)", xlab="Profit or loss per season",
   axes=("Likelihood", "Impact"), st=["Mean profit per season", "Chance of a losing season", "Worst season (5%)", "Break-even hit rate"],
   p_names=["Shows per season", "Seasons", "Seed", "Mean hit revenue", "Mean flop revenue", "Hit rate", "Studio budget per show", "Platform share"],
   p_src=["model", "model", "mulberry32", "assumption", "assumption", "assumption", "assumption", "report: 45–55%"], dollar="Follow $100", ytn="YouTube", nfn="Netflix"),
}

def plain(s, g):
    s = re.sub(r"\[\[([a-z0-9\-]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([a-z0-9\-]+)\]\]", lambda m: g[m.group(1)]["term"], s)
    return s.replace("**", "")

def bold_html(s):
    s = H.escape(s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)

def pct(x): return f"{x*100:.0f}%"

# ------------------------------------------------------------------ data
def compute(d):
    U = {}
    for p in d["unit"]["presets"]:
        v = p["vals"]; U[p["id"]] = econ.unit(v["arpu"], v["margin"] / 100, v["churn"] / 100, v["cac"])
    R = d["risk"]
    sims = {x: econ.simulate(R, excl=x) for x in (0, 2, 5)}
    sens = []
    for hit in (5, 10, 15, 20, 25, 30):
        row = [hit]
        for ex in (0, 2, 5):
            s = econ.simulate(R, hit=hit, excl=ex); row.append(s["P"]["ploss"]) if ex else row.extend([s["S"]["ploss"], s["P"]["ploss"]])
        sens.append(row)
    return U, sims, sens

def content(d, en, lang):
    g = d["glossary"]; P = lambda s: plain(s, g)
    D = d["doc"]
    if lang == "en":
        c = dict(en); c["date"] = D["date"]; c["version"] = D["version"]
        c["unit_names"] = en["unit"]["presets"]; c["unit_src"] = en["unit"]["sources"]
        c["canvasA"] = en["canvas"]["blocksA"]; c["canvas_labels"] = en["canvas"]["labels"]; c["diffs"] = en["canvas"]["diffs"]
        c["moats"] = [dict(name=m[0], why=m[1], test=m[2], score=d["moat"]["moats"][i]["score"], after=d["moat"]["moats"][i]["after"], kind=d["moat"]["moats"][i]["kind"]) for i, m in enumerate(en["moat"]["moats"])]
        c["nodes"] = en["moat"]["nodes"]; c["threats"] = [dict(label=x[0], text=x[1]) for x in en["moat"]["threats"]]
        c["breaks"] = [dict(no=r["no"], src=r["src"], lik=r["lik"], imp=r["imp"], title=e[0], what=e[1], signal=e[2], fix=e[3]) for r, e in zip(d["breaks"]["items"], en["breaks"])]
        c["build_name"] = en["build"]["name"]; c["build_head"] = en["build"]["headline"]; c["build_sum"] = en["build"]["summary"]
        c["build_why"] = en["build"]["why"]; c["build_faq"] = en["build"]["faq"]; c["build_kill"] = en["build"]["kill"]
        c["share_names"] = [en["share"]["youtube"], en["share"]["big4"]]; c["share_note"] = en["share"]["note"]
        c["takeaways"] = [dict(kind=x[0], head=x[1], text=x[2]) for x in en["takeaways"]]
        c["gloss"] = [(k, d["glossary"][k]["en"], v) for k, v in en["glossary"].items()]
        c["risk_names"] = [en["risk"]["studio"], en["risk"]["platform"]]
        c["company_rows"] = en["company"]["rows"]; c["figures"] = en["company"]["figures"]; c["tagline"] = en["company"]["tagline"]
        c["dollar"] = en["company"]["dollar"]; c["unit_lesson"] = en["unit"]["lesson"]; c["risk_intro"] = en["risk"]["intro"]; c["risk_lesson"] = en["risk"]["lesson"]
        return c
    C = d["company"]; B = d["build"]
    c = dict(title=d["title"], subtitle=P(d["subtitle"]), classification=D["classification"], to=D["to"], from_=D["from"], re=D["re"],
             disclaimer=P(d["disclaimer"]), bottomLine=D["bottomLine"], thesis=D["thesis"], verdict=D["verdict"], watch=D["watch"],
             methodology=D["methodology"], assumptions=D["assumptions"], openQuestions=D["openQuestions"], references=D["references"],
             date=D["date"], version=D["version"])
    c["from"] = D["from"]
    c["tagline"] = P(C["tagline"]); c["company_rows"] = [[r["k"], P(r["v"])] for r in C["rows"][:4]]
    c["figures"] = [[f["v"], P(f["label"]) + (f" ({P(f['cmp']['label'])})" if f.get("cmp") and "%" not in f["v"] else ""), f["src"]] for f in C["figures"]]
    c["dollar"] = "בסרטון ארוך, מ-100 דולר של מפרסם היוצר מקבל 55 ויוטיוב 45. ב-Shorts קופת היוצרים מקבלת 45 ויוטיוב 55. סטרימר קלאסי שילם את כל התקציב לפני שמישהו צפה."
    c["unit_names"] = {p["id"]: p["label"] for p in d["unit"]["presets"]}; c["unit_src"] = {p["id"]: P(p["note"]) for p in d["unit"]["presets"]}
    c["unit_lesson"] = P(d["unit"]["lesson"]).replace("מה רואים כאן: ", "")
    c["canvasA"] = {k: [P(x) for x in d["canvas"]["a"]["blocks"][k]["items"]] for k in CANVAS}; c["canvas_labels"] = CANVAS_HE
    bb = d["canvas"]["b"]["blocks"]; aa = d["canvas"]["a"]["blocks"]
    c["diffs"] = [[CANVAS_HE[k], P(aa[k]["why"]), P(bb[k]["why"])] for k in sorted(CANVAS, key=lambda k: -bb[k].get("diff", 0)) if bb[k].get("diff", 0) >= 1][:5]
    c["moats"] = [dict(name=m["name"], why=P(m["why"]), test=P(m["test"]), score=m["score"], after=m["after"], kind=m["kind"]) for m in d["moat"]["moats"]]
    c["nodes"] = [n["label"] for n in d["moat"]["flywheel"]["nodes"]]; c["threats"] = [dict(label=x["label"], text=P(x["text"])) for x in d["moat"]["flywheel"]["threats"]]
    c["breaks"] = [dict(no=r["no"], src=r["src"], lik=r["lik"], imp=r["imp"], title=r["title"], what=P(r["what"]), signal=P(r["signal"]), fix=P(r["fix"])) for r in d["breaks"]["items"]]
    c["build_name"] = "Opening Night (מוצר בדוי)"; c["build_head"] = B["pr"]["headline"]; c["build_sum"] = P(B["pr"]["summary"])
    c["build_why"] = B["faqInt"][3]["a"]; c["build_faq"] = [[x["q"], x["a"]] for x in B["faqInt"][:3]]; c["build_kill"] = P(B["kill"]).replace("מתי הייתי מוותר: ", "")
    c["share_names"] = ["YouTube", "4 הגדולים"]; c["share_note"] = P(C["share"]["src"])
    c["takeaways"] = d["takeaways"]
    c["gloss"] = [(v["term"], v["en"], v["def"]) for k, v in d["glossary"].items()]
    c["risk_names"] = [d["risk"]["labels"]["studio"], d["risk"]["labels"]["platform"]]
    c["risk_intro"] = P(d["risk"]["intro"]); c["risk_lesson"] = P(d["risk"]["lesson"]).replace("זה כל ההבדל: ", "")
    return c

def make_charts(d, c, lang, U, sims):
    t = L[lang]; s = d["company"]["share"]["series"]
    cols = {"yt": charts.ACC, "nf": "#2a5db0", "young": charts.TOOL, "broken": charts.STUDIO}
    out = {}
    out["share"] = charts.share([s[0]["pts"], s[1]["pts"]], c["share_names"], lang)
    out["unit"] = charts.unit_curves([(c["unit_names"][k], U[k]["curve"], cols[k], U[k]["breakeven"]) for k in ("yt", "nf", "young", "broken")], lang)
    out["hist"] = charts.histogram(sims[0]["studio"], sims[0]["platform"], c["risk_names"], lang, xlab=t["xlab"])
    out["hist5"] = charts.histogram(sims[5]["studio"], sims[5]["platform"], c["risk_names"], lang, xlab=t["xlab"])
    out["mini"] = charts.histogram(sims[0]["studio"], sims[0]["platform"], c["risk_names"], lang, W=360, H=150, bins=26, xlab="")
    broken = sorted({i for th in d["moat"]["flywheel"]["threats"] for i in th["breaks"]})
    out["fly"] = charts.flywheel(c["nodes"], broken, lang)
    out["mx"] = charts.risk_matrix(c["breaks"], lang, axes=t["axes"])
    return out

# ------------------------------------------------------------------ HTML / PDF
CSS = """
@page{size:A4;margin:13mm 14mm 15mm}
*{box-sizing:border-box}
html{font-family:Heebo,Arial,sans-serif;color:#1b1f1c;font-size:9.6pt;line-height:1.45}
body{margin:0}
h1,h2,h3,h4{margin:0}
.p1{height:268mm;display:flex;flex-direction:column;overflow:hidden}
.band{display:flex;justify-content:space-between;align-items:center;background:#1d5e4b;color:#e9f4ef;padding:7px 12px;border-radius:6px;
  font:600 8pt/1 'IBM Plex Mono',monospace;letter-spacing:.08em;background-image:linear-gradient(rgba(255,255,255,.09) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.09) 1px,transparent 1px);background-size:12px 12px}
.band b{color:#f5c56b}
.p1 h1{font:700 21pt/1.15 'Frank Ruhl Libre',serif;margin:9px 0 6px}
.memo{width:100%;border-collapse:collapse;font-size:8.4pt;margin-bottom:7px}
.memo td{padding:2px 6px;border-bottom:1px solid #dde0d5;vertical-align:top}
.memo td.k{font-weight:700;color:#5f6b66;width:62px;white-space:nowrap}
.bl{background:#eef6f2;border-inline-start:4px solid #17765c;padding:7px 11px;border-radius:0 6px 6px 0;font-size:10pt;line-height:1.5;margin-bottom:8px}
.bl b{color:#17765c}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px;flex:1;min-height:0}
.p1 h3{font:700 8.2pt/1 'IBM Plex Mono',Heebo,monospace;letter-spacing:.06em;color:#a35f00;text-transform:uppercase;margin:7px 0 4px;padding-bottom:3px;border-bottom:1.5px solid #a35f00}
.p1 h3:first-child{margin-top:0}
.p1 p{margin:0 0 4px}
.p1 ul{margin:0;padding-inline-start:14px}
.p1 li{margin:0 0 2.5px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin:5px 0 2px}
.kpi{border:1px solid #dde0d5;border-radius:5px;padding:4px 5px}
.kpi b{display:block;font:800 12.5pt/1.1 Heebo,sans-serif;color:#17765c;direction:ltr;text-align:start}
.kpi span{display:block;font-size:7pt;line-height:1.3;color:#5f6b66}
table.t{width:100%;border-collapse:collapse;font-size:8.2pt}
table.eq{table-layout:fixed}
table.t th{background:#1b1f1c;color:#fff;font-weight:700;text-align:start;padding:3px 5px}
table.t td{padding:2.5px 5px;border-bottom:1px solid #dde0d5;vertical-align:top}
table.t tr:nth-child(even) td{background:#f6f7f2}
td.n,th.n{font-family:'IBM Plex Mono',monospace;white-space:nowrap;text-align:end;direction:ltr}
.mini svg{width:100%;height:auto;display:block}
.stat{font-size:8.4pt;color:#1b1f1c;margin:2px 0 0}
.mlist{list-style:none;padding:0!important}
.mlist li{display:flex;justify-content:space-between;gap:6px}
.pips{direction:ltr;letter-spacing:1px;color:#17765c;font-size:8pt;white-space:nowrap}
.pips.w{color:#a35f00}
.rl{list-style:none;padding:0!important}
.rl li{display:grid;grid-template-columns:24px 1fr auto;gap:5px}
.rl .no{font:700 7.5pt/1.5 'IBM Plex Mono',monospace}
.chip{font:600 7pt/1.4 'IBM Plex Mono',monospace;padding:0 5px;border-radius:7px;white-space:nowrap}
.c1{background:#e3f1e8;color:#1f6b3d}.c2{background:#fbefd6;color:#8a5a00}.c3{background:#fbe0dc;color:#9b2316}
.verdict{margin-top:6px;background:#1d5e4b;color:#f3f7f4;border-radius:6px;padding:7px 10px;font-size:8.8pt}
.verdict b{color:#f5c56b}
.verdict ul{margin:3px 0 0}
.f1{margin-top:6px;padding-top:5px;border-top:1px solid #dde0d5;font-size:7.4pt;color:#5f6b66;display:flex;justify-content:space-between;gap:10px}
/* annexes */
.pb{page-break-before:always}
h2.a{font:700 15pt/1.2 'Frank Ruhl Libre',serif;margin:0 0 8px;padding-bottom:6px;border-bottom:2px solid #17765c;display:flex;gap:10px;align-items:baseline}
h2.a .k{font:600 8.5pt/1 'IBM Plex Mono',monospace;color:#a35f00;letter-spacing:.08em}
h3.s{font-size:10.5pt;margin:12px 0 5px;color:#17765c}
p{margin:0 0 6px}
.fig{margin:8px 0 10px;break-inside:avoid}
.fig svg{width:100%;height:auto;display:block}
.cap{font-size:8pt;color:#5f6b66;margin-top:3px}
.cap b{color:#1b1f1c}
.box{background:#f4f6f1;border-radius:6px;padding:8px 11px;margin:8px 0;break-inside:avoid}
.lc{display:grid;grid-template-columns:repeat(10,1fr);gap:4px;grid-template-areas:"pr pr so so uv uv un un se se" "pr pr me me uv uv ch ch se se" "co co co co co re re re re re";margin:6px 0 10px}
.lc div{border:1px solid #c3c8b8;border-radius:5px;padding:5px 6px;font-size:7.6pt;line-height:1.35}
.lc div b{display:block;font-size:8.2pt;margin-bottom:2px;color:#17765c}
.lc ul{margin:0;padding-inline-start:11px}
.lc .uv{background:#eef6f2}
pre{font:8pt/1.45 'IBM Plex Mono',monospace;background:#1b1f1c;color:#e9f4ef;padding:8px 10px;border-radius:6px;direction:ltr;text-align:left;white-space:pre-wrap;margin:6px 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
.toc{width:100%;border-collapse:collapse;font-size:10pt}
.toc td{padding:4px 6px;border-bottom:1px dotted #c3c8b8}
.toc td.n{width:40px}
.qq{color:#fff;font-size:1pt}
.press{border:1px solid #e3dccb;background:#fffdf7;border-radius:4px;padding:10px 13px;font-family:'Frank Ruhl Libre',serif}
.press .h{font-size:13pt;font-weight:700;line-height:1.25;margin-bottom:4px}
"""

def esc(s): return H.escape(str(s))

def build_html(d, c, lang, svg, U, sims, sens, pages=None):
    t = L[lang]; dr = t["dir"]; ID = d["id"]
    def pg(k): return str(pages.get(k, "")) if pages else ""
    def mark(k): return "" if pages else f'<span class="qq">QQ{k}QQ</span>'
    fn = [0]
    def fig(key, cap):
        fn[0] += 1
        return f'<div class="fig">{svg[key]}<div class="cap"><b>{t["fig"]} {fn[0]}.</b> {esc(cap)}</div></div>'
    o = [f'<!doctype html><html lang="{lang}" dir="{dr}"><head><meta charset="utf-8"><link rel="stylesheet" href="../kit/fonts.css"><style>{CSS}</style></head><body>']
    # ---------------- page 1: the memo
    s0, s5 = sims[0], sims[5]
    ue_rows = "".join(f'<tr><td>{esc(c["unit_names"][k])}</td><td class="n">${U[k]["ltv"]:.0f}</td><td class="n">{U[k]["ratio"]:.1f}×</td>'
                      f'<td class="n">{U[k]["payback"]:.1f} {t["months"]}</td><td class="n">{(str(U[k]["breakeven"]) + " " + t["months"]) if U[k]["breakeven"] else t["never"]}</td></tr>' for k in ("yt", "nf", "young", "broken"))
    kpis = "".join(f'<div class="kpi"><b>{esc(f[0])}</b><span>{esc(f[1])}</span></div>' for f in c["figures"])
    lvl = lambda r: "c3" if r["lik"] * r["imp"] >= 6 else "c2" if r["lik"] * r["imp"] >= 3 else "c1"
    risks = "".join(f'<li><span class="no">{r["no"]}</span><span>{esc(r["title"])}</span><span class="chip {lvl(r)}">{r["lik"]}×{r["imp"]}</span></li>' for r in c["breaks"])
    strong = "".join(f'<li><span>{esc(m["name"])}</span><span class="pips">{"■" * m["score"]}{"□" * (5 - m["score"])}</span></li>' for m in c["moats"] if m["kind"] == "strong")
    weak = "".join(f'<li><span>{esc(m["name"])}</span><span class="pips w">{"■" * m["score"]}{"□" * (5 - m["score"])}</span></li>' for m in c["moats"] if m["kind"] == "weak")
    stat = t["studio_loses"].format(s=pct(s0["S"]["ploss"]), p=pct(s0["P"]["ploss"]), x=pct(s5["P"]["ploss"]))
    o.append(f'''<section class="p1">
<div class="band"><span>TEARDOWN · <b>{esc(t["kind"])}</b></span><span>TD/{ID}</span></div>
<h1>{esc(c["title"])}</h1>
<table class="memo"><tr><td class="k">{t["to"]}</td><td>{esc(c["to"])}</td><td class="k">{t["date"]}</td><td dir="ltr" style="text-align:start">{c["date"]}</td></tr>
<tr><td class="k">{t["frm"]}</td><td>{esc(c["from"])}</td><td class="k">{t["cls"]}</td><td>{esc(c["classification"])}</td></tr>
<tr><td class="k">{t["re"]}</td><td colspan="3">{esc(c["re"])}</td></tr></table>
<div class="bl"><b>{t["bottom"]}:</b> {esc(c["bottomLine"])}</div>
<div class="cols"><div>
<h3>{t["snap"]}</h3><p>{esc(c["tagline"])}</p><div class="kpis">{kpis}</div>
<h3>{t["thesis"]}</h3><ul>{"".join(f"<li>{bold_html(x)}</li>" for x in c["thesis"])}</ul>
<h3>{t["unit"]}</h3><table class="t"><tr>{"".join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(t["ue_h"]))}</tr>{ue_rows}</table>
<h3>{t["build"]}</h3><p><b>{esc(c["build_head"])}</b></p><p>{esc(c["build_sum"])}</p>
</div><div>
<h3>{t["risk"]}</h3><div class="mini">{svg["mini"]}</div><p class="stat">{esc(stat)}</p>
<h3>{t["moat"]}</h3><ul class="mlist">{strong}</ul><p style="margin:3px 0 1px;font-size:7.8pt;color:#a35f00">{t["weak"]}:</p><ul class="mlist">{weak}</ul>
<h3>{t["breaks"]} <span style="font-weight:500;text-transform:none;letter-spacing:0">({t["brk_note"]})</span></h3><ul class="rl">{risks}</ul>
<div class="verdict"><b>{t["verdict"]}:</b> {esc(c["verdict"])}<ul>{"".join(f"<li>{esc(w)}</li>" for w in c["watch"])}</ul></div>
</div></div>
<div class="f1"><span>{esc(c["disclaimer"])}</span></div>
</section>''')
    # ---------------- page 2: control + annex index
    o.append(f'<section class="pb"><h2 class="a">{t["ctrl"]}</h2>'
             f'<table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["ctrl_h"])}</tr><tr><td class="n">{c["version"]}</td><td class="n">{c["date"]}</td><td>{esc(c["classification"])}</td><td>Teardown</td><td>{t["status"]}</td></tr></table>'
             f'<p style="margin-top:10px">{esc(c["subtitle"])}</p>'
             f'<h3 class="s">{t["annexes"]}</h3><table class="toc">' +
             "".join(f'<tr><td class="n">{chr(65+i)}</td><td>{esc(a)}</td><td class="n">{pg("A"+str(i))}</td></tr>' for i, a in enumerate(t["A"])) +
             f'</table><div class="box">{esc(c["disclaimer"])}</div></section>')
    def ah(i): return f'<h2 class="a pb"><span class="k">{t["annex"].upper()} {chr(65+i)}</span>{esc(t["A"][i])}{mark("A"+str(i))}</h2>'
    # A company
    o.append(ah(0) + f'<p>{esc(c["tagline"])}</p><table class="t">' + "".join(f'<tr><td style="width:24%"><b>{esc(r[0])}</b></td><td>{esc(r[1])}</td></tr>' for r in c["company_rows"]) + '</table>'
             + f'<h3 class="s">{t["snap"]}</h3><table class="t"><tr><th>#</th><th></th><th>{t["kpi_src"]}</th></tr>' + "".join(f'<tr><td class="n">{esc(f[0])}</td><td>{esc(f[1])}</td><td>{esc(f[2])}</td></tr>' for f in c["figures"]) + '</table>'
             + f'<h3 class="s">{t["dollar"]}</h3><p>{esc(c["dollar"])}</p>' + fig("share", t["share_cap"]) + f'<p class="cap">{esc(c["share_note"])}</p>')
    # B canvas
    lc = "".join(f'<div class="{k[:2]} {"uv" if k == "uvp" else ""}" style="grid-area:{ {"problem":"pr","solution":"so","uvp":"uv","unfair":"un","segments":"se","metrics":"me","channels":"ch","costs":"co","revenue":"re"}[k] }"><b>{i+1}. {esc(c["canvas_labels"][k])}</b><ul>{"".join(f"<li>{esc(x)}</li>" for x in c["canvasA"][k])}</ul></div>' for i, k in enumerate(CANVAS))
    o.append(ah(1) + f'<div class="lc">{lc}</div><h3 class="s">{esc(t["diffs_h"][1])} ↔ {esc(t["diffs_h"][2])}</h3><table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["diffs_h"])}</tr>'
             + "".join(f'<tr><td><b>{esc(r[0])}</b></td><td>{esc(r[1])}</td><td>{esc(r[2])}</td></tr>' for r in c["diffs"]) + '</table>')
    # C unit economics
    code = d["unit"]["formula"]["code"]
    rows = "".join(f'<tr><td>{esc(c["unit_names"][k])}</td><td class="n">${p["vals"]["arpu"]}</td><td class="n">{p["vals"]["margin"]}%</td><td class="n">{p["vals"]["churn"]}%</td><td class="n">${p["vals"]["cac"]}</td><td class="n">${U[k]["ltv"]:.0f}</td><td class="n">{U[k]["ratio"]:.1f}×</td></tr>'
                   for p in d["unit"]["presets"] for k in [p["id"]])
    srcs = "".join(f'<li><b>{esc(c["unit_names"][k])}:</b> {esc(c["unit_src"][k])}</li>' for k in ("yt", "nf", "young", "broken"))
    o.append(ah(2) + f'<h3 class="s">{t["formula"]}</h3><pre>{esc(code)}</pre><table class="t"><tr><th>{t["ue_h"][0]}</th><th class="n">ARPU</th><th class="n">Margin</th><th class="n">Churn</th><th class="n">CAC</th><th class="n">LTV</th><th class="n">LTV:CAC</th></tr>{rows}</table>'
             + fig("unit", t["ue_cap"]) + f'<ul style="font-size:8.4pt">{srcs}</ul><div class="box">{esc(c["unit_lesson"])}</div>')
    # D risk engine
    R = d["risk"]; v = {x["id"]: x["v"] for x in R["inputs"]}
    params = [(x, y, z) for (x, y, z) in zip(t["p_names"], [R["shows"], R["seasons"], R["seed"], f'${R["revHit"]}m', f'${R["revFlop"]}m', f'{v["hit"]}%', f'${v["budget"]}m', f'{v["share"]}%'], t["p_src"])]
    sens_rows = "".join(f'<tr><td class="n">{r[0]}%</td><td class="n">{pct(r[1])}</td><td class="n">{pct(r[2])}</td><td class="n">{pct(r[3])}</td><td class="n">{pct(r[4])}</td></tr>' for r in sens)
    be = s0["be"]["studio"]
    o.append(ah(3) + f'<p>{esc(c["risk_intro"])}</p><div class="two"><table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["params"])}</tr>'
             + "".join(f'<tr><td>{esc(a)}</td><td class="n">{esc(b)}</td><td>{esc(cc)}</td></tr>' for a, b, cc in params) + '</table>'
             + f'<table class="t"><tr><th></th><th class="n">{esc(c["risk_names"][0])}</th><th class="n">{esc(c["risk_names"][1])}</th></tr>'
             + f'<tr><td>{t["st"][0]}</td><td class="n">{charts.money(s0["S"]["mean"])}</td><td class="n">{charts.money(s0["P"]["mean"])}</td></tr>'
             + f'<tr><td>{t["st"][1]}</td><td class="n">{pct(s0["S"]["ploss"])}</td><td class="n">{pct(s0["P"]["ploss"])}</td></tr>'
             + f'<tr><td>{t["st"][2]}</td><td class="n">{charts.money(s0["S"]["p5"])}</td><td class="n">{charts.money(s0["P"]["p5"])}</td></tr>'
             + f'<tr><td>{t["st"][3]}</td><td class="n">{be*100:.1f}%</td><td class="n">0%</td></tr></table></div>'
             + fig("hist", t["sim_cap"]) + fig("hist5", t["sim_cap5"])
             + f'<h3 class="s">{t["sens"]}</h3><table class="t eq"><tr><th class="n">{t["hit"]}</th><th class="n">{esc(c["risk_names"][0])}</th><th class="n">{esc(c["risk_names"][1])} · $0</th><th class="n">· $2m</th><th class="n">· $5m</th></tr>{sens_rows}</table>'
             + f'<pre>{esc(R["formula"]["code"])}</pre><div class="box">{esc(c["risk_lesson"])}</div>')
    # E moat
    o.append(ah(4) + f'<div class="two"><div>{fig("fly", t["fly_cap"])}</div><div><h3 class="s">{t["threats"]}</h3><ul>' + "".join(f'<li><b>{esc(x["label"])}:</b> {esc(x["text"])}</li>' for x in c["threats"]) + '</ul></div></div>'
             + f'<table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["moat_h"])}</tr>' + "".join(f'<tr><td><b>{esc(m["name"])}</b><br><span style="color:#5f6b66">{esc(m["why"])}</span></td><td class="n">{m["score"]}/5</td><td class="n">{m["after"]}/5</td><td>{esc(m["test"])}</td></tr>' for m in c["moats"]) + '</table>')
    # F breakpoints
    o.append(ah(5) + f'<div class="two"><div>{fig("mx", t["mx_cap"])}</div><div><ul style="font-size:8.6pt">' + "".join(f'<li><b>{r["no"]} {esc(r["title"])}:</b> {esc(r["what"])}</li>' for r in c["breaks"]) + '</ul></div></div>'
             + f'<table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["reg"])}</tr>' + "".join(f'<tr><td class="n">{r["no"]}</td><td><b>{esc(r["title"])}</b></td><td>{t["rep"] if r["src"] == "report" else t["ana"]}</td><td class="n">{r["lik"]}</td><td class="n">{r["imp"]}</td><td>{esc(r["signal"])}</td><td>{esc(r["fix"])}</td></tr>' for r in c["breaks"]) + '</table>')
    # G PR/FAQ
    o.append(ah(6) + f'<div class="press"><div class="h">{esc(c["build_head"])}</div><p>{esc(c["build_sum"])}</p></div><h3 class="s">{t["why_now"]}</h3><p>{esc(c["build_why"])}</p><h3 class="s">{t["faq"]}</h3>'
             + "".join(f'<p><b>{esc(q)}</b><br>{esc(a)}</p>' for q, a in c["build_faq"]) + f'<div class="box"><b>{t["kill"]}:</b> {esc(c["build_kill"])}</div>')
    # H lessons, method
    o.append(ah(7) + f'<h3 class="s">{t["lessons"]}</h3>' + "".join(f'<p><b>{esc(x["kind"])} · {esc(x["head"])}.</b> {esc(x["text"])}</p>' for x in c["takeaways"])
             + f'<h3 class="s">{t["method"]}</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in c["methodology"]) + '</ul>'
             + f'<h3 class="s">{t["assum"]}</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in c["assumptions"]) + '</ul>'
             + f'<h3 class="s">{t["openq"]}</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in c["openQuestions"]) + '</ul>')
    # I glossary
    o.append(ah(8) + f'<table class="t"><tr>{"".join(f"<th>{h}</th>" for h in t["gl_h"])}</tr>' + "".join(f'<tr><td><b>{esc(a)}</b></td><td dir="ltr" style="text-align:start">{esc(b) if lang == "he" else ""}</td><td>{esc(cc)}</td></tr>' for a, b, cc in c["gloss"]) + '</table>'
             + f'<h3 class="s">{t["refs"]}</h3><ol dir="ltr" style="text-align:left">' + "".join(f"<li>{esc(x)}</li>" for x in c["references"]) + '</ol>')
    o.append("</body></html>")
    return "".join(o)

def find_pages(pdf):
    out = {}
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))
    for p in range(1, n + 1):
        txt = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), str(pdf), "-"], capture_output=True, text=True).stdout
        for m in re.findall(r"QQ(A\d+)QQ", txt): out.setdefault(m, p)
    return out, n

def render_pdf(pg, html_text, out, lang, ID):
    f = BUILD / f"memo-{lang}.html"; f.write_text(html_text, encoding="utf-8")
    pg.goto(SERVER + f".docbuild/memo-{lang}.html", wait_until="networkidle"); pg.evaluate("document.fonts.ready")
    over = pg.evaluate("(() => { const p = document.querySelector('.p1'); return [...p.children].some(c => c.getBoundingClientRect().bottom > p.getBoundingClientRect().bottom + 1) || p.scrollHeight > p.clientHeight + 1; })()")
    foot = (f'<div style="width:100%;font:7pt Heebo,Arial;color:#5f6b66;padding:0 14mm;display:flex;justify-content:space-between;direction:{"rtl" if lang == "he" else "ltr"}">'
            f'<span>Teardown · TD/{ID}</span><span dir="ltr"><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    pg.pdf(path=str(out), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>", footer_template=foot,
           margin={"top": "13mm", "bottom": "15mm", "left": "14mm", "right": "14mm"}, prefer_css_page_size=False)
    return over

def svg_png(pg, svgs, lang):
    out = {}
    for k, s in svgs.items():
        f = BUILD / f"chart-{lang}-{k}.html"
        f.write_text(f'<!doctype html><html dir="{"rtl" if lang == "he" else "ltr"}"><head><meta charset="utf-8"><link rel="stylesheet" href="../kit/fonts.css"><style>body{{margin:0;background:#fff}}svg{{display:block}}</style></head><body>{s}</body></html>', encoding="utf-8")
        pg.goto(SERVER + f".docbuild/{f.name}", wait_until="networkidle"); pg.evaluate("document.fonts.ready")
        p = BUILD / f"chart-{lang}-{k}.png"; pg.locator("svg").screenshot(path=str(p)); out[k] = p
    return out

# ------------------------------------------------------------------ DOCX
ACC = RGBColor(0x17, 0x76, 0x5C); TOOL = RGBColor(0xA3, 0x5F, 0x00); GREY = RGBColor(0x5F, 0x6B, 0x66); INK = RGBColor(0x1B, 0x1F, 0x1C)

def set_rtl_par(p, rtl):
    if rtl:
        # bidi only. Do NOT set jc="right": in a bidi paragraph it means "end" (= LEFT) in LibreOffice and current Word.
        pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:bidi"); b.set(qn("w:val"), "1"); pPr.append(b)

def run(p, text, rtl, bold=False, size=None, color=None, mono=False):
    r = p.add_run(text); rPr = r._r.get_or_add_rPr()
    fonts = rPr.find(qn("w:rFonts"))
    if fonts is None: fonts = OxmlElement("w:rFonts"); rPr.insert(0, fonts)
    f = "Consolas" if mono else "Arial"
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): fonts.set(qn(a), f)
    if rtl: e = OxmlElement("w:rtl"); e.set(qn("w:val"), "1"); rPr.append(e)
    r.bold = bold
    if bold and rtl: rPr.append(OxmlElement("w:bCs"))
    if size: r.font.size = Pt(size); sz = OxmlElement("w:szCs"); sz.set(qn("w:val"), str(int(size * 2))); rPr.append(sz)
    if color: r.font.color.rgb = color
    return r

def rich_run(p, text, rtl, size=None, color=None):
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part: run(p, part, rtl, bold=bool(i % 2), size=size, color=color)

def para(doc, text="", rtl=False, size=10, bold=False, color=None, after=4, style=None, before=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    set_rtl_par(p, rtl)
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.15
    if before is not None: p.paragraph_format.space_before = Pt(before)
    if text: run(p, text, rtl, bold=bold, size=size, color=color)
    return p

def heading(doc, text, rtl, kicker=None, size=15):
    p = doc.add_paragraph(style="Heading 1"); set_rtl_par(p, rtl)
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(6); p.paragraph_format.keep_with_next = True
    if kicker: run(p, kicker + "  ", rtl, bold=True, size=9, color=TOOL, mono=not rtl)
    run(p, text, rtl, bold=True, size=size, color=INK)
    return p

def sub(doc, text, rtl, size=10.5):
    p = para(doc, "", rtl, after=3, before=8); p.paragraph_format.keep_with_next = True; run(p, text, rtl, bold=True, size=size, color=ACC); return p

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcolor); tcPr.append(s)

def table(doc, header, rows, rtl, widths, size=8.5, head=True):
    t = doc.add_table(rows=1 if head else 0, cols=len(widths)); t.style = "Table Grid"; t.autofit = False; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    if rtl: t._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
    if head:
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]; c.paragraphs[0].text = ""; set_rtl_par(c.paragraphs[0], rtl)
            run(c.paragraphs[0], h, rtl, bold=True, size=size, color=RGBColor(0xFF, 0xFF, 0xFF)); shade(c, "1B1F1C")
    for ri, r in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(r):
            p = cells[i].paragraphs[0]; v = str(v)
            if ri % 2: shade(cells[i], "F6F7F2")
            if rtl and not HEB.search(v): p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; rich_run(p, v, False, size=size)
            else: set_rtl_par(p, rtl); rich_run(p, v, rtl, size=size)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w); gc = t._tbl.tblGrid.findall(qn("w:gridCol"))[i]; gc.set(qn("w:w"), str(int(Cm(w).twips)))
    for row in t.rows:
        for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(2); sp.paragraph_format.line_spacing = 0.8
    return t

def bullets(doc, items, rtl, size=9.5):
    """hand-built hanging bullets: Word's List Bullet style is left-indented and breaks in RTL"""
    for x in items:
        p = para(doc, "", rtl, after=2); f = p.paragraph_format
        if not rtl: f.left_indent = Cm(0.55); f.first_line_indent = Cm(-0.4)   # LibreOffice misaligns hanging indents in bidi paragraphs
        run(p, ("\u200f•\u00a0\u00a0\u200f" if rtl else "•\u00a0\u00a0"), rtl, size=size, color=ACC); rich_run(p, x, rtl, size=size)

def field(p, instr):
    r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin"); r._r.append(f1)
    r2 = p.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r2._r.append(it)
    r3 = p.add_run(); f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end"); r3._r.append(f2)

def figure(doc, png, cap, rtl, n, width=16.5):
    p = para(doc, "", rtl, after=1); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(png), width=Cm(width))
    cp = para(doc, "", rtl, after=8); run(cp, f"{L['he' if rtl else 'en']['fig']} {n}. ", rtl, bold=True, size=8.5); run(cp, cap, rtl, size=8.5, color=GREY)

def build_docx(d, c, lang, png, U, sims, sens, out):
    rtl = lang == "he"; t = L[lang]; ID = d["id"]; fn = [0]
    doc = Document(); sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.8); sec.top_margin = Cm(1.4); sec.bottom_margin = Cm(1.5)
    if rtl: sec._sectPr.append(OxmlElement("w:bidi"))
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10)
    hp = sec.header.paragraphs[0]; set_rtl_par(hp, rtl); run(hp, f"Teardown · TD/{ID} · {c['title']}", rtl, size=8, color=GREY)
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(fp, t["page"] + " ", rtl, size=8, color=GREY); field(fp, "PAGE")
    def fig(k, cap, w=16.5):
        fn[0] += 1; figure(doc, png[k], cap, rtl, fn[0], w)
    s0, s5 = sims[0], sims[5]
    # ---- page 1: the memo (compact)
    p = para(doc, "", rtl, after=2); run(p, "TEARDOWN · " + t["kind"] + f"   TD/{ID}", rtl, bold=True, size=8.5, color=TOOL)
    para(doc, c["title"], rtl, size=19, bold=True, after=3)
    table(doc, [], [[t["to"], c["to"], t["date"], c["date"]], [t["frm"], c["from"], t["cls"], c["classification"]], [t["re"], c["re"], "", ""]], rtl, [1.6, 7.6, 2.0, 6.2], size=8, head=False)
    p = para(doc, "", rtl, after=5); run(p, t["bottom"] + ": ", rtl, bold=True, size=9.5, color=ACC); run(p, c["bottomLine"], rtl, size=9.5)
    sub(doc, t["thesis"], rtl, 9.5); bullets(doc, c["thesis"], rtl, 8.8)
    sub(doc, t["unit"], rtl, 9.5)
    table(doc, t["ue_h"], [[c["unit_names"][k], f'${U[k]["ltv"]:.0f}', f'{U[k]["ratio"]:.1f}×', f'{U[k]["payback"]:.1f} {t["months"]}', (f'{U[k]["breakeven"]} {t["months"]}' if U[k]["breakeven"] else t["never"])] for k in ("yt", "nf", "young", "broken")], rtl, [6.6, 2.6, 2.6, 2.8, 2.8], size=8)
    sub(doc, t["risk"], rtl, 9.5)
    para(doc, t["studio_loses"].format(s=pct(s0["S"]["ploss"]), p=pct(s0["P"]["ploss"]), x=pct(s5["P"]["ploss"])), rtl, size=8.8, after=2)
    sub(doc, t["moat"] + " · " + t["breaks"], rtl, 9.5)
    table(doc, [], [[f'{m["name"]} {m["score"]}/5' for m in c["moats"][:4]], [f'{r["no"]} {r["title"]} ({r["lik"]}×{r["imp"]})' for r in c["breaks"][:4]], [f'{r["no"]} {r["title"]} ({r["lik"]}×{r["imp"]})' for r in c["breaks"][4:]] + ["", ""]], rtl, [4.35] * 4, size=7.8, head=False)
    sub(doc, t["build"], rtl, 9.5); para(doc, c["build_head"], rtl, size=8.8, bold=True, after=2)
    p = para(doc, "", rtl, after=2); run(p, t["verdict"] + ": ", rtl, bold=True, size=9, color=ACC); run(p, c["verdict"] + " " + t["watch"] + ": " + "; ".join(c["watch"]) + ".", rtl, size=9)
    para(doc, c["disclaimer"], rtl, size=7.5, color=GREY, after=0)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    # ---- control + index
    heading(doc, t["ctrl"], rtl)
    table(doc, t["ctrl_h"], [[c["version"], c["date"], c["classification"], "Teardown", t["status"]]], rtl, [2.0, 2.6, 6.0, 3.0, 3.8])
    para(doc, c["subtitle"], rtl, size=10, after=8)
    sub(doc, t["annexes"], rtl)
    for i, a in enumerate(t["A"]): p = para(doc, "", rtl, after=2); run(p, f"{chr(65+i)}   ", rtl, bold=True, color=ACC); run(p, a, rtl)
    def ah(i):
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE); heading(doc, t["A"][i], rtl, f'{t["annex"].upper()} {chr(65+i)}')
    ah(0); para(doc, c["tagline"], rtl, after=4)
    table(doc, [t["snap"], ""], c["company_rows"], rtl, [3.6, 13.8], head=False)
    table(doc, ["", "", t["kpi_src"]], c["figures"], rtl, [2.4, 11.0, 4.0])
    sub(doc, t["dollar"], rtl); para(doc, c["dollar"], rtl)
    fig("share", t["share_cap"]); para(doc, c["share_note"], rtl, size=8, color=GREY)
    ah(1)
    table(doc, [c["canvas_labels"][k] for k in ("problem", "solution", "uvp")], [["\n".join("• " + x for x in c["canvasA"][k]) for k in ("problem", "solution", "uvp")]], rtl, [5.8] * 3, size=8)
    table(doc, [c["canvas_labels"][k] for k in ("unfair", "segments", "metrics")], [["\n".join("• " + x for x in c["canvasA"][k]) for k in ("unfair", "segments", "metrics")]], rtl, [5.8] * 3, size=8)
    table(doc, [c["canvas_labels"][k] for k in ("channels", "costs", "revenue")], [["\n".join("• " + x for x in c["canvasA"][k]) for k in ("channels", "costs", "revenue")]], rtl, [5.8] * 3, size=8)
    sub(doc, f'{t["diffs_h"][1]} ↔ {t["diffs_h"][2]}', rtl); table(doc, t["diffs_h"], c["diffs"], rtl, [3.4, 7.0, 7.0], size=8)
    ah(2)
    sub(doc, t["formula"], rtl); p = para(doc, "", False, after=6)
    for ln in d["unit"]["formula"]["code"].split("\n"): run(p, ln + "\n", False, size=7.5, mono=True)
    table(doc, [t["ue_h"][0], "ARPU", "Margin", "Churn", "CAC", "LTV", "LTV:CAC"], [[c["unit_names"][p_["id"]], f'${p_["vals"]["arpu"]}', f'{p_["vals"]["margin"]}%', f'{p_["vals"]["churn"]}%', f'${p_["vals"]["cac"]}', f'${U[p_["id"]]["ltv"]:.0f}', f'{U[p_["id"]]["ratio"]:.1f}×'] for p_ in d["unit"]["presets"]], rtl, [5.0, 2.0, 2.0, 2.0, 2.0, 2.2, 2.2], size=8)
    fig("unit", t["ue_cap"])
    bullets(doc, [f'**{c["unit_names"][k]}:** {c["unit_src"][k]}' for k in ("yt", "nf", "young", "broken")], rtl, 8.5)
    para(doc, c["unit_lesson"], rtl, size=9.5, before=6)
    ah(3); para(doc, c["risk_intro"], rtl)
    table(doc, ["", c["risk_names"][0], c["risk_names"][1]], [[t["st"][0], charts.money(s0["S"]["mean"]), charts.money(s0["P"]["mean"])], [t["st"][1], pct(s0["S"]["ploss"]), pct(s0["P"]["ploss"])], [t["st"][2], charts.money(s0["S"]["p5"]), charts.money(s0["P"]["p5"])], [t["st"][3], f'{s0["be"]["studio"]*100:.1f}%', "0%"]], rtl, [5.4, 6.0, 6.0])
    fig("hist", t["sim_cap"], 15.5); fig("hist5", t["sim_cap5"], 15.5)
    sub(doc, t["sens"], rtl)
    table(doc, [t["hit"], c["risk_names"][0], c["risk_names"][1] + " · $0", "· $2m", "· $5m"], [[f"{r[0]}%"] + [pct(x) for x in r[1:]] for r in sens], rtl, [2.8, 4.0, 4.4, 3.1, 3.1], size=8)
    para(doc, c["risk_lesson"], rtl, size=9.5, before=4)
    ah(4); fig("fly", t["fly_cap"], 10.5)
    sub(doc, t["threats"], rtl); bullets(doc, [f'**{x["label"]}:** {x["text"]}' for x in c["threats"]], rtl, 9)
    table(doc, t["moat_h"], [[f'**{m["name"]}** {m["why"]}', f'{m["score"]}/5', f'{m["after"]}/5', m["test"]] for m in c["moats"]], rtl, [7.6, 1.6, 1.6, 6.6], size=8)
    ah(5); fig("mx", t["mx_cap"], 8.5)
    table(doc, t["reg"], [[r["no"], r["title"], t["rep"] if r["src"] == "report" else t["ana"], r["lik"], r["imp"], r["signal"], r["fix"]] for r in c["breaks"]], rtl, [1.1, 3.0, 1.6, 0.8, 0.8, 4.8, 5.3], size=7.8)
    ah(6); para(doc, c["build_head"], rtl, size=12, bold=True, after=4); para(doc, c["build_sum"], rtl)
    sub(doc, t["why_now"], rtl); para(doc, c["build_why"], rtl)
    sub(doc, t["faq"], rtl)
    for q, a in c["build_faq"]: para(doc, q, rtl, bold=True, after=1); para(doc, a, rtl, after=5)
    p = para(doc, "", rtl, before=4); run(p, t["kill"] + ": ", rtl, bold=True, color=ACC); run(p, c["build_kill"], rtl)
    ah(7); sub(doc, t["lessons"], rtl)
    for x in c["takeaways"]: p = para(doc, "", rtl, after=4); run(p, f'{x["kind"]} · {x["head"]}. ', rtl, bold=True); run(p, x["text"], rtl)
    sub(doc, t["method"], rtl); bullets(doc, c["methodology"], rtl)
    sub(doc, t["assum"], rtl); bullets(doc, c["assumptions"], rtl)
    sub(doc, t["openq"], rtl); bullets(doc, c["openQuestions"], rtl)
    ah(8)
    table(doc, t["gl_h"] if rtl else [t["gl_h"][0], "Definition"], [[a, b, cc] for a, b, cc in c["gloss"]] if rtl else [[b, cc] for a, b, cc in c["gloss"]], rtl, [3.6, 3.8, 10.0] if rtl else [4.4, 13.0], size=8)
    sub(doc, t["refs"], rtl)
    for i, r in enumerate(c["references"], 1): p = para(doc, "", False, after=2); run(p, f"{i}. {r}", False, size=9)
    doc.save(str(out))

# ------------------------------------------------------------------ main
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    ID = sys.argv[1]; folder = ROOT / "items" / ID; docs = folder / "docs"; docs.mkdir(parents=True, exist_ok=True); BUILD.mkdir(exist_ok=True)
    d = json.loads((folder / "item.json").read_text(encoding="utf-8")); en = json.loads((folder / "doc-en.json").read_text(encoding="utf-8"))
    U, sims, sens = compute(d)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else p.chromium.launch()
        pg = b.new_page(viewport={"width": 900, "height": 1200}, device_scale_factor=2)
        for lang in ("he", "en"):
            c = content(d, en, lang); svgs = make_charts(d, c, lang, U, sims)
            pdf = docs / f"teardown-{ID}-{lang}.pdf"
            render_pdf(pg, build_html(d, c, lang, svgs, U, sims, sens), pdf, lang, ID)
            pages, _ = find_pages(pdf)
            over = render_pdf(pg, build_html(d, c, lang, svgs, U, sims, sens, pages), pdf, lang, ID)
            _, n = find_pages(pdf)
            print(f"{pdf.name}: {n} pages, annex pages {pages}" + ("  !! PAGE 1 OVERFLOWS" if over else "  · page 1 fits"))
            if over: sys.exit("page 1 overflows: cut words, do not shrink type")
            png = svg_png(pg, svgs, lang)
            build_docx(d, c, lang, png, U, sims, sens, docs / f"teardown-{ID}-{lang}.docx"); print("wrote", f"teardown-{ID}-{lang}.docx")
        b.close()
    subprocess.run(["pdftoppm", "-png", "-r", "60", "-f", "1", "-l", "1", "-singlefile", str(docs / f"teardown-{ID}-he.pdf"), str(docs / "cover-he")], check=True)
    print("wrote docs/cover-he.png")

if __name__ == "__main__":
    main()
