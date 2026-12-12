#!/usr/bin/env python3
"""896: 894 A95 signal-rate lift market对照 - 2026 vs 2021-25 yearly, vs
limit-up count / turnover amount, descriptive only, no param change, trials=0.
Signal build copied verbatim from 894 run.py (882 438 engine A95 arm).
Anchors: total 247, yearly 27/64/12/33/26/85.
Window alignment: all yearly stats (signal rate, LU count, amount) use the
same eligible entry days t in [2021-01-04, 2026-11-27] (loop range of 894);
2026 is incomplete year. LU = main-board valid & R>=0.095 (incl ST, not
official limit price). Amount = bs_aligned_v2 amt summed over main board
per day (yuan; verified amt/(C*V_hand)~100). Paper only."""
import os, hashlib
from collections import Counter, defaultdict
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} amt_field=bs_aligned_v2.amt")
m = np.isfinite(AMT) & (AMT > 0) & np.isfinite(C) & (V > 0)
print(f"AMT unit check amt/(C*V_hand) median={np.median((AMT/(C*V))[m]):.4f} (~100 => amt in yuan, V in lots) finite_pos_share={m.mean():.4f}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)  # A95 arm, verbatim
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
stage_names = ["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"]
stages = dict.fromkeys(stage_names, 0); sig = {}
ystage = defaultdict(lambda: dict.fromkeys(stage_names, 0))
for t in range(max(2, s0), e0):
    y = days[t][:4]
    a = LU[t-1]; stages["lu_prev"] += int(a.sum()); ystage[y]["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum()); ystage[y]["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum()); ystage[y]["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum()); ystage[y]["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep)); ystage[y]["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
total = sum(len(v) for v in sig.values())
yc = Counter()
for t, idx in sig.items(): yc[days[t][:4]] += len(idx)
print(f"ANCHOR A95 signals={total} days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert [yc[str(y)] for y in range(2021,2027)] == [27,64,12,33,26,85], "yearly anchor mismatch vs 894"
# aligned window: eligible entry days t in loop range
win = list(range(max(2, s0), e0))
print(f"WINDOW entry_days {days[win[0]]}..{days[win[-1]]} n={len(win)} (2026 incomplete, Dec out of window)")
lu_day = (LU & main[None, :]).sum(axis=1)          # main-board R>=0.095 count/day, incl ST
valid_day = (valid & main[None, :]).sum(axis=1)
amt_day = np.nansum(np.where(np.isfinite(AMT) & (AMT > 0) & main[None, :], AMT, 0.0), axis=1) / 1e8  # 亿元
rows = {}
for y in range(2021, 2027):
    idx = [t for t in win if days[t].startswith(str(y))]
    nd = len(idx); ns = yc[str(y)]
    lu = lu_day[idx]; am = amt_day[idx]
    rows[y] = dict(nd=nd, ns=ns, rate=ns/nd, lu_mean=lu.mean(), lu_med=np.median(lu),
                   lu_share=(lu/valid_day[idx]).mean(), amt_mean=am.mean(), amt_med=np.median(am),
                   sig_per_100lu=100*ns/lu.sum())
    r = rows[y]
    print(f"YEAR {y}{' *incomplete' if y==2026 else ''} entry_trading_days={nd} signals={ns} sig_rate_per_day={r['rate']:.4f} "
          f"per100days={100*r['rate']:.2f} LU_per_day_mean={r['lu_mean']:.2f} median={r['lu_med']:.1f} LU_share_valid={r['lu_share']:.4f} "
          f"amt_yi_per_day_mean={r['amt_mean']:.1f} median={r['amt_med']:.1f} sig_per_100LU={r['sig_per_100lu']:.3f}")
    st = ystage[str(y)]
    print(f"  FUNNEL_Y {y} " + " ".join(f"{k}={st[k]}({st[k]/nd:.3f}/day)" for k in stage_names))
    print(f"  CONV_Y {y} rp60_of_nonST={st['rp60_le05']/st['main_valid_nonST_price3']:.4f} openband_of_rp60={st['open_band_9697']/st['rp60_le05']:.4f} sig_of_lu_prev={st['open_band_9697']/st['lu_prev']:.5f}")
# 2026 vs 2021-25 pooled and vs yearly median/range
idx25 = [t for t in win if days[t][:4] != "2026"]; idx26 = [t for t in win if days[t][:4] == "2026"]
ns25 = total - yc["2026"]
pool = dict(rate=ns25/len(idx25), lu=lu_day[idx25].mean(), amt=amt_day[idx25].mean(),
            per100=100*ns25/lu_day[idx25].sum())
r26 = rows[2026]
print(f"POOL 2021-25 days={len(idx25)} signals={ns25} sig_rate={pool['rate']:.4f} LU/day={pool['lu']:.2f} amt_yi/day={pool['amt']:.1f} sig_per_100LU={pool['per100']:.3f}")
print(f"RATIO 2026/pool2021-25 sig_rate={r26['rate']/pool['rate']:.4f} LU/day={r26['lu_mean']/pool['lu']:.4f} amt/day={r26['amt_mean']/pool['amt']:.4f} sig_per_100LU={r26['sig_per_100lu']/pool['per100']:.4f}")
for k in ["rate","lu_mean","amt_mean","sig_per_100lu"]:
    vals = [rows[y][k] for y in range(2021,2026)]
    print(f"RANGE 2021-25 {k} min={min(vals):.4f} median={np.median(vals):.4f} max={max(vals):.4f} 2026={rows[2026][k]:.4f} ratio_vs_median={rows[2026][k]/np.median(vals):.4f} ratio_vs_max={rows[2026][k]/max(vals):.4f}")
# rank order + descriptive correlation across 6 yearly points (n=6, descriptive only)
for k in ["rate","lu_mean","amt_mean"]:
    order = sorted(range(2021,2027), key=lambda y: -rows[y][k])
    print(f"RANK desc {k}: " + ">".join(str(y) for y in order))
sr = np.array([rows[y]["rate"] for y in range(2021,2027)])
for k in ["lu_mean","amt_mean"]:
    x = np.array([rows[y][k] for y in range(2021,2027)])
    pear = np.corrcoef(sr, x)[0,1]
    spear = np.corrcoef(pd.Series(sr).rank(), pd.Series(x).rank())[0,1]
    print(f"CORR yearly n=6 sig_rate vs {k} pearson={pear:.4f} spearman={spear:.4f} (descriptive, n=6 no inference)")
top = sorted(win, key=lambda t: -lu_day[t])[:5]
print("LU_TOP_DAYS in_window " + " ".join(f"{days[t]}={int(lu_day[t])}" for t in top))
print(f"LU_BOUNDARY last_window_day {days[win[-1]]} LU={int(lu_day[win[-1]])} (its t+1 entry day is out of loop, so in LU/day but not in lu_prev funnel)")
print("DONE trials=0 descriptive only, no param change, no new rule, paper only")
