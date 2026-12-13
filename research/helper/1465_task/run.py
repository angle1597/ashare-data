#!/usr/bin/env python3
"""1465 W4 narrow-band lt020 two-bin internal offset registry by year:
net50_sum of rp60<0.10 (A) vs rp60[0.10,0.20) (B) -- yearly offset
(cancellation) composition, contrasted with 1460. Descriptive only,
no filter, no new parameters, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified), exactly as 1460. Window 2021-01-04..2026-12-11.
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
Bins fixed in 1435, reused 1440/1445/1450/1455/1460, not searched.
lt020 = A union B (rp60<0.20), as in 1460.
Offset definitions (declared here, arithmetic decomposition only):
 A = net50_sum(<0.10), B = net50_sum([0.10,0.20)) in the cut (0.5% cost,
   return-points at 1 unit/event, as 1460); net_lt020 = A+B.
 gross_abs = |A|+|B|; offset_amount = gross_abs-|net_lt020|
   (=2*min(|A|,|B|) iff A,B opposite signs, else 0).
 offset_ratio = offset_amount/gross_abs (nan if gross_abs=0);
 retention = |net_lt020|/gross_abs = 1-offset_ratio.
 A_share_gross=|A|/gross_abs, B_share_gross=|B|/gross_abs;
 A_share_net=A/net, B_share_net=B/net (sum to 1; unstable / outside
   [0,1] exactly when offset occurs, printed as composition scale only).
 abs_ratio_A_over_B=|A|/|B| (nan/inf guarded).
 class: both_absent (obsA=obsB=0) / A_absent / B_absent /
   same_sign / opposite_A_dominates / opposite_B_dominates.
   A zero sum with obs=0 is absence, not a zero return, and creates
   no offset; class distinguishes it from a genuine sign.
 contrib versions divide A/B/net/offset by band_n(cut) (1460 contrib
   scale, offset_contrib = offset_amount/band_n).
 Cumulative rows cumulate A/B/net/offset from 2021 through each year-end
   (offset on cumulative sums, not sum of yearly offsets; both printed
   in trajectory summary). No filter is derived from any of these."""
import importlib.util, os, warnings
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

print(f"TOTAL1465 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f} "
      f"net05_sum={ev.net50.sum():+.4f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1465 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1460, for pool counts only) ----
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
print(f"POOL1465 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)

# 1460 reference net50_sums (A, B, lt020) copied from 1460 output.txt LOW1460
REF1460 = {
 "2021": (0.0000, -0.0270, -0.0270), "2022": (0.0000, 0.1467, 0.1467),
 "2023": (0.0000, 0.0000, 0.0000), "2024": (0.0000, 0.1471, 0.1471),
 "2025": (0.0000, 0.0000, 0.0000), "2026": (-0.1415, 0.0887, -0.0528),
 "2021-23": (0.0000, 0.1197, 0.1197), "2024-26": (-0.1415, 0.2359, 0.0944),
 "2021-25": (0.0000, 0.2668, 0.2668), "full": (-0.1415, 0.3556, 0.2141)}

def offset_stats(e):
    """e: events of cut. Returns dict for A/B/lt020 offset decomposition."""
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
                offset=off,
                offset_ratio=(off/gross if gross else nan),
                retention=(abs(net)/gross if gross else nan),
                A_share_gross=(abs(A)/gross if gross else nan),
                B_share_gross=(abs(B)/gross if gross else nan),
                A_share_net=(A/net if net != 0 else nan),
                B_share_net=(B/net if net != 0 else nan),
                abs_ratio=(abs(A)/abs(B) if B != 0 else nan),
                meanA=(float(A_e.net50.mean()) if len(A_e) else nan),
                meanB=(float(B_e.net50.mean()) if len(B_e) else nan),
                winA=(float((A_e.net50 > 0).mean()) if len(A_e) else nan),
                winB=(float((B_e.net50 > 0).mean()) if len(B_e) else nan),
                cls=cls)

cuts = [(str(y), ev[ev.yr == y]) for y in range(2021, 2027)] + [
    ("2021-23", ev[ev.yr <= 2023]), ("2024-26", ev[ev.yr >= 2024]),
    ("2021-25", ev[ev.yr <= 2025]), ("full", ev)]

store = {}
for lab, e in cuts:
    n = len(e); c = offset_stats(e); store[lab] = c
    rest = float(e.loc[e.rb >= 2, "net50"].sum())
    print(f"OFF1465 {lab} band_n={n} class={c['cls']} "
          f"A_lt010:obs{c['obsA']},net50_sum{c['A']:+.4f},net50_mean{c['meanA']:+.4f},win05{c['winA']:.4f},contrib{c['A']/n:+.4f} "
          f"B_010_020:obs{c['obsB']},net50_sum{c['B']:+.4f},net50_mean{c['meanB']:+.4f},win05{c['winB']:.4f},contrib{c['B']/n:+.4f} "
          f"lt020_net{c['net']:+.4f} lt020_contrib{c['net']/n:+.4f} gross_abs{c['gross']:.4f} "
          f"offset_amount{c['offset']:.4f} offset_contrib{c['offset']/n:.4f} "
          f"offset_ratio{c['offset_ratio']:.4f} retention{c['retention']:.4f} "
          f"A_share_gross{c['A_share_gross']:.4f} B_share_gross{c['B_share_gross']:.4f} "
          f"A_share_net{c['A_share_net']:+.4f} B_share_net{c['B_share_net']:+.4f} "
          f"abs_ratio_A_over_B{c['abs_ratio']:.4f} "
          f"rest_ge020_net50_sum{rest:+.4f} total_net50_sum{float(e.net50.sum()):+.4f} "
          f"check_AplusB_minus_lt020{c['A']+c['B']-c['net']:+.4f} "
          f"check_lt020plusRest_minus_total{c['net']+rest-float(e.net50.sum()):+.4f}")

# yearly composition shares of full-period gross / offset
full = store["full"]
for y in range(2021, 2027):
    c = store[str(y)]
    print(f"SHARE1465 {y} gross_share_of_full_gross{(c['gross']/full['gross'] if full['gross'] else float('nan')):.4f} "
          f"offset_share_of_full_offset{(c['offset']/full['offset'] if full['offset'] else float('nan')):.4f} "
          f"net_share_of_full_net{(c['net']/full['net'] if full['net'] else float('nan')):+.4f} "
          f"A_share_of_full_A{(c['A']/full['A'] if full['A'] else float('nan')):+.4f} "
          f"B_share_of_full_B{(c['B']/full['B'] if full['B'] else float('nan')):+.4f}")

# cumulative through each year-end (offset on cumulative A/B)
for y in range(2021, 2027):
    e = ev[ev.yr <= y]; c = offset_stats(e)
    print(f"CUM1465 thru{y} band_n={len(e)} class={c['cls']} obsA{c['obsA']} obsB{c['obsB']} "
          f"A_cum{c['A']:+.4f} B_cum{c['B']:+.4f} lt020_net_cum{c['net']:+.4f} "
          f"gross_abs_cum{c['gross']:.4f} offset_cum{c['offset']:.4f} "
          f"offset_ratio_cum{c['offset_ratio']:.4f} retention_cum{c['retention']:.4f}")

yrs = list(range(2021, 2027))
seq = "/".join(f"{y}:{store[str(y)]['cls']},A{store[str(y)]['A']:+.4f}(obs{store[str(y)]['obsA']}),"
               f"B{store[str(y)]['B']:+.4f}(obs{store[str(y)]['obsB']}),net{store[str(y)]['net']:+.4f},"
               f"offset{store[str(y)]['offset']:.4f},ratio{store[str(y)]['offset_ratio']:.4f}"
               for y in yrs)
cls_counts = {}
for y in yrs: cls_counts[store[str(y)]['cls']] = cls_counts.get(store[str(y)]['cls'], 0) + 1
print(f"TRAJ1465 seq={seq} class_counts={cls_counts} "
      f"sum_yearly_offset{sum(store[str(y)]['offset'] for y in yrs):.4f} "
      f"sum_yearly_gross{sum(store[str(y)]['gross'] for y in yrs):.4f} "
      f"full_offset{full['offset']:.4f} full_gross{full['gross']:.4f} "
      f"years_offset_pos={sum(1 for y in yrs if store[str(y)]['offset'] > 0)} "
      f"years_both_obs_pos={sum(1 for y in yrs if store[str(y)]['obsA'] > 0 and store[str(y)]['obsB'] > 0)}")

# xcheck vs 1460 (rounded 4dp reference)
for lab, (ra, rb_, rnet) in REF1460.items():
    c = store[lab]
    print(f"XCHECK1465vs1460 {lab} dA{c['A']-ra:+.4f} dB{c['B']-rb_:+.4f} dNet{c['net']-rnet:+.4f}")

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1465 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
s2["rb"] = rp_bin(s2.rp60.values)
for y, g in ev.groupby("yr"):
    print(f"YEAR1465 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())} S2_finite={int((s2.yr==y).sum() - s2.loc[s2.yr==y,'op'].isna().sum())}")

print("TRIALS1465 lt020_two_bins(A=<0.10,B=[0.10,0.20)) x cuts(2021..2026 "
      "yearly + 2021-23/2024-26/2021-25/full) offset cells; bins/lt020 "
      "reused from 1435/1455/1460, not searched; offset_amount/ratio/"
      "retention/share_gross/share_net/abs_ratio/class same cells; "
      "yearly shares of full gross/offset/net/A/B 6 rows; cumulative "
      "thru-year-end 6 rows; trajectory 1; xcheck vs 1460 10 cuts; "
      "new_strategy_parameters=0; no filter")
print("NOTE1465 descriptive only; A/B/net50_sum identical to 1460 by "
      "construction (XCHECK rows, 4dp rounding); offset_amount="
      "|A|+|B|-|A+B| is bin-level netting only, not event-level gross "
      "pos/neg inside a bin; obs=0 sum 0 is absence (A_absent/"
      "both_absent), creates no offset and is not a zero return; "
      "share_net outside [0,1] iff offset>0, unstable when net near "
      "zero, composition scale only; A has obs only in 2026 (n=2 full "
      "period) so yearly offset can only occur where both bins present; "
      "events by entry day, rp60 on LU day; Dec-2026 partial to 12-11; "
      "2026-12-09..11 isST placeholder unverified; event layer has no "
      "portfolio terminal/MDD; registry only, no filter derived.")
