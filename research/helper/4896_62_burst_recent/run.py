#!/usr/bin/env python3
"""4896: 62 burst-day gate, recent-segment (2025 / 2026) count distribution.
Continuation of 4893. Count only: no returns, no threshold scan, no gate change
(>20 is the pre-existing gate). Mask formulas copied verbatim from
4893_62_burst_dist/run.py (which copied 62_cold_final/run.py).
Segments: ALL 2021-01-04..2026-11-30 vs 2025 vs 2026 (2026-01-01..2026-11-30,
partial year, window end = 4893 window end).
Fail-closed: missing isST key or failed 4893 cross-checks -> raise, no numbers.
"""
import os, datetime as dt
import numpy as np, pandas as pd

SRC = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final")
W = os.path.expanduser("~/workspace/18w-work")
START, END, GATE = "2021-01-04", "2026-11-30", 20

pool = pd.read_csv(f"{SRC}/candidates_pool.csv", dtype={"code": str})
cand = pd.read_csv(f"{SRC}/candidates.csv", dtype={"code": str})
print(f"candidates_pool.csv rows={len(pool)} candidates.csv rows={len(cand)} "
      f"signal_date={sorted(cand['signal_date'].unique())} (single batch, not history)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
if "isST" not in bs.files:
    raise SystemExit("HOLD: point-in-time isST missing (fail-closed)")
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} isST_true_total={int(ISST.sum())}")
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
cnt_all = mask.sum(1); elig_all = elig.sum(1); st_all = (main & traded & ISST).sum(1)

i8 = days.index("2026-12-08")
print(f"CROSSCHECK 2026-12-08 recomputed cand={int(cnt_all[i8])} eligible={int(elig_all[i8])} pool_csv_rows={len(pool)}")
assert int(cnt_all[i8]) == len(pool) == 3

idx = [i for i, x in enumerate(days) if START <= x <= END]
wd = [days[i] for i in idx]; cnt = cnt_all[idx].astype(float); el = elig_all[idx]; st = st_all[idx]
print(f"WINDOW {wd[0]}..{wd[-1]} trading_days={len(wd)}")

def dist(name, sel):
    c = cnt[sel]; w = [wd[i] for i in sel]; e = el[sel]; s = st[sel]
    burst = int((c > GATE).sum())
    bins = [("0", int((c==0).sum())), ("1-4", int(((c>=1)&(c<=4)).sum())),
            ("5-10", int(((c>=5)&(c<=10)).sum())), ("11-20", int(((c>=11)&(c<=20)).sum())),
            ("21-50", int(((c>=21)&(c<=50)).sum())), (">50", int((c>50).sum()))]
    print(f"{name}: {w[0]}..{w[-1]} n={len(c)} mean={c.mean():.2f} sd={c.std(ddof=1):.2f} "
          f"p10={np.percentile(c,10):.1f} p25={np.percentile(c,25):.1f} median={np.median(c):.1f} "
          f"p75={np.percentile(c,75):.1f} p90={np.percentile(c,90):.1f} p95={np.percentile(c,95):.1f} "
          f"p99={np.percentile(c,99):.1f} max={c.max():.0f} zero_days={int((c==0).sum())}({(c==0).mean()*100:.1f}%) "
          f">20_days={burst}({burst/len(c)*100:.2f}%) cand_on_burst_days={int(c[c>GATE].sum())} "
          f"share={c[c>GATE].sum()/c.sum()*100:.1f}% total_cand_days={int(c.sum())} "
          f"eligible_median={np.median(e):.0f} main_traded_ST_median={np.median(s):.0f}")
    print(f"{name} HIST " + " ".join(f"{k}={v}({v/len(c)*100:.1f}%)" for k, v in bins))
    bl = [(w[i], int(c[i])) for i in range(len(c)) if c[i] > GATE]
    print(f"{name} BURST_DAYS {bl}")
    top = sorted(zip(w, c), key=lambda z: -z[1])[:5]
    print(f"{name} TOP5 {[(x, int(v)) for x, v in top]}")
    return burst

print("\n-- daily candidate count by segment (signal day) --")
b_all = dist("ALL", list(range(len(wd))))
sel25 = [i for i, x in enumerate(wd) if x[:4] == "2025"]
sel26 = [i for i, x in enumerate(wd) if x[:4] == "2026"]
sel2526 = sel25 + sel26
b25 = dist("2025", sel25)
b26 = dist("2026_partial_to_2026-11-30", sel26)
b2526 = dist("2025-2026_combined", sel2526)
# 4893 anchors: full median 4, burst 42/1431 (2.94%), 2025:2, 2026:2
assert len(wd) == 1431 and np.median(cnt) == 4.0 and b_all == 42, "4893 anchor mismatch -> HOLD"
assert b25 == 2 and b26 == 2 and b2526 == 4
print(f"CONTRAST burst_share ALL={b_all/len(wd)*100:.2f}% 2025={b25/len(sel25)*100:.2f}% "
      f"2026={b26/len(sel26)*100:.2f}% 2025-26={b2526/len(sel2526)*100:.2f}% "
      f"diff_2025-26_minus_ALL_pp={(b2526/len(sel2526)-b_all/len(wd))*100:+.2f} "
      f"median ALL={np.median(cnt):.1f} 2025={np.median(cnt[sel25]):.1f} 2026={np.median(cnt[sel26]):.1f}")

print("\n-- monthly 2025-2026 (n, median, max, >20 days) --")
for ym in sorted(set(x[:7] for x in wd if x >= "2025-01-01")):
    sel = [i for i, x in enumerate(wd) if x[:7] == ym]; c = cnt[sel]
    print(f"{ym}: n={len(c)} median={np.median(c):.1f} mean={c.mean():.2f} max={c.max():.0f} >20={int((c>GATE).sum())}")

print("NOTE count only: no returns / no threshold scan / no gate change; "
      "burst-variant original count unit (signal vs entry vs weekly) unverified per 4893.")
print("ASSERTIONS OK exit=0 formal_pass=0")
