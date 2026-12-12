#!/usr/bin/env python3
"""1204 bear/bull regime split. Regime proxy: local panel has NO HS300 index
series, so main-board equal-weight index (eng Panel mret cumprod, full panel
history for MA warmup) is used as PROXY; true HS300 unverified. Return day t
labelled by prior close: proxy level[t-1] vs MA60/MA120[t-1] (no lookahead).
Definitions: MA60 bull/bear, MA120 bull/bear, combined both-above=bull /
both-below=bear / mixed. Candidates frozen: epscold (1132 maskA&PIT epsTTM>0),
panic, eps two-leg 1/2 monthly rebalance net tau*c (1137), W4 (981 engine),
main-board EW benchmark. Descriptive split only, trials=1, 0 new parameters
(MA60/120 as tasked, not searched), paper only, no orders.
Regime factor = prod of daily simple returns on regime days (median 30 seeds,
panic deterministic); annualized = factor^(252/ndays)-1; regime MDD = MDD of
curve compounding only regime days in chronological order (discontinuous,
not a tradable sub-curve). Anchors asserted 4dp: epscold 2.3912/1.9868/1.3652,
eps-two 2.5198/2.1780/1.6293, panic 0.5% 2.2082. Panel 942 ext to 2026-12-11
(12-09..11 isST placeholder False unverified). Window 2021-01-04..2026-12-11.
Requires pyarrow (PYTHONPATH=/tmp/pylibs auto-added). Offline."""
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

def combine_k(leg_rets, dates, rebal_cost):
    """1137 verbatim."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def regime_stats(eqs, mask):
    """eqs (S,T) window curves; mask over return days (T-1)."""
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    r = rets[:, mask]; n = int(mask.sum())
    fac = np.prod(1 + r, axis=1)
    ann = fac ** (252.0 / n) - 1 if n else np.full(len(eqs), np.nan)
    mdds = []
    for k in range(len(eqs)):
        curve = np.concatenate([[1.0], np.cumprod(1 + r[k])])
        mdds.append(eng.mdd(curve))
    dmean = r.mean(axis=1); dstd = r.std(axis=1, ddof=1)
    sharpe = np.where(dstd > 0, dmean / np.maximum(dstd, 1e-12) * np.sqrt(252), np.nan)
    win = (r > 0).mean(axis=1); flat = (np.abs(r) < 1e-12).mean(axis=1)
    return dict(n=n, fac=fac, ann=ann, mdd=np.array(mdds), dmean=dmean,
                dvol=dstd * np.sqrt(252), sharpe=sharpe, win=win, flat=flat)

def print_regime(tag, name, eqs, masks):
    for rname, mask in masks.items():
        s = regime_stats(eqs, mask)
        fm, f10, f90 = q(s['fac']); am, a10, a90 = q(s['ann']); dm, d10, d90 = q(s['mdd'])
        print(f"REGIME1204 {tag} {name} {rname} ndays={s['n']} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} "
              f"ann_med={am:.4f} ann_p10={a10:.4f} ann_p90={a90:.4f} regime_mdd_med={dm:.4f} regime_mdd_p10={d10:.4f} regime_mdd_p90={d90:.4f} "
              f"daily_mean_med={med(s['dmean']):.6f} ann_vol_med={med(s['dvol']):.4f} sharpe_med={med(s['sharpe']):.4f} "
              f"win_day_med={med(s['win']):.4f} flat_day_med={med(s['flat']):.4f} logpts_med={med(np.log(s['fac'])):.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1204 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1204 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1204 PROXY regime: no HS300 series in local panel, main-board EW index "
          "(Panel.mret cumprod over full panel history) as proxy, true HS300 unverified; "
          "return day t labelled by t-1 close level vs MA60/MA120[t-1] (no lookahead); "
          "defs MA60 bull/bear, MA120 bull/bear, combined both-above/both-below/mixed; "
          "candidates frozen epscold/panic/eps-two(1/2 monthly net tau*c)/W4/EW; "
          "regime fac=prod daily rets on regime days, ann=fac^(252/ndays)-1, "
          "regime MDD on regime-days-only compounded curve (discontinuous); "
          "30 seeds panic deterministic; trials=1 descriptive, 0 search")

    # --- proxy index + regimes (full panel history for MA warmup) ---
    lvl = np.cumprod(1 + p.mret)
    ma60 = pd.Series(lvl).rolling(60).mean().values
    ma120 = pd.Series(lvl).rolling(120).mean().values
    # return day index t in [a+1, b]; label from t-1
    lab = np.arange(a, b)  # t-1 values; panel starts 2020-09-28 so MA120
    # warmup covers early window: those days labelled warmup, not forced.
    valid60 = np.isfinite(ma60[lab]); valid120 = np.isfinite(ma120[lab])
    above60 = valid60 & (lvl[lab] > ma60[lab])
    above120 = valid120 & (lvl[lab] > ma120[lab])
    both_valid = valid60 & valid120
    masks = {
        "MA60_bull": above60, "MA60_bear": valid60 & ~above60,
        "MA60_warmup": ~valid60,
        "MA120_bull": above120, "MA120_bear": valid120 & ~above120,
        "MA120_warmup": ~valid120,
        "COMB_bull_both_above": both_valid & above60 & above120,
        "COMB_bear_both_below": both_valid & (~above60) & (~above120),
        "COMB_mixed": both_valid & (above60 ^ above120),
        "COMB_warmup": ~both_valid,
    }
    print(f"WARMUP1204 ma60_valid_days={int(valid60.sum())} ma120_valid_days={int(valid120.sum())} "
          f"warmup_return_days={int((~both_valid).sum())} "
          f"first_ma120_label_day={ret_dates[int(np.argmax(valid120))] if valid120.any() else 'none'}")
    nret = b - a
    for k, m in masks.items():
        yrs = {y: int(m[ret_yrs == y].sum()) for y in range(2021, 2027)}
        print(f"DAYS1204 {k} ndays={int(m.sum())}/{nret} share={m.mean():.4f} by_year=" +
              "/".join(f"{y}:{yrs[y]}" for y in yrs))
    # regime spells (combined)
    comb = np.where(masks["COMB_warmup"], "warmup",
                    np.where(masks["COMB_bull_both_above"], "bull",
                             np.where(masks["COMB_bear_both_below"], "bear", "mixed")))
    spells = []
    start = 0
    for i in range(1, len(comb) + 1):
        if i == len(comb) or comb[i] != comb[start]:
            spells.append((comb[start], ret_dates[start], ret_dates[i-1], i - start))
            start = i
    for sname, d0, d1, ln in spells:
        print(f"SPELL1204 {sname} {d0}..{d1} ndays={ln}")
    print(f"SPELLS1204 n={len(spells)} bull={sum(s[0]=='bull' for s in spells)} "
          f"bear={sum(s[0]=='bear' for s in spells)} mixed={sum(s[0]=='mixed' for s in spells)}")
    print(f"PROXY1204 lvl_at_window_start={lvl[a]:.4f} lvl_end={lvl[b]:.4f} "
          f"ma60_end={ma60[b]:.4f} ma120_end={ma120[b]:.4f} last_label={comb[-1]} "
          f"panel_start={p.days[0]} ma120_first_valid={p.days[int(np.argmax(np.isfinite(ma120)))]}")

    # --- eps PIT mask (1137 verbatim construction) ---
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
    print(f"EPS1204 fin_codes_matched={matched}/{fin['code'].nunique()} "
          f"maskA_cells_window={int(mask_orig[a:b+1].sum())} eps_cells_window={int(mask_eps[a:b+1].sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1204 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    by = eng.w4_events(p, a, b)
    print(f"W4EVENTS1204 signal_days={len(by)} signals={sum(len(v) for v in by.values())}")
    exp_epscold = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    exp_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    store = {}
    for cost in eng.COSTS:
        legs = {}; ntr0 = {}
        for leg in ("epscold", "panic", "w4"):
            p.maskA = mask_eps if leg == "epscold" else mask_orig
            seeds = range(30) if leg != "panic" else [0]
            eqs = []
            for sd in seeds:
                if leg == "epscold":
                    eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4":
                    eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else:
                    eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0:
                    ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = q(legs[leg][:, -1])
            dm, d10, d90 = q([eng.mdd(e) for e in legs[leg]])
            print(f"LEG1204 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        p.maskA = mask_orig
        assert abs(med(legs["epscold"][:, -1]) - exp_epscold[cost]) < 5e-5
        if cost == 0.005:
            assert abs(legs["panic"][0, -1] - 2.2082) < 5e-5
        two = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["epscold"][sd][1:]/legs["epscold"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, tn = combine_k(lr, dates, cost)
            two.append(eq); turns_all += tn
        two = np.array(two)
        assert abs(med(two[:, -1]) - exp_two[cost]) < 5e-5
        tm, t10, t90 = q(two[:, -1]); dm, d10, d90 = q([eng.mdd(e) for e in two])
        print(f"COMBO1204 eps-two cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected={exp_two[cost]:.4f}")
        store[cost] = (legs, two)
    print("ASSERT1204 epscold 2.3912/1.9868/1.3652, eps-two 2.5198/2.1780/1.6293, "
          "panic 0.5% 2.2082: all match 4dp")

    # --- regime splits: main 0.5% all defs; other costs combined def only ---
    cands05 = {}
    legs, two = store[0.005]
    cands05["epscold"] = legs["epscold"]
    cands05["panic"] = np.repeat(legs["panic"], 30, axis=0)
    cands05["eps-two"] = two
    cands05["w4"] = legs["w4"]
    cands05["EW"] = ew[None, :]
    for name, eqs in cands05.items():
        print_regime("cost=0.500%", name, eqs, masks)
    comb_masks = {k: v for k, v in masks.items() if k.startswith("COMB")}
    for cost in (0.0025, 0.01):
        legs_c, two_c = store[cost]
        cc = {"epscold": legs_c["epscold"],
              "panic": np.repeat(legs_c["panic"], 30, axis=0),
              "eps-two": two_c, "w4": legs_c["w4"]}
        for name, eqs in cc.items():
            print_regime(f"cost={cost:.3%}", name, eqs, comb_masks)

    # log-point shares bull/bear/mixed (combined, 0.5%) + bull-bear ann gap
    for name, eqs in cands05.items():
        logs = {}
        for rname in comb_masks:
            logs[rname] = np.log(regime_stats(eqs, comb_masks[rname])['fac'])
        tot = sum(logs.values())
        assert np.max(np.abs(tot - np.log(eqs[:, -1]))) < 1e-9, name
        ann_b = regime_stats(eqs, comb_masks["COMB_bull_both_above"])['ann']
        ann_r = regime_stats(eqs, comb_masks["COMB_bear_both_below"])['ann']
        print(f"SHARE1204 {name} cost=0.500% logshare_bull_med={med(logs['COMB_bull_both_above']/tot):.4f} "
              f"logshare_bear_med={med(logs['COMB_bear_both_below']/tot):.4f} "
              f"logshare_mixed_med={med(logs['COMB_mixed']/tot):.4f} "
              f"logshare_warmup_med={med(logs['COMB_warmup']/tot):.4f} "
              f"total_log_med={med(tot):.4f} ann_bull_minus_bear_med={med(ann_b-ann_r):.4f} "
              f"seeds_bear_fac_gt1={int((regime_stats(eqs, comb_masks['COMB_bear_both_below'])['fac']>1).sum())}/{len(eqs)} "
              f"seeds_bull_fac_gt1={int((regime_stats(eqs, comb_masks['COMB_bull_both_above'])['fac']>1).sum())}/{len(eqs)}")

    # yearly regime day mix + candidate yearly factors (0.5%) for P2 table
    for name in ("epscold", "panic", "eps-two", "w4"):
        eqs = cands05[name]
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        parts = []
        for y in range(2021, 2027):
            m = ret_yrs == y
            parts.append(f"yr{y}={med(np.prod(1+rets[:, m], axis=1)):.4f}")
        seg = [med(np.prod(1+rets[:, ret_yrs <= 2023], axis=1)),
               med(np.prod(1+rets[:, ret_yrs >= 2024], axis=1))]
        print(f"YEAR1204 {name} cost=0.500% seg21_23={seg[0]:.4f} seg24_26={seg[1]:.4f} " + " ".join(parts))
        eng.summarize(f"{name} cost=0.500%", eqs, dates, ret_yrs, ew_w)

    # random control: eps-two rand legs (1134 pools, no eps mask) 0.5%
    p.maskA = mask_orig
    reqs_legs = {}
    eqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    reqs_legs["cold"] = np.array(eqs); eqs = []
    for sd in range(30):
        eq, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    reqs_legs["panic"] = np.array(eqs)
    req = []; rturns = []
    for sd in range(30):
        lr = np.array([reqs_legs["cold"][sd][1:]/reqs_legs["cold"][sd][:-1]-1,
                       reqs_legs["panic"][sd][1:]/reqs_legs["panic"][sd][:-1]-1])
        eq, tn = combine_k(lr, dates, 0.005); req.append(eq); rturns += tn
    req = np.array(req)
    assert abs(med(req[:, -1]) - 1.1660) < 5e-5, med(req[:, -1])
    print(f"RAND1204 rand-two cost=0.500% term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
          f"p90={pct(req[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in req]):.4f} anchor1134=1.1660")
    print_regime("cost=0.500%", "rand-two", req, comb_masks)
    eng.summarize("rand-two cost=0.500%", req, dates, ret_yrs, ew_w)

    print("TRIALS1204 trials=1; descriptive regime split only (MA60/120 as tasked, proxy EW index), "
          "0 new parameters, 0 search, no rule/filter change; legs frozen 1132/1137/981, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1204 regime is PROXY main-board EW, not HS300 (true HS300 unverified, no index series in panel); "
          "EW candidate vs EW-defined regime is partly mechanical (bull days are up days by construction, "
          "lagged 1 day only); regime fac/ann/MDD are accounting slices of one curve, not tradable "
          "regime-switching returns (positions held across regime flips, cash/flat days included); "
          "annualized extrapolates regime-day rate to 252d, not a calendar-year return; "
          "legs selected knowing 2021-2026 outcomes: in-sample/pseudo-OOS, true OOS unverified; "
          "2026 incomplete to 2026-12-11, 2021 from 2021-01-04; fin PIT pubDate<=signal (intraday timing unverified); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness, "
          "dividend adjustment, slippage beyond fixed cost, W4 auction-band fill, rebalance tau*c convention "
          "all unverified; two sleeves/W4 single-ticket conflict single-stock decision, research only. Paper only, no orders.")
    print("DONE1204")

if __name__ == "__main__":
    main()
