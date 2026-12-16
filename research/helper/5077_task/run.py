#!/usr/bin/env python3
"""5077: T+1 execution delay of 1 trading day on the 62 seed0 ledger.

Main variant: entry AND exit both shift +1 trading day (hold length
unchanged, incl. the 7 deferral trades). Sensitivity: entry +1 only,
exit fixed (hold shortened by 1 day).
Prices: 9y cache ~/workspace/18w-work/data/cache_full5_9y.npz (path per
5066_task/run.py), gross = C_exit/C_entry - 1, net = gross - cost
(ledger net_r_05 = gross_r - 0.005 exactly). Weekly t: ISO entry week,
week-mean net -> one-sample t (5062 method; overlapping holds, descriptive).
No engine rerun: same 913 trades, no reselection/slot refill, so terminal
value / drawdown under delay are NOT computed. formal_pass=0.
"""
import csv, hashlib, math, os, statistics as st
from collections import defaultdict
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
CACHE = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")

h = hashlib.sha256()
with open(CACHE, "rb") as f:
    for b in iter(lambda: f.read(1 << 20), b""):
        h.update(b)
print("ledger:", os.path.normpath(LEDGER))
print("cache :", CACHE, "SHA", h.hexdigest())

d = np.load(CACHE)
C, H, L = d["C"].astype(float), d["H"].astype(float), d["L"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
didx = {x: i for i, x in enumerate(days)}
sidx = {s: i for i, s in enumerate(syms)}
print(f"cache shape={C.shape} days {days[0]}..{days[-1]}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
print(f"rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")

trades, miss = [], 0
for r in closed:
    if r["code"] not in sidx or r["entry_date"] not in didx or r["exit_date"] not in didx:
        miss += 1
        continue
    ei, xi, j = didx[r["entry_date"]], didx[r["exit_date"]], sidx[r["code"]]
    if xi + 1 >= len(days) or not all(np.isfinite(C[t, j]) for t in (ei, ei + 1, xi, xi + 1)):
        miss += 1
        continue
    g_orig = C[xi, j] / C[ei, j] - 1
    trades.append(dict(
        code=r["code"], entry=r["entry_date"], exit=r["exit_date"],
        entry_d1=days[ei + 1], exit_d1=days[xi + 1],
        hold=int(r["hold_days"]), defer=int(r["defer_days"] or 0),
        cap=float(r["cap_ent"]),
        gross_ledger=float(r["gross_r"]), net_ledger=float(r["net_r_05"]),
        g_orig=g_orig,
        g_delay=C[xi + 1, j] / C[ei + 1, j] - 1,          # both +1, hold unchanged
        g_exitfixed=C[xi, j] / C[ei + 1, j] - 1,          # entry +1 only
        skip_day=C[ei + 1, j] / C[ei, j] - 1,             # forgone entry day
        extra_day=C[xi + 1, j] / C[xi, j] - 1,            # added exit day
        # sealed-board proxy: H==L and close vs prev close near +/-10%
        seal_up_entry_d1=bool(abs(H[ei + 1, j] - L[ei + 1, j]) < 1e-9
                              and C[ei + 1, j] / C[ei, j] - 1 >= 0.095),
        seal_dn_exit_d1=bool(abs(H[xi + 1, j] - L[xi + 1, j]) < 1e-9
                             and C[xi + 1, j] / C[xi, j] - 1 <= -0.095),
        seal_up_entry_orig=bool(abs(H[ei, j] - L[ei, j]) < 1e-9
                                and C[ei, j] / C[ei - 1, j] - 1 >= 0.095),
    ))
print(f"coverage: usable={len(trades)}/{len(closed)} missing_or_nonfinite_or_oob={miss}")
recon = [t["g_orig"] - t["gross_ledger"] for t in trades]
print(f"recon gross vs ledger: mean_diff={st.mean(recon):+.3e} max_abs={max(abs(x) for x in recon):.3e}")
print(f"hold_days dist: " + ", ".join(
    f"{k}d x{v}" for k, v in sorted(
        {h_: sum(t['hold'] == h_ for t in trades) for h_ in {t['hold'] for t in trades}}.items())))
print(f"delayed entry range {min(t['entry_d1'] for t in trades)}..{max(t['entry_d1'] for t in trades)} "
      f"delayed exit max {max(t['exit_d1'] for t in trades)}")
print(f"entry crosses ISO week: {sum(date.fromisoformat(t['entry']).isocalendar()[:2] != date.fromisoformat(t['entry_d1']).isocalendar()[:2] for t in trades)}"
      f"  crosses year: {sum(t['entry'][:4] != t['entry_d1'][:4] for t in trades)}")
print(f"sealed proxy: orig entry limit-up {sum(t['seal_up_entry_orig'] for t in trades)}"
      f" | delayed entry limit-up {sum(t['seal_up_entry_d1'] for t in trades)}"
      f" | delayed exit limit-down {sum(t['seal_dn_exit_d1'] for t in trades)} (of {len(trades)})")


def week_t(pairs):
    """pairs: (entry_date_str, net). Returns (n_weeks, week_mean, t)."""
    w = defaultdict(list)
    for ds, x in pairs:
        iso = date.fromisoformat(ds).isocalendar()
        w[(iso[0], iso[1])].append(x)
    wm = [st.mean(v) for v in w.values()]
    t = st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm))) if len(wm) > 1 else float("nan")
    return len(wm), st.mean(wm), t


def stats(label, ts, gkey, entry_key="entry"):
    net = [t[gkey] - 0.005 for t in ts]
    nw, wmean, wt = week_t([(t[entry_key], x) for t, x in zip(ts, net)])
    capw = sum(t["cap"] * x for t, x in zip(ts, net)) / sum(t["cap"] for t in ts)
    print(f"{label}: n={len(net)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"winrate={sum(x > 0 for x in net)/len(net):.4f} hits={sum(x > 0 for x in net)} "
          f"net_sum={sum(net):+.4f} capw_net_mean={capw:+.6f} "
          f"weeks={nw} week_mean={wmean:+.6f} week_t={wt:+.4f} "
          f"ge10pct={sum(x >= 0.10 for x in net)} le-10pct={sum(x <= -0.10 for x in net)} "
          f"net_mean@0.25%={st.mean([t[gkey] - 0.0025 for t in ts]):+.6f} "
          f"net_mean@1%={st.mean([t[gkey] - 0.01 for t in ts]):+.6f} "
          f"winrate@1%={sum(t[gkey] - 0.01 > 0 for t in ts)/len(ts):.4f}")
    return net


print("\n== main: orig vs delay1 (entry+exit both +1d, hold unchanged) ==")
net_o = stats("orig   ", trades, "g_orig", "entry")
net_d = stats("delay1 ", trades, "g_delay", "entry_d1")
# delayed grouped by ORIGINAL entry week (pure return effect, grouping held fixed)
nw, wmean, wt = week_t([(t["entry"], x) for t, x in zip(trades, net_d)])
print(f"delay1 grouped by orig entry week: weeks={nw} week_mean={wmean:+.6f} week_t={wt:+.4f}")
print("\n== sensitivity: entry +1 only, exit fixed (hold -1d) ==")
stats("exitfix", trades, "g_exitfixed", "entry_d1")

print("\n== paired diff delay1 - orig (per trade, net@0.5%; cost cancels) ==")
diff = [a - b for a, b in zip(net_d, net_o)]
qs = np.quantile(diff, [0.1, 0.25, 0.5, 0.75, 0.9])
print(f"diff mean={st.mean(diff):+.6f} med={st.median(diff):+.6f} sd={st.stdev(diff):.6f} "
      f"t_paired={st.mean(diff)/(st.stdev(diff)/math.sqrt(len(diff))):+.4f} (trades overlap, descriptive)")
print(f"diff quantiles p10/p25/p50/p75/p90 = " + " ".join(f"{q:+.4f}" for q in qs))
print(f"diff>0: {sum(x > 0 for x in diff)}  diff<0: {sum(x < 0 for x in diff)}  diff==0: {sum(x == 0 for x in diff)}")
print(f"win->loss flips: {sum(a > 0 >= b for a, b in zip(net_o, net_d))}  "
      f"loss->win flips: {sum(a <= 0 < b for a, b in zip(net_o, net_d))}")
print(f"forgone entry day (skip) mean={st.mean([t['skip_day'] for t in trades]):+.6f} "
      f"med={st.median([t['skip_day'] for t in trades]):+.6f}")
print(f"added exit day (extra)   mean={st.mean([t['extra_day'] for t in trades]):+.6f} "
      f"med={st.median([t['extra_day'] for t in trades]):+.6f}")

print("\n== segments by ORIGINAL entry year (grouping held fixed) ==")
for label, ts in [("2021-23", [t for t in trades if int(t["entry"][:4]) <= 2023]),
                  ("2024-26", [t for t in trades if int(t["entry"][:4]) >= 2024]),
                  ("2026   ", [t for t in trades if t["entry"][:4] == "2026"])]:
    stats(label + " orig  ", ts, "g_orig", "entry")
    stats(label + " delay1", ts, "g_delay", "entry_d1")

print("\n== yearly by ORIGINAL entry year: orig -> delay1 ==")
for y in sorted({t["entry"][:4] for t in trades}):
    ts = [t for t in trades if t["entry"][:4] == y]
    no = [t["g_orig"] - 0.005 for t in ts]
    nd = [t["g_delay"] - 0.005 for t in ts]
    _, _, wto = week_t([(t["entry"], x) for t, x in zip(ts, no)])
    _, _, wtd = week_t([(t["entry_d1"], x) for t, x in zip(ts, nd)])
    print(f"{y}: n={len(ts)} net_mean {st.mean(no):+.6f} -> {st.mean(nd):+.6f} "
          f"winrate {sum(x > 0 for x in no)/len(no):.4f} -> {sum(x > 0 for x in nd)/len(nd):.4f} "
          f"week_t {wto:+.4f} -> {wtd:+.4f}")

print("\nformal_pass=0  DONE")
