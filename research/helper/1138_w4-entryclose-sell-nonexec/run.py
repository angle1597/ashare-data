#!/usr/bin/env python3
"""1138 W4 entry-day-close sell, ONE pre-registered grid (trials=1).

*** NON-EXECUTABLE DIAGNOSTIC ONLY ***
A-share T+1: shares bought on entry day cannot be sold that same day.
Selling at entry-day close is therefore NOT executable under current rules,
cannot pass any gate, and is not a paper-tradable strategy. Numbers are
computed only to quantify the 1133 finding (overnight segment negative):
how much of W4 is the entry-day intraday segment alone.

Frozen from 1133/981: signal (prior-day limit-up, no LU prior day before
that, rp60<=0.5, main-board, PIT non-ST, prev close>=3, entry open/prevclose
in [0.960,0.970]), buy at entry-day open, single ticket, 1万 lot fraction f,
cap*=1+f*(r-cost), costs 0.25/0.5/1%, 30 seeds, panel 942 ext to 2026-12-11.
ONLY change: sell at entry-day close Cf[en] instead of next-day close
(limit-down/suspension deferral no longer applies -- hypothetical fill at
entry close assumed even if limit-down; counted and reported).
Mechanical consequence: capital freed same day, so next-day signals that
the current version would miss (still holding) can be taken; trade count
rises. A same-trade truncation attribution (freeze current version's
executed picks per seed, truncate each to entry-day close, idle otherwise)
separates 'avoid overnight' from 'extra trades'; it is decomposition only,
not a second candidate. Random control: same signal days, random main-board
ticket, same open-buy/entry-close-sell (also non-executable, control only).
Offline, local npz only. Paper research, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, weekly_log, mdd, stats = h.Panel, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_w4_sameday(p, a, b, cost, seed, by, rand=False):
    """981 run_w4 with ONLY exit changed to entry-day close (x=t).
    Entry/seed/lot/cost logic verbatim; settlement same day at close."""
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b - a + 1); trades = []
    free_after = -1
    for t in range(a, b + 1):
        if t > free_after and t in by and t < b:
            if rand:
                pool = np.where(p.main & p.valid[t-1] & ~p.ISST[t-1] & (p.Cf[t-1] >= 3)
                                & np.isfinite(p.O[t]) & (p.O[t] > 0))[0]
                i = int(rng.choice(pool))
            else:
                lst = by[t]; i, op, x_old = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]; sh = int(10000 // (px * 100)) * 100
            f = sh * px / 10000 if sh > 0 else 0.0
            r = p.Cf[t, i] / px - 1
            trades.append((t, t, i, float(r), float(cap), float(f), float(px)))
            cap *= (1 + f * (r - cost)); free_after = t
        eq[t - a] = cap
    return eq, trades

def trunc_curve(p, a, b, cost, trades_cur):
    """Freeze current version's executed picks; truncate to entry-day close.
    Capital idle on the freed day(s). Decomposition only."""
    cap = 1.0; eq = np.ones(b - a + 1); settle = {}
    for (en, x, i, r_old, capb, f, px) in trades_cur:
        r = p.Cf[en, i] / px - 1
        settle[en] = settle.get(en, 1.0) * (1 + f * (r - cost))
    for t in range(a, b + 1):
        if t in settle: cap *= settle[t]
        eq[t - a] = cap
    return eq

def curve_stats(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
           for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
            for y0 in range(2021, 2025)}
    print(f"CURVE1138 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return tm

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = h.w4_events(p, a, b)
    sigs = [(en, i, op, x) for en in sorted(by) for (i, op, x) in by[en]]
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={len(sigs)}")
    print("CONV1138 NON-EXECUTABLE under A-share T+1 (same-day bought shares cannot be sold same day): "
          "diagnostic only, cannot pass. Frozen 1133/981 signal+open buy+single ticket+1万 lot-f+cap*=1+f*(r-cost); "
          "ONLY sell moved next-day close -> entry-day close Cf[en]; capital freed same day so next-day signals "
          "become takeable (trade count rises, mechanical); hypothetical entry-close fill assumed even if "
          "limit-down/suspended (counted below); panel942ext 12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1138 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- event level: entry-day intraday only vs current total, all signals ----
    r_sd = np.array([p.Cf[en, i] / p.O[en, i] - 1 for en, i, op, x in sigs])
    r_cur = np.array([p.Cf[x, i] / p.O[en, i] - 1 for en, i, op, x in sigs])
    yrs_sig = np.array([int(p.days[en][:4]) for en, i, op, x in sigs])
    ld_en = sum(1 for en, i, op, x in sigs if p.valid[en, i] and p.R[en, i] <= -0.095)
    miss_en = sum(1 for en, i, op, x in sigs if not np.isfinite(p.C[en, i]))
    print(f"EVENT1138 all_signals n={len(sigs)} entry_close_sell mean_simple={r_sd.mean():.4f} med_simple={np.median(r_sd):.4f} "
          f"win={np.mean(r_sd>0):.4f} sumlog={np.log1p(r_sd).sum():.4f} | current_nextclose mean_simple={r_cur.mean():.4f} "
          f"med_simple={np.median(r_cur):.4f} win={np.mean(r_cur>0):.4f} sumlog={np.log1p(r_cur).sum():.4f} "
          f"| entry_day_limitdown={ld_en} entry_close_missing={miss_en}")
    for y in range(2021, 2027):
        m = yrs_sig == y
        if m.sum():
            print(f"EVENT1138 yr{y} n={int(m.sum())} entry_close mean_simple={r_sd[m].mean():.4f} win={np.mean(r_sd[m]>0):.4f} "
                  f"sumlog={np.log1p(r_sd[m]).sum():.4f} | current mean_simple={r_cur[m].mean():.4f} win={np.mean(r_cur[m]>0):.4f} "
                  f"sumlog={np.log1p(r_cur[m]).sum():.4f}")
    for nm, m in (("seg21-23", yrs_sig <= 2023), ("seg24-26", yrs_sig >= 2024)):
        print(f"EVENT1138 {nm} n={int(m.sum())} entry_close mean_simple={r_sd[m].mean():.4f} win={np.mean(r_sd[m]>0):.4f} "
              f"sumlog={np.log1p(r_sd[m]).sum():.4f} | current mean_simple={r_cur[m].mean():.4f} win={np.mean(r_cur[m]>0):.4f} "
              f"sumlog={np.log1p(r_cur[m]).sum():.4f}")

    # ---- curves: current (anchor) vs entry-close (diagnostic) vs truncation vs random ----
    store = {}
    for cost in COSTS:
        eqs_cur, eqs_sd, eqs_tr, eqs_r = [], [], [], []
        n_cur, n_sd = [], []
        for sd in range(30):
            eq, tr = h.run_w4(p, a, b, cost, sd, by)
            eqs_cur.append(eq); n_cur.append(len(tr))
            eqs_tr.append(trunc_curve(p, a, b, cost, tr))
            eq2, tr2 = run_w4_sameday(p, a, b, cost, sd, by)
            eqs_sd.append(eq2); n_sd.append(len(tr2))
            eqr, _ = run_w4_sameday(p, a, b, cost, sd, by, rand=True)
            eqs_r.append(eqr)
        store[cost] = (np.array(eqs_cur), np.array(eqs_sd), np.array(eqs_tr), np.array(eqs_r))
        for nm, eqs, nn in (("current_nextclose", eqs_cur, n_cur), ("entryclose_NONEXEC", eqs_sd, n_sd),
                            ("trunc_sametrades_NONEXEC", eqs_tr, n_cur), ("random_entryclose_NONEXEC", eqs_r, None)):
            tm, t10, t90 = stats(np.array(eqs)[:, -1])
            print(f"LEG1138 {nm} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f}"
                  + (f" ntr_med={np.median(nn):.0f} ntr_seed0={nn[0]}" if nn else ""))
            curve_stats(f"{nm} cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        # paired per-seed ratios + weekly diff t entry-close vs current
        ratio = np.array(eqs_sd)[:, -1] / np.array(eqs_cur)[:, -1]
        ratio_tr = np.array(eqs_tr)[:, -1] / np.array(eqs_cur)[:, -1]
        dts = []
        for sd in range(30):
            l1 = weekly_log(eqs_sd[sd], dates); l0 = weekly_log(eqs_cur[sd], dates)
            df = pd.concat([l1, l0], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            dts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        print(f"PAIR1138 cost={cost:.3%} entryclose/current term_ratio med={np.median(ratio):.4f} "
              f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} frac_gt1={np.mean(ratio>1):.4f} "
              f"weekly_diff_t_med={np.median(dts):.2f} | trunc/current med={np.median(ratio_tr):.4f} "
              f"p10={np.percentile(ratio_tr,10):.4f} p90={np.percentile(ratio_tr,90):.4f} frac_gt1={np.mean(ratio_tr>1):.4f} "
              f"| extra_trades_med={np.median(np.array(n_sd)-np.array(n_cur)):.0f}")

    # executed trade stats 0.5% entry-close
    eqs_sd = store[0.005][1]
    _, tr0 = run_w4_sameday(p, a, b, 0.005, 0, by)
    fs = []
    pooled_r = []
    for sd in range(30):
        _, tr = run_w4_sameday(p, a, b, 0.005, sd, by)
        fs += [f for (en, x, i, r, capb, f, px) in tr]
        pooled_r += [r for (en, x, i, r, capb, f, px) in tr]
    fs = np.array(fs); pooled_r = np.array(pooled_r)
    print(f"LOT1138 entryclose f mean={fs.mean():.4f} med={np.median(fs):.4f} n_pooled={len(fs)} "
          f"pooled_trade mean_simple={pooled_r.mean():.4f} med_simple={np.median(pooled_r):.4f} win={np.mean(pooled_r>0):.4f}")

    got = float(np.median(store[0.005][0][:, -1]))
    assert abs(got - 3.4146) < 5e-5, got
    print("ASSERT1138 current term_med 0.25/0.5/1% = "
          + "/".join(f"{np.median(store[c][0][:,-1]):.4f}" for c in COSTS)
          + " expected 0.5% = 3.4146 (1124/1133 W4 leg) | entryclose_NONEXEC = "
          + "/".join(f"{np.median(store[c][1][:,-1]):.4f}" for c in COSTS))
    print("TRIALS1138 trials=1 pre-registered single grid (sell timing only), 0 searched, 0 new parameters; "
          "truncation = decomposition of same grid, not a candidate; selection/engine inherited 945/955 via 981, "
          "panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1138 NON-EXECUTABLE: A-share T+1 forbids selling same-day purchases same day; entry-close sell "
          "cannot be traded or paper-tracked as a strategy and cannot pass any gate regardless of terminal value. "
          "Dec2026 to 2026-12-11, 12-09..11 isST placeholder False unverified; auction fill at [0.960,0.970] open "
          "unverified; entry-close hypothetical fill (incl. limit-down days counted above) unverified; adjusted "
          "O/Cf dividend treatment unverified; delisted final-crash completeness unverified; slippage beyond fixed "
          "cost unverified. Paper research only, no orders.")
    print("DONE1138")

if __name__ == "__main__":
    main()
