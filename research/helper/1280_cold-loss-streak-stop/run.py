#!/usr/bin/env python3
"""1280 cold-pool v2 loss-streak / drawdown stop-entry rules (paper only, no orders).
Frozen anchor: 62 maskA (main-board 3446 incl delisted, PIT isST excl, price>=3,
listed>=120d, bad60==0; elig-inner r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2),
gate EW>MA20 judged t-1, t close entry lag1, 8 slots hold10 close sell, sealed-LU
excl / LD-suspension defer, pool>free random pick. Engine copied from helper981
run_cold + stop state machine; mode='none' asserted seed0 eq/trades verbatim equal
to helper981 run_cold at all 3 costs (and 30-seed 0.5% median anchor 1.9978).
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount missing,
unverified). Window 2021-01-04..2026-12-11, 30 paired seeds, costs 0.25/0.5/1%.

Pre-fixed stop rules (2 cells only, written before running, no parameter search):
Both judged before entry on day t using information through t-1 close only (PIT);
existing holdings always held to normal expiry; stop blocks new entries only;
stop length counts trading (entry) days regardless of gate; closes/crossings that
occur on a stopped day do not trigger or extend (no retrigger on same episode).
(a) streak5: if a trade closed on t-1 (not a stopped day) and the most recent 5
    closed trades (slot order within a day) all have net return r-cost<0, block
    new entries on t..t+9 (10 trading days).
(b) dd10_20d: sole resumption rule chosen = fixed 20 trading days (the
    'narrow to 5%' alternative is NOT used). If portfolio equity at t-1 close
    first crosses to drawdown <=-10% from running peak (incl. initial 1.0;
    dd[t-1]<=-0.10 and dd[t-2]>-0.10; t-1 not a stopped day), block new entries
    on t..t+19. Same-episode level below -10% does not retrigger; a new trigger
    needs recovery above -10% then a fresh crossing after resumption.
Highest cell is not selected as a new frozen rule. trials=2 cells + hist ~15000.
Offline, local npz only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_stop(p, a, b, cost, seed, mode):
    """helper981 run_cold copy + stop state machine. mode in none/A/B."""
    assert mode in ('none', 'A', 'B')
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []
    closed_net = []          # net returns in close order (slot order within day)
    last_close_day = -10**9
    stop_until = -10**9      # inclusive panel-day index of last blocked entry day
    triggers = []            # (entry_day_t, info_day_t-1)
    stopped_days = []        # entry days t<b actually blocked
    peak = 1.0               # running peak of eq through t-1 (incl initial capital)
    dd_prev = 0.0            # drawdown at t-2 close
    dd_last = 0.0            # drawdown at t-1 close
    for t in range(a, b + 1):
        # --- stop trigger, judged on info through t-1, before today's exits/entries ---
        if mode != 'none' and t > a and t > stop_until:
            fire = False; length = 0
            if mode == 'A':
                length = 10
                fire = (last_close_day == t - 1 and stop_until < t - 1
                        and len(closed_net) >= 5 and all(x < 0 for x in closed_net[-5:]))
            else:  # B
                length = 20
                fire = (dd_last <= -0.10 and dd_prev > -0.10 and stop_until < t - 1)
            if fire:
                stop_until = t + length - 1
                triggers.append((t, t - 1))
        stopped = (t <= stop_until)
        if stopped and t < b:
            stopped_days.append(t)
        # --- exits (verbatim engine) ---
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
                closed_net.append(float(r - cost)); last_close_day = t
        # --- entries (verbatim engine, gated by stop) ---
        if t < b and not stopped and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]; entries.append(t)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
        # update peak/dd state with today's close for tomorrow's trigger
        peak = max(peak, eq[t - a]); dd_prev = dd_last; dd_last = eq[t - a] / peak - 1
    return eq, trades, entries, triggers, stopped_days

def curve_stats(eqs, dates, ret_yrs, ew_w):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    seg = {}; seg10 = {}; seg90 = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        vals = [np.prod(1 + rets[k, m]) for k in range(len(eqs))]
        seg[nm] = float(np.median(vals)); seg10[nm] = float(np.percentile(vals, 10)); seg90[nm] = float(np.percentile(vals, 90))
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts = []; te = []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna(); diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1; roll = {}
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    return seg, seg10, seg90, yrs, float(np.median(ts)), float(np.median(te)), roll

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1280 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    gate_days = sum(1 for t in range(a, b) if p.above[t-1])
    print(f"WINDOW1280 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} entry_days={b-a} gate_open_entry_days={gate_days} main={int(p.main.sum())}")
    print("CONV1280 cold-v2=62 maskA; gate t-1; t close entry; 8slot hold10; stop judged pre-entry on info thru t-1; A=last5 closed net(r-cost)<0 with close on t-1 -> block t..t+9; B=eq dd crossing <=-10% at t-1 -> block t..t+19 (sole resumption=fixed20d, narrow-to-5% NOT used); closes/crossings on stopped days no trigger/extend; holdings held to expiry; stop days count trading days regardless gate")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1280 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")

    modes = [('none', 'anchor'), ('A', 'streak5_stop10'), ('B', 'dd10_stop20')]
    store = {}
    for cost in COSTS:
        for mode, name in modes:
            eqs = []; ntr = []; nent = []; ntrig = []; nstop = []; stop_gate = []; trig_years = []
            for sd in range(30):
                eq, tr, ent, trig, sdays = run_stop(p, a, b, cost, sd, mode)
                if mode == 'none' and sd == 0:
                    eq0, tr0 = run_cold(p, a, b, cost, 0)
                    assert np.array_equal(eq, eq0) and tr == tr0, "none seed0 != helper981 run_cold"
                eqs.append(eq); ntr.append(len(tr)); nent.append(len(ent))
                ntrig.append(len(trig)); nstop.append(len(sdays))
                stop_gate.append(sum(1 for t in sdays if p.above[t-1]))
                trig_years.append([int(p.days[t][:4]) for t, _ in trig])
            eqs = np.array(eqs); store[(cost, mode)] = eqs
            tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
            seg, seg10, seg90, yrs, wt, wte, roll = curve_stats(eqs, dates, ret_yrs, ew_w)
            print(f"CURVE1280 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
                  f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} entries_med={np.median(nent):.1f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
            print(f"STOP1280 {name} cost={cost:.3%} triggers_med={np.median(ntrig):.1f} triggers_p10={np.percentile(ntrig,10):.1f} triggers_p90={np.percentile(ntrig,90):.1f} "
                  f"triggers_min={min(ntrig)} triggers_max={max(ntrig)} stopped_days_med={np.median(nstop):.1f} stopped_days_p10={np.percentile(nstop,10):.1f} stopped_days_p90={np.percentile(nstop,90):.1f} "
                  f"stopped_share_entrydays_med={np.median(nstop)/(b-a):.4f} stopped_gateopen_days_med={np.median(stop_gate):.1f} stopped_share_gateopen_med={np.median(stop_gate)/gate_days:.4f} "
                  + " ".join(f"trigyr{y}_med={np.median([sum(1 for yy in ty if yy==y) for ty in trig_years]):.1f}" for y in range(2021, 2027)))
    # anchor assert
    tm = float(np.median(store[(0.005, 'none')][:, -1]))
    print(f"ANCHOR1280 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} none_seed0_eq_trades_verbatim_vs_helper981=all3costs")
    assert abs(tm - 1.9978) < 5e-5
    # paired diff vs anchor, per cost
    for cost in COSTS:
        anch = store[(cost, 'none')]
        for mode, name in modes[1:]:
            eqs = store[(cost, mode)]
            dterm = eqs[:, -1] - anch[:, -1]; ratio = eqs[:, -1] / anch[:, -1]
            dmdd = np.array([mdd(e) for e in eqs]) - np.array([mdd(e) for e in anch])
            # per-seed weekly log diff t (cell - anchor), median across seeds
            wts = []
            for k in range(30):
                lw = weekly_log(eqs[k], dates); aw = weekly_log(anch[k], dates)
                df = pd.concat([lw, aw], axis=1, join='inner').dropna(); diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
                wts.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))) if diff.std(ddof=1) > 0 else 0.0)
            print(f"PAIR1280 {name} cost={cost:.3%} dterm_med={np.median(dterm):+.4f} dterm_p10={np.percentile(dterm,10):+.4f} dterm_p90={np.percentile(dterm,90):+.4f} "
                  f"ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f} "
                  f"seeds_beat_anchor={int((dterm>0).sum())}/30 dmdd_med={np.median(dmdd):+.4f} dmdd_p10={np.percentile(dmdd,10):+.4f} dmdd_p90={np.percentile(dmdd,90):+.4f} "
                  f"seeds_mdd_shallower={int((dmdd>0).sum())}/30 weekly_paired_diff_t_med={np.median(wts):.2f} weekly_paired_diff_t_p10={np.percentile(wts,10):.2f} weekly_paired_diff_t_p90={np.percentile(wts,90):.2f}")
    # seed0 trigger dates at 0.5% for audit
    for mode, name in modes[1:]:
        _, tr, ent, trig, sdays = run_stop(p, a, b, 0.005, 0, mode)
        print(f"SEED0_1280 {name} cost=0.500% triggers={len(trig)} stopped_days={len(sdays)} entries={len(ent)} closed={len(tr)} "
              f"trigger_entry_days=" + ",".join(p.days[t] for t, _ in trig))
    print("TRIALS1280 trials=2 cells (A streak5-stop10, B dd10-stop20) + anchor; pre-fixed, no search, highest cell not selected/not frozen; hist ~15000 param-set selection bias not removed")
    print("NOTE1280 rng consumption diverges after first blocked entry (paired seed = same initial rng only); same-day close order = slot order (arbitrary); B equity incl unrealized, open-position exit cost not yet deducted (engine convention); 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1280")

if __name__ == "__main__":
    main()
