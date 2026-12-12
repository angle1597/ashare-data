#!/usr/bin/env python3
"""916: 911 joint-high two months in detail. Daily signal composition and
daily two-stage trajectories for 2026-08 and 2026-11 (both stages >=75th
percentile in 911), contrasted with 2026-07 (pool-expansion month,
pct_rp60=97.9, pct_open=71.1). Descriptive only, trials=0, no param
change, no rule, paper only.
Two stages (verbatim 906/911): c_rp60_le05=rp60_le05/main_valid_nonST_price3;
c_open_band_9697=open_band_9697/rp60_le05. Monthly values are pooled counts;
daily values use that entry day's counts (c_open undefined/NA if rp60 pool=0).
Signal build verbatim 911/906/901 (894 A95): prev-day LU R>=0.095, no LU
prior 2nd day, main-board valid non-ST price>=3, rp60<=0.5, open band
[0.96,0.97]. Entry window 2021-01-04..2026-11-27 (2026 incomplete).
Percentile rank (911): pct_rank=100*(#months_below+0.5*#months_equal)/71
over all 71 months 2021-01..2026-11, self included.
Daily summaries per target month: signal-day/zero-day counts, per-day signal
distribution, top-1/top-3 day concentration, first/last signal date, date
cumulative signals first reach >=50% of month, longest zero-signal streak
(in entry days), pooled vs daily-mean/median/min/max two-stage rates,
first-half vs second-half entry days (first half = first floor(n/2) entry
days), and within-month daily Pearson correlations (descriptive only).
"""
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
dstage = {}  # entry-date -> stage counts that day
for t in range(max(2, s0), e0):
    y, m = days[t][:4], days[t][:7]; yday[y] += 1; mday[m] += 1
    dst = dict.fromkeys(stage_names, 0); dstage[days[t]] = dst
    a = LU[t-1]
    for store in (stages, ystage[y], mstage[m], dst): store["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]
    for store in (stages, ystage[y], mstage[m], dst): store["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    for store in (stages, ystage[y], mstage[m], dst): store["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    for store in (stages, ystage[y], mstage[m], dst): store["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        for store in (stages, ystage[y], mstage[m], dst): store["open_band_9697"] += int(len(keep))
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
    return (st["rp60_le05"]/st["main_valid_nonST_price3"] if st["main_valid_nonST_price3"] else float("nan"),
            st["open_band_9697"]/st["rp60_le05"] if st["rp60_le05"] else float("nan"))

months = sorted(mstage)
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

x = np.array([r[3] for r in mrows]); yv = np.array([r[4] for r in mrows])
pear = float(np.corrcoef(x, yv)[0,1]); spear = float(np.corrcoef(ranks(x), ranks(yv))[0,1])
print(f"CORR monthly_2021-01..2026-11 n=71 pearson={pear:.4f} spearman={spear:.4f} "
      f"orig906=0.0139/0.2310 match={round(pear,4)==0.0139 and round(spear,4)==0.2310}")
assert round(pear, 4) == 0.0139 and round(spear, 4) == 0.2310

def pct_rank(v, arr):
    arr = np.asarray(arr, float)
    return 100.0*(float((arr < v).sum()) + 0.5*float((arr == v).sum()))/len(arr)

pr = {r[0]: pct_rank(r[3], x) for r in mrows}
po = {r[0]: pct_rank(r[4], yv) for r in mrows}
# 911 anchors for the three target months
ANCH = {"2026-07": (23, 20, 0.6516, 97.9, 0.0244, 71.1, 0),
        "2026-08": (21, 15, 0.4521, 89.4, 0.0292, 79.6, 1),
        "2026-11": (20, 15, 0.5661, 95.1, 0.0321, 82.4, 1)}
for m, (nd, s, cr, p_r, co, p_o, jh) in ANCH.items():
    r = next(r for r in mrows if r[0] == m)
    ok = (r[1] == nd and r[2]["open_band_9697"] == s and round(r[3],4) == cr
          and round(pr[m],1) == p_r and round(r[4],4) == co and round(po[m],1) == p_o
          and int(pr[m] >= 75 and po[m] >= 75) == jh)
    print(f"ANCHOR911 {m} entry_days={r[1]} signals={r[2]['open_band_9697']} "
          f"c_rp60_le05={r[3]:.4f} pct_rp60={pr[m]:.1f} c_open_band_9697={r[4]:.4f} "
          f"pct_open={po[m]:.1f} joint_high75={int(pr[m]>=75 and po[m]>=75)} match={ok}")
    assert ok
jh26 = [r for r in mrows if r[0] >= "2026" and pr[r[0]] >= 75 and po[r[0]] >= 75]
js = sum(r[2]["open_band_9697"] for r in jh26)
print(f"ANCHOR911 joint_high75_2026 months={[r[0] for r in jh26]} signals={js} "
      f"share_2026_signals={js/85:.4f} orig=30/0.3529 match={js==30 and round(js/85,4)==0.3529}")
assert js == 30 and round(js/85, 4) == 0.3529

TARGETS = ["2026-07", "2026-08", "2026-11"]
def month_dates(m):
    return sorted(dt for dt in dstage if dt[:7] == m)

def fmt(v, nd=4):
    return "NA" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.{nd}f}"

def summarize(label, dates, halves=True):
    sts = [dstage[dt] for dt in dates]
    agg = {k: sum(s[k] for s in sts) for k in stage_names}
    cr_pool, co_pool = conv(agg)
    s_day = np.array([s["open_band_9697"] for s in sts], float)
    main_day = np.array([s["main_valid_nonST_price3"] for s in sts], float)
    rp_day = np.array([s["rp60_le05"] for s in sts], float)
    cr_day = np.array([conv(s)[0] for s in sts], float)
    co_day = np.array([conv(s)[1] for s in sts], float)
    n = len(dates); tot = int(s_day.sum())
    dist = Counter(int(v) for v in s_day)
    srt = np.sort(s_day)[::-1]
    sig_dates = [dates[i] for i in range(n) if s_day[i] > 0]
    cum = np.cumsum(s_day)
    half_date = dates[int(np.argmax(cum >= tot/2))] if tot else "NA"
    # longest zero streak in entry days
    best = cur = 0
    for v in s_day:
        cur = cur + 1 if v == 0 else 0; best = max(best, cur)
    def corr(a, b):
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() < 3 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0: return float("nan")
        return float(np.corrcoef(a[ok], b[ok])[0,1])
    print(f"SUMMARY {label} entry_days={n} signals={tot} sig_per_day={tot/n:.4f} "
          f"share_2026_signals={tot/85:.4f} share_all_signals={tot/total:.4f} "
          f"signal_days={len(sig_dates)} zero_signal_days={n-len(sig_dates)} "
          f"signal_day_share={len(sig_dates)/n:.4f} max_signals_day={int(s_day.max())} "
          f"dist_signals_per_day={dict(sorted(dist.items()))} "
          f"top1_day_share={srt[0]/tot:.4f} top3_days_share={srt[:3].sum()/tot:.4f}")
    print(f"SUMMARY2 {label} first_signal={sig_dates[0] if sig_dates else 'NA'} "
          f"last_signal={sig_dates[-1] if sig_dates else 'NA'} cum50_date={half_date} "
          f"longest_zero_streak_entry_days={best} "
          f"main_pool_per_day_mean={main_day.mean():.2f} median={np.median(main_day):.1f} "
          f"rp60_pool_per_day_mean={rp_day.mean():.2f} median={np.median(rp_day):.1f} "
          f"min={int(rp_day.min())} max={int(rp_day.max())}")
    print(f"STAGES {label} pooled c_rp60_le05={cr_pool:.4f} c_open_band_9697={co_pool:.4f} "
          f"daily_c_rp60 mean={np.nanmean(cr_day):.4f} median={np.nanmedian(cr_day):.4f} "
          f"min={np.nanmin(cr_day):.4f} max={np.nanmax(cr_day):.4f} "
          f"daily_c_open mean={np.nanmean(co_day):.4f} median={np.nanmedian(co_day):.4f} "
          f"min={np.nanmin(co_day):.4f} max={np.nanmax(co_day):.4f} "
          f"days_c_open_defined={int(np.isfinite(co_day).sum())}/{n} "
          f"days_c_open_gt0={int((co_day > 0).sum())}")
    print(f"CORR_DAILY {label} n={n} pearson_c_rp60_vs_c_open={fmt(corr(cr_day, co_day))} "
          f"pearson_rp60_pool_vs_signals={fmt(corr(rp_day, s_day))} "
          f"pearson_c_rp60_vs_signals={fmt(corr(cr_day, s_day))} "
          f"pearson_c_open_vs_signals={fmt(corr(co_day, s_day))}")
    # halves by entry-day order (skipped for the non-contiguous Aug+Nov pool)
    if not halves:
        return agg
    h = n//2
    for lab, idx in [("first_half", range(0, h)), ("second_half", range(h, n))]:
        idx = list(idx); sub = [sts[i] for i in idx]
        a2 = {k: sum(s[k] for s in sub) for k in stage_names}
        cr2, co2 = conv(a2)
        print(f"HALF {label} {lab} dates={dates[idx[0]]}..{dates[idx[-1]]} entry_days={len(idx)} "
              f"signals={a2['open_band_9697']} sig_per_day={a2['open_band_9697']/len(idx):.4f} "
              f"share_of_label_signals={a2['open_band_9697']/tot:.4f} "
              f"pooled_c_rp60_le05={fmt(cr2)} pooled_c_open_band_9697={fmt(co2)} "
              f"rp60_pool={a2['rp60_le05']} main_pool={a2['main_valid_nonST_price3']}")
    return agg

for m in TARGETS:
    dates = month_dates(m)
    agg = summarize(m, dates)
    # daily trajectory lines
    cum = 0; tot_m = agg["open_band_9697"]
    for dt in dates:
        s = dstage[dt]; cr, co = conv(s); cum += s["open_band_9697"]
        print(f"DAY {dt} lu_prev={s['lu_prev']} no_lu_prev2={s['no_lu_prev2']} "
              f"main_pool={s['main_valid_nonST_price3']} rp60_pool={s['rp60_le05']} "
              f"c_rp60_le05={fmt(cr)} signals={s['open_band_9697']} c_open_band_9697={fmt(co)} "
              f"cum_signals={cum} cum_share_month={cum/tot_m:.4f}")

# pooled contrast: joint-high Aug+Nov vs Jul expansion month
summarize("2026-08+11_joint_high", month_dates("2026-08") + month_dates("2026-11"), halves=False)
# ratios (from printed pooled values, recomputed here for the report)
def pooled(m):
    st = mstage[m]; return conv(st), st
(cr_j, co_j), _ = pooled("2026-07")
agg_jh = {k: mstage["2026-08"][k] + mstage["2026-11"][k] for k in stage_names}
cr_h, co_h = conv(agg_jh)
print(f"CONTRAST joint_high_08+11_vs_2026-07 sig_per_day_ratio={(30/41)/(20/23):.4f} "
      f"c_rp60_ratio={cr_h/cr_j:.4f} c_open_ratio={co_h/co_j:.4f} "
      f"joint_c_rp60={cr_h:.4f} joint_c_open={co_h:.4f} jul_c_rp60={cr_j:.4f} jul_c_open={co_j:.4f}")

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
