#!/usr/bin/env python3
"""Teardown · shared maths, identical to TeardownEcon in assets/item.js.

unit(v)            unit economics for one subscriber: contribution, LTV, LTV:CAC, payback, 60-month curve, break-even month
rng(seed)          mulberry32, bit-exact with the JS version (so the PDF and the page show the same simulation)
draws/season/stats the upfront-vs-revenue-share slate simulation

Run directly for a self-test that prints the numbers quoted in the item text:
    python3 tools/econ.py items/<ID>/item.json
"""
import json, math, sys

M32 = 0xFFFFFFFF

def _imul(a, b):
    return ((a & M32) * (b & M32)) & M32

def rng(seed):
    a = seed & M32
    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = a
        t = _imul(t ^ (t >> 15), t | 1)
        t = ((t + _imul(t ^ (t >> 7), t | 61)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return nxt

def unit(arpu, margin, churn, cac):
    contrib = arpu * margin
    ltv = contrib / churn
    curve, acc, be = [], -cac, None
    for m in range(61):
        if m > 0:
            acc += contrib * (1 - churn) ** (m - 1)
        curve.append(acc)
        if be is None and m > 0 and acc >= 0:
            be = m
    return dict(contrib=contrib, life=1 / churn, ltv=ltv, ratio=(ltv / cac if cac > 0 else math.inf),
                payback=(cac / contrib if contrib > 0 else math.inf), curve=curve, breakeven=be)

def draws(seed, seasons, n):
    r = rng(seed)
    return [[(r(), r()) for _ in range(n)] for _ in range(seasons)]

def season(row, hit, rev_hit, rev_flop, budget, share, excl):
    rev, hits = 0.0, 0
    for u1, u2 in row:
        if u1 < hit:
            rev += rev_hit * (0.6 + 0.8 * u2); hits += 1
        else:
            rev += rev_flop * (0.4 + 1.2 * u2)
    n = len(row)
    return dict(rev=rev, hits=hits, studio=rev - n * budget, platform=share * rev - n * excl)

def stats(arr):
    a = sorted(arr); n = len(a)
    return dict(mean=sum(a) / n, ploss=sum(1 for x in a if x < 0) / n, p5=a[int(0.05 * (n - 1))], p95=a[int(0.95 * (n - 1))], min=a[0], max=a[-1])

def break_even_hit(rev_hit, rev_flop, budget, share, excl):
    st = (budget - rev_flop) / (rev_hit - rev_flop)
    pl = (excl / share - rev_flop) / (rev_hit - rev_flop) if excl > 0 else 0
    return dict(studio=st, platform=max(0, pl))

def simulate(R, **over):
    """R = item['risk']; overrides by input id (hit/share in percent, budget/excl in $m)."""
    v = {x["id"]: x["v"] for x in R["inputs"]}; v.update(over)
    D = draws(R["seed"], R["seasons"], R["shows"])
    res = [season(row, v["hit"] / 100, R["revHit"], R["revFlop"], v["budget"], v["share"] / 100, v["excl"]) for row in D]
    return dict(v=v, studio=[r["studio"] for r in res], platform=[r["platform"] for r in res],
                S=stats([r["studio"] for r in res]), P=stats([r["platform"] for r in res]),
                be=break_even_hit(R["revHit"], R["revFlop"], v["budget"], v["share"] / 100, v["excl"]), seasons=res)

if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    r = rng(1); print("rng(1) first three:", [round(r(), 9) for _ in range(3)])
    for p in d["unit"]["presets"]:
        v = p["vals"]; u = unit(v["arpu"], v["margin"] / 100, v["churn"] / 100, v["cac"])
        print(f'{p["id"]:7s} LTV ${u["ltv"]:.0f}  ratio {u["ratio"]:.1f}x  payback {u["payback"]:.1f}m  breakeven {u["breakeven"]}')
    R = d["risk"]
    for ex in (0, 2, 5):
        s = simulate(R, excl=ex)
        print(f'excl {ex}: studio mean {s["S"]["mean"]:.0f} ploss {s["S"]["ploss"]:.1%} p5 {s["S"]["p5"]:.0f} | '
              f'platform mean {s["P"]["mean"]:.0f} ploss {s["P"]["ploss"]:.1%} p5 {s["P"]["p5"]:.0f} | be {s["be"]["studio"]:.3f} {s["be"]["platform"]:.3f}')
