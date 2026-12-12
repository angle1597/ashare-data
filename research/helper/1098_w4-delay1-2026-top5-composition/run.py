#!/usr/bin/env python3
"""1098 W4 delay-1-day 2026 top5 composition (paper only, descriptive).

Only 2026-entry trades from the 1079/1083 event-paired layer: delayed-exit
net minus original-exit net per signal (same cost both legs, so delta is
cost-invariant; reported at 0.5%). Question: after removing the best 3
gains and the best 5% of gains (ceil(0.05*93)=5 trades; floor=4 printed
as sensitivity), what direction/magnitude remains? No rule change.

Reconciled by assertion against 1083's 2026 numbers. Portfolio en+1/en+2
layers recomputed only for the P2 fixed table and asserted vs 1047/1083.
Engine imported from ~/workspace/helper981/run.py; panel helper942 ext
2021-01-04..2026-12-11 (2026 partial; 2026-12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Offline, local npz only."""
import os, math, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4, w4_events = h.Panel, h.run_w4, h.w4_events
summarize, weekly_log, mdd = h.summarize, h.weekly_log, h.mdd
COSTS = [0.0025, 0.005, 0.01]
EXPECTED_PORT = {(1, 0.0025): 4.8644, (1, 0.005): 3.4146, (1, 0.01): 1.6782,
                 (2, 0.0025): 6.6627, (2, 0.005): 4.9594, (2, 0.01): 2.7422}  # 1047/1083
# 1083 2026 event-paired constants (YEAR1083/CONC1083), 4dp as printed
EXP1083 = dict(n=93, orig_mean=-0.0049, orig_med=-0.0057, orig_p10=-0.0924,
               delayed_mean=0.0025, delayed_med=-0.0022, delayed_p10=-0.1097,
               delta_mean=0.0074, delta_med=0.0054, delta_p10=-0.0494,
               delta_p90=0.0638, delta_pos=50, delta_sum=0.6871,
               delta_sum_share_of_all=0.6821, top1_share=0.1823,
               top3_share=0.5158, top5_share=0.7924,
               ex_top3_delta_mean=0.0037, ex_top5_delta_mean=0.0016)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def w4_events_param(p, a, b, hold):
    # Copy of 1047/1033/1083 w4_events_param, rp_cap=0.5, band[0.96,0.97] fixed.
    by = {}
    for en in range(max(a, 2), b):
        cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                       & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1])
                       & (p.rp60[en-1] <= 0.5))[0]
        lst = []
        for i in cnd:
            if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0: continue
            op = p.O[en, i] / p.Cf[en-1, i]
            if not (0.96 <= op <= 0.97): continue
            x = en + hold
            while x < p.T and (not np.isfinite(p.C[x, i]) or (p.valid[x, i] and p.R[x, i] <= -0.095)): x += 1
            if x >= p.T: continue
            lst.append((int(i), float(op), x))
        if lst: by[en] = lst
    return by

def desc(v):
    v = np.asarray(v, float)
    return (f"mean={v.mean():+.4f} med={np.median(v):+.4f} p10={np.percentile(v,10):+.4f} "
            f"p90={np.percentile(v,90):+.4f} win={(v>0).mean():.4f} sum={v.sum():+.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1098 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1098 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1098 event paired (1079/1083口径): 255 frozen W4 signals, delayed exit=first non-missing/non-limitdown "
          "day >=orig_exit+1, 2 tail signals capped at 2026-12-11 delta=0; net=gross-cost no f; delta=delayed_net-orig_net "
          "per signal, cost-invariant; capital occupation/blocking NOT accounted; this item uses ONLY 2026-entry subset; "
          "best5pct primary k=ceil(0.05*n), floor k printed as sensitivity; year=entry year; 2026 to 12-11 partial")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1098 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          f"yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    # ---- portfolio layers (P2 contrast only, asserted vs 1047/1083) ----
    bys = {1: w4_events(p, a, b), 2: w4_events_param(p, a, b, 2)}
    assert bys[1] == w4_events_param(p, a, b, 1)
    for hold in (1, 2):
        print(f"EVENTS1098 hold=en+{hold} signals={sum(len(v) for v in bys[hold].values())} signal_days={len(bys[hold])}")
        for cost in COSTS:
            eqs, ntr = [], []
            for sd in range(30):
                eq, tr = run_w4(p, a, b, cost, sd, bys[hold]); eqs.append(eq); ntr.append(len(tr))
            tm = float(np.median([e[-1] for e in eqs]))
            assert abs(tm - EXPECTED_PORT[(hold, cost)]) < 5e-5, (hold, cost, tm)
            print(f"PORT1098 hold=en+{hold} cost={cost:.3%} ntr_med={np.median(ntr):.0f} term_med={tm:.4f} mdd_med={np.median([mdd(e) for e in eqs]):.4f} expected1047_1083={EXPECTED_PORT[(hold,cost)]:.4f}")
            if cost == 0.005:
                summarize(f"w4_en{hold}_1098", eqs, dates, ret_yrs, ew_w)

    # ---- event paired layer, all signals (for share-of-all) ----
    rows = []
    for en, lst in sorted(bys[1].items()):
        for i, op, x in lst:
            px = p.O[en, i]
            y = x + 1
            while y < p.T and (not np.isfinite(p.C[y, i]) or (p.valid[y, i] and p.R[y, i] <= -0.095)): y += 1
            capped = y >= p.T; y = min(y, b)
            rows.append(dict(en=en, i=i, x=x, y=y, capped=capped,
                             g0=p.Cf[x, i]/px - 1, g1=p.Cf[y, i]/px - 1,
                             yr=int(p.days[en][:4]), mo=p.days[en][:7]))
    assert len(rows) == 255 and sum(r['capped'] for r in rows) == 2
    n0 = np.array([r['g0'] - 0.005 for r in rows]); n1 = np.array([r['g1'] - 0.005 for r in rows]); d = n1 - n0
    print(f"EVENT1098 cost=0.500% n=255 orig {desc(n0)}")
    print(f"EVENT1098 cost=0.500% n=255 delayed {desc(n1)}")
    print(f"EVENT1098 cost=0.500% delta {desc(d)} delta_pos_share={(d>0).mean():.4f}")

    # ---- 2026 subset: head dependence ----
    idx26 = np.array([k for k, r in enumerate(rows) if r['yr'] == 2026])
    d26, o26, l26 = d[idx26], n0[idx26], n1[idx26]
    order = idx26[np.argsort(-d26)]           # global row ids, best delta first
    ds = d[order]                              # 2026 deltas sorted desc
    n = len(idx26); k_ceil = math.ceil(0.05 * n); k_floor = math.floor(0.05 * n)
    print(f"Y2026_1098 n={n} orig {desc(o26)}")
    print(f"Y2026_1098 n={n} delayed {desc(l26)}")
    print(f"Y2026_1098 n={n} delta {desc(d26)} delta_pos={(d26>0).sum()}/{n} "
          f"delta_pos_share={(d26>0).mean():.4f} delta_sum_share_of_all={d26.sum()/d.sum():+.4f} "
          f"k_best5pct_ceil={k_ceil} k_best5pct_floor={k_floor}")
    for rank, k in enumerate(order[:6], 1):
        r = rows[k]
        print(f"TOP2026_1098 rank={rank} entry={p.days[r['en']]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} "
              f"sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f} "
              f"cum_top{rank}_sum={ds[:rank].sum():+.4f} cum_top{rank}_share_of_2026sum={ds[:rank].sum()/ds.sum():.4f}")
    def ex_line(lab, k):
        rem = ds[k:]; rem_rows = order[k:]
        print(f"EX2026_1098 {lab} k_removed={k} removed_sum={ds[:k].sum():+.4f} "
              f"removed_share_of_2026sum={ds[:k].sum()/ds.sum():.4f} "
              f"remaining_n={len(rem)} remaining_delta_sum={rem.sum():+.4f} "
              f"remaining_delta_mean={rem.mean():+.4f} remaining_delta_med={np.median(rem):+.4f} "
              f"remaining_delta_p10={np.percentile(rem,10):+.4f} remaining_delta_p90={np.percentile(rem,90):+.4f} "
              f"remaining_delta_pos={(rem>0).sum()}/{len(rem)} remaining_delta_pos_share={(rem>0).mean():.4f} "
              f"remaining_orig_mean={n0[rem_rows].mean():+.4f} remaining_delayed_mean={n1[rem_rows].mean():+.4f} "
              f"mean_retained_vs_full={rem.mean()/ds.mean():.4f} direction={'positive' if rem.mean()>0 else 'non-positive'}")
        return rem
    ex_line("ex_best3", 3)
    ex_line("ex_best5pct_ceil", k_ceil)
    ex_line("ex_best5pct_floor_sensitivity", k_floor)
    ex_line("ex_best5_for1083check", 5)

    # ---- 1098: top5 composition (months / magnitude / orig vs delayed / timing) ----
    top5 = order[:5]; rest = order[5:]
    EXP_TOP5 = [("2026-08-05","sz001267",0.2481,0.3734,0.1253),
                ("2026-03-27","sz002361",0.2429,0.3677,0.1248),
                ("2026-03-04","sh603778",0.0351,0.1395,0.1043),
                ("2026-08-31","sh605006",-0.0415,0.0548,0.0963),
                ("2026-08-19","sh600367",-0.0677,0.0261,0.0938)]  # 1088 TOP2026 rows, 4dp
    for rank,k in enumerate(top5,1):
        r=rows[k]; e=EXP_TOP5[rank-1]
        assert p.days[r['en']]==e[0] and p.syms[r['i']]==e[1], (rank,p.days[r['en']],p.syms[r['i']],e)
        assert abs(n0[k]-e[2])<5e-5 and abs(n1[k]-e[3])<5e-5 and abs(d[k]-e[4])<5e-5, (rank,n0[k],n1[k],d[k],e)
        cls = "orig_pos_to_more_pos" if n0[k]>0 else ("orig_neg_to_pos_flip" if n1[k]>0 else "orig_neg_stays_neg")
        print(f"HEAD5_1098 rank={rank} entry={p.days[r['en']]} entry_month={p.days[r['en']][:7]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} delayed_month={p.days[r['y']][:7]} sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f} share_of_2026_delta_sum={d[k]/ds.sum():.4f} share_of_top5_delta={d[k]/ds[:5].sum():.4f} delta_x_2026mean={d[k]/ds.mean():.4f} delta_x_2026p90={d[k]/np.percentile(ds,90):.4f} class={cls}")
    o5,l5,d5 = n0[top5], n1[top5], d[top5]
    print(f"HEAD5AGG_1098 n=5 delta_sum={d5.sum():+.4f} delta_mean={d5.mean():+.4f} delta_med={np.median(d5):+.4f} delta_min={d5.min():+.4f} delta_max={d5.max():+.4f} delta_range={d5.max()-d5.min():.4f} max_min_ratio={d5.max()/d5.min():.4f} share_of_2026_delta_sum={d5.sum()/ds.sum():.4f} orig_sum={o5.sum():+.4f} orig_mean={o5.mean():+.4f} orig_med={np.median(o5):+.4f} orig_pos={(o5>0).sum()}/5 orig_neg={(o5<0).sum()}/5 delayed_sum={l5.sum():+.4f} delayed_mean={l5.mean():+.4f} delayed_med={np.median(l5):+.4f} delayed_pos={(l5>0).sum()}/5 neg_to_pos_flip={int(((o5<0)&(l5>0)).sum())} pos_to_more_pos={int(((o5>0)&(l5>o5)).sum())}")
    print(f"REST88_1098 n={len(rest)} delta_sum={d[rest].sum():+.4f} delta_mean={d[rest].mean():+.4f} delta_med={np.median(d[rest]):+.4f} orig_mean={n0[rest].mean():+.4f} delayed_mean={n1[rest].mean():+.4f} head5_delta_mean_x_rest={d5.mean()/d[rest].mean():.4f}")
    # monthly denominator: all 2026 entries by entry month
    months = sorted(set(rows[k]['mo'] for k in idx26))
    top5_months = [rows[k]['mo'] for k in top5]
    from collections import Counter
    cnt5 = Counter(top5_months)
    for mo in months:
        mk = np.array([k for k in idx26 if rows[k]['mo']==mo])
        t5k = np.array([k for k in top5 if rows[k]['mo']==mo], dtype=int)
        exk = np.array([k for k in mk if k not in set(top5.tolist())], dtype=int)
        print(f"MONTH1098 month={mo} n={len(mk)} n_share_of_93={len(mk)/n:.4f} delta_sum={d[mk].sum():+.4f} delta_mean={d[mk].mean():+.4f} delta_pos={(d[mk]>0).sum()}/{len(mk)} delta_share_of_2026sum={d[mk].sum()/ds.sum():+.4f} orig_mean={n0[mk].mean():+.4f} delayed_mean={n1[mk].mean():+.4f} top5_count={len(t5k)} top5_delta_sum={(d[t5k].sum() if len(t5k) else 0.0):+.4f} top5_share_of_month_delta={(d[t5k].sum()/d[mk].sum() if len(t5k) and d[mk].sum()!=0 else 0.0):+.4f} ex_top5_n={len(exk)} ex_top5_delta_sum={d[exk].sum():+.4f} ex_top5_delta_mean={d[exk].mean():+.4f}")
    distinct = sorted(cnt5)
    hhi_count = sum((c/5)**2 for c in cnt5.values())
    # delta-weighted month shares within top5
    mshare = {mo: float(d[[k for k in top5 if rows[k]['mo']==mo]].sum()/d5.sum()) for mo in distinct}
    hhi_delta = sum(v*v for v in mshare.values())
    head_month_idx = np.array([k for k in idx26 if rows[k]['mo'] in distinct])
    print(f"CONC1098 top5_distinct_entry_months={len(distinct)} months={','.join(distinct)} counts=" + ",".join(f"{mo}:{cnt5[mo]}" for mo in distinct) + f" max_month_count_share={max(cnt5.values())/5:.4f} hhi_count={hhi_count:.4f} hhi_delta_weighted={hhi_delta:.4f} delta_share_by_month=" + ",".join(f"{mo}:{mshare[mo]:.4f}" for mo in distinct) + f" months_present_in_93={len(months)} head_months_n={len(head_month_idx)} head_months_n_share={len(head_month_idx)/n:.4f} head_months_delta_sum={d[head_month_idx].sum():+.4f} head_months_delta_share={d[head_month_idx].sum()/ds.sum():+.4f} top5_share_of_head_months_delta={d5.sum()/d[head_month_idx].sum():.4f}")
    # timing sorted by entry
    by_entry = sorted(top5, key=lambda k: rows[k]['en'])
    import datetime as _dt
    edates=[_dt.date.fromisoformat(p.days[rows[k]['en']]) for k in by_entry]
    gaps=[(edates[i+1]-edates[i]).days for i in range(len(edates)-1)]
    print("TIMING1098 by_entry=" + ",".join(f"{p.days[rows[k]['en']]}:{p.syms[rows[k]['i']]}:delta{d[k]:+.4f}" for k in by_entry) + f" span_days={(edates[-1]-edates[0]).days} gaps_days={','.join(str(g) for g in gaps)} mar_pair_span_days={(edates[1]-edates[0]).days} aug_trio_span_days={(edates[-1]-edates[2]).days} inter_cluster_gap_days={(edates[2]-edates[1]).days}")
    assert len(distinct)==2 and cnt5.get("2026-08")==3 and cnt5.get("2026-03")==2
    assert abs(d5.sum()/ds.sum()-0.7924)<5e-5

    # ---- reconciliation assertions vs 1083 2026 ----
    got = dict(n=n, orig_mean=o26.mean(), orig_med=np.median(o26), orig_p10=np.percentile(o26, 10),
               delayed_mean=l26.mean(), delayed_med=np.median(l26), delayed_p10=np.percentile(l26, 10),
               delta_mean=d26.mean(), delta_med=np.median(d26), delta_p10=np.percentile(d26, 10),
               delta_p90=np.percentile(d26, 90), delta_pos=int((d26 > 0).sum()), delta_sum=d26.sum(),
               delta_sum_share_of_all=d26.sum()/d.sum(), top1_share=ds[0]/ds.sum(),
               top3_share=ds[:3].sum()/ds.sum(), top5_share=ds[:5].sum()/ds.sum(),
               ex_top3_delta_mean=ds[3:].mean(), ex_top5_delta_mean=ds[5:].mean())
    for key, exp in EXP1083.items():
        tol = 0 if key in ("n", "delta_pos") else 5e-5
        assert abs(got[key] - exp) <= tol, (key, got[key], exp)
    print("ASSERT1098 vs1083_2026 " + " ".join(
        f"{k}={got[k]:+.4f}/exp{EXP1083[k]:+.4f}" if isinstance(EXP1083[k], float) else f"{k}={got[k]}/exp{EXP1083[k]}"
        for k in EXP1083) + " ALL_MATCH_4DP")
    print("TRIALS1098 trials=1; descriptive top5 composition of 2026 delay-1-day paired gain only "
          "(months/magnitude/orig-vs-delayed/timing concentration, ex-best lines inherited from 1088 for reconciliation), 0 new parameters, 0 search, no rule change; en+2 portfolio layer is "
          "1033 post-hoc highest of 15 cells (inherited selection), historical ~15000 parameter sets; "
          "capital occupation/blocking not in event layer")
    print("NOTE1098 2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "1079 local file absent (1083口径沿用); dividends/slippage beyond fixed cost/limit-down deferral fill/"
          "delisted tail unverified. Paper only, no orders.")
    print("DONE1098")

if __name__ == "__main__":
    main()
