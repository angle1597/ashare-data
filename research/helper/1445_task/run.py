#!/usr/bin/env python3
"""1445 W4 narrow-band event rp60 composition by year registry: the 255
band events' rp60 5-bin (same as 1435/1440) composition per year
2021..2026, contrasted with the 1440 two-way table (S2 pool rp60 shares
and within-bin band rate per year, enrichment = band share / pool share).
Descriptive only, no filter, no new parameters, no return-by-bin search,
paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified). Window 2021-01-04..2026-12-11. Definitions identical
to 1430/1435/1440:
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
Bins are the fixed descriptive partitions declared in 1435 and reused in
1440, not searched; aggregates rp60<0.20 / rp60>=0.40 are sums of those
bins, declared here. No returns computed by bin."""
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

print(f"TOTAL1445 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1445 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1435/1440) ----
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
print(f"POOL1445 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

RP_LAB = ["<0.10", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.40)", "[0.40,0.50]"]
def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)
s2["rb"] = rp_bin(s2.rp60.values)
fin = s2.dropna(subset=["op"]).copy()  # 1440 joint-table denominator

# ---- per-year band-event rp60 composition + pool contrast (1440 bins) ----
def comp_line(lab, e, pool):
    n = len(e); pn = len(pool)
    ec = np.array([(e.rb == r).sum() for r in range(5)])
    pc = np.array([(pool.rb == r).sum() for r in range(5)])
    cells = " ".join(f"rp60{RP_LAB[r]}={ec[r]}({ec[r]/n:.4f}ofband,"
                     f"pool{pc[r]/pn:.4f},enrich{(ec[r]/n)/(pc[r]/pn):.4f},"
                     f"bandrate{ec[r]/pc[r]:.4f})" for r in range(5))
    print(f"BANDYEAR1445 {lab} band_n={n} pool_finite_n={pn} {cells} "
          f"rp_lt020={ec[:2].sum()}({ec[:2].sum()/n:.4f}) "
          f"rp_ge040={ec[4]}({ec[4]/n:.4f}) "
          f"rp60_mean={e.rp60.mean():.4f} rp60_median={e.rp60.median():.4f} "
          f"rp60_p25={e.rp60.quantile(0.25):.4f} rp60_p75={e.rp60.quantile(0.75):.4f} "
          f"pool_rp60_median={pool.rp60.median():.4f} "
          f"pool_rp_lt020_share={(pool.rp60<0.20).mean():.4f} "
          f"pool_rp_ge040_share={(pool.rp60>=0.40).mean():.4f}")

for y in range(2021, 2027):
    comp_line(str(y), ev[ev.yr == y], fin[fin.yr == y])
comp_line("2021-23", ev[ev.yr <= 2023], fin[fin.yr <= 2023])
comp_line("2024-26", ev[ev.yr >= 2024], fin[fin.yr >= 2024])
comp_line("2021-25", ev[ev.yr <= 2025], fin[fin.yr <= 2025])
comp_line("full", ev, fin)

# ---- cross-check vs 1440 BANDCOL (2026 band_n=93, 2021-25=162, full=255) ----
for lab, e in (("2026", ev[ev.yr == 2026]), ("2021-25", ev[ev.yr <= 2025]), ("full", ev)):
    ec = np.array([(e.rb == r).sum() for r in range(5)])
    print(f"XCHECK1445 {lab} band_n={len(e)} " + " ".join(
        f"rp60{RP_LAB[r]}={ec[r]}({ec[r]/len(e):.4f}ofband)" for r in range(5)))

# year-to-year share changes of the two declared aggregates (descriptive)
prev = None
for y in range(2021, 2027):
    e = ev[ev.yr == y]
    lo = (e.rp60 < 0.20).mean(); hi = (e.rp60 >= 0.40).mean(); med = e.rp60.median()
    d = "" if prev is None else (f" d_rp_lt020={lo-prev[0]:+.4f} d_rp_ge040={hi-prev[1]:+.4f} "
                                 f"d_median={med-prev[2]:+.4f}")
    print(f"YOY1445 {y} band_n={len(e)} rp_lt020_share={lo:.4f} rp_ge040_share={hi:.4f} "
          f"rp60_median={med:.4f}{d}")
    prev = (lo, hi, med)

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1445 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1445 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())} S2_finite={int((fin.yr==y).sum())}")

print("TRIALS1445 band rp60 composition 5 bins x cuts(2021..2026 yearly + 2021-23/2024-26/"
      "2021-25/full); bins reused from 1435/1440, not searched; pool contrast "
      "(share/enrichment/bandrate) 5 bins x same cuts; declared aggregates "
      "rp_lt020/rp_ge040; yoy share changes 5; returns_by_bin=0; "
      "new_strategy_parameters=0; no filter")
print("NOTE1445 descriptive only; events and S2 by entry day (LU day = prior trading day, "
      "rp60 measured on LU day); pool shares use finite open-ratio denominator as in 1440; "
      "Dec-2026 partial to 12-11; 2026-12-09..11 isST placeholder unverified; "
      "event layer has no portfolio terminal/MDD; small yearly band_n (esp. 2023) "
      "shares are noisy, registry only.")
