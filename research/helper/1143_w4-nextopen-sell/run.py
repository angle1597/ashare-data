#!/usr/bin/env python3
"""1143 W4 next-day-open sell, ONE pre-registered grid (trials=1).

T+1-executable version of 1138 (entry-day-close sell, non-executable):
buy at entry-day open, sell at NEXT trading day's open, avoiding the
exit-day intraday segment while keeping the overnight segment.
Frozen from 1133/1138/981: signal (prior-day limit-up, no LU the day
before that, rp60<=0.5, main-board, PIT non-ST, prev close>=3, entry
open/prevclose in [0.960,0.970]), buy at entry-day open, single ticket,
1万 lot fraction f, cap*=1+f*(r-cost), costs 0.25/0.5/1%, 30 seeds,
panel 942 ext to 2026-12-11. ONLY change vs current W4: sell timing
next-day close -> next-day open.
Execution details (declared, mirroring current deferral spirit):
- Suspension (open or close missing/non-positive on exit day) or
  open sealed limit-down (O[x]/Cf[x-1]-1 <= -0.095): defer sell to
  next tradable non-limit-down open, repeat.
- No same-day re-entry on the sell day (sell auction and a new buy
  auction are simultaneous, cash/fill unconfirmed); free_after=exit
  day exactly as frozen engine, so entry selection per seed is
  unchanged unless a deferral difference blocks a later signal.
- Window-end: if deferred exit falls past 2026-12-11, forced mark at
  Cf[b] like the frozen engine's final settlement (counted).
- Marking: holding days marked at Cf; exit day equity = settled cap
  (flat for the rest of that day).
Anchors asserted: current next-close 0.5% term_med=3.4146 and 1138
entry-close hypothetical (non-executable, recomputed for reference
only) 0.5% term_med=4.2042.
Random control: same signal days, random main-board ticket, same
open-buy/next-open-sell with same deferral. Offline, local npz only.
Paper research, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, weekly_log, mdd, stats = h.Panel, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def exit_open_day(p, en, i):
    """First day >en with tradable open not sealed limit-down.
    Returns (x, n_deferred, reasons dict). x may be >=p.T."""
    x = en + 1; nd = 0; susp = 0; ld = 0
    while x < p.T:
        if not np.isfinite(p.O[x, i]) or p.O[x, i] <= 0 or not np.isfinite(p.C[x, i]):
            susp += 1; nd += 1; x += 1; continue
        if p.O[x, i] / p.Cf[x - 1, i] - 1 <= -0.095:
            ld += 1; nd += 1; x += 1; continue
        break
    return x, nd, susp, ld

def run_w4_nextopen(p, a, b, cost, seed, by, rand=False):
    """981 run_w4 with ONLY exit changed to next-day open (deferral above)."""
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b - a + 1); trades = []
    cur = None; free_after = -1
    for t in range(a, b + 1):
        if cur and t >= cur[2]:
            i, en, x, px, f, capb = cur
            sell_px = p.O[x, i] if x <= b else p.Cf[b, i]
            r = sell_px / px - 1; cap *= (1 + f * (r - cost))
            trades.append((en, x, i, float(r), float(capb), float(f), float(px)))
            free_after = x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            if rand:
                pool = np.where(p.main & p.valid[t-1] & ~p.ISST[t-1] & (p.Cf[t-1] >= 3)
                                & np.isfinite(p.O[t]) & (p.O[t] > 0))[0]
                i = int(rng.choice(pool)); x, *_ = exit_open_day(p, t, i)
                if x >= p.T: i = None
            else:
                lst = by[t]; i, op, x_old = lst[int(rng.choice(len(lst)))]
                x, *_ = exit_open_day(p, t, i)
                if x >= p.T: i = None
            if i is not None:
                px = p.O[t, i]; sh = int(10000 // (px * 100)) * 100
                f = sh * px / 10000 if sh > 0 else 0.0
                cur = (i, t, x, px, f, cap)
        eq[t - a] = cap * (1 + cur[4] * (p.Cf[t, cur[0]] / cur[3] - 1)) if cur else cap
    if cur:
        i, en, x, px, f, capb = cur; r = p.Cf[b, i] / px - 1
        trades.append((en, b, i, float(r), float(capb), float(f), float(px)))
        eq[-1] = cap * (1 + f * (r - cost))
    return eq, trades

def run_w4_sameday(p, a, b, cost, seed, by):
    """1138 entry-day-close sell, verbatim, anchor/reference only (NON-EXEC)."""
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b - a + 1); trades = []
    free_after = -1
    for t in range(a, b + 1):
        if t > free_after and t in by and t < b:
            lst = by[t]; i, op, x_old = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]; sh = int(10000 // (px * 100)) * 100
            f = sh * px / 10000 if sh > 0 else 0.0
            r = p.Cf[t, i] / px - 1
            trades.append((t, t, i, float(r), float(cap), float(f), float(px)))
            cap *= (1 + f * (r - cost)); free_after = t
        eq[t - a] = cap
    return eq, trades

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
    print(f"CURVE1143 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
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
    print("CONV1143 T+1-EXECUTABLE: frozen 1133/1138/981 signal+open buy+single ticket+1万 lot-f+"
          "cap*=1+f*(r-cost); ONLY sell moved next-day close -> next-day open O[en+1] (avoid exit-day "
          "intraday, keep overnight); suspension/open-limit-down(<=-9.5% vs prev Cf) defer to next "
          "tradable open; no same-day re-entry on sell day (free_after=exit day, frozen); window-end "
          "deferred exit forced-mark Cf[b]; panel942ext 12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1143 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- event level: next-open vs current next-close vs 1138 entry-close ----
    r_no, r_cur, r_sd, yrs_sig = [], [], [], []
    n_def = n_susp = n_ld = n_past = 0
    for en, i, op, x in sigs:
        xo, nd, susp, ld = exit_open_day(p, en, i)
        n_def += int(nd > 0); n_susp += susp; n_ld += ld; n_past += int(xo > b)
        sell = p.O[xo, i] if xo <= b else p.Cf[b, i]
        r_no.append(sell / p.O[en, i] - 1)
        r_cur.append(p.Cf[x, i] / p.O[en, i] - 1)
        r_sd.append(p.Cf[en, i] / p.O[en, i] - 1)
        yrs_sig.append(int(p.days[en][:4]))
    r_no, r_cur, r_sd, yrs_sig = map(np.array, (r_no, r_cur, r_sd, yrs_sig))
    def ev(tag, m):
        print(f"EVENT1143 {tag} n={int(m.sum())} nextopen mean_simple={r_no[m].mean():.4f} "
              f"med_simple={np.median(r_no[m]):.4f} win={np.mean(r_no[m]>0):.4f} sumlog={np.log1p(r_no[m]).sum():.4f} | "
              f"current_nextclose mean_simple={r_cur[m].mean():.4f} win={np.mean(r_cur[m]>0):.4f} sumlog={np.log1p(r_cur[m]).sum():.4f} | "
              f"entryclose_NONEXEC mean_simple={r_sd[m].mean():.4f} win={np.mean(r_sd[m]>0):.4f} sumlog={np.log1p(r_sd[m]).sum():.4f}")
    ev("all_signals", np.ones(len(sigs), bool))
    for y in range(2021, 2027): ev(f"yr{y}", yrs_sig == y)
    ev("seg21-23", yrs_sig <= 2023); ev("seg24-26", yrs_sig >= 2024)
    print(f"DEFER1143 signals_with_deferral={n_def}/{len(sigs)} suspension_days={n_susp} "
          f"open_limitdown_days={n_ld} exit_past_window={n_past}")

    # ---- curves ----
    store = {}
    for cost in COSTS:
        eqs_cur, eqs_no, eqs_sd, eqs_r = [], [], [], []
        n_cur, n_no = [], []
        for sd in range(30):
            eq, tr = h.run_w4(p, a, b, cost, sd, by)
            eqs_cur.append(eq); n_cur.append(len(tr))
            eq2, tr2 = run_w4_nextopen(p, a, b, cost, sd, by)
            eqs_no.append(eq2); n_no.append(len(tr2))
            eq3, _ = run_w4_sameday(p, a, b, cost, sd, by)
            eqs_sd.append(eq3)
            eqr, _ = run_w4_nextopen(p, a, b, cost, sd, by, rand=True)
            eqs_r.append(eqr)
        store[cost] = (np.array(eqs_cur), np.array(eqs_no), np.array(eqs_sd), np.array(eqs_r))
        for nm, eqs, nn in (("current_nextclose", eqs_cur, n_cur), ("nextopen", eqs_no, n_no),
                            ("entryclose_NONEXEC_ref1138", eqs_sd, None),
                            ("random_nextopen", eqs_r, None)):
            tm, t10, t90 = stats(np.array(eqs)[:, -1])
            print(f"LEG1143 {nm} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f}"
                  + (f" ntr_med={np.median(nn):.0f} ntr_seed0={nn[0]}" if nn else ""))
            curve_stats(f"{nm} cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        ratio = np.array(eqs_no)[:, -1] / np.array(eqs_cur)[:, -1]
        dts = []
        for sd in range(30):
            l1 = weekly_log(eqs_no[sd], dates); l0 = weekly_log(eqs_cur[sd], dates)
            df = pd.concat([l1, l0], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            dts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        print(f"PAIR1143 cost={cost:.3%} nextopen/current term_ratio med={np.median(ratio):.4f} "
              f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} frac_gt1={np.mean(ratio>1):.4f} "
              f"weekly_diff_t_med={np.median(dts):.2f} | extra_trades_med={np.median(np.array(n_no)-np.array(n_cur)):.0f}")

    # executed trade stats 0.5% nextopen
    fs, pooled_r, hold = [], [], []
    for sd in range(30):
        _, tr = run_w4_nextopen(p, a, b, 0.005, sd, by)
        fs += [f for (en, x, i, r, capb, f, px) in tr]
        pooled_r += [r for (en, x, i, r, capb, f, px) in tr]
        hold += [x - en for (en, x, i, r, capb, f, px) in tr]
    fs, pooled_r, hold = map(np.array, (fs, pooled_r, hold))
    print(f"LOT1143 nextopen f mean={fs.mean():.4f} med={np.median(fs):.4f} n_pooled={len(fs)} "
          f"pooled_trade mean_simple={pooled_r.mean():.4f} med_simple={np.median(pooled_r):.4f} "
          f"win={np.mean(pooled_r>0):.4f} hold_days_med={np.median(hold):.0f} hold_gt1={int((hold>1).sum())}")

    got_cur = float(np.median(store[0.005][0][:, -1]))
    got_sd = float(np.median(store[0.005][2][:, -1]))
    assert abs(got_cur - 3.4146) < 5e-5, got_cur
    assert abs(got_sd - 4.2042) < 5e-5, got_sd
    print("ASSERT1143 current term_med 0.25/0.5/1% = "
          + "/".join(f"{np.median(store[c][0][:,-1]):.4f}" for c in COSTS)
          + " expected 0.5%=3.4146 | entryclose_NONEXEC = "
          + "/".join(f"{np.median(store[c][2][:,-1]):.4f}" for c in COSTS)
          + " expected 0.5%=4.2042 (1138) | nextopen = "
          + "/".join(f"{np.median(store[c][1][:,-1]):.4f}" for c in COSTS))
    print("TRIALS1143 trials=1 pre-registered single grid (sell timing only), 0 searched, 0 new "
          "parameters; entryclose leg = 1138 anchor reference only, not a candidate; selection/engine "
          "inherited 945/955 via 981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1143 Dec2026 to 2026-12-11 incomplete, 12-09..11 isST placeholder False unverified; "
          "auction fill at [0.960,0.970] entry open and next-day open sell fill (queue/limit-down "
          "approximation -9.5%) unverified; adjusted O/Cf dividend treatment unverified; delisted "
          "final-crash completeness unverified; slippage beyond fixed cost unverified; rolling windows "
          "are pseudo-OOS (leg selected on full sample), true OOS unverified. Paper research only, no orders.")
    print("DONE1143")

if __name__ == "__main__":
    main()
