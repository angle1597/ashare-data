#!/usr/bin/env python3
"""1460 W4 narrow-band rp60 low-bin negative-diff vs net-return contribution
registry by year: the two low bins (<0.10 and [0.10,0.20), both with negative
observed-minus-expected counts in 1455) -- yearly count gap contrasted with
that bin's net (0.5% cost) return contribution composition.
Descriptive only, no filter, no new parameters, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified), exactly as 1455. Window 2021-01-04..2026-12-11.
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
Bins are the fixed partitions declared in 1435, reused 1440/1445/1450/1455,
not searched. Expected count = band_n(cut) * same-cut S2 pool share of bin
(finite open-ratio denominator, independence benchmark as in 1450/1455);
diff = observed - expected; diff_per100 = 100*diff/band_n.
Contribution definitions (declared here, arithmetic decomposition only):
 net50_sum = sum of event net returns (gross-0.005) in the bin-cut cell,
   i.e. return-points at 1 unit per event;
 contrib_to_mean = net50_sum / band_n(cut): the cell's additive contribution
   to the cut's event mean (cells partition the mean exactly);
 share_abs_contrib = |net50_sum| / sum over the 5 bins |bin net50_sum|
   within the cut (composition scale; denominator computed over all 5 bins
   but only low bins + lt020/rest/total are reported);
 share_of_total_sum = net50_sum / total net50_sum of cut (unstable when the
   total is near zero or negative; printed with that warning, not ranked);
 year_share_of_bin_full = bin-year net50_sum / bin full-period net50_sum,
   and gap_year_share = bin-year diff / sum of the 6 yearly diffs of bin
   (yearly composition of the bin's own total; sign flips possible);
 implied_missing_contrib = (-diff) * bin net50_mean when obs>0, else nan:
   purely arithmetic 'gap count valued at the observed bin mean', NOT a
   realizable counterfactual (missing events do not exist; obs=0 years
   have no bin mean). No filter is derived from any of these."""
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

print(f"TOTAL1460 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f} "
      f"net05_sum={ev.net50.sum():+.4f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1460 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1455) ----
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
print(f"POOL1460 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

RP_LAB = ["<0.10", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.40)", "[0.40,0.50]"]
def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)
s2["rb"] = rp_bin(s2.rp60.values)
fin = s2.dropna(subset=["op"]).copy()

# full-period bin sums (denominator for year_share_of_bin_full)
full_bin_sum = {r: float(ev.loc[ev.rb == r, "net50"].sum()) for r in range(5)}
full_bin_n = {r: int((ev.rb == r).sum()) for r in range(5)}
print("FULLBIN1460 " + " ".join(
    f"rp60{RP_LAB[r]}:n{full_bin_n[r]},net50_sum{full_bin_sum[r]:+.4f},"
    f"net50_mean{(full_bin_sum[r]/full_bin_n[r] if full_bin_n[r] else float('nan')):+.4f}"
    for r in (0, 1)) +
    f" lt020:n{full_bin_n[0]+full_bin_n[1]},net50_sum{full_bin_sum[0]+full_bin_sum[1]:+.4f} "
    f"rest_ge020:n{len(ev)-full_bin_n[0]-full_bin_n[1]},"
    f"net50_sum{ev.net50.sum()-full_bin_sum[0]-full_bin_sum[1]:+.4f} "
    f"total:n{len(ev)},net50_sum{ev.net50.sum():+.4f}")

# yearly diffs first (for gap_year_share denominators), same formula as 1455
yearly = {}   # (bin, year) -> dict
def cell_stats(e_sub, band_n, exp_c, total_sum, abs_denom):
    obs = len(e_sub); diff = obs - exp_c
    s = float(e_sub.net50.sum()) if obs else 0.0
    mean = float(e_sub.net50.mean()) if obs else float('nan')
    med = float(e_sub.net50.median()) if obs else float('nan')
    win = float((e_sub.net50 > 0).mean()) if obs else float('nan')
    implied = (-diff) * mean if obs else float('nan')
    return dict(obs=obs, exp=exp_c, diff=diff, diff_per100=100*diff/band_n,
                net50_sum=s, net50_mean=mean, net50_median=med, win05=win,
                contrib_to_mean=s/band_n,
                share_abs_contrib=(abs(s)/abs_denom if abs_denom else float('nan')),
                share_of_total_sum=(s/total_sum if total_sum != 0 else float('nan')),
                implied_missing_contrib=implied,
                implied_missing_per_bandn=(implied/band_n if obs else float('nan')))

def fmt_cell(name, c, extra=""):
    return (f"{name}:obs{c['obs']},exp{c['exp']:.2f},diff{c['diff']:+.2f},"
            f"diff_per100{c['diff_per100']:+.2f},net50_sum{c['net50_sum']:+.4f},"
            f"net50_mean{c['net50_mean']:+.4f},net50_median{c['net50_median']:+.4f},"
            f"win05{c['win05']:.4f},contrib_to_mean{c['contrib_to_mean']:+.4f},"
            f"share_abs_contrib{c['share_abs_contrib']:.4f},"
            f"share_of_total_sum{c['share_of_total_sum']:+.4f},"
            f"implied_missing_contrib{c['implied_missing_contrib']:+.4f},"
            f"implied_missing_per_bandn{c['implied_missing_per_bandn']:+.4f}{extra}")

cuts = [(str(y), ev[ev.yr == y], fin[fin.yr == y]) for y in range(2021, 2027)] + [
    ("2021-23", ev[ev.yr <= 2023], fin[fin.yr <= 2023]),
    ("2024-26", ev[ev.yr >= 2024], fin[fin.yr >= 2024]),
    ("2021-25", ev[ev.yr <= 2025], fin[fin.yr <= 2025]),
    ("full", ev, fin)]

# precompute yearly diff sums per low bin for gap_year_share
gap_year_sum = {0: 0.0, 1: 0.0}
for lab, e, pool in cuts[:6]:
    n, pn = len(e), len(pool)
    for r in (0, 1):
        gap_year_sum[r] += (e.rb == r).sum() - n * (pool.rb == r).sum() / pn

store = {}
for lab, e, pool in cuts:
    n, pn = len(e), len(pool)
    pc = np.array([(pool.rb == r).sum() for r in range(5)], float)
    exp_r = n * pc / pn
    bin_sums = [float(e.loc[e.rb == r, "net50"].sum()) for r in range(5)]
    abs_denom = sum(abs(x) for x in bin_sums)
    total_sum = float(e.net50.sum())
    cells = {}
    for r in (0, 1):
        cells[r] = cell_stats(e[e.rb == r], n, exp_r[r], total_sum, abs_denom)
    cells["lt020"] = cell_stats(e[e.rb <= 1], n, exp_r[0] + exp_r[1], total_sum, abs_denom)
    cells["rest"] = cell_stats(e[e.rb >= 2], n, exp_r[2:].sum(), total_sum, abs_denom)
    store[lab] = cells
    extra = {0: "", 1: ""}
    if lab.isdigit():
        for r in (0, 1):
            ys = cells[r]["net50_sum"] / full_bin_sum[r] if full_bin_sum[r] != 0 else float('nan')
            gs = cells[r]["diff"] / gap_year_sum[r] if gap_year_sum[r] != 0 else float('nan')
            extra[r] = f",year_share_of_bin_full_sum{ys:+.4f},gap_year_share{gs:+.4f}"
            yearly[(r, int(lab))] = cells[r]
    print(f"LOW1460 {lab} band_n={n} pool_finite_n={pn} total_net50_sum{total_sum:+.4f} "
          f"abs_contrib_denom{abs_denom:.4f} " +
          fmt_cell(f"rp60{RP_LAB[0]}", cells[0], extra[0]) + " " +
          fmt_cell(f"rp60{RP_LAB[1]}", cells[1], extra[1]) + " " +
          fmt_cell("lt020", cells["lt020"]) + " " +
          fmt_cell("rest_ge020", cells["rest"]) +
          f" check_contrib_sum{cells['lt020']['contrib_to_mean']+cells['rest']['contrib_to_mean']:+.4f}"
          f" mean05{e.net50.mean():+.4f} check_diff_sum{cells['lt020']['diff']+cells['rest']['diff']:+.2f}")

# ---- trajectories: gap sign vs contribution sign, yearly composition ----
for r in (0, 1):
    yrs = list(range(2021, 2027))
    diffs = np.array([yearly[(r, y)]["diff"] for y in yrs])
    sums = np.array([yearly[(r, y)]["net50_sum"] for y in yrs])
    contribs = np.array([yearly[(r, y)]["contrib_to_mean"] for y in yrs])
    obs = np.array([yearly[(r, y)]["obs"] for y in yrs])
    def corr(x, z):
        if np.std(x) == 0 or np.std(z) == 0: return float('nan')
        return float(np.corrcoef(x, z)[0, 1])
    seq = "/".join(f"{y}:diff{yearly[(r,y)]['diff']:+.2f},sum{yearly[(r,y)]['net50_sum']:+.4f},"
                   f"contrib{yearly[(r,y)]['contrib_to_mean']:+.4f},obs{yearly[(r,y)]['obs']}"
                   for y in yrs)
    print(f"TRAJ1460 rp60{RP_LAB[r]} seq={seq} sum_yearly_diff{diffs.sum():+.2f} "
          f"sum_yearly_net50{sums.sum():+.4f} years_diff_neg={int((diffs<0).sum())} "
          f"years_diff_zero={int((diffs==0).sum())} years_obs_zero={int((obs==0).sum())} "
          f"years_sum_pos={int((sums>0).sum())} years_sum_neg={int((sums<0).sum())} "
          f"years_sum_zero={int((sums==0).sum())} "
          f"corr_diff_vs_contrib6y{corr(diffs, contribs):+.4f} "
          f"corr_absdiff_vs_abssum6y{corr(np.abs(diffs), np.abs(sums)):+.4f} "
          f"max_abs_sum_year={yrs[int(np.argmax(np.abs(sums)))]} "
          f"max_abs_diff_year={yrs[int(np.argmax(np.abs(diffs)))]}")
for name in ("lt020", "rest"):
    yrs = list(range(2021, 2027))
    diffs = np.array([store[str(y)][name]["diff"] for y in yrs])
    sums = np.array([store[str(y)][name]["net50_sum"] for y in yrs])
    seq = "/".join(f"{y}:diff{store[str(y)][name]['diff']:+.2f},sum{store[str(y)][name]['net50_sum']:+.4f},"
                   f"contrib{store[str(y)][name]['contrib_to_mean']:+.4f},obs{store[str(y)][name]['obs']}"
                   for y in yrs)
    print(f"TRAJ1460 {name} seq={seq} sum_yearly_diff{diffs.sum():+.2f} "
          f"sum_yearly_net50{sums.sum():+.4f} years_diff_neg={int((diffs<0).sum())} "
          f"years_sum_pos={int((sums>0).sum())} years_sum_neg={int((sums<0).sum())}")

# xcheck diffs vs 1455 (low bins, full + yearly lt020)
print("XCHECK1460 full " + " ".join(
    f"rp60{RP_LAB[r]}:obs{store['full'][r]['obs']},exp{store['full'][r]['exp']:.2f},"
    f"diff{store['full'][r]['diff']:+.2f}" for r in (0, 1)) +
    f" lt020:obs{store['full']['lt020']['obs']},exp{store['full']['lt020']['exp']:.2f},"
    f"diff{store['full']['lt020']['diff']:+.2f}")

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1460 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1460 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())} S2_finite={int((fin.yr==y).sum())}")

print("TRIALS1460 low_bins(<0.10,[0.10,0.20)) x cuts(2021..2026 yearly + "
      "2021-23/2024-26/2021-25/full) gap-vs-contribution cells; bins reused "
      "from 1435/1440/1445/1450/1455, not searched; lt020/rest_ge020 "
      "complements same cuts (partition identity); contrib_to_mean/"
      "share_abs_contrib/share_of_total_sum/year_share/gap_year_share/"
      "implied_missing same cells; trajectories 2 low bins + 2 aggregates; "
      "corr6y 2 per low bin (n=6 descriptive); xcheck vs 1455 full; "
      "new_strategy_parameters=0; no filter")
print("NOTE1460 descriptive only; expected=band_n x same-cut S2 pool share "
      "(independence benchmark as in 1450/1455), diff=observed-expected; "
      "contrib_to_mean partitions the cut mean exactly (lt020+rest=mean, "
      "check lines); share_of_total_sum unstable when total sum near zero/"
      "negative (e.g. 2026), use share_abs_contrib for composition scale; "
      "implied_missing_contrib=(-diff)x bin mean is arithmetic only, missing "
      "events do not exist, nan when obs=0 (no bin mean); <0.10 bin has obs "
      "only in 2026 (n=2 full period), its yearly sums are 0 by absence, not "
      "by return; events/S2 by entry day, rp60 on LU day; Dec-2026 partial "
      "to 12-11; 2026-12-09..11 isST placeholder unverified; event layer has "
      "no portfolio terminal/MDD; small yearly band_n (esp. 2023 n=12), "
      "registry only, no filter derived.")
