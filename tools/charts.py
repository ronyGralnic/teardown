#!/usr/bin/env python3
"""Teardown · print charts for the memo (SVG strings, he/en).

Every chart is drawn from data, never copied. RTL rule (see record.md): with direction="rtl",
text-anchor="start" puts the RIGHT edge of the text at x, "end" puts the LEFT edge at x.
Helper t() takes the logical side we want ("right"/"left" edge at x) and the language.
"""
import math

ACC, STUDIO, TOOL, INK, GREY, LINE, SOFT = "#17765c", "#b42318", "#a35f00", "#1b1f1c", "#5f6b66", "#dde0d5", "#eef2ee"
SANS, MONO, SERIF = "Heebo, Arial, sans-serif", "IBM Plex Mono, monospace", "Frank Ruhl Libre, serif"

def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def t(x, y, s, lang="en", edge="left", size=11, fill=INK, weight=400, font=SANS, extra=""):
    """edge = which edge of the text sits at x: 'left', 'right' or 'mid'."""
    rtl = lang == "he" and font != MONO
    if edge == "mid": anchor = "middle"
    elif rtl: anchor = "start" if edge == "right" else "end"
    else: anchor = "start" if edge == "left" else "end"
    d = "rtl" if rtl else "ltr"
    return (f'<text x="{x:.1f}" y="{y:.1f}" direction="{d}" text-anchor="{anchor}" font-family="{font}" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{esc(s)}</text>')

def svg(W, H, body): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{body}</svg>'

def nice_ticks(lo, hi, n=4):
    span = hi - lo; step = 10 ** math.floor(math.log10(span / n)); err = span / n / step
    step *= 10 if err >= 7.5 else 5 if err >= 3 else 2 if err >= 1.5 else 1
    v = math.ceil(lo / step) * step; out = []
    while v <= hi + 1e-9: out.append(round(v, 6)); v += step
    return out

def money(v):
    a = abs(v); s = "−" if v < 0 else ""
    return f"{s}${a/1000:.1f}bn" if a >= 1000 else f"{s}${a:.0f}m"

# ------------------------------------------------------------------ 1. viewing share (rebuilt)
def share(series, names, lang, W=680, H=260):
    L, R, T, B = 40, 110, 16, 30
    n = len(series[0]); ymax = 20
    X = lambda i: L + i * (W - L - R) / (n - 1); Y = lambda v: T + (1 - v / ymax) * (H - T - B)
    o = []
    for v in range(0, ymax + 1, 5):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE}"/>')
        o.append(t(L - 6, Y(v) + 4, f"{v}%", "en", "right", 10, GREY, font=MONO))
    for i, p in enumerate(series[0]):
        if p[2]: o.append(t(X(i), H - 8, p[2], "en", "mid", 10, GREY, font=MONO))
    cols = [STUDIO, GREY]
    ends = [Y(s[-1][1]) for s in series]
    if abs(ends[0] - ends[1]) < 18:
        m = (ends[0] + ends[1]) / 2; hi = 0 if series[0][-1][1] >= series[1][-1][1] else 1
        ends[hi] = m - 9; ends[1 - hi] = m + 9
    for k, s in enumerate(series):
        d = " ".join(f'{"M" if i == 0 else "L"}{X(i):.1f} {Y(p[1]):.1f}' for i, p in enumerate(s))
        dash = ' stroke-dasharray="6 4"' if k else ""
        o.append(f'<path d="{d}" fill="none" stroke="{cols[k]}" stroke-width="2.6"{dash}/>')
        for i, p in enumerate(s): o.append(f'<circle cx="{X(i):.1f}" cy="{Y(p[1]):.1f}" r="{4 if i == n-1 else 2.6}" fill="{cols[k]}"/>')
        o.append(t(X(n - 1) + 10, ends[k] + 4, f"{names[k]} {s[-1][1]:.1f}%", lang, "left", 11, cols[k], 700))
    return svg(W, H, "".join(o))

# ------------------------------------------------------------------ 2. unit-economics curves
def unit_curves(rows, lang, W=680, H=270):
    """rows: [(label, curve[61], color, breakeven)]"""
    L, R, T, B = 52, 150, 14, 30
    allv = [v for r in rows for v in r[1]]; lo, hi = min(allv + [0]), max(allv)
    pad = (hi - lo) * .06; lo -= pad; hi += pad
    X = lambda m: L + m / 60 * (W - L - R); Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    o = []
    for m in (0, 12, 24, 36, 48, 60):
        o.append(f'<line x1="{X(m):.1f}" x2="{X(m):.1f}" y1="{T}" y2="{H-B}" stroke="{LINE}"/>')
        o.append(t(X(m), H - 10, f"{m}m", "en", "mid", 10, GREY, font=MONO))
    for v in nice_ticks(lo, hi, 4): o.append(t(L - 6, Y(v) + 4, f"${v:.0f}", "en", "right", 10, GREY, font=MONO))
    o.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width="1.2"/>')
    labs = []
    for lab, curve, col, be in rows:
        d = " ".join(f'{"M" if m == 0 else "L"}{X(m):.1f} {Y(v):.1f}' for m, v in enumerate(curve))
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        if be is not None: o.append(f'<circle cx="{X(be):.1f}" cy="{Y(0):.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
        labs.append([Y(curve[-1]), lab, col])
    labs.sort()
    for i in range(1, len(labs)):
        if labs[i][0] - labs[i-1][0] < 14: labs[i][0] = labs[i-1][0] + 14
    for y, lab, col in labs: o.append(t(W - R + 8, y + 4, lab, lang, "left", 10.5, col, 700))
    return svg(W, H, "".join(o))

# ------------------------------------------------------------------ 3. simulation histogram
def histogram(studio, platform, names, lang, W=680, H=230, bins=34, xlab=""):
    L, R, T, B = 16, 16, 18, 44
    lo = min(min(studio), min(platform), 0); hi = max(max(studio), max(platform)); sp = hi - lo
    lo -= sp * .03; hi += sp * .03; bw = (hi - lo) / bins
    cs, cp = [0] * bins, [0] * bins
    for x in studio: cs[min(bins - 1, int((x - lo) / bw))] += 1
    for x in platform: cp[min(bins - 1, int((x - lo) / bw))] += 1
    ym = max(cs + cp)
    X = lambda x: L + (x - lo) / (hi - lo) * (W - L - R); Y = lambda c: T + (1 - c / ym) * (H - T - B)
    o = [f'<rect x="{L}" y="{T}" width="{max(0, X(0)-L):.1f}" height="{H-T-B}" fill="{STUDIO}" opacity=".06"/>']
    for c, col in ((cs, STUDIO), (cp, ACC)):
        for i, n in enumerate(c):
            if n:
                x0 = X(lo + i * bw); w = max(1, X(lo + (i + 1) * bw) - x0 - 1)
                o.append(f'<rect x="{x0:.1f}" y="{Y(n):.1f}" width="{w:.1f}" height="{H-B-Y(n):.1f}" fill="{col}" opacity=".72"/>')
    o.append(f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="{T-6}" y2="{H-B}" stroke="{INK}" stroke-width="1.2"/>')
    for v in nice_ticks(lo, hi, 5): o.append(t(X(v), H - B + 15, money(v), "en", "mid", 10, GREY, font=MONO))
    o.append(t(W / 2, H - 8, xlab, lang, "mid", 10.5, GREY))
    # legend, top corner away from the bars' mass (right side in he, right in en too: bars sit left/center)
    lx = W - R - 4
    for k, (nm, col) in enumerate(zip(names, (STUDIO, ACC))):
        y = T + 4 + k * 16
        if lang == "he":
            o.append(f'<rect x="{lx-10:.1f}" y="{y-9}" width="10" height="10" fill="{col}" opacity=".8"/>')
            o.append(t(lx - 16, y, nm, lang, "right", 10.5, INK))
        else:
            o.append(f'<rect x="{lx-10:.1f}" y="{y-9}" width="10" height="10" fill="{col}" opacity=".8"/>')
            o.append(t(lx - 16, y, nm, lang, "right", 10.5, INK))
    return svg(W, H, "".join(o))

# ------------------------------------------------------------------ 4. flywheel
def flywheel(nodes, broken, lang, W=420, H=330):
    cx, cy, R = W / 2, H / 2, 118; n = len(nodes)
    pos = [(cx + R * math.cos(-math.pi / 2 + i * 2 * math.pi / n), cy + R * math.sin(-math.pi / 2 + i * 2 * math.pi / n)) for i in range(n)]
    o = [f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{ACC}"/></marker>'
         f'<marker id="b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{STUDIO}"/></marker></defs>']
    for i in range(n):
        (ax, ay), (bx, by) = pos[i], pos[(i + 1) % n]
        mx, my = (ax + bx) / 2, (ay + by) / 2; dx, dy = mx - cx, my - cy; dl = math.hypot(dx, dy) or 1
        qx, qy = cx + dx / dl * (dl + R * .3), cy + dy / dl * (dl + R * .3)
        # shorten the ends so arrows stop at the node rim
        def trim(px, py, tx, ty, r=34):
            vx, vy = tx - px, ty - py; l = math.hypot(vx, vy); return px + vx / l * r, py + vy / l * r
        sx, sy = trim(ax, ay, qx, qy); ex, ey = trim(bx, by, qx, qy)
        b = i in broken
        o.append(f'<path d="M{sx:.1f} {sy:.1f} Q{qx:.1f} {qy:.1f} {ex:.1f} {ey:.1f}" fill="none" stroke="{STUDIO if b else ACC}" stroke-width="2.2"'
                 f'{" stroke-dasharray=&quot;5 4&quot;" if b else ""} marker-end="url(#{"b" if b else "a"})"/>'.replace("&quot;", '"'))
        if b: o.append(t(qx, qy + 5, "✕", "en", "mid", 15, STUDIO, 800))
    for i, lab in enumerate(nodes):
        x, y = pos[i]
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="33" fill="#fff" stroke="{ACC}" stroke-width="2"/>')
        words = lab.split(" "); lines, cur = [], ""
        for w in words:
            if len((cur + " " + w).strip()) > 11 and cur: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        lines.append(cur)
        for j, ln in enumerate(lines[:3]):
            o.append(t(x, y + 4 + (j - (len(lines) - 1) / 2) * 12, ln, lang, "mid", 10, INK, 700))
    return svg(W, H, "".join(o))

# ------------------------------------------------------------------ 5. risk matrix
def risk_matrix(items, lang, W=330, H=300, axes=("Likelihood", "Impact")):
    L, B, T, R = 40, 36, 10, 10; cw = (W - L - R) / 3; ch = (H - T - B) / 3
    col = {1: "#e3f1e8", 2: "#e3f1e8", 3: "#fbefd6", 4: "#fbefd6", 6: "#fbe0dc", 9: "#fbe0dc"}
    o = []
    for lik in (1, 2, 3):
        for imp in (1, 2, 3):
            x, y = L + (lik - 1) * cw, T + (3 - imp) * ch
            o.append(f'<rect x="{x+2:.1f}" y="{y+2:.1f}" width="{cw-4:.1f}" height="{ch-4:.1f}" rx="7" fill="{col[lik*imp]}"/>')
            here = [r for r in items if r["lik"] == lik and r["imp"] == imp]
            for k, r in enumerate(here):
                cx = x + cw / 2 + (k - (len(here) - 1) / 2) * 38; cy = y + ch / 2
                o.append(f'<rect x="{cx-17:.1f}" y="{cy-11:.1f}" width="34" height="22" rx="11" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
                o.append(t(cx, cy + 4, r["no"], "en", "mid", 10.5, INK, 700, MONO))
    for i in (1, 2, 3):
        o.append(t(L + (i - .5) * cw, H - B + 15, str(i), "en", "mid", 10, GREY, font=MONO))
        o.append(t(L - 12, T + (3 - i + .5) * ch + 4, str(i), "en", "mid", 10, GREY, font=MONO))
    o.append(t(L + 1.5 * cw, H - 6, axes[0] + " →", "en" if lang != "he" else "he", "mid", 10.5, GREY))
    o.append(f'<g transform="translate(12 {T + 1.5*ch:.1f}) rotate(-90)">{t(0, 0, axes[1] + " →", lang, "mid", 10.5, GREY)}</g>')
    return svg(W, H, "".join(o))

# ------------------------------------------------------------------ 6. mini bars (page-1 KPI comparison)
def pair_bars(rows, lang, W=330, H=96):
    """rows: [(label, a, b, a_lab, b_lab)] two bars per row: YouTube vs Netflix"""
    o = []; mx = max(max(r[1], r[2]) for r in rows); rh = H / len(rows)
    lab_w = 70
    for i, (lab, a, b, al, bl) in enumerate(rows):
        y = i * rh + 6
        if lang == "he":
            o.append(t(W, y + 12, lab, lang, "right", 10, INK, 700))
            for k, (v, vl, c) in enumerate(((a, al, ACC), (b, bl, "#b9c2bd"))):
                w = (W - lab_w - 60) * v / mx; x1 = W - lab_w
                o.append(f'<rect x="{x1-w:.1f}" y="{y+2+k*12:.1f}" width="{w:.1f}" height="9" rx="3" fill="{c}"/>')
                o.append(t(x1 - w - 5, y + 10 + k * 12, vl, "en", "right", 9, GREY, font=MONO))
        else:
            o.append(t(0, y + 12, lab, lang, "left", 10, INK, 700))
            for k, (v, vl, c) in enumerate(((a, al, ACC), (b, bl, "#b9c2bd"))):
                w = (W - lab_w - 60) * v / mx
                o.append(f'<rect x="{lab_w}" y="{y+2+k*12:.1f}" width="{w:.1f}" height="9" rx="3" fill="{c}"/>')
                o.append(t(lab_w + w + 5, y + 10 + k * 12, vl, "en", "left", 9, GREY, font=MONO))
    return svg(W, H, "".join(o))
