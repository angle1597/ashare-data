#!/usr/bin/env python3
"""1450 W4 narrow-band low-position enrichment ratio by year registry:
rp60 5-bin enrichment (band share / same-year S2 pool share, bins reused
from 1435/1440/1445) per year 2021..2026 plus declared aggregates
rp60<0.20 / rp60>=0.40, contrasted with the 1445 pool composition.
Also registers, descriptively, observed vs independence-expected band
counts per bin-year and per-bin enrichment range across years.
Descriptive only, no filter, no new parameters, no return-by-bin, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified). Window 2021-01-04..2026-12-11. Definitions identical
to 1430/1435/1440/1445:
 S2 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      & no LU[en-2] & finite rp60[en-1]<=0.5 (= engine candidate pool)
 band event = S2 & open ratio O[en]/Cf[en-1] in [0.96,0.97], buy open,
      sell next close (limit-down/suspension deferral, engine rule)
 rp60 = p.rp60[en-1] (limit-up day), assigned to entry-day year.
Bins are the fixed descriptive partitions declared in 1435 and reused in
1440/1445, not searched; aggregates are sums of those bins, declared here.
Pool shares use finite open-ratio denominator as in 1440/1445.
Enrichment undefined (nan) when pool bin count is 0."""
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

print(f"TOTAL1450 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1450 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1435/1440/1445) ----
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
print(f"POOL1450 S2_total={len(s2)} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)} "
      f"band_minus_events={int(s2.band.sum())-len(ev)}")

RP_LAB = ["<0.10", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.40)", "[0.40,0.50]"]
def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
ev["rb"] = rp_bin(ev.rp60.values)
s2["rb"] = rp_bin(s2.rp60.values)
fin = s2.dropna(subset=["op"]).copy()  # 1440/1445 joint-table denominator

def enrich(ec, n, pc, pn):
    if pc == 0 or n == 0 or pn == 0: return float('nan')
    return (ec / n) / (pc / pn)

# ---- per-cut 5-bin enrichment + observed vs independence-expected ----
yearly_enrich = {r: [] for r in range(5)}   # (year, enrich) for defined years
yearly_agg = {"lt020": [], "ge040": []}
def enrich_line(lab, e, pool, is_year=False):
    n = len(e); pn = len(pool)
    ec = np.array([(e.rb == r).sum() for r in range(5)], float)
    pc = np.array([(pool.rb == r).sum() for r in range(5)], float)
    cells = []
    for r in range(5):
        en_r = enrich(ec[r], n, pc[r], pn)
        exp_r = n * pc[r] / pn if pn else float('nan')
        cells.append(f"rp60{RP_LAB[r]}:band{int(ec[r])}({ec[r]/n:.4f}),pool{int(pc[r])}({pc[r]/pn:.4f}),"
                     f"enrich{en_r:.4f},exp{exp_r:.2f},obs_minus_exp{ec[r]-exp_r:+.2f}")
        if is_year and np.isfinite(en_r):
            yearly_enrich[r].append((int(lab), en_r))
    # declared aggregates
    agg = []
    for name, sel in (("lt020", [0, 1]), ("ge040", [4])):
        e_a = ec[sel].sum(); p_a = pc[sel].sum()
        en_a = enrich(e_a, n, p_a, pn); exp_a = n * p_a / pn
        agg.append(f"{name}:band{int(e_a)}({e_a/n:.4f}),pool{int(p_a)}({p_a/pn:.4f}),"
                   f"enrich{en_a:.4f},exp{exp_a:.2f},obs_minus_exp{e_a-exp_a:+.2f}")
        if is_year and np.isfinite(en_a):
            yearly_agg[name].append((int(lab), en_a))
    print(f"ENRICH1450 {lab} band_n={n} pool_finite_n={pn} " + " ".join(cells) + " " + " ".join(agg))

for y in range(2021, 2027):
    enrich_line(str(y), ev[ev.yr == y], fin[fin.yr == y], is_year=True)
enrich_line("2021-23", ev[ev.yr <= 2023], fin[fin.yr <= 2023])
enrich_line("2024-26", ev[ev.yr >= 2024], fin[fin.yr >= 2024])
enrich_line("2021-25", ev[ev.yr <= 2025], fin[fin.yr <= 2025])
enrich_line("full", ev, fin)

# ---- per-bin enrichment trajectory summary across the 6 years ----
for r in range(5):
    vals = yearly_enrich[r]
    arr = np.array([v for _, v in vals], float)
    seq = "/".join(f"{y}:{v:.4f}" for y, v in vals)
    print(f"BINTRAJ1450 rp60{RP_LAB[r]} defined_years={len(vals)} seq={seq} "
          f"min={arr.min():.4f} median={np.median(arr):.4f} max={arr.max():.4f} "
          f"years_gt1={int((arr>1).sum())} years_lt1={int((arr<1).sum())} "
          f"years_eq0={int((arr==0).sum())}")
for name in ("lt020", "ge040"):
    vals = yearly_agg[name]; arr = np.array([v for _, v in vals], float)
    seq = "/".join(f"{y}:{v:.4f}" for y, v in vals)
    print(f"AGGTRAJ1450 {name} defined_years={len(vals)} seq={seq} "
          f"min={arr.min():.4f} median={np.median(arr):.4f} max={arr.max():.4f} "
          f"years_gt1={int((arr>1).sum())} years_lt1={int((arr<1).sum())}")

# ---- cross-check vs 1445 BANDYEAR (band counts + pool shares + enrich) ----
for lab, e, pool in (("2026", ev[ev.yr == 2026], fin[fin.yr == 2026]),
                     ("2021-25", ev[ev.yr <= 2025], fin[fin.yr <= 2025]),
                     ("full", ev, fin)):
    n = len(e); pn = len(pool)
    ec = np.array([(e.rb == r).sum() for r in range(5)], float)
    pc = np.array([(pool.rb == r).sum() for r in range(5)], float)
    print(f"XCHECK1450 {lab} band_n={n} pool_finite_n={pn} " + " ".join(
        f"rp60{RP_LAB[r]}={int(ec[r])}({ec[r]/n:.4f}ofband,pool{pc[r]/pn:.4f},"
        f"enrich{enrich(ec[r],n,pc[r],pn):.4f})" for r in range(5)))

# year-to-year enrichment changes of the two declared aggregates (descriptive)
prev = None
for y in range(2021, 2027):
    e = ev[ev.yr == y]; pool = fin[fin.yr == y]; n = len(e); pn = len(pool)
    lo = enrich((e.rp60 < 0.20).sum(), n, (pool.rp60 < 0.20).sum(), pn)
    hi = enrich((e.rp60 >= 0.40).sum(), n, (pool.rp60 >= 0.40).sum(), pn)
    d = "" if prev is None else f" d_lt020_enrich={lo-prev[0]:+.4f} d_ge040_enrich={hi-prev[1]:+.4f}"
    print(f"YOY1450 {y} band_n={n} lt020_enrich={lo:.4f} ge040_enrich={hi:.4f}{d}")
    prev = (lo, hi)

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1450 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1450 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())} S2_finite={int((fin.yr==y).sum())}")

print("TRIALS1450 enrichment 5 bins x cuts(2021..2026 yearly + 2021-23/2024-26/"
      "2021-25/full); bins reused from 1435/1440/1445, not searched; declared "
      "aggregates lt020/ge040 enrichment same cuts; obs-vs-expected same cells; "
      "per-bin trajectory summaries 5 + aggregates 2; yoy aggregate enrichment "
      "changes 5; returns_by_bin=0; new_strategy_parameters=0; no filter")
print("NOTE1450 descriptive only; enrichment=band share/pool share, >1 over-"
      "represented vs same-year S2 pool, <1 under-represented; undefined (nan) "
      "when pool bin empty (2023 <0.10); events and S2 by entry day (LU day = "
      "prior trading day, rp60 measured on LU day); pool shares use finite "
      "open-ratio denominator as in 1440/1445; Dec-2026 partial to 12-11; "
      "2026-12-09..11 isST placeholder unverified; event layer has no portfolio "
      "terminal/MDD; small yearly band_n (esp. 2023) enrichment noisy, registry only.")
