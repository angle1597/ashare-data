#!/usr/bin/env python3
"""4893: 62 burst-day gate candidate-count distribution audit.
Count only: no returns, no threshold scan (>20 is the pre-existing gate).
Reads candidates_pool.csv / candidates.csv (single batch day) and recomputes
daily candidate counts over the backtest window with the exact mask formulas
from 62_cold_final/run.py, cross-checking the batch day against the CSVs.
"""
import os, datetime as dt
import numpy as np, pandas as pd

SRC = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final")
W = os.path.expanduser("~/workspace/18w-work")
START, END, GATE = "2021-01-04", "2026-11-30", 20

# ---- funnel stage 1: CSVs on disk ----
pool = pd.read_csv(f"{SRC}/candidates_pool.csv", dtype={"code": str})
cand = pd.read_csv(f"{SRC}/candidates.csv", dtype={"code": str})
print(f"candidates_pool.csv rows={len(pool)} cols={list(pool.columns)}")
print(f"candidates.csv rows={len(cand)} cols={list(cand.columns)}")
print(f"candidates signal_date={sorted(cand['signal_date'].unique())} entry_date={sorted(cand['entry_date'].unique())}")
print(f"pool codes={sorted(pool['code'])} cand codes={sorted(cand['code'])}")
print("NOTE pool/cand are a single batch (signal 2026-12-08), not a history; "
      "distribution below is recomputed with the same mask formulas.")

# ---- funnel stage 2: panel + mask (formulas copied from 62 run.py) ----
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf = np.where(np.isfinite(H), H, Cf)
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
cnt_all = mask.sum(1); elig_all = elig.sum(1)

# cross-check batch day
i8 = days.index("2026-12-08")
print(f"CROSSCHECK 2026-12-08 recomputed cand={int(cnt_all[i8])} eligible={int(elig_all[i8])} "
      f"pool_csv_rows={len(pool)} (report.md: eligible 2822, candidates 3)")
assert int(cnt_all[i8]) == len(pool) == 3
assert len(cand) == 2 and set(cand["code"]) <= set(pool["code"])

# ---- window ----
idx = [i for i, x in enumerate(days) if START <= x <= END]
wd = [days[i] for i in idx]; cnt = cnt_all[idx].astype(float); el = elig_all[idx]
print(f"WINDOW {wd[0]}..{wd[-1]} trading_days={len(wd)} eligible/day median={np.median(el):.0f} "
      f"p10={np.percentile(el,10):.0f} p90={np.percentile(el,90):.0f}")

def dist(name, c):
    burst = int((c > GATE).sum())
    print(f"{name}: n={len(c)} mean={c.mean():.2f} median={np.median(c):.1f} "
          f"p10={np.percentile(c,10):.1f} p90={np.percentile(c,90):.1f} p99={np.percentile(c,99):.1f} "
          f"max={c.max():.0f} zero_days={int((c==0).sum())}({(c==0).mean()*100:.1f}%) "
          f">20_days={burst}({burst/len(c)*100:.2f}%) cand_on_burst_days_share="
          f"{c[c>GATE].sum()/c.sum()*100:.1f}% total_cand_days={int(c.sum())}")
    return burst

print("\n-- daily candidate count (signal day) --")
b_all = dist("ALL", cnt)
half = len(cnt)//2
b1 = dist(f"FIRST_HALF {wd[0]}..{wd[half-1]}", cnt[:half])
b2 = dist(f"SECOND_HALF {wd[half]}..{wd[-1]}", cnt[half:])
print(f"HALF_DIFF burst_share_pp={ (b2/(len(cnt)-half)-b1/half)*100:+.2f} "
      f"median_diff={np.median(cnt[half:])-np.median(cnt[:half]):+.1f}")
assert b1 + b2 == b_all
for seg, sel in (("2021-23", [i for i,x in enumerate(wd) if x <= "2023-12-31"]),
                 ("2024-26", [i for i,x in enumerate(wd) if x >= "2024-01-01"])):
    dist(seg, cnt[sel])
print("\n-- yearly --")
for y in range(2021, 2027):
    sel = [i for i, x in enumerate(wd) if x[:4] == str(y)]
    if sel: dist(str(y), cnt[sel])

print("\n-- weekly aggregation (ISO week; burst-variant count unit unverified, both shown) --")
wk = {}
for x, c in zip(wd, cnt):
    k = dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(k, []).append(c)
wsum = np.array([sum(v) for v in wk.values()], float)
wmax = np.array([max(v) for v in wk.values()], float)
print(f"weeks={len(wk)} weekly_sum median={np.median(wsum):.1f} p10={np.percentile(wsum,10):.1f} "
      f"p90={np.percentile(wsum,90):.1f} max={wsum.max():.0f} sum>20_weeks={int((wsum>GATE).sum())}"
      f"({(wsum>GATE).mean()*100:.1f}%)")
print(f"weekly_max_daily median={np.median(wmax):.1f} p90={np.percentile(wmax,90):.1f} max={wmax.max():.0f} "
      f"weeks_with_any_day>20={int((wmax>GATE).sum())}({(wmax>GATE).mean()*100:.2f}%)")
top = sorted(zip(wd, cnt), key=lambda z: -z[1])[:10]
print("TOP10 burst days:", [(x, int(c)) for x, c in top])
print(f"burst days by year: " + ", ".join(
    f"{y}:{int(sum(1 for x,c in zip(wd,cnt) if x[:4]==str(y) and c>GATE))}" for y in range(2021,2027)))
print("ASSERTIONS OK exit=0")
