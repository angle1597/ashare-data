#!/usr/bin/env python3
"""1254 panic 2024-06-07 batch composition (descriptive only).
Premise from 1249: entry 2024-06-07 batch c_exit=-0.0997 = 0.5167 of
entry-year 2024 c_exit=-0.1929. Per-trade trigger(pre)/hold9/exitd three
segments for that batch vs the other 2024 batches (24 trades, 9 cohorts). trials=1, 0 new params, no filter/rule/weight change.
First reproduce anchors (panic 3-cost terminals 2.4369/2.2082/1.8118 and
2024 exitd numbers) and assert, then describe.
Segments/contrib definitions identical to 1244:
  pre=Cf[entry]/Cf[trig]-1 (not held); hold9=Cf[exit-1]/Cf[entry]-1;
  exitd=Cf[exit]/Cf[exit-1]-1; (1+hold9)*(1+exitd)-1=gross; net=gross-cost.
  contrib=entcap*net=entcap*hold9+entcap*(1+hold9)*exitd-entcap*cost
  (initial-equity units, exact, asserted per trade).
Frozen panic rule via ~/workspace/helper981/run.py run_panic; panel
~/workspace/helper942 ext to 2026-12-11 (2026-12-09..11 isST placeholder
False / amount NaN unverified). Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util, csv
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def mean(v): return float(np.mean(np.asarray(v, float)))
def pct(v, q): return float(np.percentile(np.asarray(v, float), q))

def dist(label, rows, key):
    v = np.array([r[key] for r in rows], float)
    w = np.array([r['entcap'] for r in rows], float); wn = w / w.sum()
    print(f"DIST1254 {label} seg={key} n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
          f"wmean_entcap={float(np.sum(wn*v)):.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f} "
          f"pos={int((v>0).sum())}/{len(v)} pos_rate={float((v>0).mean()):.4f} "
          f"neg={int((v<0).sum())}/{len(v)} zero={int((v==0).sum())} "
          f"p10={pct(v,10):.4f} p25={pct(v,25):.4f} p75={pct(v,75):.4f} p90={pct(v,90):.4f} "
          f"min={v.min():.4f} max={v.max():.4f} sum={v.sum():.4f}")

def contrib_line(label, rows, denom=None, denom_name=""):
    ch = sum(r['c_hold'] for r in rows); ce = sum(r['c_exit'] for r in rows)
    cc = sum(r['c_cost'] for r in rows); cn = sum(r['contrib'] for r in rows)
    assert abs(ch + ce + cc - cn) < 1e-9
    absum = abs(ch) + abs(ce) + abs(cc)
    extra = ""
    if denom:
        extra = (f" rel_{denom_name} hold={ch/denom:.4f} exit={ce/denom:.4f} "
                 f"cost={cc/denom:.4f} net={cn/denom:.4f}")
    print(f"CONTRIB1254 {label} n={len(rows)} wins_net={sum(r['net']>0 for r in rows)}/{len(rows)} "
          f"entcap_sum={sum(r['entcap'] for r in rows):.4f} "
          f"c_hold={ch:.4f} c_exit={ce:.4f} c_cost={cc:.4f} c_net={cn:.4f} "
          f"share_of_net hold={ch/cn if cn else float('nan'):.4f} exit={ce/cn if cn else float('nan'):.4f} "
          f"cost={cc/cn if cn else float('nan'):.4f} "
          f"abs_share hold={abs(ch)/absum:.4f} exit={abs(ce)/absum:.4f} cost={abs(cc)/absum:.4f}"
          f"{extra}")
    return ch, ce, cc, cn

def joint(label, rs):
    print(f"JOINT1254 {label} n={len(rs)} hold9pos_exitdpos={sum(r['hold9']>0 and r['exitd']>0 for r in rs)} "
          f"hold9pos_exitdneg={sum(r['hold9']>0 and r['exitd']<0 for r in rs)} "
          f"hold9neg_exitdpos={sum(r['hold9']<0 and r['exitd']>0 for r in rs)} "
          f"hold9neg_exitdneg={sum(r['hold9']<0 and r['exitd']<0 for r in rs)} "
          f"hold9zero={sum(r['hold9']==0 for r in rs)} "
          f"exitd_neg_and_net_neg={sum(r['exitd']<0 and r['net']<0 for r in rs)} "
          f"exitd_pos_and_net_pos={sum(r['exitd']>0 and r['net']>0 for r in rs)} "
          f"corr_hold9_exitd={float(np.corrcoef([r['hold9'] for r in rs],[r['exitd'] for r in rs])[0,1]) if len(rs)>2 else float('nan'):.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1254 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    start26 = max(i for i, d in enumerate(p.days) if d < "2026-01-01")
    print(f"WINDOW1254 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_trigger_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"start2026_base={p.days[start26]} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1254 panic frozen: trigger t-1 nDN>=50 (main-board LD R<=-0.095 & PIT non-ST & valid), "
          "entry close t (trigger+1 trading day) free slots of 3, picks panic_picks(t-1) "
          "r20pct+vrpct ascending filtered traded/R<0.095/not held, planned exit entry+10 close "
          "deferred if invalid/limit-down, gross=Cf[exit]/Cf[entry]-1, net=gross-cost subtracted once; "
          "segments pre=Cf[entry]/Cf[trig]-1 (not held) hold9=Cf[exit-1]/Cf[entry]-1 "
          "exitd=Cf[exit]/Cf[exit-1]-1, (1+hold9)*(1+exitd)-1=gross; contrib initial-equity units "
          "=entcap*net=entcap*hold9+entcap*(1+hold9)*exitd-entcap*cost; yearly/cohort by ENTRY; "
          "2024-06-07 batch singled out ex post from 1249 (0.5167 of 2024 c_exit); trials=1 descriptive 0 new params no filter")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1254 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    # ---- anchor reproduction 1: panic three cost tiers ----
    exp_term = {0.0025: 2.4369, 0.005: 2.2082, 0.01: 1.8118}
    exp_2026 = {0.0025: 0.9571, 0.005: 0.9284, 0.01: 0.8734}
    store = {}
    for cost in eng.COSTS:
        eq, tr, pdays = eng.run_panic(p, a, b, cost, 0)
        assert abs(eq[-1] - exp_term[cost]) < 5e-5, (cost, eq[-1])
        f26 = eq[-1] / eq[start26 - a]
        assert abs(f26 - exp_2026[cost]) < 5e-5, (cost, f26)
        store[cost] = (eq, tr, pdays)
        print(f"LEG1254 panic cost={cost:.3%} term={eq[-1]:.4f} expected1244={exp_term[cost]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} n_entry_cohorts={len(set(t[0] for t in tr))} "
              f"eq_2025-12-31={eq[start26-a]:.4f} factor2026={f26:.4f} expected1244={exp_2026[cost]:.4f} "
              f"log2026={np.log(f26):.4f}")
    print("ASSERT1254 anchors panic term 2.4369/2.2082/1.8118 and 2026 factor 0.9571/0.9284/0.8734 all match 4dp (1244)")
    eq, trades, pdays = store[0.005]
    eq0_26 = float(eq[start26 - a]); f26 = float(eq[-1] / eq0_26)
    eng.summarize("panic cost=0.500%", eq[None, :], dates, ret_yrs, ew_w)

    reqs = []
    for sd in range(30):
        e_r, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); reqs.append(e_r)
    reqs = np.array(reqs)
    eng.summarize("rand-panic cost=0.500%", reqs, dates, ret_yrs, ew_w)
    pan_w = eng.weekly_log(eq, dates); diff_ts = []
    for sd in range(30):
        rw = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([pan_w, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        diff_ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    rand_f26 = reqs[:, -1] / reqs[:, start26 - a]
    print(f"RAND1254 rand-panic cost=0.500% term_med={med(reqs[:,-1]):.4f} "
          f"term_p10={pct(reqs[:,-1],10):.4f} term_p90={pct(reqs[:,-1],90):.4f} "
          f"factor2026_med={med(rand_f26):.4f} factor2026_p10={pct(rand_f26,10):.4f} "
          f"factor2026_p90={pct(rand_f26,90):.4f} "
          f"panic_vs_rand_weekly_diff_t_med={med(diff_ts):.2f} "
          f"panic2026_below_rand_med={int(f26 < med(rand_f26))} "
          f"panic2026_pctile_in_rand={float((rand_f26 < f26).mean()):.4f}")

    # ---- build all closed trades with segments (0.5% cost) ----
    rows = []
    for k, (ent, x, i, r, cap) in enumerate(sorted(trades, key=lambda t: (t[0], t[1])), 1):
        trig = ent - 1
        pre = float(p.Cf[ent, i] / p.Cf[trig, i] - 1)
        hold9 = float(p.Cf[x - 1, i] / p.Cf[ent, i] - 1)
        exitd = float(p.Cf[x, i] / p.Cf[x - 1, i] - 1)
        gross = float(p.Cf[x, i] / p.Cf[ent, i] - 1)
        assert abs(gross - r) < 1e-12
        assert abs((1 + hold9) * (1 + exitd) - 1 - gross) < 1e-12
        net = gross - 0.005
        c_hold = cap * hold9; c_exit = cap * (1 + hold9) * exitd; c_cost = cap * (-0.005)
        assert abs(c_hold + c_exit + c_cost - cap * net) < 1e-12
        rows.append(dict(
            seq=k, idx=int(i), r20_trig=float(p.r20[trig,i]), vr_trig=float(p.vr[trig,i]), trig=p.days[trig], nDN=int(p.nDN[trig]), entry=p.days[ent],
            exit=p.days[x], entry_year=int(p.days[ent][:4]), exit_year=int(p.days[x][:4]),
            code=p.syms[i], hold_td=int(x - ent), deferred=int(x - ent > 10),
            pre=pre, hold9=hold9, exitd=exitd, gross=gross, net=float(net),
            entcap=float(cap), contrib=float(cap * net),
            c_hold=float(c_hold), c_exit=float(c_exit), c_cost=float(c_cost),
            ew_pre=float(p.mret[ent]),
            ew_hold9=float(np.prod(1 + p.mret[ent + 1:x]) - 1),
            ew_exitd=float(p.mret[x]),
            ew_hold=float(np.prod(1 + p.mret[ent + 1:x + 1]) - 1)))
    assert len(rows) == 120
    for r in rows:
        r['hold9_ex'] = r['hold9'] - r['ew_hold9']
        r['exitd_ex'] = r['exitd'] - r['ew_exitd']; r['pre_ex'] = r['pre'] - r['ew_pre']
    cohorts_all = sorted(set(r['entry'] for r in rows))
    print(f"SAMPLE1254 closed_n={len(rows)} entry_cohorts={len(cohorts_all)} "
          f"distinct_exit_days={len(set(r['exit'] for r in rows))} "
          f"first_entry={rows[0]['entry']} last_entry={max(r['entry'] for r in rows)} "
          f"last_exit={max(r['exit'] for r in rows)} "
          f"hold_td_counts=" + " ".join(f"{d}:{sum(r['hold_td']==d for r in rows)}"
                                         for d in sorted(set(r['hold_td'] for r in rows))) +
          f" deferred_n={sum(r['deferred'] for r in rows)} "
          f"cross_year_entry_exit_n={sum(r['entry_year']!=r['exit_year'] for r in rows)} "
          f"wins_net={sum(r['net']>0 for r in rows)}/{len(rows)}")

    # ---- full-period + two-segment context (for P2 table) ----
    for key in ('hold9', 'exitd', 'net', 'ew_hold9', 'ew_exitd', 'hold9_ex', 'exitd_ex'):
        dist("full", rows, key)
    ch_f, ce_f, cc_f, cn_f = contrib_line("full", rows)
    print(f"RECON1254 closed_contrib_net_initial_units={cn_f:.4f} final_eq={eq[-1]:.4f} "
          f"final_minus1={eq[-1]-1:.4f} implied_open_mtm={eq[-1]-1-cn_f:.4f} "
          f"closed_share_of_final_minus1={cn_f/(eq[-1]-1):.4f}")
    for label, ys in (("seg21-23", (2021, 2022, 2023)), ("seg24-26", (2024, 2025, 2026))):
        rs = [r for r in rows if r['entry_year'] in ys]
        for key in ('hold9', 'exitd'):
            dist(label, rs, key)
        contrib_line(label, rs)

    # ---- yearly exitd ranking (worst-year check) + prior year-end bases ----
    base_eq = {}
    for y in range(2021, 2027):
        if y == 2021:
            base_eq[y] = float(eq[0]); base_day = dates[0]
        else:
            idx = max(i for i, d in enumerate(p.days) if d < f"{y}-01-01")
            base_eq[y] = float(eq[idx - a]); base_day = p.days[idx]
        print(f"BASE1254 entry_year={y} base_day={base_day} base_eq={base_eq[y]:.4f}")
    year_stats = {}
    for y in range(2021, 2027):
        rs = [r for r in rows if r['entry_year'] == y]
        ce_y = sum(r['c_exit'] for r in rs); ch_y = sum(r['c_hold'] for r in rs)
        cn_y = sum(r['contrib'] for r in rs)
        year_stats[y] = dict(n=len(rs), cohorts=len(set(r['entry'] for r in rs)),
                             exitd_mean=mean([r['exitd'] for r in rs]),
                             exitd_pos=sum(r['exitd'] > 0 for r in rs),
                             hold9_mean=mean([r['hold9'] for r in rs]),
                             hold9_pos=sum(r['hold9'] > 0 for r in rs),
                             c_hold=ch_y, c_exit=ce_y, c_net=cn_y,
                             wins=sum(r['net'] > 0 for r in rs))
        print(f"YEAR1254 entry_year={y} n={len(rs)} cohorts={year_stats[y]['cohorts']} "
              f"wins_net={year_stats[y]['wins']}/{len(rs)} "
              f"hold9_mean={year_stats[y]['hold9_mean']:.4f} hold9_pos={year_stats[y]['hold9_pos']}/{len(rs)} "
              f"exitd_mean={year_stats[y]['exitd_mean']:.4f} exitd_pos={year_stats[y]['exitd_pos']}/{len(rs)} "
              f"c_hold={ch_y:.4f} c_exit={ce_y:.4f} c_net={cn_y:.4f} "
              f"c_exit_rel_base={ce_y/base_eq[y]:.4f}")
    rank_ce = sorted(year_stats, key=lambda y: year_stats[y]['c_exit'])
    rank_mean = sorted(year_stats, key=lambda y: year_stats[y]['exitd_mean'])
    rank_posrate = sorted(year_stats, key=lambda y: year_stats[y]['exitd_pos'] / year_stats[y]['n'])
    print(f"RANK1254 by_c_exit_ascending={'<'.join(str(y) for y in rank_ce)} "
          f"by_exitd_mean_ascending={'<'.join(str(y) for y in rank_mean)} "
          f"by_exitd_pos_rate_ascending={'<'.join(str(y) for y in rank_posrate)}")

    # ---- anchor reproduction 2: 2024 exitd numbers from 1244 ----
    y24 = [r for r in rows if r['entry_year'] == 2024]
    assert len(y24) == 27
    assert len(set(r['entry'] for r in y24)) == 10
    assert len(set(r['exit'] for r in y24)) == 12
    assert sum(r['net'] > 0 for r in y24) == 14
    assert sum(r['deferred'] for r in y24) == 3
    assert sum(r['exit_year'] != 2024 for r in y24) == 3
    assert abs(sum(r['c_exit'] for r in y24) - (-0.1929)) < 5e-5
    assert abs(mean([r['exitd'] for r in y24]) - (-0.0171)) < 5e-5
    assert sum(r['exitd'] > 0 for r in y24) == 8
    assert abs(sum(r['c_hold'] for r in y24) - 0.5083) < 5e-5
    assert abs(mean([r['hold9'] for r in y24]) - 0.0434) < 5e-5
    assert sum(r['hold9'] > 0 for r in y24) == 17
    assert abs(sum(r['contrib'] for r in y24) - 0.2446) < 5e-5
    assert rank_ce[0] == 2024 and rank_mean[0] == 2024
    print(f"ASSERT1254 anchors1244 y2024 n=27 cohorts=10 exit_days=12 wins_net=14/27 deferred=3 cross_year=3 "
          f"c_exit={sum(r['c_exit'] for r in y24):.4f} expected=-0.1929 "
          f"exitd_mean={mean([r['exitd'] for r in y24]):.4f} expected=-0.0171 exitd_pos=8/27 "
          f"c_hold={sum(r['c_hold'] for r in y24):.4f} expected=0.5083 "
          f"hold9_mean={mean([r['hold9'] for r in y24]):.4f} expected=0.0434 hold9_pos=17/27 "
          f"c_net={sum(r['contrib'] for r in y24):.4f} expected=0.2446 "
          f"worst_by_c_exit_and_exitd_mean=2024")

    # ---- 2024 distributions + contribution ----
    for key in ('pre', 'hold9', 'exitd', 'gross', 'net', 'ew_hold9', 'ew_exitd', 'hold9_ex', 'exitd_ex'):
        dist("y2024", y24, key)
    joint("y2024", y24)
    ch24, ce24, cc24, cn24 = contrib_line("y2024", y24, denom=base_eq[2024], denom_name="base_eq2024")
    print(f"OFFSET1254 y2024 abs_c_exit_over_c_hold={abs(ce24)/ch24:.4f} "
          f"c_net_if_exitd_zero_accounting={ch24+cc24:.4f} "
          f"c_net_if_hold9_zero_accounting={ce24+cc24:.4f} "
          f"c_exit_share_of_full_c_exit={ce24/ce_f:.4f} (full c_exit near zero, share not interpretable) "
          f"c_hold_share_of_full_c_hold={ch24/ch_f:.4f} c_net_share_of_full_closed_net={cn24/cn_f:.4f}")
    # sign groups (accounting only; sign known only at exit, not a filter)
    contrib_line("y2024_exitd_neg", [r for r in y24 if r['exitd'] < 0])
    contrib_line("y2024_exitd_pos", [r for r in y24 if r['exitd'] > 0])
    contrib_line("y2024_hold9_neg", [r for r in y24 if r['hold9'] < 0])
    contrib_line("y2024_hold9_pos", [r for r in y24 if r['hold9'] > 0])
    contrib_line("y2024_hold9_zero", [r for r in y24 if r['hold9'] == 0])
    contrib_line("y2024_deferred", [r for r in y24 if r['deferred']])
    contrib_line("y2024_cross_year", [r for r in y24 if r['exit_year'] != 2024])
    contrib_line("y2024_not_deferred_not_cross",
                 [r for r in y24 if not r['deferred'] and r['exit_year'] == 2024])

    # ---- per-cohort (batch) composition of 2024 ----
    cohort_days = sorted(set(r['entry'] for r in y24))
    coh = []
    for ent_day in cohort_days:
        rs = [r for r in y24 if r['entry'] == ent_day]
        coh.append(dict(
            entry=ent_day, trig=rs[0]['trig'], nDN=rs[0]['nDN'], n=len(rs),
            exits=",".join(sorted(set(r['exit'] for r in rs))),
            codes=",".join(r['code'] for r in rs),
            deferred=sum(r['deferred'] for r in rs),
            wins=sum(r['net'] > 0 for r in rs),
            hold9_mean=mean([r['hold9'] for r in rs]),
            hold9_pos=sum(r['hold9'] > 0 for r in rs),
            exitd_mean=mean([r['exitd'] for r in rs]),
            exitd_med=med([r['exitd'] for r in rs]),
            exitd_pos=sum(r['exitd'] > 0 for r in rs),
            exitd_min=min(r['exitd'] for r in rs), exitd_max=max(r['exitd'] for r in rs),
            ew_exitd_mean=mean([r['ew_exitd'] for r in rs]),
            exitd_ex_mean=mean([r['exitd_ex'] for r in rs]),
            net_mean=mean([r['net'] for r in rs]),
            entcap=sum(r['entcap'] for r in rs),
            c_hold=sum(r['c_hold'] for r in rs), c_exit=sum(r['c_exit'] for r in rs),
            c_cost=sum(r['c_cost'] for r in rs), c_net=sum(r['contrib'] for r in rs)))
    assert abs(sum(c['c_exit'] for c in coh) - ce24) < 1e-9
    assert abs(sum(c['c_hold'] for c in coh) - ch24) < 1e-9
    assert abs(sum(c['c_net'] for c in coh) - cn24) < 1e-9
    neg_ce_coh = sum(c['c_exit'] for c in coh if c['c_exit'] < 0)
    pos_ce_coh = sum(c['c_exit'] for c in coh if c['c_exit'] > 0)
    for c in coh:
        print(f"COHORT1254 entry={c['entry']} trig={c['trig']} nDN={c['nDN']} n={c['n']} "
              f"exits={c['exits']} deferred={c['deferred']} wins_net={c['wins']}/{c['n']} "
              f"hold9_mean={c['hold9_mean']:.4f} hold9_pos={c['hold9_pos']}/{c['n']} "
              f"exitd_mean={c['exitd_mean']:.4f} exitd_med={c['exitd_med']:.4f} "
              f"exitd_pos={c['exitd_pos']}/{c['n']} exitd_min={c['exitd_min']:.4f} exitd_max={c['exitd_max']:.4f} "
              f"ew_exitd_mean={c['ew_exitd_mean']:.4f} exitd_ex_mean={c['exitd_ex_mean']:.4f} "
              f"net_mean={c['net_mean']:.4f} entcap_sum={c['entcap']:.4f} "
              f"c_hold={c['c_hold']:.4f} c_exit={c['c_exit']:.4f} c_cost={c['c_cost']:.4f} c_net={c['c_net']:.4f} "
              f"c_exit_share_of_y2024_c_exit={c['c_exit']/ce24:.4f} "
              f"c_exit_share_of_neg_cohort_c_exit={c['c_exit']/neg_ce_coh if c['c_exit']<0 else float('nan'):.4f} "
              f"codes={c['codes']}")
    coh_sorted = sorted(coh, key=lambda c: c['c_exit'])
    cum = 0.0
    for rank, c in enumerate(coh_sorted, 1):
        cum += c['c_exit']
        print(f"COHORTRANK1254 rank_by_c_exit_asc={rank} entry={c['entry']} n={c['n']} "
              f"c_exit={c['c_exit']:.4f} cum_c_exit={cum:.4f} cum_share_of_y2024_c_exit={cum/ce24:.4f} "
              f"c_hold={c['c_hold']:.4f} c_net={c['c_net']:.4f} exitd_mean={c['exitd_mean']:.4f} "
              f"hold9_mean={c['hold9_mean']:.4f}")
    print(f"COHORTSUM1254 n_cohorts={len(coh)} cohort_sizes=" +
          " ".join(f"{s}:{sum(1 for c in coh if c['n']==s)}" for s in sorted(set(c['n'] for c in coh))) +
          f" c_exit_neg_cohorts={sum(c['c_exit']<0 for c in coh)}/{len(coh)} "
          f"c_exit_pos_cohorts={sum(c['c_exit']>0 for c in coh)}/{len(coh)} "
          f"neg_cohort_c_exit_sum={neg_ce_coh:.4f} pos_cohort_c_exit_sum={pos_ce_coh:.4f} "
          f"pos_offset_ratio_vs_neg={pos_ce_coh/abs(neg_ce_coh):.4f} "
          f"exitd_allneg_cohorts={sum(c['exitd_pos']==0 for c in coh)}/{len(coh)} "
          f"exitd_allpos_cohorts={sum(c['exitd_pos']==c['n'] for c in coh)}/{len(coh)} "
          f"c_hold_pos_cohorts={sum(c['c_hold']>0 for c in coh)}/{len(coh)} "
          f"c_net_pos_cohorts={sum(c['c_net']>0 for c in coh)}/{len(coh)} "
          f"cohort_exitd_mean_of_means={mean([c['exitd_mean'] for c in coh]):.4f} "
          f"cohort_exitd_mean_med={med([c['exitd_mean'] for c in coh]):.4f} "
          f"cohort_hold9_mean_of_means={mean([c['hold9_mean'] for c in coh]):.4f} "
          f"cohort_hold9_mean_med={med([c['hold9_mean'] for c in coh]):.4f} "
          f"corr_cohort_c_hold_c_exit={float(np.corrcoef([c['c_hold'] for c in coh],[c['c_exit'] for c in coh])[0,1]):.4f}")
    # concentration: worst-k cohorts / trades within gross negative c_exit
    for k in (1, 2, 3, 5):
        worst = sum(c['c_exit'] for c in coh_sorted[:k])
        print(f"CONC1254 worst{k}_cohorts_c_exit={worst:.4f} share_of_y2024_c_exit={worst/ce24:.4f} "
              f"share_of_neg_cohort_c_exit={worst/neg_ce_coh:.4f}")
    neg_trades = sorted([r for r in y24 if r['c_exit'] < 0], key=lambda r: r['c_exit'])
    pos_trades = [r for r in y24 if r['c_exit'] > 0]
    print(f"TRADECONC1254 c_exit_neg_trades={len(neg_trades)}/27 c_exit_pos_trades={len(pos_trades)}/27 "
          f"neg_trade_c_exit_sum={sum(r['c_exit'] for r in neg_trades):.4f} "
          f"pos_trade_c_exit_sum={sum(r['c_exit'] for r in pos_trades):.4f} "
          f"pos_offset_ratio_vs_neg={sum(r['c_exit'] for r in pos_trades)/abs(sum(r['c_exit'] for r in neg_trades)):.4f}")
    for k in (1, 3, 5, 10):
        worst = sum(r['c_exit'] for r in neg_trades[:k])
        print(f"TRADECONC1254 worst{k}_trades_c_exit={worst:.4f} share_of_y2024_c_exit={worst/ce24:.4f} "
              f"share_of_neg_trade_c_exit={worst/sum(r['c_exit'] for r in neg_trades):.4f}")
    # extremes within 2024
    for r in sorted(y24, key=lambda r: r['exitd'])[:5] + sorted(y24, key=lambda r: -r['exitd'])[:5]:
        print(f"EXTREME1254 code={r['code']} entry={r['entry']} exit={r['exit']} hold_td={r['hold_td']} "
              f"pre={r['pre']:.4f} hold9={r['hold9']:.4f} exitd={r['exitd']:.4f} gross={r['gross']:.4f} "
              f"net={r['net']:.4f} entcap={r['entcap']:.4f} contrib={r['contrib']:.4f} "
              f"c_hold={r['c_hold']:.4f} c_exit={r['c_exit']:.4f} ew_exitd={r['ew_exitd']:.4f}")
    for r in sorted(y24, key=lambda r: r['c_exit'])[:5]:
        print(f"WORSTCEXIT1254 code={r['code']} entry={r['entry']} exit={r['exit']} hold_td={r['hold_td']} "
              f"hold9={r['hold9']:.4f} exitd={r['exitd']:.4f} net={r['net']:.4f} entcap={r['entcap']:.4f} "
              f"c_hold={r['c_hold']:.4f} c_exit={r['c_exit']:.4f} c_net={r['contrib']:.4f} ew_exitd={r['ew_exitd']:.4f}")
    # calendar split by entry half (descriptive accounting only)
    for label, rs in (("y2024_H1_entry", [r for r in y24 if r['entry'] < "2024-07-01"]),
                      ("y2024_H2_entry", [r for r in y24 if r['entry'] >= "2024-07-01"])):
        if rs:
            dist(label, rs, 'exitd'); dist(label, rs, 'hold9')
            contrib_line(label, rs)

    # ---- 1254 focus: 2024-06-07 batch per-trade three segments vs rest of 2024 ----
    batch = [r for r in y24 if r['entry'] == "2024-06-07"]
    rest = [r for r in y24 if r['entry'] != "2024-06-07"]
    assert len(batch) == 3 and len(rest) == 24
    assert len(set(r['entry'] for r in rest)) == 9
    assert all(r['trig'] == "2024-06-06" and r['exit'] == "2024-06-24" and r['nDN'] == 71 for r in batch)
    assert abs(sum(r['c_exit'] for r in batch) - (-0.0997)) < 5e-5
    assert abs(sum(r['c_exit'] for r in batch) / ce24 - 0.5167) < 5e-5
    assert abs(sum(r['c_hold'] for r in batch) - 0.0572) < 5e-5
    assert abs(sum(r['contrib'] for r in batch) - (-0.0510)) < 5e-5
    assert sum(r['exitd'] > 0 for r in batch) == 0 and sum(r['net'] > 0 for r in batch) == 0
    print(f"ASSERT1254 batch20240607 n=3 trig=2024-06-06 nDN=71 exit=2024-06-24 codes="
          f"{','.join(r['code'] for r in batch)} c_exit={sum(r['c_exit'] for r in batch):.4f} "
          f"share_of_y2024_c_exit={sum(r['c_exit'] for r in batch)/ce24:.4f} "
          f"c_hold={sum(r['c_hold'] for r in batch):.4f} c_net={sum(r['contrib'] for r in batch):.4f} "
          f"exitd_pos=0/3 wins_net=0/3 rest_n=24 rest_cohorts=9")
    for r in batch:
        print(f"TRADE1254 code={r['code']} trig={r['trig']} nDN={r['nDN']} entry={r['entry']} exit={r['exit']} "
              f"hold_td={r['hold_td']} r20_trig={r['r20_trig']:.4f} vr_trig={r['vr_trig']:.4f} "
              f"pre={r['pre']:.4f} ew_pre={r['ew_pre']:.4f} pre_ex={r['pre_ex']:.4f} "
              f"hold9={r['hold9']:.4f} ew_hold9={r['ew_hold9']:.4f} hold9_ex={r['hold9_ex']:.4f} "
              f"exitd={r['exitd']:.4f} ew_exitd={r['ew_exitd']:.4f} exitd_ex={r['exitd_ex']:.4f} "
              f"gross={r['gross']:.4f} net={r['net']:.4f} entcap={r['entcap']:.4f} "
              f"c_hold={r['c_hold']:.4f} c_exit={r['c_exit']:.4f} c_cost={r['c_cost']:.4f} c_net={r['contrib']:.4f} "
              f"c_exit_share_of_batch={r['c_exit']/sum(x['c_exit'] for x in batch):.4f} "
              f"c_exit_share_of_y2024={r['c_exit']/ce24:.4f}")
    for label, rs in (("batch20240607", batch), ("rest2024", rest)):
        for key in ('pre','pre_ex','hold9','ew_hold9','hold9_ex','exitd','ew_exitd','exitd_ex','gross','net','r20_trig','vr_trig'):
            dist(label, rs, key)
        joint(label, rs)
        contrib_line(label, rs, denom=base_eq[2024], denom_name="base_eq2024")
    bch = sum(r['c_hold'] for r in batch); bce = sum(r['c_exit'] for r in batch)
    bcc = sum(r['c_cost'] for r in batch); bcn = sum(r['contrib'] for r in batch)
    rch = sum(r['c_hold'] for r in rest); rce = sum(r['c_exit'] for r in rest)
    rcn = sum(r['contrib'] for r in rest)
    print(f"SHARE1254 batch_of_y2024 c_hold_share={bch/ch24:.4f} c_exit_share={bce/ce24:.4f} "
          f"c_cost_share={bcc/cc24:.4f} c_net_share={bcn/cn24:.4f} entcap_share="
          f"{sum(r['entcap'] for r in batch)/sum(r['entcap'] for r in y24):.4f} "
          f"rest_c_hold={rch:.4f} rest_c_exit={rce:.4f} rest_c_net={rcn:.4f} "
          f"batch_abs_c_exit_over_c_hold={abs(bce)/bch:.4f} rest_abs_c_exit_over_c_hold={abs(rce)/rch:.4f} "
          f"batch_c_net_if_exitd_zero_accounting={bch+bcc:.4f} batch_c_net_if_hold9_zero_accounting={bce+bcc:.4f}")
    # daily path entry..exit: cum return from entry close per code + EW cum
    ent_i = p.di["2024-06-07"]; exit_i = p.di["2024-06-24"]
    for t in range(ent_i, exit_i + 1):
        cums = " ".join(f"{r['code']}={float(p.Cf[t, r['idx']]/p.Cf[ent_i, r['idx']]-1):.4f}" for r in batch)
        ewcum = float(np.prod(1 + p.mret[ent_i+1:t+1]) - 1) if t > ent_i else 0.0
        print(f"PATH1254 date={p.days[t]} td_from_entry={t-ent_i} {cums} ew_cum={ewcum:.4f} ew_day={float(p.mret[t]):.4f}")
    # batch rank among 10 cohorts of 2024 (1=lowest) + rest-cohort distribution
    coh_pre = {}
    for ent_day in cohort_days:
        rs = [r for r in y24 if r['entry'] == ent_day]
        coh_pre[ent_day] = dict(pre_mean=mean([r['pre'] for r in rs]),
                                r20_mean=mean([r['r20_trig'] for r in rs]),
                                vr_mean=mean([r['vr_trig'] for r in rs]))
    for c in coh:
        c.update(coh_pre[c['entry']])
        print(f"COHORT1254 entry={c['entry']} nDN={c['nDN']} n={c['n']} pre_mean={c['pre_mean']:.4f} "
              f"r20_trig_mean={c['r20_mean']:.4f} vr_trig_mean={c['vr_mean']:.4f} "
              f"hold9_mean={c['hold9_mean']:.4f} exitd_mean={c['exitd_mean']:.4f} "
              f"ew_exitd_mean={c['ew_exitd_mean']:.4f} exitd_ex_mean={c['exitd_ex_mean']:.4f} "
              f"c_hold={c['c_hold']:.4f} c_exit={c['c_exit']:.4f} c_net={c['c_net']:.4f}")
    tgt = [c for c in coh if c['entry'] == "2024-06-07"][0]
    for key in ('nDN','pre_mean','r20_mean','vr_mean','hold9_mean','exitd_mean','ew_exitd_mean','exitd_ex_mean','c_hold','c_exit','c_net','entcap'):
        rank_low = 1 + sum(c[key] < tgt[key] for c in coh)
        rest_vals = [c[key] for c in coh if c['entry'] != "2024-06-07"]
        print(f"RANK1254 metric={key} batch={tgt[key]:.4f} rank_low_to_high={rank_low}/10 "
              f"rest_cohort_mean={mean(rest_vals):.4f} rest_cohort_med={med(rest_vals):.4f} "
              f"rest_cohort_min={min(rest_vals):.4f} rest_cohort_max={max(rest_vals):.4f}")
    # trigger-day context: nDN of all 2024 cohorts vs batch; exit-day EW rank among 2024 exit days
    exit_days24 = sorted(set(r['exit'] for r in y24))
    ew_by_exit = {d: float(p.mret[p.di[d]]) for d in exit_days24}
    print(f"EXITDAY1254 batch_exit=2024-06-24 ew_exitd={ew_by_exit['2024-06-24']:.4f} "
          f"rank_low_to_high={1+sum(v < ew_by_exit['2024-06-24'] for v in ew_by_exit.values())}/{len(exit_days24)} "
          f"y2024_exit_day_ew_min={min(ew_by_exit.values()):.4f} max={max(ew_by_exit.values()):.4f} "
          f"all=" + ",".join(f"{d}:{ew_by_exit[d]:.4f}" for d in exit_days24))


    here = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(here, "trades1254_2024.csv")
    fields = [k for k in y24[0]]
    with open(csv_path, "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=fields); wtr.writeheader()
        for r in y24:
            wtr.writerow({k: (f"{r[k]:.6f}" if isinstance(r[k], float) else r[k]) for k in fields})
    print(f"CSV1254 wrote {csv_path} rows={len(y24)}")
    coh_csv = os.path.join(here, "cohorts1254_2024.csv")
    with open(coh_csv, "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=list(coh[0])); wtr.writeheader()
        for c in coh:
            wtr.writerow({k: (f"{c[k]:.6f}" if isinstance(c[k], float) else c[k]) for k in c})
    print(f"CSV1254 wrote {coh_csv} rows={len(coh)}")
    print("TRIALS1254 trials=1; descriptive 2024-06-07 batch three-segment composition vs rest of 2024 only, "
          "0 new parameters, 0 search, no filter/rule/weight change proposed; 2024 singled out ex post "
          "from 1249 as 0.5167 of 2024 c_exit; panic rule frozen via 981 engine, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1254 pre segment is not held and excluded from gross; hold9 interior to exit-1 "
          "(9 td unless deferred, then hold_td-1); exitd sign known only on exit day, sign/cohort "
          "grouping is ex-post accounting not a tradable filter; c_net_if_*_zero lines are arithmetic "
          "decomposition, not an executable alternative exit; yearly/cohort by entry, cross-year "
          "trades counted in entry year/cohort; trades within a cohort share entry day and mostly "
          "exit day (deferred trades exit later) so 27 trades are not 27 independent observations "
          "(10 cohorts, 12 exit days); EW windows use panel mret descriptively, no excess-return "
          "claim; full-period c_exit near zero so 2024 share of full c_exit is not interpretable; "
          "2026-12-09..11 isST placeholder unverified affects full-period tail trigger check; "
          "delisted final-crash completeness, dividend adjustment, slippage beyond fixed cost "
          "unverified; deterministic single run, p10/p90 are point values; pseudo-OOS, true OOS "
          "unverified. Paper only, no orders.")
    print("DONE1254")

if __name__ == "__main__":
    main()
