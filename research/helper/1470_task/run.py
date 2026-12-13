#!/usr/bin/env python3
"""1470 W4 narrow-band lt020 merged-offset cross-year composition registry:
full-period offset (0.2830 in 1465) minus sum of yearly offsets (0.1775),
decomposed into cross-year merging sources. Descriptive only, no filter,
no new parameters, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified), exactly as 1465. Window 2021-01-04..2026-12-11.
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
 A = net50_sum(rp60<0.10), B = net50_sum(rp60[0.10,0.20)) (0.5% cost,
   return-points at 1 unit/event, as 1465); net_lt020 = A+B.
 offset(cut) = |A|+|B|-|A+B| (=2*min(|A|,|B|) iff opposite signs, else 0).
Decompositions declared here (arithmetic identities only):
 D = offset(full) - sum_y offset(y).
 (1) Triangle-shrinkage identity: for X in {A,B,net}, S_X =
     sum_y|X_y| - |sum_y X_y| >= 0, and D = S_net - S_A - S_B exactly.
     S_X = 2*min(sum of positive X_y, |sum of negative X_y|).
 (2) Min/headroom form: only 2026 has yearly offset>0 and A exists only
     in 2026, so D = 2*min(|A_full|,|B_full|) - 2*min(|A_2026|,|B_2026|)
     with the limiting side switching B_2026 -> A_full; headroom
     |A_2026|-|B_2026| is filled by pre-2026 B, excess becomes net.
 (3) Merge counterfactuals: 2026 merged with each single other year,
     leave-one-year-out from full, chronological cumulative merge, and
     segment 2024-26; these show saturation/redundancy of attribution.
 (4) Shapley attribution of offset(full) over the 6 year-blocks
     (v(S)=offset of merged subset S, all 64 subsets enumerated);
     sums exactly to offset(full). Order-free attribution, descriptive.
No filter is derived from any of these."""
import importlib.util, itertools, os, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p = eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
              os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]

by = eng.w4_events(p, a, b); rows = []
for en, lst in sorted(by.items()):
    for i, op, x in lst:
        rows.append((p.days[en], p.syms[i], op, float(p.rp60[en-1, i]),
                     p.Cf[x, i] / p.O[en, i] - 1))
ev = pd.DataFrame(rows, columns=["d", "s", "op", "rp60", "gross"])
for c in eng.COSTS:
    ev[f"net{int(c*10000)}"] = ev.gross - c
ev["yr"] = ev.d.str[:4].astype(int)
ev["wk"] = (pd.to_datetime(ev.d) + pd.to_timedelta((4 - pd.to_datetime(ev.d).dt.weekday) % 7, unit="D")).dt.strftime("%Y-%m-%d")

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return float('nan')
    return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))

print(f"TOTAL1470 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f} "
      f"net05_sum={ev.net50.sum():+.4f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1470 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

rec = []
for en in range(max(a, 2), b):
    s2m = (p.main & p.LU[en-1] & p.valid[en-1] & ~p.ISST[en-1] & (p.Cf[en-1] >= 3)
           & ~p.LU[en-2] & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5))
    idx = np.where(s2m)[0]
    if len(idx) == 0: continue
    op = np.where(np.isfinite(p.O[en, idx]) & (p.O[en, idx] > 0),
                  p.O[en, idx] / p.Cf[en-1, idx], np.nan)
    rec.append(pd.DataFrame({"d": p.days[en], "yr": int(p.days[en][:4]),
                             "rp60": p.rp60[en-1, idx], "op": op}))
s2 = pd.concat(rec, ignore_index=True)
s2["band"] = (s2.op >= 0.96) & (s2.op <= 0.97)
print(f"POOL1470 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)

def offset_stats(e):
    A_e, B_e = e[e.rb == 0], e[e.rb == 1]
    A = float(A_e.net50.sum()) if len(A_e) else 0.0
    B = float(B_e.net50.sum()) if len(B_e) else 0.0
    net = A + B; gross = abs(A) + abs(B); off = gross - abs(net)
    nan = float('nan')
    if len(A_e) == 0 and len(B_e) == 0: cls = "both_absent"
    elif len(A_e) == 0: cls = "A_absent"
    elif len(B_e) == 0: cls = "B_absent"
    elif A * B > 0: cls = "same_sign"
    elif A * B < 0: cls = "opposite_A_dominates" if abs(A) > abs(B) else "opposite_B_dominates"
    else: cls = "one_zero_sum"
    return dict(obsA=len(A_e), obsB=len(B_e), A=A, B=B, net=net, gross=gross,
                offset=off, offset_ratio=(off/gross if gross else nan),
                retention=(abs(net)/gross if gross else nan), cls=cls)

YRS = list(range(2021, 2027))
cuts = [(str(y), ev[ev.yr == y]) for y in YRS] + [
    ("2021-23", ev[ev.yr <= 2023]), ("2024-26", ev[ev.yr >= 2024]),
    ("2021-25", ev[ev.yr <= 2025]), ("full", ev)]
store = {}
for lab, e in cuts:
    c = offset_stats(e); store[lab] = c
    print(f"OFF1470 {lab} band_n={len(e)} class={c['cls']} obsA{c['obsA']} obsB{c['obsB']} "
          f"A{c['A']:+.4f} B{c['B']:+.4f} net{c['net']:+.4f} gross_abs{c['gross']:.4f} "
          f"offset{c['offset']:.4f} offset_ratio{c['offset_ratio']:.4f} retention{c['retention']:.4f}")

# 1465 reference offsets (4dp, from 1465 output.txt OFF1465/TRAJ1465)
REF1465 = {"2021": 0.0000, "2022": 0.0000, "2023": 0.0000, "2024": 0.0000,
           "2025": 0.0000, "2026": 0.1775, "2024-26": 0.2830, "full": 0.2830,
           "sum_yearly": 0.1775}
for lab, ref in REF1465.items():
    val = sum(store[str(y)]['offset'] for y in YRS) if lab == "sum_yearly" else store[lab]['offset']
    print(f"XCHECK1470vs1465 {lab} offset{val:.4f} ref1465_{ref:.4f} diff{val-ref:+.4f}")

full = store["full"]; y26 = store["2026"]
sum_off = sum(store[str(y)]['offset'] for y in YRS)
D = full['offset'] - sum_off
print(f"DIFF1470 offset_full{full['offset']:.4f} sum_yearly_offset{sum_off:.4f} "
      f"D_full_minus_sum_yearly{D:+.4f} D_over_offset_full{(D/full['offset'] if full['offset'] else float('nan')):.4f} "
      f"D_over_sum_yearly{(D/sum_off if sum_off else float('nan')):.4f} "
      f"offset_full_6dp{full['offset']:.6f} sum_yearly_6dp{sum_off:.6f} D_6dp{D:+.6f}")

# (1) triangle-shrinkage identity D = S_net - S_A - S_B
def shrink(key):
    vals = [store[str(y)][key] for y in YRS]
    pos = sum(v for v in vals if v > 0); neg = sum(v for v in vals if v < 0)
    S = sum(abs(v) for v in vals) - abs(sum(vals))
    return vals, pos, neg, S
S = {}
for key, lab in (("A", "A"), ("B", "B"), ("net", "net")):
    vals, pos, neg, s = shrink(key); S[key] = s
    print(f"SHRINK1470 {lab} yearly=" + "/".join(f"{y}:{v:+.4f}" for y, v in zip(YRS, vals)) +
          f" sum_pos_years{pos:+.4f} sum_neg_years{neg:+.4f} sum_abs_yearly{sum(abs(v) for v in vals):.4f} "
          f"abs_full{abs(sum(vals)):.4f} S_{lab}{s:.4f} S_check_2min_pos_negabs{2*min(pos, abs(neg)):.4f}")
print(f"IDENT1470 D{D:+.4f} S_net{S['net']:.4f} minus_S_A{S['A']:.4f} minus_S_B{S['B']:.4f} "
      f"S_net_minus_S_A_minus_S_B{S['net']-S['A']-S['B']:+.4f} "
      f"check_D_minus_identity{D-(S['net']-S['A']-S['B']):+.6f}")

# (2) min/headroom form and pre-2026 B filling
preB = sum(store[str(y)]['B'] for y in YRS if y < 2026)
preB_pos = sum(store[str(y)]['B'] for y in YRS if y < 2026 and store[str(y)]['B'] > 0)
preB_neg = sum(store[str(y)]['B'] for y in YRS if y < 2026 and store[str(y)]['B'] < 0)
headroom = abs(y26['A']) - abs(y26['B'])   # = |net_2026|, A dominates 2026
print(f"HEAD1470 A_2026{y26['A']:+.4f} B_2026{y26['B']:+.4f} net_2026{y26['net']:+.4f} "
      f"limiting_2026_B_abs{abs(y26['B']):.4f} offset_2026_2xB{2*abs(y26['B']):.4f} "
      f"A_full{full['A']:+.4f} B_full{full['B']:+.4f} limiting_full_A_abs{abs(full['A']):.4f} "
      f"offset_full_2xA{2*abs(full['A']):.4f} headroom_absA_minus_absB2026{headroom:.4f} "
      f"D_check_2xheadroom{2*headroom:+.4f} check_D_minus_2headroom{D-2*headroom:+.6f} "
      f"pre2026_B{preB:+.4f} pre2026_B_pos_years{preB_pos:+.4f} pre2026_B_neg_years{preB_neg:+.4f} "
      f"pre2026_B_by_year=" + "/".join(f"{y}:{store[str(y)]['B']:+.4f}(obs{store[str(y)]['obsB']})" for y in YRS if y < 2026) +
      f" pre2026_B_over_headroom{(preB/headroom if headroom else float('nan')):.4f} "
      f"excess_pre2026_B_beyond_headroom{preB-headroom:+.4f} net_full{full['net']:+.4f} "
      f"check_excess_minus_net_full{(preB-headroom)-full['net']:+.6f} "
      f"headroom_filled_share_of_pre2026_B{(headroom/preB if preB else float('nan')):.4f}")

# (3a) 2026 merged with each single other year
for y in YRS:
    if y == 2026: continue
    c = offset_stats(ev[ev.yr.isin([2026, y])])
    pair_sum = store["2026"]['offset'] + store[str(y)]['offset']
    print(f"PAIR1470 2026+{y} A{c['A']:+.4f} B{c['B']:+.4f} net{c['net']:+.4f} "
          f"offset_merged{c['offset']:.4f} sum_of_two_yearly_offsets{pair_sum:.4f} "
          f"merge_gain{c['offset']-pair_sum:+.4f} reaches_full_offset{int(abs(c['offset']-full['offset']) < 5e-5)}")
# (3b) leave-one-year-out from full
for y in YRS:
    c = offset_stats(ev[ev.yr != y])
    rest_sum = sum(store[str(k)]['offset'] for k in YRS if k != y)
    print(f"LOO1470 drop{y} A{c['A']:+.4f} B{c['B']:+.4f} net{c['net']:+.4f} "
          f"offset_merged_without{c['offset']:.4f} delta_vs_full{c['offset']-full['offset']:+.4f} "
          f"D_without{c['offset']-rest_sum:+.4f}")
# (3c) chronological cumulative merge vs sum of yearly offsets to date
for y in YRS:
    c = offset_stats(ev[ev.yr <= y])
    s = sum(store[str(k)]['offset'] for k in YRS if k <= y)
    print(f"CUMD1470 thru{y} offset_cum_merged{c['offset']:.4f} sum_yearly_to_date{s:.4f} "
          f"D_cum{c['offset']-s:+.4f} A_cum{c['A']:+.4f} B_cum{c['B']:+.4f} net_cum{c['net']:+.4f}")
# (3d) segment 2024-26 same D?
seg = store["2024-26"]
seg_sum = sum(store[str(y)]['offset'] for y in (2024, 2025, 2026))
print(f"SEG1470 2024-26 offset_merged{seg['offset']:.4f} sum_yearly_2024_2026{seg_sum:.4f} "
      f"D_seg{seg['offset']-seg_sum:+.4f} B_2024{store['2024']['B']:+.4f} "
      f"B_2024_over_headroom{(store['2024']['B']/headroom if headroom else float('nan')):.4f} "
      f"offset_2021-23_merged{store['2021-23']['offset']:.4f} B_2021-23{store['2021-23']['B']:+.4f}")

# (4) Shapley attribution of offset(full) over 6 year-blocks
def v_of(subset):
    if not subset: return 0.0
    return offset_stats(ev[ev.yr.isin(list(subset))])['offset']
import math
shap = {}
for y in YRS:
    others = [k for k in YRS if k != y]; tot = 0.0
    for r in range(len(others) + 1):
        for sub in itertools.combinations(others, r):
            w = math.factorial(r) * math.factorial(len(YRS) - r - 1) / math.factorial(len(YRS))
            tot += w * (v_of(set(sub) | {y}) - v_of(set(sub)))
    shap[y] = tot
for y in YRS:
    print(f"SHAP1470 {y} shapley_offset_full{shap[y]:+.4f} "
          f"share_of_offset_full{(shap[y]/full['offset'] if full['offset'] else float('nan')):.4f} "
          f"yearly_offset{store[str(y)]['offset']:.4f} shapley_minus_yearly{shap[y]-store[str(y)]['offset']:+.4f}")
print(f"SHAP1470 sum_shapley{sum(shap.values()):.4f} offset_full{full['offset']:.4f} "
      f"check_sum_minus_full{sum(shap.values())-full['offset']:+.6f} "
      f"sum_shapley_minus_yearly{sum(shap.values())-sum_off:+.4f} D{D:+.4f} "
      f"pre2026_shapley_sum{sum(shap[y] for y in YRS if y < 2026):+.4f}")

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEGSTAT1470 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1470 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")

print("TRIALS1470 lt020_two_bins(A=<0.10,B=[0.10,0.20)) reused from "
      "1435/1455/1460/1465, not searched; D=offset(full)-sum_yearly_offset "
      "1 quantity; decompositions: triangle-shrinkage identity 3 terms, "
      "min/headroom 1, pair-merge 2026+each year 5, leave-one-year-out 6, "
      "cumulative-merge 6, segment 2024-26 1, Shapley over 6 year-blocks "
      "(64 subsets) 6 attributions; xcheck vs 1465 9 offsets; "
      "new_strategy_parameters=0; no filter")
print("NOTE1470 descriptive only; D is a merging-accounting difference "
      "between two offset definitions (merged sums vs sum of yearly), "
      "not extra yearly offset and not a return; attribution of D to "
      "individual pre-2026 years is redundant/saturated (pair and LOO "
      "rows) except under the declared Shapley convention; A has obs "
      "only in 2026 (n=2 full period) so all quantities hinge on those "
      "2 events and B yearly sums; obs=0 sum 0 is absence, not zero "
      "return; events by entry day, rp60 on LU day; Dec-2026 partial "
      "to 12-11; 2026-12-09..11 isST placeholder unverified; event "
      "layer has no portfolio terminal/MDD; registry only, no filter.")
