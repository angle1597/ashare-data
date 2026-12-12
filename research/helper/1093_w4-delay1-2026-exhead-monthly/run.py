#!/usr/bin/env python3
"""1093 W4 delay-1-day 2026 ex-head monthly direction (paper only, descriptive).

1088 ex-best-5 (ceil 5pct) remaining 88 trades: monthly (entry month)
delta sign/mean only. No rule change. Reconciled vs 1088 remaining mean
+0.0016 (also sum +0.1426, n=88). Portfolio en+1/en+2 recomputed only
for P2 fixed table, asserted vs 1047/1083/1088. Engine helper981,
panel helper942 ext to 2026-12-11. Offline."""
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
    for f in p.files: print(f"MANIFEST1093 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1093 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1093 event paired (1079/1083口径): 255 frozen W4 signals, delayed exit=first non-missing/non-limitdown "
          "day >=orig_exit+1, 2 tail signals capped at 2026-12-11 delta=0; net=gross-cost no f; delta=delayed_net-orig_net "
          "per signal, cost-invariant; capital occupation/blocking NOT accounted; this item uses ONLY 2026-entry subset; "
          "best5pct primary k=ceil(0.05*n), floor k printed as sensitivity; 1093 monthly=entry month of remaining 88 after ex-best5; year=entry year; 2026 to 12-11 partial")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1093 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          f"yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    # ---- portfolio layers (P2 contrast only, asserted vs 1047/1083) ----
    bys = {1: w4_events(p, a, b), 2: w4_events_param(p, a, b, 2)}
    assert bys[1] == w4_events_param(p, a, b, 1)
    for hold in (1, 2):
        print(f"EVENTS1093 hold=en+{hold} signals={sum(len(v) for v in bys[hold].values())} signal_days={len(bys[hold])}")
        for cost in COSTS:
            eqs, ntr = [], []
            for sd in range(30):
                eq, tr = run_w4(p, a, b, cost, sd, bys[hold]); eqs.append(eq); ntr.append(len(tr))
            tm = float(np.median([e[-1] for e in eqs]))
            assert abs(tm - EXPECTED_PORT[(hold, cost)]) < 5e-5, (hold, cost, tm)
            print(f"PORT1093 hold=en+{hold} cost={cost:.3%} ntr_med={np.median(ntr):.0f} term_med={tm:.4f} mdd_med={np.median([mdd(e) for e in eqs]):.4f} expected1047_1083={EXPECTED_PORT[(hold,cost)]:.4f}")
            if cost == 0.005:
                summarize(f"w4_en{hold}_1093", eqs, dates, ret_yrs, ew_w)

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
    print(f"EVENT1093 cost=0.500% n=255 orig {desc(n0)}")
    print(f"EVENT1093 cost=0.500% n=255 delayed {desc(n1)}")
    print(f"EVENT1093 cost=0.500% delta {desc(d)} delta_pos_share={(d>0).mean():.4f}")

    # ---- 2026 subset: head dependence ----
    idx26 = np.array([k for k, r in enumerate(rows) if r['yr'] == 2026])
    d26, o26, l26 = d[idx26], n0[idx26], n1[idx26]
    order = idx26[np.argsort(-d26)]           # global row ids, best delta first
    ds = d[order]                              # 2026 deltas sorted desc
    n = len(idx26); k_ceil = math.ceil(0.05 * n); k_floor = math.floor(0.05 * n)
    print(f"Y2026_1093 n={n} orig {desc(o26)}")
    print(f"Y2026_1093 n={n} delayed {desc(l26)}")
    print(f"Y2026_1093 n={n} delta {desc(d26)} delta_pos={(d26>0).sum()}/{n} "
          f"delta_pos_share={(d26>0).mean():.4f} delta_sum_share_of_all={d26.sum()/d.sum():+.4f} "
          f"k_best5pct_ceil={k_ceil} k_best5pct_floor={k_floor}")
    for rank, k in enumerate(order[:6], 1):
        r = rows[k]
        print(f"TOP2026_1093 rank={rank} entry={p.days[r['en']]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} "
              f"sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f} "
              f"cum_top{rank}_sum={ds[:rank].sum():+.4f} cum_top{rank}_share_of_2026sum={ds[:rank].sum()/ds.sum():.4f}")
    def ex_line(lab, k):
        rem = ds[k:]; rem_rows = order[k:]
        print(f"EX2026_1093 {lab} k_removed={k} removed_sum={ds[:k].sum():+.4f} "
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


    # ---- 1093: remaining 88 after ex-best5, by entry month ----
    rem_rows = order[5:]; rem_d = d[rem_rows]
    assert len(rem_rows) == 88
    assert abs(rem_d.mean() - 0.0016) <= 5e-5, rem_d.mean()
    assert abs(rem_d.sum() - 0.1426) <= 5e-5, rem_d.sum()
    assert abs(np.median(rem_d) - 0.0040) <= 5e-5
    assert int((rem_d > 0).sum()) == 45
    print(f"REM1093 ex_best5 remaining_n={len(rem_rows)} remaining_delta_sum={rem_d.sum():+.4f} "
          f"remaining_delta_mean={rem_d.mean():+.4f} exp1088_mean=+0.0016 exp1088_sum=+0.1426 "
          f"remaining_delta_med={np.median(rem_d):+.4f} remaining_delta_pos={(rem_d>0).sum()}/{len(rem_rows)} "
          f"remaining_orig_mean={n0[rem_rows].mean():+.4f} remaining_delayed_mean={n1[rem_rows].mean():+.4f} MATCH_1088_4DP")
    removed_set = set(int(k) for k in order[:5])
    month_sums = []
    pos_months = neg_months = zero_months = empty_months = 0
    for mm in range(1, 13):
        tag = f"2026-{mm:02d}"
        full_k = [int(k) for k in idx26 if rows[k]['mo'] == tag]
        rem_k = [int(k) for k in rem_rows if rows[k]['mo'] == tag]
        rem_removed = [k for k in full_k if k in removed_set]
        if rem_k:
            v = d[np.array(rem_k)]; month_sums.append(v.sum())
            sign = "positive" if v.mean() > 0 else ("negative" if v.mean() < 0 else "zero")
            if sign == "positive": pos_months += 1
            elif sign == "negative": neg_months += 1
            else: zero_months += 1
            print(f"MONTH1093 month={tag} n_full={len(full_k)} n_removed_best5={len(rem_removed)} n_remaining={len(rem_k)} "
                  f"delta_sum={v.sum():+.4f} delta_mean={v.mean():+.4f} delta_med={np.median(v):+.4f} "
                  f"delta_pos={(v>0).sum()}/{len(v)} delta_pos_share={(v>0).mean():.4f} sign={sign} "
                  f"orig_mean={n0[np.array(rem_k)].mean():+.4f} delayed_mean={n1[np.array(rem_k)].mean():+.4f}")
        else:
            empty_months += 1
            print(f"MONTH1093 month={tag} n_full={len(full_k)} n_removed_best5={len(rem_removed)} n_remaining=0 "
                  f"delta_sum=+0.0000 delta_mean=nan delta_med=nan delta_pos=0/0 sign=no_sample")
    assert abs(sum(month_sums) - rem_d.sum()) < 1e-9
    print(f"MONTHSUM1093 months_positive={pos_months} months_negative={neg_months} months_zero={zero_months} "
          f"months_no_sample={empty_months} sum_monthly_delta={sum(month_sums):+.4f} remaining_delta_sum={rem_d.sum():+.4f} "
          f"remaining_delta_mean={rem_d.mean():+.4f} n_remaining=88 RECONCILED")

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
    print("ASSERT1093 vs1083_2026 " + " ".join(
        f"{k}={got[k]:+.4f}/exp{EXP1083[k]:+.4f}" if isinstance(EXP1083[k], float) else f"{k}={got[k]}/exp{EXP1083[k]}"
        for k in EXP1083) + " ALL_MATCH_4DP")
    print("TRIALS1093 trials=1; descriptive monthly direction of 2026 delay-1-day paired gain after ex-best5 only "
          "(remaining 88 by entry month), 0 new parameters, 0 search, no rule change; en+2 portfolio layer is "
          "1033 post-hoc highest of 15 cells (inherited selection), historical ~15000 parameter sets; "
          "capital occupation/blocking not in event layer")
    print("NOTE1093 2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "1079 local file absent (1083口径沿用); dividends/slippage beyond fixed cost/limit-down deferral fill/"
          "delisted tail unverified. Paper only, no orders.")
    print("DONE1093")

if __name__ == "__main__":
    main()
