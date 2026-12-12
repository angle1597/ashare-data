#!/usr/bin/env python3
"""1259 panic exitd EW vs excess full-period composition (descriptive only).
Premise from 1254: 2024-06-07 batch exitd mean -0.0575 = ew_exitd -0.0327
+ exitd_excess -0.0249, c_exit=-0.0997 (0.5167 of 2024). Here: all 120
closed panic trades, exitd = ew_exitd + exitd_ex per trade (exact), and
c_exit = c_exit_ew + c_exit_ex with c_exit_* = entcap*(1+hold9)*component
(initial-equity units, exact, asserted). Yearly (by ENTRY, same as
1244/1249/1254; exit-year shown as supplement) and per-cohort (41 entry
batches) mean/med/pos-rate/contribution shares; same-sign stacking vs
hedging counts. trials=1, 0 new params, no filter/rule/weight change.
First reproduce anchors (panic 3-cost terminals 2.4369/2.2082/1.8118,
2024 exitd numbers, 2024-06-07 batch split) and assert, then describe.
Frozen panic rule via ~/workspace/helper981/run.py run_panic; panel
~/workspace/helper942 ext to 2026-12-11 (2026-12-09..11 isST placeholder
False / amount NaN unverified). Paper only, offline, no orders."""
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
def mean(v): return float(np.mean(np.asarray(v, float)))
def pct(v, q): return float(np.percentile(np.asarray(v, float), q))
def sgn(x): return (x > 0) - (x < 0)

def dist(label, rows, key):
    v = np.array([r[key] for r in rows], float)
    w = np.array([r['entcap'] for r in rows], float); wn = w / w.sum()
    print(f"DIST1259 {label} seg={key} n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
          f"wmean_entcap={float(np.sum(wn*v)):.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f} "
          f"pos={int((v>0).sum())}/{len(v)} pos_rate={float((v>0).mean()):.4f} "
          f"neg={int((v<0).sum())}/{len(v)} zero={int((v==0).sum())} "
          f"p10={pct(v,10):.4f} p25={pct(v,25):.4f} p75={pct(v,75):.4f} p90={pct(v,90):.4f} "
          f"min={v.min():.4f} max={v.max():.4f} sum={v.sum():.4f}")

def contrib_line(label, rows):
    ch = sum(r['c_hold'] for r in rows); ce = sum(r['c_exit'] for r in rows)
    cw = sum(r['c_exit_ew'] for r in rows); cx = sum(r['c_exit_ex'] for r in rows)
    cc = sum(r['c_cost'] for r in rows); cn = sum(r['contrib'] for r in rows)
    assert abs(cw + cx - ce) < 1e-9 and abs(ch + ce + cc - cn) < 1e-9
    absum = abs(cw) + abs(cx)
    gross_abs = sum(abs(r['c_exit_ew']) + abs(r['c_exit_ex']) for r in rows)
    print(f"CONTRIB1259 {label} n={len(rows)} wins_net={sum(r['net']>0 for r in rows)}/{len(rows)} "
          f"entcap_sum={sum(r['entcap'] for r in rows):.4f} "
          f"c_hold={ch:.4f} c_exit={ce:.4f} c_exit_ew={cw:.4f} c_exit_ex={cx:.4f} "
          f"c_cost={cc:.4f} c_net={cn:.4f} "
          f"share_of_c_exit ew={cw/ce if ce else float('nan'):.4f} ex={cx/ce if ce else float('nan'):.4f} "
          f"abs_share_of_c_exit_parts ew={abs(cw)/absum if absum else float('nan'):.4f} "
          f"ex={abs(cx)/absum if absum else float('nan'):.4f} "
          f"gross_abs_parts={gross_abs:.4f} net_over_gross_abs_c_exit={ce/gross_abs if gross_abs else float('nan'):.4f} "
          f"pos_part_ew={sum(r['c_exit_ew'] for r in rows if r['c_exit_ew']>0):.4f} "
          f"neg_part_ew={sum(r['c_exit_ew'] for r in rows if r['c_exit_ew']<0):.4f} "
          f"pos_part_ex={sum(r['c_exit_ex'] for r in rows if r['c_exit_ex']>0):.4f} "
          f"neg_part_ex={sum(r['c_exit_ex'] for r in rows if r['c_exit_ex']<0):.4f}")
    return ch, ce, cw, cx, cc, cn

def sign_line(label, rows):
    n = len(rows)
    pp = sum(r['ew_exitd'] > 0 and r['exitd_ex'] > 0 for r in rows)
    nn = sum(r['ew_exitd'] < 0 and r['exitd_ex'] < 0 for r in rows)
    pn = sum(r['ew_exitd'] > 0 and r['exitd_ex'] < 0 for r in rows)
    np_ = sum(r['ew_exitd'] < 0 and r['exitd_ex'] > 0 for r in rows)
    zz = n - pp - nn - pn - np_
    same = [r for r in rows if sgn(r['ew_exitd']) == sgn(r['exitd_ex']) and r['ew_exitd'] != 0]
    hedge = [r for r in rows if sgn(r['ew_exitd']) == -sgn(r['exitd_ex']) and r['ew_exitd'] != 0 and r['exitd_ex'] != 0]
    ew_dom = sum(abs(r['ew_exitd']) > abs(r['exitd_ex']) for r in rows)
    ex_dom = sum(abs(r['exitd_ex']) > abs(r['ew_exitd']) for r in rows)
    # within same-sign: ew share of |exitd|; within hedge: offset ratio min/max
    ew_sh = [abs(r['ew_exitd']) / (abs(r['ew_exitd']) + abs(r['exitd_ex'])) for r in same]
    off = [min(abs(r['ew_exitd']), abs(r['exitd_ex'])) /
           max(abs(r['ew_exitd']), abs(r['exitd_ex'])) for r in hedge]
    print(f"SIGN1259 {label} n={n} both_pos={pp} both_neg={nn} ew_pos_ex_neg={pn} "
          f"ew_neg_ex_pos={np_} zero_involved={zz} "
          f"same_sign_stack={pp+nn}/{n} same_sign_rate={(pp+nn)/n if n else float('nan'):.4f} "
          f"hedge={pn+np_}/{n} hedge_rate={(pn+np_)/n if n else float('nan'):.4f} "
          f"exitd_pos={sum(r['exitd']>0 for r in rows)}/{n} exitd_neg={sum(r['exitd']<0 for r in rows)}/{n} "
          f"exitd_zero={sum(r['exitd']==0 for r in rows)} "
          f"abs_ew_gt_abs_ex={ew_dom}/{n} abs_ex_gt_abs_ew={ex_dom}/{n} "
          f"same_sign_ew_share_of_abs_exitd_mean={mean(ew_sh) if ew_sh else float('nan'):.4f} "
          f"med={med(ew_sh) if ew_sh else float('nan'):.4f} "
          f"hedge_offset_ratio_mean={mean(off) if off else float('nan'):.4f} "
          f"med={med(off) if off else float('nan'):.4f} "
          f"corr_ew_ex={float(np.corrcoef([r['ew_exitd'] for r in rows],[r['exitd_ex'] for r in rows])[0,1]) if n>2 else float('nan'):.4f} "
          f"c_exit_same_sign={sum(r['c_exit'] for r in same):.4f} "
          f"c_exit_hedge={sum(r['c_exit'] for r in hedge):.4f} "
          f"c_exit_both_neg={sum(r['c_exit'] for r in rows if r['ew_exitd']<0 and r['exitd_ex']<0):.4f} "
          f"c_exit_both_pos={sum(r['c_exit'] for r in rows if r['ew_exitd']>0 and r['exitd_ex']>0):.4f}")

def group_block(label, rows):
    for key in ('exitd', 'ew_exitd', 'exitd_ex'):
        dist(label, rows, key)
    sign_line(label, rows)
    return contrib_line(label, rows)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1259 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    start26 = max(i for i, d in enumerate(p.days) if d < "2026-01-01")
    print(f"WINDOW1259 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_trigger_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"start2026_base={p.days[start26]} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1259 panic frozen: trigger t-1 nDN>=50 (main-board LD R<=-0.095 & PIT non-ST & valid), "
          "entry close t (trigger+1 trading day) free slots of 3, picks panic_picks(t-1) "
          "r20pct+vrpct ascending filtered traded/R<0.095/not held, planned exit entry+10 close "
          "deferred if invalid/limit-down, gross=Cf[exit]/Cf[entry]-1, net=gross-cost subtracted once; "
          "exitd=Cf[exit]/Cf[exit-1]-1, ew_exitd=mret[exit] (main-board EW that day), "
          "exitd_ex=exitd-ew_exitd (simple difference, exact: exitd=ew_exitd+exitd_ex); "
          "contrib initial-equity units =entcap*net, c_exit=entcap*(1+hold9)*exitd "
          "=c_exit_ew+c_exit_ex with c_exit_*=entcap*(1+hold9)*component; yearly/cohort by ENTRY "
          "(exit-year supplement printed); trials=1 descriptive 0 new params no filter")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1259 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_term = {0.0025: 2.4369, 0.005: 2.2082, 0.01: 1.8118}
    exp_2026 = {0.0025: 0.9571, 0.005: 0.9284, 0.01: 0.8734}
    store = {}
    for cost in eng.COSTS:
        eq, tr, pdays = eng.run_panic(p, a, b, cost, 0)
        assert abs(eq[-1] - exp_term[cost]) < 5e-5, (cost, eq[-1])
        f26 = eq[-1] / eq[start26 - a]
        assert abs(f26 - exp_2026[cost]) < 5e-5, (cost, f26)
        store[cost] = (eq, tr, pdays)
        print(f"LEG1259 panic cost={cost:.3%} term={eq[-1]:.4f} expected1254={exp_term[cost]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} n_entry_cohorts={len(set(t[0] for t in tr))} "
              f"eq_2025-12-31={eq[start26-a]:.4f} factor2026={f26:.4f} expected1254={exp_2026[cost]:.4f} "
              f"log2026={np.log(f26):.4f}")
    print("ASSERT1259 anchors panic term 2.4369/2.2082/1.8118 and 2026 factor 0.9571/0.9284/0.8734 all match 4dp (1254)")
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
    print(f"RAND1259 rand-panic cost=0.500% term_med={med(reqs[:,-1]):.4f} "
          f"term_p10={pct(reqs[:,-1],10):.4f} term_p90={pct(reqs[:,-1],90):.4f} "
          f"factor2026_med={med(rand_f26):.4f} factor2026_p10={pct(rand_f26,10):.4f} "
          f"factor2026_p90={pct(rand_f26,90):.4f} "
          f"panic_vs_rand_weekly_diff_t_med={med(diff_ts):.2f} "
          f"panic2026_below_rand_med={int(f26 < med(rand_f26))} "
          f"panic2026_pctile_in_rand={float((rand_f26 < f26).mean()):.4f}")

    rows = []
    for k, (ent, x, i, r, cap) in enumerate(sorted(trades, key=lambda t: (t[0], t[1])), 1):
        trig = ent - 1
        hold9 = float(p.Cf[x - 1, i] / p.Cf[ent, i] - 1)
        exitd = float(p.Cf[x, i] / p.Cf[x - 1, i] - 1)
        gross = float(p.Cf[x, i] / p.Cf[ent, i] - 1)
        assert abs(gross - r) < 1e-12
        assert abs((1 + hold9) * (1 + exitd) - 1 - gross) < 1e-12
        ew_exitd = float(p.mret[x]); exitd_ex = exitd - ew_exitd
        assert abs(ew_exitd + exitd_ex - exitd) < 1e-15
        net = gross - 0.005
        c_hold = cap * hold9; c_exit = cap * (1 + hold9) * exitd; c_cost = cap * (-0.005)
        c_ew = cap * (1 + hold9) * ew_exitd; c_ex = cap * (1 + hold9) * exitd_ex
        assert abs(c_ew + c_ex - c_exit) < 1e-12
        assert abs(c_hold + c_exit + c_cost - cap * net) < 1e-12
        rows.append(dict(
            seq=k, trig=p.days[trig], nDN=int(p.nDN[trig]), entry=p.days[ent],
            exit=p.days[x], entry_year=int(p.days[ent][:4]), exit_year=int(p.days[x][:4]),
            code=p.syms[i], hold_td=int(x - ent), deferred=int(x - ent > 10),
            hold9=hold9, exitd=exitd, ew_exitd=ew_exitd, exitd_ex=exitd_ex,
            gross=gross, net=float(net), entcap=float(cap), contrib=float(cap * net),
            c_hold=float(c_hold), c_exit=float(c_exit), c_exit_ew=float(c_ew),
            c_exit_ex=float(c_ex), c_cost=float(c_cost)))
    assert len(rows) == 120
    cohorts_all = sorted(set(r['entry'] for r in rows))
    assert len(cohorts_all) == 41
    print(f"SAMPLE1259 closed_n={len(rows)} entry_cohorts={len(cohorts_all)} "
          f"distinct_exit_days={len(set(r['exit'] for r in rows))} "
          f"first_entry={rows[0]['entry']} last_entry={max(r['entry'] for r in rows)} "
          f"last_exit={max(r['exit'] for r in rows)} "
          f"hold_td_counts=" + " ".join(f"{d}:{sum(r['hold_td']==d for r in rows)}"
                                         for d in sorted(set(r['hold_td'] for r in rows))) +
          f" deferred_n={sum(r['deferred'] for r in rows)} "
          f"cross_year_entry_exit_n={sum(r['entry_year']!=r['exit_year'] for r in rows)} "
          f"wins_net={sum(r['net']>0 for r in rows)}/{len(rows)}")

    # anchors from 1254: 2024 + 2024-06-07 batch split
    y24 = [r for r in rows if r['entry_year'] == 2024]
    batch = [r for r in y24 if r['entry'] == "2024-06-07"]
    assert len(y24) == 27 and len(batch) == 3
    assert abs(sum(r['c_exit'] for r in y24) - (-0.1929)) < 5e-5
    assert abs(mean([r['exitd'] for r in y24]) - (-0.0171)) < 5e-5
    assert sum(r['exitd'] > 0 for r in y24) == 8
    assert abs(mean([r['exitd'] for r in batch]) - (-0.0575)) < 5e-5
    assert abs(mean([r['ew_exitd'] for r in batch]) - (-0.0327)) < 5e-5
    assert abs(mean([r['exitd_ex'] for r in batch]) - (-0.0249)) < 5e-5
    assert abs(sum(r['c_exit'] for r in batch) - (-0.0997)) < 5e-5
    print(f"ASSERT1259 anchors1254 y2024 n=27 c_exit={sum(r['c_exit'] for r in y24):.4f} expected=-0.1929 "
          f"exitd_mean={mean([r['exitd'] for r in y24]):.4f} expected=-0.0171 exitd_pos=8/27 "
          f"batch20240607 n=3 exitd_mean={mean([r['exitd'] for r in batch]):.4f} expected=-0.0575 "
          f"ew_exitd_mean={mean([r['ew_exitd'] for r in batch]):.4f} expected=-0.0327 "
          f"exitd_ex_mean={mean([r['exitd_ex'] for r in batch]):.4f} expected=-0.0249 "
          f"c_exit={sum(r['c_exit'] for r in batch):.4f} expected=-0.0997 "
          f"c_exit_ew={sum(r['c_exit_ew'] for r in batch):.4f} c_exit_ex={sum(r['c_exit_ex'] for r in batch):.4f}")

    # ---- full period + two segments ----
    ch_f, ce_f, cw_f, cx_f, cc_f, cn_f = group_block("full", rows)
    print(f"RECON1259 closed_contrib_net_initial_units={cn_f:.4f} final_eq={eq[-1]:.4f} "
          f"final_minus1={eq[-1]-1:.4f} implied_open_mtm={eq[-1]-1-cn_f:.4f} "
          f"closed_share_of_final_minus1={cn_f/(eq[-1]-1):.4f}")
    # variance decomposition (population, descriptive)
    v_exit = np.var([r['exitd'] for r in rows]); v_ew = np.var([r['ew_exitd'] for r in rows])
    v_ex = np.var([r['exitd_ex'] for r in rows])
    cov = float(np.cov([r['ew_exitd'] for r in rows], [r['exitd_ex'] for r in rows], ddof=0)[0, 1])
    assert abs(v_ew + v_ex + 2 * cov - v_exit) < 1e-12
    print(f"VAR1259 full var_exitd={v_exit:.6f} var_ew={v_ew:.6f} var_ex={v_ex:.6f} cov_ew_ex={cov:.6f} "
          f"share_var ew={v_ew/v_exit:.4f} ex={v_ex/v_exit:.4f} 2cov={2*cov/v_exit:.4f} "
          f"sd_exitd={np.sqrt(v_exit):.4f} sd_ew={np.sqrt(v_ew):.4f} sd_ex={np.sqrt(v_ex):.4f}")
    for label, ys in (("seg21-23", (2021, 2022, 2023)), ("seg24-26", (2024, 2025, 2026))):
        group_block(label, [r for r in rows if r['entry_year'] in ys])

    # conditional on exitd sign (ex-post accounting only)
    for label, rs in (("full_exitd_neg", [r for r in rows if r['exitd'] < 0]),
                      ("full_exitd_pos", [r for r in rows if r['exitd'] > 0]),
                      ("full_exitd_zero", [r for r in rows if r['exitd'] == 0]),
                      ("full_both_neg", [r for r in rows if r['ew_exitd'] < 0 and r['exitd_ex'] < 0]),
                      ("full_both_pos", [r for r in rows if r['ew_exitd'] > 0 and r['exitd_ex'] > 0]),
                      ("full_hedge", [r for r in rows if sgn(r['ew_exitd']) == -sgn(r['exitd_ex'])
                                      and r['ew_exitd'] != 0 and r['exitd_ex'] != 0])):
        if rs:
            group_block(label, rs)

    # ---- yearly by entry (primary) + exit-year supplement ----
    base_eq = {}
    for y in range(2021, 2027):
        if y == 2021:
            base_eq[y] = float(eq[0]); base_day = dates[0]
        else:
            idx = max(i for i, d in enumerate(p.days) if d < f"{y}-01-01")
            base_eq[y] = float(eq[idx - a]); base_day = p.days[idx]
        print(f"BASE1259 entry_year={y} base_day={base_day} base_eq={base_eq[y]:.4f}")
    for y in range(2021, 2027):
        rs = [r for r in rows if r['entry_year'] == y]
        print(f"YEAR1259 entry_year={y} n={len(rs)} cohorts={len(set(r['entry'] for r in rs))} "
              f"exit_days={len(set(r['exit'] for r in rs))} base_eq={base_eq[y]:.4f}")
        ch, ce, cw, cx, cc, cn = group_block(f"y{y}", rs)
        print(f"YEARREL1259 entry_year={y} c_exit_rel_base={ce/base_eq[y]:.4f} "
              f"c_exit_ew_rel_base={cw/base_eq[y]:.4f} c_exit_ex_rel_base={cx/base_eq[y]:.4f} "
              f"c_exit_share_of_full_c_exit={ce/ce_f if ce_f else float('nan'):.4f} "
              f"(full c_exit near zero, share not interpretable) "
              f"c_exit_ew_share_of_full_c_exit_ew={cw/cw_f if cw_f else float('nan'):.4f} "
              f"c_exit_ex_share_of_full_c_exit_ex={cx/cx_f if cx_f else float('nan'):.4f}")
    for y in range(2021, 2027):
        rs = [r for r in rows if r['exit_year'] == y]
        if rs:
            print(f"EXITYEAR1259 exit_year={y} n={len(rs)} cohorts={len(set(r['entry'] for r in rs))}")
            group_block(f"exity{y}", rs)

    # ---- per-cohort (41 batches) ----
    coh = []
    for ent_day in cohorts_all:
        rs = [r for r in rows if r['entry'] == ent_day]
        c = dict(entry=ent_day, entry_year=rs[0]['entry_year'], trig=rs[0]['trig'],
                 nDN=rs[0]['nDN'], n=len(rs),
                 exits=",".join(sorted(set(r['exit'] for r in rs))),
                 exitd_mean=mean([r['exitd'] for r in rs]), exitd_med=med([r['exitd'] for r in rs]),
                 exitd_pos=sum(r['exitd'] > 0 for r in rs),
                 ew_mean=mean([r['ew_exitd'] for r in rs]), ew_med=med([r['ew_exitd'] for r in rs]),
                 ew_pos=sum(r['ew_exitd'] > 0 for r in rs),
                 ex_mean=mean([r['exitd_ex'] for r in rs]), ex_med=med([r['exitd_ex'] for r in rs]),
                 ex_pos=sum(r['exitd_ex'] > 0 for r in rs),
                 both_pos=sum(r['ew_exitd'] > 0 and r['exitd_ex'] > 0 for r in rs),
                 both_neg=sum(r['ew_exitd'] < 0 and r['exitd_ex'] < 0 for r in rs),
                 hedge=sum(sgn(r['ew_exitd']) == -sgn(r['exitd_ex']) and r['ew_exitd'] != 0
                           and r['exitd_ex'] != 0 for r in rs),
                 entcap=sum(r['entcap'] for r in rs),
                 c_exit=sum(r['c_exit'] for r in rs), c_exit_ew=sum(r['c_exit_ew'] for r in rs),
                 c_exit_ex=sum(r['c_exit_ex'] for r in rs), c_net=sum(r['contrib'] for r in rs))
        assert abs(c['c_exit_ew'] + c['c_exit_ex'] - c['c_exit']) < 1e-9
        assert abs(c['ew_mean'] + c['ex_mean'] - c['exitd_mean']) < 1e-12
        coh.append(c)
        print(f"COHORT1259 entry={c['entry']} trig={c['trig']} nDN={c['nDN']} n={c['n']} exits={c['exits']} "
              f"exitd_mean={c['exitd_mean']:.4f} exitd_med={c['exitd_med']:.4f} exitd_pos={c['exitd_pos']}/{c['n']} "
              f"ew_mean={c['ew_mean']:.4f} ew_med={c['ew_med']:.4f} ew_pos={c['ew_pos']}/{c['n']} "
              f"ex_mean={c['ex_mean']:.4f} ex_med={c['ex_med']:.4f} ex_pos={c['ex_pos']}/{c['n']} "
              f"both_pos={c['both_pos']} both_neg={c['both_neg']} hedge={c['hedge']} "
              f"entcap_sum={c['entcap']:.4f} c_exit={c['c_exit']:.4f} c_exit_ew={c['c_exit_ew']:.4f} "
              f"c_exit_ex={c['c_exit_ex']:.4f} c_net={c['c_net']:.4f} "
              f"share_of_c_exit ew={c['c_exit_ew']/c['c_exit'] if c['c_exit'] else float('nan'):.4f} "
              f"ex={c['c_exit_ex']/c['c_exit'] if c['c_exit'] else float('nan'):.4f} "
              f"mean_sign_class={'both_pos' if c['ew_mean']>0 and c['ex_mean']>0 else 'both_neg' if c['ew_mean']<0 and c['ex_mean']<0 else 'hedge'}")
    assert abs(sum(c['c_exit'] for c in coh) - ce_f) < 1e-9
    assert abs(sum(c['c_exit_ew'] for c in coh) - cw_f) < 1e-9
    assert abs(sum(c['c_exit_ex'] for c in coh) - cx_f) < 1e-9
    cls = lambda c: ('both_pos' if c['ew_mean'] > 0 and c['ex_mean'] > 0 else
                     'both_neg' if c['ew_mean'] < 0 and c['ex_mean'] < 0 else 'hedge')
    for k in ('both_pos', 'both_neg', 'hedge'):
        cs = [c for c in coh if cls(c) == k]
        print(f"COHORTCLASS1259 class={k} cohorts={len(cs)}/{len(coh)} "
              f"trades={sum(c['n'] for c in cs)}/{len(rows)} "
              f"c_exit_sum={sum(c['c_exit'] for c in cs):.4f} "
              f"c_exit_ew_sum={sum(c['c_exit_ew'] for c in cs):.4f} "
              f"c_exit_ex_sum={sum(c['c_exit_ex'] for c in cs):.4f} "
              f"exitd_mean_of_cohort_means={mean([c['exitd_mean'] for c in cs]) if cs else float('nan'):.4f} "
              f"ew_mean_of_cohort_means={mean([c['ew_mean'] for c in cs]) if cs else float('nan'):.4f} "
              f"ex_mean_of_cohort_means={mean([c['ex_mean'] for c in cs]) if cs else float('nan'):.4f}")
    print(f"COHORTSUM1259 n_cohorts={len(coh)} cohort_sizes=" +
          " ".join(f"{s}:{sum(1 for c in coh if c['n']==s)}" for s in sorted(set(c['n'] for c in coh))) +
          f" cohort_exitd_mean_of_means={mean([c['exitd_mean'] for c in coh]):.4f} "
          f"med={med([c['exitd_mean'] for c in coh]):.4f} "
          f"cohort_ew_mean_of_means={mean([c['ew_mean'] for c in coh]):.4f} "
          f"med={med([c['ew_mean'] for c in coh]):.4f} "
          f"cohort_ex_mean_of_means={mean([c['ex_mean'] for c in coh]):.4f} "
          f"med={med([c['ex_mean'] for c in coh]):.4f} "
          f"cohort_exitd_mean_pos={sum(c['exitd_mean']>0 for c in coh)}/{len(coh)} "
          f"cohort_ew_mean_pos={sum(c['ew_mean']>0 for c in coh)}/{len(coh)} "
          f"cohort_ex_mean_pos={sum(c['ex_mean']>0 for c in coh)}/{len(coh)} "
          f"corr_cohort_ew_mean_ex_mean={float(np.corrcoef([c['ew_mean'] for c in coh],[c['ex_mean'] for c in coh])[0,1]):.4f} "
          f"c_exit_neg_cohorts={sum(c['c_exit']<0 for c in coh)}/{len(coh)} "
          f"neg_cohort_c_exit_sum={sum(c['c_exit'] for c in coh if c['c_exit']<0):.4f} "
          f"pos_cohort_c_exit_sum={sum(c['c_exit'] for c in coh if c['c_exit']>0):.4f}")
    # concentration of negative c_exit parts by cohort
    for part in ('c_exit', 'c_exit_ew', 'c_exit_ex'):
        neg = sorted([c for c in coh if c[part] < 0], key=lambda c: c[part])
        neg_sum = sum(c[part] for c in neg)
        for k in (1, 3, 5, 10):
            worst = sum(c[part] for c in neg[:k])
            print(f"CONC1259 part={part} worst{k}_cohorts={worst:.4f} "
                  f"share_of_neg_cohort_sum={worst/neg_sum if neg_sum else float('nan'):.4f} "
                  f"entries={','.join(c['entry'] for c in neg[:k])}")
    # extremes: most negative exitd / ew / ex trades
    for key in ('exitd', 'ew_exitd', 'exitd_ex'):
        for r in sorted(rows, key=lambda r: r[key])[:3] + sorted(rows, key=lambda r: -r[key])[:3]:
            print(f"EXTREME1259 by={key} code={r['code']} entry={r['entry']} exit={r['exit']} "
                  f"exitd={r['exitd']:.4f} ew_exitd={r['ew_exitd']:.4f} exitd_ex={r['exitd_ex']:.4f} "
                  f"entcap={r['entcap']:.4f} c_exit={r['c_exit']:.4f} "
                  f"c_exit_ew={r['c_exit_ew']:.4f} c_exit_ex={r['c_exit_ex']:.4f}")

    print("TRIALS1259 trials=1; descriptive full-period exitd EW/excess composition by year and "
          "cohort only, 0 new parameters, 0 search, no filter/rule/weight change proposed; "
          "panic rule frozen via 981 engine, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1259 exitd_ex is a simple difference vs same-day main-board EW (mret), not a "
          "beta/market-model excess; ew_exitd is common to trades sharing an exit day so 120 trades "
          "are not 120 independent observations (41 cohorts, 43 exit days); sign/hedge grouping is "
          "known only on exit day, ex-post accounting not a tradable filter; share_of_c_exit is "
          "unstable when c_exit is near zero (full period) and is reported with abs_share and "
          "gross_abs_parts for that reason; yearly/cohort by entry, cross-year trades counted in "
          "entry year/cohort (exit-year supplement printed); c_exit parts carry the (1+hold9) "
          "compounding factor, exact decomposition not approximation; 2026-12-09..11 isST "
          "placeholder unverified affects full-period tail trigger check; delisted final-crash "
          "completeness, dividend adjustment, slippage beyond fixed cost unverified; deterministic "
          "single run, p10/p90 are point values; pseudo-OOS, true OOS unverified. Paper only, no orders.")
    print("DONE1259")

if __name__ == "__main__":
    main()
