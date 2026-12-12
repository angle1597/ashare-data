#!/usr/bin/env python3
"""911: 906 staggering detail. 2026 monthly two-stage percentile ranks in all
71 months, percentile gap, monthly signal-rate composition, and signal share
of months where both stages are jointly high. Descriptive only, trials=0,
no param change, no rule, paper only.
Two stages (verbatim 906): c_rp60_le05=rp60_le05/main_valid_nonST_price3
(rp60<=0.5 share); c_open_band_9697=open_band_9697/rp60_le05 (open-band
[0.96,0.97] hit rate). Signal build verbatim 906/901 (894 A95): prev-day LU
R>=0.095, no LU prior 2nd day, main-board valid non-ST price>=3, rp60<=0.5,
open band [0.96,0.97]. Entry window 2021-01-04..2026-11-27 (2026 incomplete).
Percentile rank definition: pct_rank(v)=100*(#{months: x<v}+0.5*#{months: x=v})/71,
computed over all 71 months 2021-01..2026-11 (the month itself included).
Gap = pct_rp60 - pct_open (signed, percentile points); |gap| also printed.
Joint-high month definition: pct_rp60>=75 AND pct_open>=75 (both in top
quartile of the 71-month distribution). Headline scope is the 11 months of
2026; the all-71-month joint-high tally is printed for reference.
Signal-rate composition per 2026 month: signals, entry_days, sig_per_day,
share of 2026 signals (85), share of all-period signals (247), cumulative
share of 2026 signals in calendar order."""
import os, hashlib
from collections import Counter, defaultdict
from datetime import date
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
weeks = {(date.fromisoformat(days[t]).isocalendar()[0],
          date.fromisoformat(days[t]).isocalendar()[1]) for t in sig}
print(f"SAMPLE signals={total} signal_days={len(sig)} independent_iso_weeks={len(weeks)}")

def conv(st):
    return st["rp60_le05"]/st["main_valid_nonST_price3"], st["open_band_9697"]/st["rp60_le05"]

months = sorted(mstage)
print(f"MONTHS n={len(months)} {months[0]}..{months[-1]}")
assert len(months) == 71 and months[0] == "2021-01" and months[-1] == "2026-11"
mrows = []
for m in months:
    st = mstage[m]; cr, co = conv(st); mrows.append((m, mday[m], st, cr, co))

def ranks(x):
    x = np.asarray(x, float); order = np.argsort(x, kind="stable"); r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j+1 < len(x) and x[order[j+1]] == x[order[i]]: j += 1
        r[order[i:j+1]] = (i+j)/2 + 1; i = j+1
    return r

# --- 906 anchors: 71-month correlations must reproduce ---
x = np.array([r[3] for r in mrows]); yv = np.array([r[4] for r in mrows])
pear = float(np.corrcoef(x, yv)[0,1]); spear = float(np.corrcoef(ranks(x), ranks(yv))[0,1])
print(f"CORR monthly_2021-01..2026-11 n=71 pearson={pear:.4f} spearman={spear:.4f} "
      f"orig906=0.0139/0.2310 match={round(pear,4)==0.0139 and round(spear,4)==0.2310}")
assert round(pear, 4) == 0.0139 and round(spear, 4) == 0.2310

def pct_rank(v, arr):
    arr = np.asarray(arr, float)
    return 100.0*(float((arr < v).sum()) + 0.5*float((arr == v).sum()))/len(arr)

for r in mrows:
    pass
pr = {r[0]: pct_rank(r[3], x) for r in mrows}
po = {r[0]: pct_rank(r[4], yv) for r in mrows}
print("PCT_DEF pct_rank=100*(#months_below+0.5*#months_equal)/71 over all 71 months, self included")
print("JOINT_HIGH_DEF pct_rp60>=75 and pct_open>=75")

# --- 2026 monthly detail: percentile ranks, gap, signal-rate composition ---
rows26 = [r for r in mrows if r[0] >= "2026"]
sig26 = sum(r[2]["open_band_9697"] for r in rows26)
days26 = sum(r[1] for r in rows26)
assert sig26 == 85
print(f"YEAR2026 months={len(rows26)} entry_days={days26} signals={sig26} "
      f"sig_per_day={sig26/days26:.4f} share_of_all_signals={sig26/total:.4f}")
cum = 0
for r in rows26:
    m, nd, st, cr, co = r; s = st["open_band_9697"]; cum += s
    gap = pr[m] - po[m]
    print(f"M2026 {m} entry_days={nd} signals={s} sig_per_day={s/nd:.4f} "
          f"share_2026={s/sig26:.4f} share_all={s/total:.4f} cum_share_2026={cum/sig26:.4f} "
          f"c_rp60_le05={cr:.4f} pct_rp60={pr[m]:.1f} c_open_band_9697={co:.4f} pct_open={po[m]:.1f} "
          f"pct_gap_rp_minus_open={gap:+.1f} abs_gap={abs(gap):.1f} "
          f"joint_high75={int(pr[m] >= 75 and po[m] >= 75)}")

# --- gap summary 2026 vs earlier years (descriptive) ---
for label, rows in [("2021-2025", [r for r in mrows if r[0] < "2026"]),
                    ("2026_01-11", rows26), ("all71", mrows)]:
    g = np.array([pr[r[0]] - po[r[0]] for r in rows]); ag = np.abs(g)
    print(f"GAP {label} n={len(rows)} mean_gap={g.mean():+.1f} median_gap={np.median(g):+.1f} "
          f"mean_abs_gap={ag.mean():.1f} median_abs_gap={np.median(ag):.1f} "
          f"months_rp_higher={int((g > 0).sum())} months_open_higher={int((g < 0).sum())} "
          f"months_abs_gap_ge50={int((ag >= 50).sum())}")

# --- joint-high months: signal share (headline 2026 scope; all-71 reference) ---
for label, rows in [("2026_01-11", rows26), ("2021-2025", [r for r in mrows if r[0] < "2026"]),
                    ("all71", mrows)]:
    jh = [r for r in rows if pr[r[0]] >= 75 and po[r[0]] >= 75]
    js = sum(r[2]["open_band_9697"] for r in jh)
    print(f"JOINT_HIGH75 {label} months={len(jh)}/{len(rows)} month_list={[r[0] for r in jh]} "
          f"signals={js} share_2026_signals={js/sig26:.4f} share_all_signals={js/total:.4f} "
          f"sig_per_day_in_joint={js/sum(r[1] for r in jh):.4f}" if jh else
          f"JOINT_HIGH75 {label} months=0/{len(rows)} month_list=[] signals=0 "
          f"share_2026_signals=0.0000 share_all_signals=0.0000")
# complement within 2026 for composition check
jh26 = [r for r in rows26 if pr[r[0]] >= 75 and po[r[0]] >= 75]
nj = [r for r in rows26 if r not in jh26]
print(f"JOINT_HIGH75_2026_COMPLEMENT months={len(nj)}/{len(rows26)} "
      f"signals={sum(r[2]['open_band_9697'] for r in nj)} "
      f"share_2026_signals={sum(r[2]['open_band_9697'] for r in nj)/sig26:.4f} "
      f"sig_per_day={sum(r[2]['open_band_9697'] for r in nj)/sum(r[1] for r in nj):.4f}")

# --- yearly / segment descriptive conversions for the fixed table ---
for y in range(2021, 2027):
    st = ystage[str(y)]; cr, co = conv(st)
    print(f"YEAR {y}{' *incomplete' if y==2026 else ''} entry_days={yday[str(y)]} "
          f"signals={st['open_band_9697']} sig_per_day={st['open_band_9697']/yday[str(y)]:.4f} "
          f"c_rp60_le05={cr:.4f} c_open_band_9697={co:.4f}")
for label, years in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]:
    st = {k: sum(ystage[str(y)][k] for y in years) for k in stage_names}
    nd = sum(yday[str(y)] for y in years); cr, co = conv(st)
    print(f"SEGMENT {label} entry_days={nd} signals={st['open_band_9697']} "
          f"sig_per_day={st['open_band_9697']/nd:.4f} c_rp60_le05={cr:.4f} c_open_band_9697={co:.4f}")
print("DONE trials=0 descriptive only, no param change, no new rule, paper only")
