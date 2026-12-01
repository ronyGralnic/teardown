#!/usr/bin/env python3
"""Teardown · validate and build one item folder.

Usage:  python3 tools/build_item.py <ID> [--base https://ronygralnic.github.io/teardown/] [--check-only]

Validates items/<ID>/item.json (see validate() for the rules), then writes
  items/<ID>/index.html  (from templates/item.html, title/description/OG filled in)
  items/<ID>/data.js     (window.DESK_ITEM = item.json; lets the page work from file:// with no server)
and updates items/index.json + items/data.js (window.DESK_INDEX).
item.json / index.json are the source of truth; data.js files are generated. Never edit them by hand.
A new item needs no engine change: add a folder with item.json (+ doc-en.json for the English memo) and run this.
"""
import json, sys, html, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://ronygralnic.github.io/teardown/"
TERM = re.compile(r"\[\[([a-z0-9\-]+)(?:\|[^\]]+)?\]\]")
CANVAS = ["problem", "solution", "uvp", "unfair", "segments", "metrics", "channels", "costs", "revenue"]
SECTIONS = ["company", "canvas", "unit", "risk", "moat", "breaks", "build", "rebuild"]

def strip_markup(s):
    s = re.sub(r"\[\[[a-z0-9\-]+\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([a-z0-9\-]+)\]\]", r"\1", s)
    s = re.sub(r"==([^=]+)==", r"\1", s)
    s = re.sub(r"\|\|([^|]+)\|\|", r"\1", s)
    return s.replace("**", "")

def walk(o, path=""):
    if isinstance(o, str): yield path, o
    elif isinstance(o, list):
        for i, x in enumerate(o): yield from walk(x, f"{path}[{i}]")
    elif isinstance(o, dict):
        for k, x in o.items(): yield from walk(x, f"{path}.{k}" if path else k)

def validate(d):
    errs = []
    g = d.get("glossary", {})
    for k, v in g.items():
        for f in ("term", "en", "def", "example"):
            if not v.get(f): errs.append(f"glossary.{k} missing {f}")
    for path, s in walk({k: v for k, v in d.items() if k not in ("glossary", "doc")}):
        for t in TERM.findall(s):
            if t not in g: errs.append(f"{path}: term [[{t}]] not in glossary")
        if "כתבה" in s: errs.append(f"{path}: uses the word כתבה (say הסיפור / הדיווח)")
        if any("[[" in b for b in re.findall(r"\*\*([^*]+)\*\*", s)): errs.append(f"{path}: a term inside **bold** does not render")
    for path, s in walk(d.get("doc", {})):
        if "כתבה" in s: errs.append(f"doc.{path}: uses the word כתבה")
    quotes = [q for q in (d.get("minute", {}).get("quote"), d.get("moat", {}).get("quote")) if q]
    if len(quotes) > 1: errs.append("more than one quote in the item")
    for q in quotes:
        if len(q["text"].split()) >= 15: errs.append(f"quote has {len(q['text'].split())} words (must be < 15)")
    if len(d.get("trailer", [])) < 2 or not d["trailer"][-1].strip().endswith("?"): errs.append("trailer must end with an open question")
    if not 3 <= len(d.get("takeaways", [])) <= 5: errs.append("takeaways: 3–5 items")
    for s in SECTIONS:
        if s in d and s not in d.get("teach", {}): errs.append(f"teach.{s} missing (what / why / how box)")
    for p in d.get("parts", []):
        if p["to"] not in d: errs.append(f"part P-{p['no']} points at missing section {p['to']}")
    if "canvas" in d:
        for side in ("a", "b"):
            for k in CANVAS:
                if k not in d["canvas"][side]["blocks"]: errs.append(f"canvas.{side} missing block {k}")
    if "unit" in d:
        ids = {x["id"] for x in d["unit"]["inputs"]}
        if ids != {"arpu", "margin", "churn", "cac"}: errs.append("unit.inputs must be exactly arpu, margin, churn, cac")
        for p in d["unit"]["presets"]:
            if set(p["vals"]) != ids: errs.append(f"unit preset {p['id']} must set all four inputs")
            if not p.get("note"): errs.append(f"unit preset {p['id']} needs a note saying where each number comes from")
    if "risk" in d:
        if {x["id"] for x in d["risk"]["inputs"]} != {"hit", "budget", "share", "excl"}: errs.append("risk.inputs must be hit, budget, share, excl")
    if "breaks" in d:
        for r in d["breaks"]["items"]:
            if r["src"] not in ("report", "analysis"): errs.append(f"{r['id']}: src must be report or analysis")
            if not (1 <= r["lik"] <= 3 and 1 <= r["imp"] <= 3): errs.append(f"{r['id']}: lik/imp must be 1–3")
    if "rebuild" in d:
        for i, q in enumerate(d["rebuild"]["quiz"]):
            if not 0 <= q["a"] < len(q["o"]): errs.append(f"quiz {i}: answer index out of range")
    STATIONS = set(SECTIONS) | {"minute", "takeaways", "docs"}
    for k in d.get("stations", {}):
        if k not in STATIONS: errs.append(f"stations.{k}: unknown station")
        elif not d["stations"][k].get("name"): errs.append(f"stations.{k}: name missing")
    for k, t in d.get("hooks", {}).items():
        if k not in STATIONS: errs.append(f"hooks.{k}: unknown station")
        if not t.strip(): errs.append(f"hooks.{k}: empty")
    for path, s in walk({k: v for k, v in d.items() if k not in ("glossary", "doc")}):
        if s.count("==") % 2 or s.count("||") % 2: errs.append(f"{path}: unbalanced == or || markup")
    for t in d.get("ticker", []):
        if not (t.get("k") and t.get("v")): errs.append("ticker entries need k and v")
    for k in ("disclaimer", "sourceLine"):
        if not d.get(k): errs.append(f"{k} missing")
    return errs

def write_js(path, var, obj):
    body = json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")
    path.write_text(f"/* generated by tools/build_item.py from JSON. do not edit */\nwindow.{var} = {body};\n", encoding="utf-8")

def main():
    args = sys.argv[1:]
    if not args: sys.exit(__doc__)
    item_id = args[0]
    base = args[args.index("--base") + 1] if "--base" in args else BASE
    folder = ROOT / "items" / item_id
    d = json.loads((folder / "item.json").read_text(encoding="utf-8"))
    assert d["id"] == item_id, "item.json id does not match folder name"
    errs = validate(d)
    if errs:
        print("validation failed:"); [print("  -", e) for e in errs]; sys.exit(1)
    print(f"validated {item_id}: {len(d['glossary'])} terms, all references resolve")
    if "--check-only" in args: return

    url = f"{base}items/{item_id}/"
    tpl = (ROOT / "templates" / "item.html").read_text(encoding="utf-8")
    out = (tpl.replace("{{TITLE}}", html.escape(d["title"]))
              .replace("{{DESC}}", html.escape(strip_markup(d["summary"])))
              .replace("{{URL}}", url).replace("{{OG}}", f"{url}og.png"))
    (folder / "index.html").write_text(out, encoding="utf-8")
    write_js(folder / "data.js", "DESK_ITEM", d)

    idx_path = ROOT / "items" / "index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"site": "teardown", "format": "TEAR", "items": []}
    entry = {k: d[k] for k in ("id", "issue", "title", "subtitle", "summary", "region", "country", "domain", "model", "tags", "keyMetric")}
    entry["subtitle"] = strip_markup(entry["subtitle"])
    entry["company"] = d.get("company", {}).get("short", "")
    entry["ticker"] = d.get("ticker", [])[:6]
    entry["og"] = f"items/{item_id}/og.png"
    idx["items"] = [e for e in idx["items"] if e["id"] != item_id] + [entry]
    idx["items"].sort(key=lambda e: (e["issue"], e["id"]), reverse=True)
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_js(ROOT / "items" / "data.js", "DESK_INDEX", idx)
    print(f"built items/{item_id}/index.html · index.json has {len(idx['items'])} item(s)")

if __name__ == "__main__":
    main()
