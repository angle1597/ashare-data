#!/usr/bin/env python3
"""1293 Composition of 1280(a) streak5_stop10 triggers (paper only, no orders).
Descriptive only, no parameter search/selection, no freeze change. Reuses 1280
run_stop engine (helper981 run_cold + stop state machine) and 942 ext panel;
first reproduces anchors: anchor 0.5% term med 1.9978, (a) 2.4721, triggers
med 19.0, stopped 190.0d (asserted). Decomposition at 0.5%, 30 seeds pooled
(triggers across seeds share one history -> not independent; per-seed medians
also printed). Definitions fixed before running:
- Trigger day t = first blocked entry day; info thru t-1; gate for entry day s
  is above[s-1] (EW>MA20 judged s-1). Year = year of t.
- Market state at trigger: EW trailing ret prod(1+mret[t-k..t-1])-1 k=5/10/20;
  EW lvl/MA20-1 at t-1; EW drawdown from running peak thru t-1. Bins:
  ret20 <=-5%,(-5,0],(0,5],>5%; dd >-5%,(-10,-5],<=-10%. Baseline = all entry
  days t in window with same t-1 state. Forward EW stop window =
  prod(1+mret[t..t+9])-1 (close t-1 to t+9); post window mret[t+10..t+19].
- Avoided-return composition, three descriptive layers, none causal:
  (1) candidate-pool forward: each gate-open entry day s, pool=maskA[s-1]&
      traded[s]&~luS[s], fwd10=P[min(s+10,b)]/P[s]-1-cost (exit deferral
      ignored, truncated at b); day-equal mean of pool mean/median/share<0
      for stopped vs non-stopped gate-open seed-days and all gate-open days.
  (2) anchor-path trades whose entry day falls in same-seed (a) stop window
      vs anchor trades entered on non-stopped days (paths diverge after first
      stop, so NOT a counterfactual).
  (3) timing of log(eqA/eqAnchor) increments: return dates inside stop
      windows vs 10d after resumption vs rest, median across seeds.
- Blocked slot-days = free slots after exits on stopped gate-open days.
Offline, local npz only. trials=0 new (descriptive decomposition of 1280(a))."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(10, 25, 50, 75, 90)):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return "/".join(f"{np.percentile(v, p):.4f}" for p in ps) if len(v) else "nan"
def ms(v):  # mean/median/share<0/n
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} share_neg={(v<0).mean():.4f} q10/90={np.percentile(v,10):+.4f}/{np.percentile(v,90):+.4f}"

def run_stop(p, a, b, cost, seed, mode):
    """1280 run_stop verbatim logic + instrumentation (no rng/state change)."""
    assert mode in ('none', 'A')
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []
    closed = []  # (day, net)
    last_close_day = -10**9; stop_until = -10**9
    triggers = []; stopped_days = []; blocked = []  # (day, free_slots, pool_n) stopped gate-open
    peak = 1.0; dd_last = 0.0
    for t in range(a, b + 1):
        if mode == 'A' and t > a and t > stop_until:
            if (last_close_day == t - 1 and stop_until < t - 1
                    and len(closed) >= 5 and all(x[1] < 0 for x in closed[-5:])):
                stop_until = t + 9
                triggers.append(dict(t=t, last5=[x[1] for x in closed[-5:]],
                                     last5_days=[x[0] for x in closed[-5:]],
                                     eq_dd=dd_last, held=sum(1 for h in hold if h >= 0)))
        stopped = (t <= stop_until)
        if stopped and t < b: stopped_days.append(t)
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
                closed.append((t, float(r - cost))); last_close_day = t
        if t < b and stopped and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            held = {h for h in hold if h >= 0}
            blocked.append((t, sum(1 for h in hold if h < 0),
                            sum(1 for i in cand if int(i) not in held)))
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
        peak = max(peak, eq[t - a]); dd_last = eq[t - a] / peak - 1
    return eq, trades, entries, triggers, stopped_days, blocked

def curve_stats(eqs, dates, ret_yrs, ew_w):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1; seg = {}; seg10 = {}; seg90 = {}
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
    for f in p.files: print(f"MANIFEST1293 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    gate_days = sum(1 for t in range(a, b) if p.above[t-1])
    print(f"WINDOW1293 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={b-a} entry_days={b-a} gate_open_entry_days={gate_days} main={int(p.main.sum())}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1293 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    # EW level/MA20/dd on panel index
    lvl = np.cumprod(1 + p.mret); ma20 = pd.Series(lvl).rolling(20).mean().values
    ew_dd = lvl / np.maximum.accumulate(lvl) - 1
    def trail(t, k): return float(np.prod(1 + p.mret[t-k:t]) - 1)      # thru t-1
    def fwd(t, k): return float(np.prod(1 + p.mret[t:t+k]) - 1) if t + k <= b else np.nan

    store = {}; primary = {}
    for cost in COSTS:
        for mode, name in [('none', 'anchor'), ('A', 'streak5_stop10')]:
            eqs = []; ntr = []; nent = []; ntrig = []; nstop = []; stop_gate = []
            runs = []
            for sd in range(30):
                eq, tr, ent, trig, sdays, blocked = run_stop(p, a, b, cost, sd, mode)
                if mode == 'none' and sd == 0:
                    eq0, tr0 = run_cold(p, a, b, cost, 0)
                    assert np.array_equal(eq, eq0) and tr == tr0
                eqs.append(eq); ntr.append(len(tr)); nent.append(len(ent))
                ntrig.append(len(trig)); nstop.append(len(sdays))
                stop_gate.append(sum(1 for t in sdays if p.above[t-1]))
                runs.append((eq, tr, ent, trig, sdays, blocked))
            eqs = np.array(eqs); store[(cost, mode)] = eqs
            if cost == 0.005: primary[mode] = runs
            tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
            seg, seg10, seg90, yrs, wt, wte, roll = curve_stats(eqs, dates, ret_yrs, ew_w)
            print(f"CURVE1293 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
                  f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} ntr_med={np.median(ntr):.1f} entries_med={np.median(nent):.1f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
            print(f"STOP1293 {name} cost={cost:.3%} triggers_med={np.median(ntrig):.1f} triggers_p10={np.percentile(ntrig,10):.1f} triggers_p90={np.percentile(ntrig,90):.1f} "
                  f"triggers_min={min(ntrig)} triggers_max={max(ntrig)} stopped_days_med={np.median(nstop):.1f} stopped_gateopen_days_med={np.median(stop_gate):.1f}")
    anch_med = float(np.median(store[(0.005, 'none')][:, -1]))
    a_med = float(np.median(store[(0.005, 'A')][:, -1]))
    trig_med = float(np.median([len(r[3]) for r in primary['A']]))
    stop_med = float(np.median([len(r[4]) for r in primary['A']]))
    print(f"ANCHOR1293 anchor_term_med_0.5={anch_med:.4f} expected1.9978 diff={anch_med-1.9978:+.4f} "
          f"A_term_med_0.5={a_med:.4f} expected2.4721 diff={a_med-2.4721:+.4f} "
          f"A_triggers_med={trig_med:.1f} expected19.0 A_stopped_med={stop_med:.1f} expected190.0 none_seed0_verbatim_vs_helper981=all3costs")
    assert abs(anch_med - 1.9978) < 5e-5 and abs(a_med - 2.4721) < 5e-5
    assert trig_med == 19.0 and stop_med == 190.0
    # paired A vs anchor 0.5%
    eqA, eqN = store[(0.005, 'A')], store[(0.005, 'none')]
    dterm = eqA[:, -1] - eqN[:, -1]; wts = []
    for k in range(30):
        lw = weekly_log(eqA[k], dates); aw = weekly_log(eqN[k], dates)
        df = pd.concat([lw, aw], axis=1, join='inner').dropna(); diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        wts.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    print(f"PAIR1293 A_vs_anchor cost=0.500% dterm_med={np.median(dterm):+.4f} ratio_med={np.median(eqA[:,-1]/eqN[:,-1]):.4f} "
          f"seeds_beat={int((dterm>0).sum())}/30 weekly_paired_diff_t_med={np.median(wts):.2f}")

    # ---- decomposition, 0.5% ----
    runsA, runsN = primary['A'], primary['none']
    trigs = [(sd, g) for sd in range(30) for g in runsA[sd][3]]
    print(f"TRIG1293 pooled_triggers={len(trigs)} per_seed_med={trig_med:.1f} "
          f"unique_trigger_days={len({g['t'] for _, g in trigs})} seeds_share_one_history_not_independent")
    # year
    for y in range(2021, 2027):
        cnt = [sum(1 for g in runsA[sd][3] if int(p.days[g['t']][:4]) == y) for sd in range(30)]
        pool = sum(cnt); ed = sum(1 for t in range(a, b) if int(p.days[t][:4]) == y)
        gd = sum(1 for t in range(a, b) if int(p.days[t][:4]) == y and p.above[t-1])
        sg_list = [sum(1 for t in runsA[sd][4] if int(p.days[t][:4]) == y and p.above[t-1]) for sd in range(30)]
        sg = sum(sg_list)
        print(f"YEAR1293 {y} pooled_triggers={pool} share={pool/len(trigs):.4f} per_seed_med={np.median(cnt):.1f} "
              f"entry_days={ed} gate_open_days={gd} triggers_per100_entrydays_perseed={np.median(cnt)/ed*100:.2f} "
              f"stopped_gateopen_seeddays={sg} per_seed_med={np.median(sg_list):.1f} per_seed_mean={sg/30:.1f}")
    # gate state
    start_open = [bool(p.above[g['t']-1]) for _, g in trigs]
    per_trig_gate = [sum(1 for s in range(g['t'], g['t']+10) if s < b and p.above[s-1]) for _, g in trigs]
    flips = [sum(1 for s in range(g['t']+1, g['t']+10) if s < b and p.above[s-1] != p.above[s-2]) for _, g in trigs]
    all_stop = [t for sd in range(30) for t in runsA[sd][4]]
    print(f"GATE1293 trigger_start_gateopen={sum(start_open)}/{len(trigs)} share={np.mean(start_open):.4f} "
          f"baseline_gateopen_share_entrydays={gate_days/(b-a):.4f} "
          f"stopped_seeddays={len(all_stop)} stopped_gateopen_seeddays={sum(1 for t in all_stop if p.above[t-1])} "
          f"share={np.mean([bool(p.above[t-1]) for t in all_stop]):.4f} "
          f"per_trigger_gateopen_stopped_days q10/25/50/75/90={q(per_trig_gate)} "
          f"bins0/1-3/4-6/7-10={sum(1 for x in per_trig_gate if x==0)}/{sum(1 for x in per_trig_gate if 1<=x<=3)}/"
          f"{sum(1 for x in per_trig_gate if 4<=x<=6)}/{sum(1 for x in per_trig_gate if x>=7)} "
          f"gate_flips_in_window_med={np.median(flips):.1f} mean={np.mean(flips):.4f}")
    blocked_all = [x for sd in range(30) for x in runsA[sd][5]]
    print(f"BLOCKED1293 stopped_gateopen_seeddays={len(blocked_all)} per_seed_med={np.median([len(runsA[sd][5]) for sd in range(30)]):.1f} per_seed_mean={len(blocked_all)/30:.1f} "
          f"free_slots_day q10/25/50/75/90={q([x[1] for x in blocked_all])} mean={np.mean([x[1] for x in blocked_all]):.4f} "
          f"blocked_slot_days_pooled={sum(x[1] for x in blocked_all)} per_seed_med={np.median([sum(x[1] for x in runsA[sd][5]) for sd in range(30)]):.1f} "
          f"pool_size_day q10/25/50/75/90={q([x[2] for x in blocked_all])} "
          f"days_free0_share={np.mean([x[1]==0 for x in blocked_all]):.4f}")
    # market state: triggers vs all entry days baseline
    def state(t):
        return dict(r5=trail(t, 5), r10=trail(t, 10), r20=trail(t, 20),
                    dist=float(lvl[t-1]/ma20[t-1]-1), dd=float(ew_dd[t-1]))
    ts_ = [state(g['t']) for _, g in trigs]
    base = [state(t) for t in range(a+1, b)]
    for k in ('r5', 'r10', 'r20', 'dist', 'dd'):
        print(f"MKT1293 {k} trigger {ms([s[k] for s in ts_])} | baseline_all_entrydays {ms([s[k] for s in base])}")
    def bins(vals, edges):
        c = np.histogram(vals, bins=[-np.inf]+edges+[np.inf])[0]
        return "/".join(f"{x}({x/len(vals):.4f})" for x in c)
    print(f"MKTBINS1293 r20_bins<=-5/(-5,0]/(0,5]/>5 trigger={bins([s['r20'] for s in ts_],[-0.05,0,0.05])} "
          f"baseline={bins([s['r20'] for s in base],[-0.05,0,0.05])} "
          f"dd_bins<=-10/(-10,-5]/>-5 trigger={bins([s['dd'] for s in ts_],[-0.10,-0.05])} "
          f"baseline={bins([s['dd'] for s in base],[-0.10,-0.05])}")
    # cross: gate x r20 sign; year x gate
    for lab, m in [('gateopen', start_open), ('gateclosed', [not x for x in start_open])]:
        sub = [ts_[i] for i in range(len(ts_)) if m[i]]
        print(f"CROSS1293 {lab} n={len(sub)} share={len(sub)/len(ts_):.4f} r20 {ms([s['r20'] for s in sub])} dd_med={np.median([s['dd'] for s in sub]):+.4f}")
    # preceding streak + portfolio state + forward market
    l5mean = [np.mean(g['last5']) for _, g in trigs]; l5sum = [np.sum(g['last5']) for _, g in trigs]
    l5min = [np.min(g['last5']) for _, g in trigs]
    span = [g['last5_days'][-1]-g['last5_days'][0] for _, g in trigs]
    print(f"STREAK1293 last5_net_mean {ms(l5mean)} last5_net_sum_med={np.median(l5sum):+.4f} q10/90={np.percentile(l5sum,10):+.4f}/{np.percentile(l5sum,90):+.4f} "
          f"worst_of5_med={np.median(l5min):+.4f} close_span_days_med={np.median(span):.1f} q10/90={np.percentile(span,10):.1f}/{np.percentile(span,90):.1f} "
          f"eq_dd_at_trigger {ms([g['eq_dd'] for _, g in trigs])} held_slots_med={np.median([g['held'] for _, g in trigs]):.1f}")
    fw = [fwd(g['t'], 10) for _, g in trigs]; post = [fwd(g['t']+10, 10) for _, g in trigs]
    base_fw = [fwd(t, 10) for t in range(a+1, b-10)]
    print(f"FWD1293 EW_stopwindow10d {ms(fw)} | EW_post10d {ms(post)} | baseline_all_entrydays_fwd10 {ms(base_fw)}")
    print(f"FWDBINS1293 stopwindow_bins<=-5/(-5,0]/(0,5]/>5 {bins([x for x in fw if np.isfinite(x)],[-0.05,0,0.05])}")
    gaps = [g2['t']-g1['t'] for sd in range(30) for g1, g2 in zip(runsA[sd][3][:-1], runsA[sd][3][1:])]
    print(f"GAP1293 inter_trigger_gap_days q10/25/50/75/90={q(gaps)} min={min(gaps)}")

    # (1) candidate-pool forward
    pool = {}
    for s in range(a, b):
        if not p.above[s-1]: continue
        cand = np.where(p.maskA[s-1] & p.traded[s] & ~p.luS[s])[0]
        if len(cand) == 0: continue
        r = p.P[min(s+10, b), cand] / p.P[s, cand] - 1 - 0.005
        pool[s] = (float(r.mean()), float(np.median(r)), float((r < 0).mean()), len(cand))
    def pool_agg(days, lab):
        rows = [pool[s] for s in days if s in pool]
        print(f"POOL1293 {lab} seeddays_with_pool={len(rows)} seeddays_no_pool_excluded={len(days)-len(rows)} poolmean_dayeq {ms([r[0] for r in rows])} "
              f"poolmedian_dayeq_mean={np.mean([r[1] for r in rows]):+.4f} share_neg_dayeq_mean={np.mean([r[2] for r in rows]):.4f} "
              f"pool_n_med={np.median([r[3] for r in rows]):.1f}")
        return rows
    stop_go = [t for sd in range(30) for t in runsA[sd][4] if p.above[t-1]]
    nonstop_go = [t for sd in range(30) for t in range(a, b)
                  if p.above[t-1] and t not in set(runsA[sd][4])]
    pool_agg(stop_go, 'stopped_gateopen')
    pool_agg(nonstop_go, 'nonstopped_gateopen_Aseeddays')
    pool_agg(sorted(pool), 'all_gateopen_unique_days')
    for y in range(2021, 2027):
        pool_agg([t for t in stop_go if int(p.days[t][:4]) == y], f'stopped_gateopen_{y}')
    # unique stopped days (any seed) vs never-stopped gate-open days
    uniq_stop = sorted({t for t in stop_go}); never = [s for s in sorted(pool) if s not in set(uniq_stop)]
    print(f"POOLUNIQ1293 unique_stopped_gateopen_days={len(uniq_stop)}/{len(pool)} never_stopped_gateopen_days={len(never)}")
    pool_agg(uniq_stop, 'unique_stopped_gateopen')
    pool_agg(never, 'never_stopped_gateopen')

    # (2) anchor-path trades in stop windows
    def trade_agg(rows, lab):
        net = [r[3]-0.005 for r in rows]
        perseed = [sum(r[4]*(r[3]-0.005) for r in rows if r[5]==sd) for sd in range(30)]
        print(f"ANCHTR1293 {lab} {ms(net)} sum_entcap_x_net_pooled={sum(r[4]*(r[3]-0.005) for r in rows):+.4f} "
              f"per_seed_sum_entcap_x_net_med={np.median(perseed):+.4f}")
    in_rows, out_rows = [], []
    for sd in range(30):
        ss = set(runsA[sd][4])
        for tr in runsN[sd][1]:
            (in_rows if tr[0] in ss else out_rows).append(tr + (sd,))
    # per-seed counts separately
    print(f"ANCHTR1293 per_seed_inwindow_n_med={np.median([sum(1 for tr in runsN[sd][1] if tr[0] in set(runsA[sd][4])) for sd in range(30)]):.1f} "
          f"anchor_entries_med={np.median([len(runsN[sd][2]) for sd in range(30)]):.1f} A_entries_med={np.median([len(runsA[sd][2]) for sd in range(30)]):.1f}")
    trade_agg(in_rows, 'anchor_trades_entered_in_A_stopwindow')
    trade_agg(out_rows, 'anchor_trades_entered_outside')
    for y in range(2021, 2027):
        trade_agg([r for r in in_rows if int(p.days[r[0]][:4]) == y], f'anchor_inwindow_{y}')
    # gate split of in-window anchor trades (entry gate must be open by construction if entered)
    print(f"ANCHTR1293 inwindow_entry_gateopen_share={np.mean([bool(p.above[r[0]-1]) for r in in_rows]):.4f}")

    # (3) log-ratio accrual timing
    cats = {'stop': [], 'post10': [], 'rest': [], 'total': []}
    yr_cat = {y: [] for y in range(2021, 2027)}
    for sd in range(30):
        d = np.diff(np.log(eqA[sd])) - np.diff(np.log(eqN[sd]))  # return dates a+1..b
        ss = set(runsA[sd][4])
        postset = {t for g in runsA[sd][3] for t in range(g['t']+10, g['t']+20)}
        s_stop = s_post = s_rest = 0.0
        for i, t in enumerate(range(a+1, b+1)):
            if t in ss: s_stop += d[i]
            elif t in postset: s_post += d[i]
            else: s_rest += d[i]
            yr_cat[int(p.days[t][:4])].append(d[i]) if False else None
        cats['stop'].append(s_stop); cats['post10'].append(s_post)
        cats['rest'].append(s_rest); cats['total'].append(d.sum())
    for k in cats:
        v = np.array(cats[k])
        print(f"LOGRATIO1293 {k} med={np.median(v):+.4f} mean={v.mean():+.4f} q10/90={np.percentile(v,10):+.4f}/{np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f}")
    for y in range(2021, 2027):
        vals = []
        for sd in range(30):
            d = np.diff(np.log(eqA[sd])) - np.diff(np.log(eqN[sd]))
            vals.append(sum(d[i] for i, t in enumerate(range(a+1, b+1)) if int(p.days[t][:4]) == y))
        print(f"LOGRATIO1293 year{y} med={np.median(vals):+.4f} mean={np.mean(vals):+.4f} q10/90={np.percentile(vals,10):+.4f}/{np.percentile(vals,90):+.4f}")
    print("TRIALS1293 trials=0 new descriptive decomposition of 1280(a) (1280: 2 pre-fixed cells; 1285 placebo p~0.09-0.10); no search, no selection, no freeze change; hist ~15000 selection bias not removed")
    print("NOTE1293 pooled triggers/seed-days share one 2021-2026 history, not independent samples; pool fwd ignores exit deferral and truncates at b; anchor-in-window is not counterfactual (rng/path diverge); log-ratio timing includes holdings divergence; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash, dividends, slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1293")

if __name__ == "__main__":
    main()
