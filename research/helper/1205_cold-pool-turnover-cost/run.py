#!/usr/bin/env python3
"""1205 cold-pool (eps-cold actual trades) turnover & impact-cost estimate.
eps-cold = 1132 frozen maskA & PIT epsTTM>0, engine run_cold unchanged
(8 slots, hold10 lag1 close, gate t-1), 30 seeds, panel 942 ext to
2026-12-11 (2026-12-09..11 amount/turnover NaN, isST placeholder False,
unverified). Anchors asserted: epscold terminal median 2.3912/1.9868/
1.3652 at 0.25/0.5/1% roundtrip cost (1132/1153).

Question: are the assumed fixed roundtrip costs (esp. 0.5%=50bp) plausible
given the traded names' liquidity, at hypothetical capital 100k / 1M CNY?
Descriptive only, trials=1, zero new strategy parameters, no search,
paper only, no orders. Capital sizes and impact-model coefficients below
are declared hypotheticals for cost estimation, NOT strategy parameters
and NOT fitted to returns.

Amount: p.AMT (bs_aligned amt, CNY; verified scale: AMT/(close*volume_lots)
median ~100 on 2024-06-03, i.e. volume in lots). Entry/exit-day amount is
same-day realized amount (ex-post denominator; the trade itself is part of
it, and entry is at close so intraday participation path is unverified).
Also reported: prior-20d mean amount (t-20..t-1, PIT) as denominator
sensitivity. No shares-outstanding field in panel -> stock turnover rate
(%) cannot be computed, unverified; "turnover" here = portfolio turnover
(trades/yr, buy+sell notional multiple) + amount distribution.

Participation: per-trade notional = capital/8 (one of 8 slots, equal-slot
convention; slot capital drifts in engine, ignored here, declared) for
capital 100k and 1M CNY; full-position (capital in one name) shown as
sensitivity only (conflicts 8-slot engine, single-stock decision noted).

Impact model (declared assumption, coefficient UNVERIFIED, not estimated
from data): square-root law one-way impact_bp = Y * sigma20_bp *
sqrt(participation), sigma20 = std of daily returns over prior 20 trading
days (PIT, entry: t-20..t-1; exit likewise), Y in {0.5, 1.0} sensitivity
(Almgren-style order of magnitude; true Y for A-share cold names
unverified). Roundtrip impact = entry + exit one-way. Explicit fees/taxes
and bid-ask spread are NOT in this impact number and are unverified here;
compare impact-only vs the 25/50/100bp all-in fixed tiers with that caveat.
Trades with NaN amount (entry/exit in 2026-12-09..11) excluded from amount
stats and counted. Pooled-across-seeds trade stats: seeds share the same
pool/days, trades overlap across seeds, NOT independent samples; per-seed
medians also reported. Offline: local npz + fin parquet only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))
def dist(tag, v, unit=""):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    print(f"{tag} n={len(v)} p5={pct(v,5):.4g} p10={pct(v,10):.4g} p25={pct(v,25):.4g} "
          f"med={med(v):.4g} p75={pct(v,75):.4g} p90={pct(v,90):.4g} p95={pct(v,95):.4g} "
          f"mean={v.mean():.4g} min={v.min():.4g} max={v.max():.4g}{unit}")

CAPS = [100_000.0, 1_000_000.0]      # hypothetical total capital, CNY
YS = [0.5, 1.0]                     # sqrt-law coefficient, UNVERIFIED
BINS = [0, 0.5e8, 1e8, 2e8, 5e8, 10e8, np.inf]  # entry amount, CNY
BINLAB = ["<0.5yi", "0.5-1yi", "1-2yi", "2-5yi", "5-10yi", ">10yi"]

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1205 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1205 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amt_NaN_unverified")
    print("CONV1205 epscold=1132 maskA&PIT_epsTTM>0, 8slot hold10 lag1 close gate t-1, 30 seeds; "
          "amount=p.AMT CNY (vol in lots, ratio~100 checked in-script); participation=notional/entry-day amount, "
          "notional=capital/8 (capital 100k/1M CNY hypothetical) + full-position sensitivity; "
          "impact_bp=Y*sigma20_bp*sqrt(participation) one-way, Y=0.5/1.0 UNVERIFIED declared, "
          "roundtrip=entry+exit; fees/spread excluded unverified; trials=1 descriptive, 0 strategy params")

    # amount scale check (one day, descriptive)
    t0 = p.di["2024-06-03"]; m0 = p.traded[t0] & np.isfinite(p.AMT[t0]) & (p.V[t0] > 0)
    ratio = p.AMT[t0][m0] / (p.Cf[t0][m0] * p.V[t0][m0])
    print(f"AMTSCALE1205 day={p.days[t0]} n={int(m0.sum())} amt_med_cny={med(p.AMT[t0][m0]):.4g} "
          f"amt_over_close_x_vol_lots_med={med(ratio):.2f} (expect ~100 if vol in lots)")
    for d in ("2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"):
        t = p.di[d]
        print(f"AMTNAN1205 day={d} amt_finite={int(np.isfinite(p.AMT[t]).sum())} traded={int(p.traded[t].sum())}")

    # eps PIT panel, verbatim 1153 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    print(f"POOL1205 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={int(mask_orig[sl].sum())} "
          f"eps_pos_cells={int(mask_eps[sl].sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1205 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    # anchors + curves, all cost tiers
    exp_leg = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    p.maskA = mask_eps
    trades_by_seed = None
    for cost in eng.COSTS:
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eqs.append(eq); ntrs.append(len(tr))
            if cost == 0.005:
                if trades_by_seed is None: trades_by_seed = []
                trades_by_seed.append(tr)
        eqs = np.array(eqs); tm, t10, t90 = q(eqs[:, -1])
        assert abs(tm - exp_leg[cost]) < 5e-5, (cost, tm)
        print(f"LEG1205 epscold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"expected={exp_leg[cost]:.4f} mdd_med={med([eng.mdd(e) for e in eqs]):.4f} "
              f"mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_med={med(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} nseeds=30")
        if cost == 0.005:
            eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)
            eps_eqs = eqs
    print("ASSERT1205 epscold anchors 2.3912/1.9868/1.3652 at 0.25/0.5/1% match 4dp (1132/1153)")

    # random-cold control 0.5% (engine rand pool = elig, 1153 convention)
    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1205 randcold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("randcold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    ts = []
    for k in range(30):
        lw = eng.weekly_log(eps_eqs[k], dates); rw = eng.weekly_log(reqs[k], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    print(f"RANDDIFF1205 epscold_vs_randcold paired_seed_weekly_logdiff_t_med={med(ts):.2f} "
          f"p10={pct(ts,10):.2f} p90={pct(ts,90):.2f} nweeks={len(df)}")

    # ---- trade-level liquidity (0.5% trade list; picks/exits cost-invariant) ----
    # prior-20d mean amount & sigma20 (PIT, strictly before day t)
    AMT0 = np.where(np.isfinite(p.AMT), p.AMT, 0.0)
    AMTn = np.isfinite(p.AMT).astype(float)
    csA = np.cumsum(AMT0, 0); cnA = np.cumsum(AMTn, 0)
    amt20 = np.full_like(p.AMT, np.nan)
    amt20[20:] = (csA[19:-1] - np.vstack([np.zeros((1, p.N)), csA[:-21]])) / \
                 np.maximum(cnA[19:-1] - np.vstack([np.zeros((1, p.N)), cnA[:-21]]), 1)
    # sigma20 of daily returns Rc, prior 20 days
    R = p.Rc
    csR = np.cumsum(R, 0); csR2 = np.cumsum(R * R, 0)
    def win20(cs, t):  # sum over [t-20, t-1]
        return cs[t-1] - (cs[t-21] if t >= 21 else 0.0)
    rows = []
    for sd, trs in enumerate(trades_by_seed):
        for (en, x, i, r, entcap) in trs:
            s_en = np.sqrt(max(win20(csR2, en)[i] / 20 - (win20(csR, en)[i] / 20) ** 2, 0.0)) if en >= 21 else np.nan
            s_x = np.sqrt(max(win20(csR2, x)[i] / 20 - (win20(csR, x)[i] / 20) ** 2, 0.0)) if x >= 21 else np.nan
            rows.append(dict(sd=sd, en=en, x=x, i=i, r=r, hold=x-en,
                             amt_en=p.AMT[en, i], amt_x=p.AMT[x, i],
                             amt20_en=amt20[en, i], sig_en=s_en, sig_x=s_x,
                             yr=int(p.days[en][:4])))
    df = pd.DataFrame(rows)
    print(f"TRADES1205 pooled_30seeds={len(df)} per_seed_med={med(df.groupby('sd').size()):.1f} "
          f"unique_entry_day_stock={df.drop_duplicates(['en','i']).shape[0]} "
          f"hold_days_med={med(df.hold):.1f} hold_p90={pct(df.hold,90):.1f} hold_max={df.hold.max()} "
          f"amt_en_nan={int(df.amt_en.isna().sum())} amt_x_nan={int(df.amt_x.isna().sum())} "
          f"amt20_en_nan={int(df.amt20_en.isna().sum())} sig_nan={int(df.sig_en.isna().sum())}")
    dist("AMT1205 entry_day_amount_cny", df.amt_en.values)
    dist("AMT1205 exit_day_amount_cny", df.amt_x.values)
    dist("AMT1205 prior20d_mean_amount_cny", df.amt20_en.values)
    dist("AMT1205 sigma20_entry", df.sig_en.values)
    # per-seed medians (seed-level, less overlap illusion)
    g = df.groupby('sd').amt_en.median()
    print(f"AMT1205 per_seed_median_entry_amount med_of_meds={med(g):.4g} min={g.min():.4g} max={g.max():.4g}")
    for y in range(2021, 2027):
        sub = df[df.yr == y]
        if len(sub):
            print(f"AMTYR1205 yr={y} n_pooled={len(sub)} entry_amt_med={med(sub.amt_en.dropna()):.4g} "
                  f"entry_amt_p10={pct(sub.amt_en.dropna(),10):.4g} trades_per_seed_med={med(sub.groupby('sd').size().reindex(range(30),fill_value=0)):.1f}")

    # portfolio turnover: trades/yr and buy+sell notional multiple (slot=1/8, declared)
    yrs_span = (b - a + 1) / 252.0
    n_per_yr = [len(trs) / yrs_span for trs in trades_by_seed]
    occ = [sum(x - en for (en, x, i, r, c) in trs) / (8 * (b - a + 1)) for trs in trades_by_seed]
    print(f"TURN1205 trades_per_year_med={med(n_per_yr):.1f} min={min(n_per_yr):.1f} max={max(n_per_yr):.1f} "
          f"buy_plus_sell_notional_multiple_per_year_med={med([2*n/8 for n in n_per_yr]):.2f}x_capital "
          f"(slot=1/8 declared, growth/drift ignored) slot_occupancy_med={med(occ):.4f} "
          f"window_years={yrs_span:.2f}")

    # bins by entry amount + participation + impact
    df['bin'] = pd.cut(df.amt_en, BINS, labels=BINLAB, right=False)
    print("BIN1205 cols: bin n share amt_med sigma20_med | per cap(100k,1M slot=cap/8): part_med part_p90 impact1way_bp_med(Y=1) impact1way_bp_p90(Y=1) | full-position 1M part_med")
    for lab in BINLAB:
        sub = df[df.bin == lab]
        if len(sub) == 0:
            print(f"BIN1205 {lab} n=0"); continue
        parts = []
        for cap in CAPS:
            part = (cap / 8) / sub.amt_en
            imp = 1.0 * sub.sig_en * np.sqrt(part) * 1e4
            parts.append(f"cap{int(cap/10000)}wan part_med={med(part):.6f} part_p90={pct(part,90):.6f} "
                         f"imp1way_bp_med_Y1={med(imp.dropna()):.2f} imp1way_bp_p90_Y1={pct(imp.dropna(),90):.2f}")
        print(f"BIN1205 {lab} n={len(sub)} share={len(sub)/df.amt_en.notna().sum():.4f} "
              f"amt_med={med(sub.amt_en):.4g} sigma20_med={med(sub.sig_en.dropna()):.4f} "
              + " | ".join(parts) + f" | fullpos1M part_med={med(1e6/sub.amt_en):.6f}")

    # overall participation / roundtrip impact per capital & Y
    for cap in CAPS:
        for frac, lab in ((1/8, "slot1/8"), (1.0, "fullpos")):
            notional = cap * frac
            part_en = notional / df.amt_en
            part_x = notional / df.amt_x
            print(f"PART1205 cap={int(cap)} {lab} notional={notional:.0f} entry_part_med={med(part_en.dropna()):.6f} "
                  f"entry_part_p90={pct(part_en.dropna(),90):.6f} entry_part_p99={pct(part_en.dropna(),99):.6f} "
                  f"share_part_gt1pct={float((part_en>0.01).mean()):.4f} share_part_gt5pct={float((part_en>0.05).mean()):.4f} "
                  f"share_part_gt10pct={float((part_en>0.10).mean()):.4f}")
            for Y in YS:
                imp_en = Y * df.sig_en * np.sqrt(part_en) * 1e4
                imp_x = Y * df.sig_x * np.sqrt(part_x) * 1e4
                rt = (imp_en + imp_x).dropna()
                print(f"IMPACT1205 cap={int(cap)} {lab} Y={Y} oneway_entry_bp_med={med(imp_en.dropna()):.2f} "
                      f"oneway_entry_bp_p90={pct(imp_en.dropna(),90):.2f} roundtrip_bp_med={med(rt):.2f} "
                      f"roundtrip_bp_p10={pct(rt,10):.2f} roundtrip_bp_p90={pct(rt,90):.2f} "
                      f"roundtrip_bp_mean={rt.mean():.2f} share_rt_gt25bp={float((rt>25).mean()):.4f} "
                      f"share_rt_gt50bp={float((rt>50).mean()):.4f} share_rt_gt100bp={float((rt>100).mean()):.4f} n_rt={len(rt)}")
    # denominator sensitivity: prior-20d amount instead of entry-day
    for cap in CAPS:
        part20 = (cap / 8) / df.amt20_en
        imp20 = 1.0 * df.sig_en * np.sqrt(part20) * 1e4
        print(f"PART20_1205 cap={int(cap)} slot1/8 part_vs_amt20_med={med(part20.dropna()):.6f} "
              f"part_vs_amt20_p90={pct(part20.dropna(),90):.6f} imp1way_bp_med_Y1={med(imp20.dropna()):.2f} "
              f"imp1way_bp_p90_Y1={pct(imp20.dropna(),90):.2f}")
    # capacity: capital (slot convention) where median/p10-amount participation hits 1/5/10%
    amt_med = med(df.amt_en.dropna()); amt_p10 = pct(df.amt_en.dropna(), 10)
    for tgt in (0.01, 0.05, 0.10):
        print(f"CAPACITY1205 target_part={tgt:.0%} capital_at_median_amount={tgt*amt_med*8:.4g} "
              f"capital_at_p10_amount={tgt*amt_p10*8:.4g} (slot=capital/8)")
    # implied terminal if roundtrip impact (Y=1, slot) replaced fixed 50bp: rough per-trade drag diff
    for cap in CAPS:
        part_en = (cap / 8) / df.amt_en; part_x = (cap / 8) / df.amt_x
        rt_bp = (df.sig_en * np.sqrt(part_en) + df.sig_x * np.sqrt(part_x)) * 1e4
        per_seed_drag = []
        tmp = df.assign(rt=rt_bp)
        for sd, sub in tmp.groupby('sd'):
            # each trade drag on 1/8 slot: log approx sum (rt_bp-50)/1e4/8, fees excluded
            per_seed_drag.append(float(((sub.rt.dropna() - 50) / 1e4 / 8).sum()))
        print(f"DRAG1205 cap={int(cap)} slot1/8 Y=1 extra_log_drag_vs_50bp_fixed_med={med(per_seed_drag):.4f} "
              f"min={min(per_seed_drag):.4f} max={max(per_seed_drag):.4f} (impact-only vs all-in 50bp, fees/spread excluded, rough)")

    print("TRIALS1205 trials=1; descriptive liquidity/impact estimate on epscold actual trades only, "
          "0 strategy parameters, 0 search; capital 100k/1M and Y=0.5/1.0 are declared hypotheticals, not fitted")
    print("NOTE1205 impact coefficient Y unverified (no execution data; sqrt-law order-of-magnitude only); "
          "entry at close vs intraday participation path unverified; entry-day amount includes own trade and "
          "same-day news volume (amt20 sensitivity reported); fees/taxes/spread excluded from impact, unverified; "
          "slot notional fixed capital/8 ignores engine slot-capital drift/growth; pooled seeds overlap, not independent; "
          "stock turnover rate (%) unverified (no shares outstanding in panel); 2026-12-09..11 amount NaN trades excluded+counted, "
          "isST placeholder unverified; eps filter/legs in-sample pseudo-OOS, true OOS unverified; delisted final-crash, "
          "dividend adjustment unverified; 8-slot conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1205")

if __name__ == "__main__":
    main()
