#!/usr/bin/env python3
"""5532: 632 frozen-rule parameter-neighbourhood stability audit (report only).

Frozen 632 (prereg ~/workspace/18w-work/632_bidincseq_lowcold_prereg.md,
script 632_bidincseq_lowcold.py):
  prior bid (ANN contract, title contains bid-win, excl. terminate/cancel/
  candidate/pre-bid/intended) 31..365 calendar days before trigger
  (increase plan, excl. terminate/cancel, same-stock same-day dedup);
  same-stock 180d dedup; lowcold pos60[t-1]<=0.40 AND Cf[t-1]/Cf[t-21]-1<=0;
  buy signal_date open, hold 5 trading days (exit deferral as original),
  PIT isST, prev close>=3, sealed limit-up unbuyable, 10k 100-share lots,
  0.5% cost, basket seeds 0-29 single-position.
Neighbourhood (audit only, NO selection, frozen rule unchanged):
  window low  31 -> {25,31,37}   (31*0.8=24.8->25, 31*1.2=37.2->37)
  window high 365 -> {292,365,438} (exact -20%/+20%)
  pos60 thr 0.40 -> {0.32,0.40,0.48} (exact -20%/+20%)
  full factorial 3x3x3=27 cells incl. centre replication (26 new configs).
  ret20<=0 threshold is 0, multiplicative +-20% undefined -> held fixed,
  its neighbourhood NOT audited here. 180d dedup / hold / cost held fixed.
Per cell: buyable events, basket terminal median/p10/p90 @0.5% (seeds 0-29),
trade-point max drawdown (median & worst across seeds), median>=1.44 flag.
Centre cell must replicate 632 exactly (n=35, median 1.5274, p10 1.4683)
or the script stops. formal_pass=0.
"""
import datetime as dt
import glob
import hashlib
import itertools
import warnings

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

warnings.filterwarnings("ignore", category=RuntimeWarning)

WORK = "/home/hatch/workspace/18w-work"
DATA = WORK + "/data"
ANN = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0
COST = 0.005


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


assert sha(f"{DATA}/cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605", "cache SHA STOP"
assert sha(f"{WORK}/bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf", "bs SHA STOP"
print("SHA GATE PASSED (same hashes as frozen 632)")

d = np.load(f"{DATA}/cache_full5_v2.npz", allow_pickle=False)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms):
    code_idx.setdefault(s[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N))
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
jdx = np.arange(N)
s = days.index("2021-01-04")
e = days.index("2026-11-30")
print(f"universe T={T} N={N} window {days[s]}..{days[e]}")

# ---- announcements (same paths/filters as frozen 632) ----
rows = []
for f in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv")):
    rows.append(pd.read_csv(f, usecols=["code", "signal_date", "category", "stage", "title"], dtype={"code": str}))
allr = pd.concat(rows, ignore_index=True)
allr["code"] = allr.code.astype(str).str.zfill(6)
allr["signal_date"] = allr.signal_date.astype(str).str[:10]
prior = allr[(allr.category == "contract") & (allr.title.str.contains("中标", na=False))
             & (~allr.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False))]
pmap = {}
for c, sd in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
for c in pmap:
    pmap[c].sort()
trig = allr[(allr.category == "increase") & (allr.stage == "plan")
            & (~allr.title.str.contains("终止|取消", na=False))].sort_values(
    ["code", "signal_date"]).drop_duplicates(["code", "signal_date"])
trig_list = [(row.code, row.signal_date) for row in trig.itertuples()]
print(f"ann rows={len(allr)} prior_bid={len(prior)} trigger_inc_plan_dedup={len(trig_list)}")

# ---- pos60 (identical construction to frozen 632) ----
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sliding_window_view(Cf[:, j0:j0 + 512], 60, axis=0)
    mn = np.nanmin(w, axis=2)
    mx = np.nanmax(w, axis=2)
    pos60[59:, j0:j0 + 512] = np.where(mx > mn, (Cf[59:, j0:j0 + 512] - mn) / np.where(mx > mn, mx - mn, np.nan), np.nan)

# ---- exit deferral (identical to frozen 632) ----
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T - 1, dtype=np.int32)
_nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt)
    _next[_t] = _nxt


def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T - 1), jdx], np.minimum(ex + 60, T - 1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)


def build(lo, hi, pos_thr):
    """Return (by_day buyable events, funnel dict). Hold=5, as frozen A."""
    seq = []
    for code, sd in trig_list:
        dd = dt.date.fromisoformat(sd)
        if any(lo <= (dd - d0).days <= hi for d0 in pmap.get(code, [])):
            seq.append((code, sd))
    keep, last = [], {}
    for c, sd in seq:
        dd = dt.date.fromisoformat(sd)
        if c not in last or (dd - last[c]).days > 180:
            keep.append((c, sd))
            last[c] = dd
    sig = np.zeros((T, N), bool)
    n_mapped = n_lowcold_drop = 0
    for code, sd in keep:
        if sd not in day_idx or code not in code_idx:
            continue
        t, i = day_idx[sd], code_idx[code]
        n_mapped += 1
        if t < 61 or not (np.isfinite(pos60[t - 1, i]) and pos60[t - 1, i] <= pos_thr
                          and Cf[t - 1, i] / Cf[t - 21, i] - 1 <= 0):
            n_lowcold_drop += 1
            continue
        sig[t, i] = True
    sig[:s] = False
    sig[e + 1:] = False
    by, sk = {}, dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
    for t in range(s, e + 1):
        if not sig[t].any():
            continue
        en, ex_tgt = t, t + 4
        if ex_tgt >= T:
            continue
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32))
        lst = []
        for i in np.where(sig[t])[0]:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0:
                sk["no_open"] += 1
                continue
            if isST[en, i]:
                sk["st_en"] += 1
                continue
            if Cf[t - 1, i] < 3:
                sk["lowprice"] += 1
                continue
            if o >= 1.095 * Cf[t - 1, i]:
                sk["sealed"] += 1
                continue
            sh = int(CAP // (o * 100)) * 100
            if sh <= 0:
                sk["lot0"] += 1
                continue
            if not ok[i]:
                sk["exit_void"] += 1
                continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms[i],
                            f=float(sh * o / CAP), r=float(C[ex_all[i], i] / o - 1),
                            yr=int(yrs[t]), date=days[t]))
        if lst:
            by[t] = lst
    funnel = dict(sequence=len(seq), dedup180=len(keep), mapped=n_mapped,
                  lowcold_drop=n_lowcold_drop, signal=int(sig.sum()),
                  signal_days=int((sig.sum(1) > 0).sum()),
                  buyable=sum(len(v) for v in by.values()), buyable_days=len(by), skips=sk)
    return by, funnel


def basket_runs(by, cost=COST):
    runs = []
    for seed in range(30):
        rng = np.random.default_rng(seed)
        taken, free, cap = [], -1, 1.0
        equity = [1.0]
        for t in sorted(by):
            if t <= free:
                continue
            lst = by[t]
            tr = lst[int(rng.integers(len(lst)))]
            taken.append(tr)
            free = tr["ex"]
            cap *= 1 + tr["f"] * (tr["r"] - cost)
            equity.append(cap)
        eq = np.array(equity)
        peak = np.maximum.accumulate(eq)
        mdd = float(np.min(eq / peak - 1)) if len(eq) > 1 else 0.0
        runs.append(dict(terminal=cap, trades=taken, mdd=mdd))
    return runs


def evaluate(by):
    runs = basket_runs(by)
    terms = np.array([r["terminal"] for r in runs])
    mdds = np.array([r["mdd"] for r in runs])
    ev = [x for v in by.values() for x in v]
    return dict(
        n=len(ev), days=len(by),
        median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
        p90=float(np.percentile(terms, 90)),
        mdd_median=float(np.median(mdds)), mdd_worst=float(np.min(mdds)),
        trades_median=int(np.median([len(r["trades"]) for r in runs])),
        ge144=bool(np.median(terms) >= 1.44),
        runs=runs, events=ev,
    )


LOWS = [25, 31, 37]
HIGHS = [292, 365, 438]
POSS = [0.32, 0.40, 0.48]
print("\n=== 27-cell neighbourhood (lo x hi x pos60_thr), hold5, cost0.5%, seeds0-29 ===")
print("lo hi pos | seq dedup signal buyable(days) | median p10 p90 | mdd_med mdd_worst | trades_med | >=1.44")
cells = {}
for lo, hi, pos in itertools.product(LOWS, HIGHS, POSS):
    by, fn = build(lo, hi, pos)
    res = evaluate(by)
    cells[(lo, hi, pos)] = (fn, res)
    print(f"{lo} {hi} {pos:.2f} | {fn['sequence']} {fn['dedup180']} {fn['signal']} "
          f"{res['n']}({res['days']}) | {res['median']:.4f} {res['p10']:.4f} {res['p90']:.4f} | "
          f"{res['mdd_median']:.4f} {res['mdd_worst']:.4f} | {res['trades_median']} | "
          f"{'YES' if res['ge144'] else 'no'}")

centre_fn, centre = cells[(31, 365, 0.40)]
print(f"\nCENTRE funnel={centre_fn}")
print(f"CENTRE n={centre['n']} median={centre['median']:.4f} p10={centre['p10']:.4f} "
      f"p90={centre['p90']:.4f} mdd_med={centre['mdd_median']:.4f} mdd_worst={centre['mdd_worst']:.4f}")
assert centre["n"] == 35 and round(centre["median"], 4) == 1.5274 and round(centre["p10"], 4) == 1.4683, \
    "CENTRE REPLICATION FAILED vs frozen 632 STOP"
print("CENTRE REPLICATION OK: n=35 median=1.5274 p10=1.4683 == frozen 632")

# ---- centre extra diagnostics for P2 table ----
by_c, _ = build(31, 365, 0.40)
for cost in (0.0025, 0.005, 0.01):
    terms = np.array([r["terminal"] for r in basket_runs(by_c, cost)])
    print(f"CENTRE cost={cost:.4f} median={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")
ev = centre["events"]
dates = sorted(x["date"] for x in ev)
print(f"CENTRE event dates {dates[0]}..{dates[-1]} n={len(ev)} days={centre['days']}")
for name, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
    vals = [float(np.prod([1 + x["f"] * (x["r"] - COST) for x in r["trades"] if m(x["yr"])]))
            if any(m(x["yr"]) for x in r["trades"]) else np.nan for r in centre["runs"]]
    print(f"CENTRE segment {name} median={np.nanmedian(vals):.4f}")
for y in sorted(set(x["yr"] for x in ev)):
    rs = [np.log1p(x["f"] * (x["r"] - COST)) for x in ev if x["yr"] == y]
    print(f"CENTRE year {y} n={len(rs)} mean_log_net={np.mean(rs):+.6f}")
# weekly t on event net returns (descriptive)
wk = {}
for x in ev:
    iso = dt.date.fromisoformat(x["date"]).isocalendar()
    wk.setdefault((iso[0], iso[1]), []).append(x["r"] - COST)
wmeans = np.array([np.mean(v) for v in wk.values()])
tstat = wmeans.mean() / (wmeans.std(ddof=1) / np.sqrt(len(wmeans))) if len(wmeans) > 1 else np.nan
print(f"CENTRE weekly: weeks={len(wmeans)} week_mean_net={wmeans.mean():+.6f} t={tstat:+.4f}")

# ---- heat slices: median (n) ----
for pos in POSS:
    print(f"\nHEAT pos60<={pos:.2f}: rows=lo, cols=hi, cell=median(n)[>=1.44?]")
    print("lo\\hi " + " ".join(f"{hi:>16d}" for hi in HIGHS))
    for lo in LOWS:
        row = []
        for hi in HIGHS:
            _, r = cells[(lo, hi, pos)]
            row.append(f"{r['median']:.4f}({r['n']}){'*' if r['ge144'] else ' '}".rjust(16))
        print(f"{lo:>5d} " + " ".join(row))

# ---- one-at-a-time summary + counts ----
print("\nONE-AT-A-TIME (other params at frozen centre):")
for label, keys in (
    ("lo", [(lo, 365, 0.40) for lo in LOWS]),
    ("hi", [(31, hi, 0.40) for hi in HIGHS]),
    ("pos", [(31, 365, p) for p in POSS]),
):
    print(label + ": " + "; ".join(
        f"{k} n={cells[k][1]['n']} med={cells[k][1]['median']:.4f} p10={cells[k][1]['p10']:.4f} "
        f"mdd={cells[k][1]['mdd_median']:.4f} ge144={cells[k][1]['ge144']}" for k in keys))

meds = np.array([r["median"] for _, r in cells.values()])
ns = np.array([r["n"] for _, r in cells.values()])
n_ge = int(sum(r["ge144"] for _, r in cells.values()))
print(f"\nSUMMARY cells=27 (centre replication 1 + neighbourhood 26) ge144={n_ge}/27 "
      f"median_range=[{meds.min():.4f},{meds.max():.4f}] n_range=[{ns.min()},{ns.max()}]")
print("NOTE audit only: no cell selected, frozen 632 unchanged; ret20<=0 / 180d dedup / hold5 held fixed (ret20 neighbourhood not audited).")
print("formal_pass=0")
