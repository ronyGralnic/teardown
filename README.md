# Teardown

**Business teardowns from the news.** Each item takes one company from a news report and takes it apart the way an
investor or product manager would: company card, Lean Canvas, unit economics, who carries the risk, moat,
breakpoints, and what I'd build (PR/FAQ). Hebrew site, one-pager memo in Hebrew and English (PDF + DOCX).

Live: <https://ronygralnic.github.io/teardown/> · Part of the Desk family (after-action, blueprint, attack-surface, hidden-algorithm, decision-log).

> Educational analysis, not investment advice. Every number is marked as reported (with a source), calculated (with the formula) or an illustrative assumption.

## Structure

```
index.html              home: ticker, dossier hero, "investigation not summary", six animated tests, how-to-investigate protocol, templates, case-file gallery
about.html              method, sources, what this is not
templates/item.html     item page shell (filled by tools/build_item.py)
assets/item.js          item engine: every station is data-driven, nothing item-specific
assets/home.js          home page
assets/site.css         Teardown identity on top of kit/: the analyst's investigation room (charcoal/manila desk, paper
                        documents, highlighter accent, redaction, red string on an evidence board, stamps; YouTube red)
assets/fonts/           Karantina (display) + Amatic SC (handwriting), OFL, self-hosted
assets/og-template.html Open Graph card template (site identity)
assets/templates/       blank one-pager memo + Lean Canvas (he/en DOCX)
kit/                    shared Desk design kit, copied unchanged from ronygralnic/after-action
items/index.json        gallery index (source of truth); items/data.js is generated
items/<ID>/item.json    the item (source of truth); doc-en.json = English memo content
items/<ID>/docs/        memo PDF/DOCX he/en + cover-he.png
tools/                  econ.py (shared maths), build_item.py, og.py, charts.py, build_docs.py, build_template.py, check.py
interview/              private, git-ignored
```

## Adding an item (no engine change)

```bash
python3 -m http.server 8765 &                 # site root
mkdir items/<ID> && $EDITOR items/<ID>/item.json items/<ID>/doc-en.json
python3 tools/build_item.py <ID>              # validate + index.html + data.js + index.json
python3 tools/og.py <ID>                      # share image
python3 tools/build_docs.py <ID>              # memo he/en, PDF + DOCX (fails if page 1 overflows)
python3 tools/check.py --item <ID>            # 24 page loads + interactions + downloads (~5 min)
```

Works from `file://` too: `data.js` files carry the JSON so no server is needed to read the site.

## Maths you can check

`tools/econ.py` is a line-for-line mirror of `TeardownEcon` in `assets/item.js`, including a bit-exact
mulberry32 generator, so the simulation in the page and in the PDF are the same 400 seasons.
`python3 tools/econ.py items/<ID>/item.json` prints the numbers the item text quotes.
