#!/usr/bin/env python3
"""906: post-901 late-two-stage co-movement.
Monthly/yearly correlation between c_rp60_le05 (=rp60_le05/main_valid_nonST_price3,
rp60<=0.5 share) and c_open_band_9697 (=open_band_9697/rp60_le05, open-band hit rate),
plus 2026 monthly trajectory. Descriptive only, trials=0, no param change, no rule.
Funnel/signal build copied verbatim from helper901 run.py (894 A95): LU R>=0.095,
prev-day LU, no LU prior 2nd day, main-board valid non-ST price>=3, rp60<=0.5,
open band [0.96,0.97]. Anchors: signals 247, funnel 80600->61470->58272->13001->247,
yearly 27/64/12/33/26/85. Entry window 2021-01-04..2026-11-27 (2026 incomplete).
Monthly conversion = month stage count / month previous-stage count (count-weighted
within month); correlations across months are unweighted across months."""
import os, hashlib, math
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
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
stage_names = ["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"]
stages = dict.fromkeys(stage_names, 0); sig = {}
mstage = defaultdict(lambda: dict.fromkeys(stage_names, 0)); mday = Counter()
ystage = defaultdict(lambda: dict.fromkeys(stage_names, 0)); yday = Counter()
for t in range(max(2, s0), e0):
    y, m = days[t][:4], days[t][:7]; yday[y] += 1; mday[m] += 1
    a = LU[t-1]
    for store in (stages, ystage[y], mstage[m]): store["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]
    for store in (stages, ystage[y], mstage[m]): store["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    for store in (stages, ystage[y], mstage[m]): store["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    for store in (stages, ystage[y], mstage[m]): store["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        for store in (stages, ystage[y], mstage[m]): store["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items())
      + " orig=80600/61470/58272/13001/247 match="
      + str([stages[k] for k in stage_names] == [80600,61470,58272,13001,247]))
assert [stages[k] for k in stage_names] == [80600,61470,58272,13001,247]
total = sum(len(v) for v in sig.values())
yc = Counter()
for t, idx in sig.items(): yc[days[t][:4]] += len(idx)
print(f"ANCHOR A95 signals={total} days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
assert [yc[str(y)] for y in range(2021,2027)] == [27,64,12,33,26,85]
print(f"ANCHOR yearly signals={[yc[str(y)] for y in range(2021,2027)]} orig=[27,64,12,33,26,85] match=True")
win = list(range(max(2, s0), e0))
print(f"WINDOW entry_days {days[win[0]]}..{days[win[-1]]} n={len(win)} (2026 incomplete, Dec out of window)")

def conv(st):
    return st["rp60_le05"]/st["main_valid_nonST_price3"], st["open_band_9697"]/st["rp60_le05"]

months = sorted(mstage)
print(f"MONTHS n={len(months)} {months[0]}..{months[-1]}")
mrows = []
for m in months:
    st = mstage[m]; cr, co = conv(st); mrows.append((m, mday[m], st, cr, co))
    print(f"MONTH {m} entry_days={mday[m]} main_valid_nonST_price3={st['main_valid_nonST_price3']} "
          f"rp60_le05={st['rp60_le05']} open_band_9697={st['open_band_9697']} "
          f"c_rp60_le05={cr:.4f} c_open_band_9697={co:.4f} sig_per_day={st['open_band_9697']/mday[m]:.4f}")
yrows = []
for y in range(2021, 2027):
    st = ystage[str(y)]; cr, co = conv(st); yrows.append((str(y), yday[str(y)], st, cr, co))
    print(f"YEAR {y}{' *incomplete' if y==2026 else ''} entry_days={yday[str(y)]} "
          f"main_valid_nonST_price3={st['main_valid_nonST_price3']} rp60_le05={st['rp60_le05']} "
          f"open_band_9697={st['open_band_9697']} c_rp60_le05={cr:.4f} c_open_band_9697={co:.4f}")

def ranks(x):
    x = np.asarray(x, float); order = np.argsort(x, kind="stable"); r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j+1 < len(x) and x[order[j+1]] == x[order[i]]: j += 1
        r[order[i:j+1]] = (i+j)/2 + 1; i = j+1
    return r

def corr(label, rows):
    x = np.array([r[3] for r in rows]); yv = np.array([r[4] for r in rows])
    pear = float(np.corrcoef(x, yv)[0,1]); spear = float(np.corrcoef(ranks(x), ranks(yv))[0,1])
    print(f"CORR {label} n={len(rows)} pearson={pear:.4f} spearman={spear:.4f} "
          f"c_rp60_mean={x.mean():.4f} c_rp60_median={np.median(x):.4f} c_rp60_min={x.min():.4f} c_rp60_max={x.max():.4f} "
          f"c_open_mean={yv.mean():.4f} c_open_median={np.median(yv):.4f} c_open_min={yv.min():.4f} c_open_max={yv.max():.4f}")
    return pear, spear

corr("monthly_2021-01..2026-11", mrows)
corr("monthly_2021-2025", [r for r in mrows if r[0] < "2026"])
corr("monthly_2026_01-11", [r for r in mrows if r[0] >= "2026"])
corr("yearly_2021-2026_n6_caution", yrows)
corr("yearly_2021-2025_n5_caution", yrows[:5])
# segment pooled conversions (count-weighted, as in 901) for the two-segment column
for label, years in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026]),("2021-25pool",[2021,2022,2023,2024,2025])]:
    st = {k: sum(ystage[str(y)][k] for y in years) for k in stage_names}
    nd = sum(yday[str(y)] for y in years); cr, co = conv(st)
    print(f"SEGMENT {label} entry_days={nd} signals={st['open_band_9697']} sig_per_day={st['open_band_9697']/nd:.4f} "
          f"c_rp60_le05={cr:.4f} c_open_band_9697={co:.4f}")

# 2026 trajectory vs 2021-25 monthly distribution (descriptive placement only)
base = [r for r in mrows if r[0] < "2026"]
for idx, nm in [(3,"c_rp60_le05"),(4,"c_open_band_9697")]:
    bv = np.array([r[idx] for r in base])
    print(f"BASE_MONTHLY_2021-25 {nm} n={len(bv)} median={np.median(bv):.4f} p25={np.percentile(bv,25):.4f} "
          f"p75={np.percentile(bv,75):.4f} p90={np.percentile(bv,90):.4f} max={bv.max():.4f}")
for r in [r for r in mrows if r[0] >= "2026"]:
    pct = []
    for idx in (3,4):
        bv = np.array([b[idx] for b in base]); pct.append(100*float((bv < r[idx]).mean()))
    print(f"TRAJ2026 {r[0]} entry_days={r[1]} rp60_le05={r[2]['rp60_le05']} signals={r[2]['open_band_9697']} "
          f"c_rp60_le05={r[3]:.4f} pct_vs_2021-25_months={pct[0]:.1f} "
          f"c_open_band_9697={r[4]:.4f} pct_vs_2021-25_months={pct[1]:.1f} sig_per_day={r[2]['open_band_9697']/r[1]:.4f}")
# joint-high months: both conversions above their 2021-25 monthly medians (count only)
med_r = float(np.median([r[3] for r in base])); med_o = float(np.median([r[4] for r in base]))
for label, rows in [("2021-2025", base), ("2026_01-11", [r for r in mrows if r[0] >= "2026"]),
                    ("2021-01..2026-11", mrows)]:
    both = sum(1 for r in rows if r[3] > med_r and r[4] > med_o)
    print(f"JOINT_ABOVE_2021-25_MEDIANS {label} both={both}/{len(rows)} share={both/len(rows):.4f} "
          f"(med_c_rp60={med_r:.4f} med_c_open={med_o:.4f})")
print("DONE trials=0 descriptive only, no param change, no new rule, paper only")
