#!/usr/bin/env python3
"""1455 W4 narrow-band enrichment expected-difference by year registry:
rp60 5-bin observed-minus-independence-expected band counts per year
2021..2026, their within-year composition, contrasted with 1450.
Descriptive only, no filter, no new parameters, no return-by-bin, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified). Window 2021-01-04..2026-12-11. Definitions identical
to 1430/1435/1440/1445/1450:
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
Bins are the fixed descriptive partitions declared in 1435 and reused in
1440/1445/1450, not searched; aggregates lt020/ge040 are sums of those
bins, declared in 1450 and reused here. Pool shares use finite open-ratio
denominator as in 1440/1445/1450.
Expected count for a bin-year = band_n(year) * pool share of that bin in
the same year (independence benchmark, as in 1450). diff = observed -
expected. diff_per100 = 100*diff/band_n (=100*(band share-pool share),
declared here only as a scale normalisation because yearly band_n ranges
12..93; not a searched parameter). Within a cut, the five bin diffs sum
to 0 by construction; sum_pos = sum of positive diffs, sum_abs = sum of
|diff| (=2*sum_pos up to rounding), share_abs = |diff|/sum_abs.
Enrichment (1450) is recomputed only for the 1450 contrast / cross-check;
undefined (nan) when pool bin count is 0 (2023 <0.10, diff then 0.00)."""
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

print(f"TOTAL1455 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1455 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1435/1440/1445/1450) ----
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
print(f"POOL1455 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

RP_LAB = ["<0.10", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.40)", "[0.40,0.50]"]
def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)
s2["rb"] = rp_bin(s2.rp60.values)
fin = s2.dropna(subset=["op"]).copy()  # 1440/1445/1450 denominator

def enrich(ec, n, pc, pn):
    if pc == 0 or n == 0 or pn == 0: return float('nan')
    return (ec / n) / (pc / pn)

# ---- per-cut 5-bin observed-expected diff + composition ----
yearly_diff = {r: [] for r in range(5)}      # (year, diff, diff_per100, enrich)
yearly_agg = {"lt020": [], "ge040": []}     # (year, diff, diff_per100)
cut_store = {}
def diff_line(lab, e, pool, is_year=False):
    n = len(e); pn = len(pool)
    ec = np.array([(e.rb == r).sum() for r in range(5)], float)
    pc = np.array([(pool.rb == r).sum() for r in range(5)], float)
    exp_r = n * pc / pn
    diff = ec - exp_r
    sum_abs = np.abs(diff).sum(); sum_pos = diff[diff > 0].sum()
    cells = []
    for r in range(5):
        en_r = enrich(ec[r], n, pc[r], pn)
        cells.append(f"rp60{RP_LAB[r]}:obs{int(ec[r])},exp{exp_r[r]:.2f},"
                     f"diff{diff[r]:+.2f},diff_per100{100*diff[r]/n:+.2f},"
                     f"share_abs{(abs(diff[r])/sum_abs if sum_abs else float('nan')):.4f},"
                     f"enrich1450={en_r:.4f}")
        if is_year:
            yearly_diff[r].append((int(lab), float(diff[r]), float(100*diff[r]/n), float(en_r)))
    agg = []
    for name, sel in (("lt020", [0, 1]), ("ge040", [4])):
        e_a = ec[sel].sum(); exp_a = exp_r[sel].sum(); d_a = e_a - exp_a
        agg.append(f"{name}:obs{int(e_a)},exp{exp_a:.2f},diff{d_a:+.2f},"
                   f"diff_per100{100*d_a/n:+.2f}")
        if is_year:
            yearly_agg[name].append((int(lab), float(d_a), float(100*d_a/n)))
    rmax = int(np.argmax(np.abs(diff)))
    print(f"DIFF1455 {lab} band_n={n} pool_finite_n={pn} " + " ".join(cells) + " " + " ".join(agg) +
          f" sum_diff{diff.sum():+.2f} sum_pos{sum_pos:.2f} sum_abs{sum_abs:.2f} "
          f"sum_abs_per100{100*sum_abs/n:.2f} max_abs_bin=rp60{RP_LAB[rmax]} "
          f"max_abs_diff{diff[rmax]:+.2f} n_pos_bins={int((diff>0).sum())} "
          f"n_neg_bins={int((diff<0).sum())} n_zero_bins={int((diff==0).sum())}")
    cut_store[lab] = (ec.copy(), exp_r.copy(), diff.copy())

for y in range(2021, 2027):
    diff_line(str(y), ev[ev.yr == y], fin[fin.yr == y], is_year=True)
diff_line("2021-23", ev[ev.yr <= 2023], fin[fin.yr <= 2023])
diff_line("2024-26", ev[ev.yr >= 2024], fin[fin.yr >= 2024])
diff_line("2021-25", ev[ev.yr <= 2025], fin[fin.yr <= 2025])
diff_line("full", ev, fin)

# ---- per-bin diff trajectory across the 6 years ----
for r in range(5):
    vals = yearly_diff[r]
    arr = np.array([v[1] for v in vals], float)
    arr100 = np.array([v[2] for v in vals], float)
    seq = "/".join(f"{y}:{d:+.2f}" for y, d, _, _ in vals)
    seq100 = "/".join(f"{y}:{d:+.2f}" for y, _, d, _ in vals)
    print(f"BINDIFF1455 rp60{RP_LAB[r]} seq={seq} sum_yearly_diff{arr.sum():+.2f} "
          f"min{arr.min():+.2f} median{np.median(arr):+.2f} max{arr.max():+.2f} "
          f"years_pos={int((arr>0).sum())} years_neg={int((arr<0).sum())} "
          f"years_zero={int((arr==0).sum())} seq_per100={seq100} "
          f"median_per100{np.median(arr100):+.2f}")
for name in ("lt020", "ge040"):
    vals = yearly_agg[name]
    arr = np.array([v[1] for v in vals], float)
    arr100 = np.array([v[2] for v in vals], float)
    seq = "/".join(f"{y}:{d:+.2f}" for y, d, _ in vals)
    print(f"AGGDIFF1455 {name} seq={seq} sum_yearly_diff{arr.sum():+.2f} "
          f"min{arr.min():+.2f} median{np.median(arr):+.2f} max{arr.max():+.2f} "
          f"years_pos={int((arr>0).sum())} years_neg={int((arr<0).sum())} "
          f"median_per100{np.median(arr100):+.2f}")

# ---- yearly-diff sums vs pooled-cut diffs (1450 contrast: expectation base) ----
# Sum of the six yearly diffs uses each year's own pool share; the full-cut
# diff uses the pooled 2021-26 pool share, so they need not agree. Register
# both and their gap per bin, plus the same for 2021-25 (sum 2021..2025).
for lab, years in (("full", list(range(2021, 2027))), ("2021-25", list(range(2021, 2026))),
                   ("2021-23", [2021, 2022, 2023]), ("2024-26", [2024, 2025, 2026])):
    pooled_diff = cut_store[lab][2]
    cells = []
    for r in range(5):
        sy = sum(d for y, d, _, _ in yearly_diff[r] if y in years)
        cells.append(f"rp60{RP_LAB[r]}:sum_yearly{sy:+.2f},pooled{pooled_diff[r]:+.2f},"
                     f"gap_sum_minus_pooled{sy-pooled_diff[r]:+.2f}")
    print(f"SUMVSPOOL1455 {lab} " + " ".join(cells))

# ---- cross-check vs 1450 ENRICH1450 obs/exp/diff (full + 2026 + 2021-25) ----
for lab in ("2026", "2021-25", "full"):
    ec, exp_r, diff = cut_store[lab]
    print(f"XCHECK1455 {lab} " + " ".join(
        f"rp60{RP_LAB[r]}:obs{int(ec[r])},exp{exp_r[r]:.2f},diff{diff[r]:+.2f}"
        for r in range(5)))

# ---- 1450 contrast: enrichment rank vs |diff| rank within each year ----
for y in range(2021, 2027):
    en = np.array([yearly_diff[r][y-2021][3] for r in range(5)], float)
    df = np.array([yearly_diff[r][y-2021][1] for r in range(5)], float)
    defined = np.isfinite(en)
    r_en_max = int(np.nanargmax(np.where(defined, en, -np.inf)))
    r_en_min = int(np.nanargmin(np.where(defined, en, np.inf)))
    r_abs_max = int(np.argmax(np.abs(df)))
    print(f"CONTRAST1455 {y} max_enrich_bin=rp60{RP_LAB[r_en_max]} enrich{en[r_en_max]:.4f} "
          f"its_diff{df[r_en_max]:+.2f} min_enrich_bin=rp60{RP_LAB[r_en_min]} "
          f"enrich{en[r_en_min]:.4f} its_diff{df[r_en_min]:+.2f} "
          f"max_abs_diff_bin=rp60{RP_LAB[r_abs_max]} diff{df[r_abs_max]:+.2f} "
          f"its_enrich{en[r_abs_max]:.4f} same_max_bin={int(r_en_max==r_abs_max)}")

# year-to-year changes of aggregate diffs (descriptive, raw and per100)
prev = None
for i, y in enumerate(range(2021, 2027)):
    lo = yearly_agg["lt020"][i]; hi = yearly_agg["ge040"][i]
    d = "" if prev is None else (f" d_lt020_diff{lo[1]-prev[0][1]:+.2f} "
                                 f"d_ge040_diff{hi[1]-prev[1][1]:+.2f} "
                                 f"d_lt020_per100{lo[2]-prev[0][2]:+.2f} "
                                 f"d_ge040_per100{hi[2]-prev[1][2]:+.2f}")
    print(f"YOY1455 {y} lt020_diff{lo[1]:+.2f} ge040_diff{hi[1]:+.2f} "
          f"lt020_per100{lo[2]:+.2f} ge040_per100{hi[2]:+.2f}{d}")
    prev = (lo, hi)

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1455 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1455 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())} S2_finite={int((fin.yr==y).sum())}")

print("TRIALS1455 obs_minus_expected_diff 5 bins x cuts(2021..2026 yearly + "
      "2021-23/2024-26/2021-25/full); bins reused from 1435/1440/1445/1450, "
      "not searched; declared aggregates lt020/ge040 diff same cuts; "
      "diff_per100/share_abs/sum_pos/sum_abs composition same cells; "
      "per-bin diff trajectories 5 + aggregates 2; sum-of-yearly vs pooled "
      "diff 4 cuts; xcheck vs 1450 3 cuts; enrich-vs-|diff| contrast 6 years; "
      "yoy aggregate diff changes 5; returns_by_bin=0; "
      "new_strategy_parameters=0; no filter")
print("NOTE1455 descriptive only; expected=band_n x same-cut S2 pool share "
      "(independence benchmark as in 1450), diff=observed-expected, five bin "
      "diffs sum to 0 within each cut by construction; diff_per100 scales by "
      "yearly band_n (12..93) so raw diffs are not comparable across years "
      "without it; sum of yearly diffs (own-year pool base) need not equal "
      "pooled-cut diff (pooled pool base); 2023 <0.10 pool empty, enrich nan, "
      "exp0.00 diff+0.00; events and S2 by entry day (LU day = prior trading "
      "day, rp60 measured on LU day); pool shares use finite open-ratio "
      "denominator as in 1440/1445/1450; Dec-2026 partial to 12-11; "
      "2026-12-09..11 isST placeholder unverified; event layer has no "
      "portfolio terminal/MDD; small yearly band_n (esp. 2023) diffs noisy, "
      "registry only.")
