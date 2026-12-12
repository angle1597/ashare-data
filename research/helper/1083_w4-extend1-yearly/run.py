#!/usr/bin/env python3
"""1083 W4 delay-exit-1-day yearly direction + 2026 contrast (paper only).

1079 (given): delaying W4 exit by 1 day, event-layer net mean +0.0110 vs
original +0.0069, but p10 worse, capital occupation NOT accounted.
This item only splits that paired gain by entry year and contrasts 2026;
no rule change, no parameter search, trials=1.

Event paired layer (1079 reproduction attempt): all 255 frozen W4 signals
(981 w4_events), entry open en, original exit x = first day >=en+1 not
missing/limit-down; delayed exit = first day >=x+1 not missing/limit-down
(literal +1 trading day from actual exit, same defer rule). 2 signals
entered 2026-12-10 have delayed exit beyond panel end 2026-12-11: capped
at 2026-12-11 (= original exit, delta=0), flagged. net = gross - cost
(no 1wan lot fraction f; this reproduces 1079 original mean 0.0069 at
4dp; f-weighted version printed as sensitivity). Same signals both legs,
so blocking/capital occupation/selection cascade are NOT accounted --
that is the separate portfolio en+2 layer (1033/1047, exit scheduled
en+2, single ticket, 131 trades/seed), recomputed here only as P2
contrast and asserted vs 1047 terminals. The two layers must not be
mixed: event delta is per-signal arithmetic, portfolio en+2 mixes
fewer trades/blocking and is a post-hoc highest cell of 1033's 15.

Engine imported from ~/workspace/helper981/run.py; panel helper942 ext
2021-01-04..2026-12-11 (2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified). 30 seeds, costs 0.25/0.5/1%.
Year = entry year. Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4, w4_events = h.Panel, h.run_w4, h.w4_events
summarize, weekly_log, mdd = h.summarize, h.weekly_log, h.mdd
COSTS = [0.0025, 0.005, 0.01]
EXPECTED = {(1, 0.0025): 4.8644, (1, 0.005): 3.4146, (1, 0.01): 1.6782,
            (2, 0.0025): 6.6627, (2, 0.005): 4.9594, (2, 0.01): 2.7422}  # 1047

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def w4_events_param(p, a, b, hold):
    # Copy of 1047/1033 w4_events_param with rp_cap=0.5, band[0.96,0.97] fixed.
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
    for f in p.files: print(f"MANIFEST1083 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1083 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1083 event paired: 255 frozen signals, delayed exit=first non-missing/non-limitdown day >=orig_exit+1, "
          "2 tail signals capped at 2026-12-11 delta=0; net=gross-cost no f (1079口径); capital occupation/blocking NOT accounted; "
          "portfolio en+2 (scheduled en+2, single ticket) separate layer asserted vs 1047; year=entry year; 2026 to 12-11 partial")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1083 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          f"yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    # ---- portfolio layers (P2 contrast only) ----
    bys = {1: w4_events(p, a, b), 2: w4_events_param(p, a, b, 2)}
    assert bys[1] == w4_events_param(p, a, b, 1)
    for hold in (1, 2):
        print(f"EVENTS1083 hold=en+{hold} signals={sum(len(v) for v in bys[hold].values())} signal_days={len(bys[hold])}")
        for cost in COSTS:
            eqs, ntr = [], []
            for sd in range(30):
                eq, tr = run_w4(p, a, b, cost, sd, bys[hold]); eqs.append(eq); ntr.append(len(tr))
            tm = float(np.median([e[-1] for e in eqs]))
            assert abs(tm - EXPECTED[(hold, cost)]) < 5e-5, (hold, cost, tm)
            print(f"PORT1083 hold=en+{hold} cost={cost:.3%} ntr_med={np.median(ntr):.0f} term_med={tm:.4f} mdd_med={np.median([mdd(e) for e in eqs]):.4f} expected1047={EXPECTED[(hold,cost)]:.4f}")
            if cost == 0.005:
                summarize(f"w4_en{hold}_1083", eqs, dates, ret_yrs, ew_w)

    # ---- event paired layer ----
    rows = []
    for en, lst in sorted(bys[1].items()):
        for i, op, x in lst:
            px = p.O[en, i]; sh = int(10000 // (px * 100)) * 100
            f = sh * px / 10000 if sh > 0 else 0.0
            y = x + 1
            while y < p.T and (not np.isfinite(p.C[y, i]) or (p.valid[y, i] and p.R[y, i] <= -0.095)): y += 1
            capped = y >= p.T; y = min(y, b)
            rows.append(dict(en=en, i=i, x=x, y=y, capped=capped, f=f,
                             g0=p.Cf[x, i]/px - 1, g1=p.Cf[y, i]/px - 1,
                             yr=int(p.days[en][:4]), mo=p.days[en][:7]))
    assert len(rows) == 255 and sum(r['capped'] for r in rows) == 2
    for cost in COSTS:
        n0 = np.array([r['g0'] - cost for r in rows]); n1 = np.array([r['g1'] - cost for r in rows])
        print(f"EVENT1083 cost={cost:.3%} n=255 orig {desc(n0)}")
        print(f"EVENT1083 cost={cost:.3%} n=255 delayed {desc(n1)}")
        print(f"EVENT1083 cost={cost:.3%} delta {desc(n1-n0)} delta_pos_share={(n1-n0>0).mean():.4f}")
    n0 = np.array([r['g0'] - 0.005 for r in rows]); n1 = np.array([r['g1'] - 0.005 for r in rows]); d = n1 - n0
    fw0 = np.array([r['f']*(r['g0']-0.005) for r in rows]); fw1 = np.array([r['f']*(r['g1']-0.005) for r in rows])
    print(f"EVENTFW1083 cost=0.500% f-weighted orig {desc(fw0)}")
    print(f"EVENTFW1083 cost=0.500% f-weighted delayed {desc(fw1)} delta_mean={np.mean(fw1-fw0):+.4f}")
    print(f"ASSERT1083 orig_mean={n0.mean():.4f} expected1079=0.0069 delayed_mean={n1.mean():.4f} given1079=0.0110 "
          f"diff={n1.mean()-0.0110:+.4f} orig_p10={np.percentile(n0,10):.4f} delayed_p10={np.percentile(n1,10):.4f} "
          f"p10_worse={bool(np.percentile(n1,10) < np.percentile(n0,10))} capped_tail=2")
    assert abs(n0.mean() - 0.0069) < 5e-5 and np.percentile(n1, 10) < np.percentile(n0, 10)

    # ---- yearly / segment direction ----
    groups = [(str(y), [k for k, r in enumerate(rows) if r['yr'] == y]) for y in range(2021, 2027)]
    groups += [("2021-23", [k for k, r in enumerate(rows) if r['yr'] <= 2023]),
               ("2024-26", [k for k, r in enumerate(rows) if r['yr'] >= 2024]),
               ("2021-25", [k for k, r in enumerate(rows) if r['yr'] <= 2025]),
               ("ALL", list(range(len(rows))))]
    for name, idx in groups:
        idx = np.array(idx)
        print(f"YEAR1083 {name} n={len(idx)} orig_mean={n0[idx].mean():+.4f} orig_med={np.median(n0[idx]):+.4f} "
              f"orig_p10={np.percentile(n0[idx],10):+.4f} orig_win={(n0[idx]>0).mean():.4f} "
              f"delayed_mean={n1[idx].mean():+.4f} delayed_med={np.median(n1[idx]):+.4f} "
              f"delayed_p10={np.percentile(n1[idx],10):+.4f} delayed_win={(n1[idx]>0).mean():.4f} "
              f"delta_mean={d[idx].mean():+.4f} delta_med={np.median(d[idx]):+.4f} "
              f"delta_p10={np.percentile(d[idx],10):+.4f} delta_p90={np.percentile(d[idx],90):+.4f} "
              f"delta_pos={(d[idx]>0).sum()}/{len(idx)} delta_pos_share={(d[idx]>0).mean():.4f} "
              f"delta_sum={d[idx].sum():+.4f} delta_sum_share_of_all={d[idx].sum()/d.sum():+.4f}")
    # 2026 monthly + concentration
    for mo in sorted(set(r['mo'] for r in rows if r['yr'] == 2026)):
        idx = np.array([k for k, r in enumerate(rows) if r['mo'] == mo])
        print(f"MON2026_1083 {mo} n={len(idx)} orig_mean={n0[idx].mean():+.4f} delayed_mean={n1[idx].mean():+.4f} "
              f"delta_mean={d[idx].mean():+.4f} delta_med={np.median(d[idx]):+.4f} delta_pos={(d[idx]>0).sum()}/{len(idx)} delta_sum={d[idx].sum():+.4f}")
    order = np.argsort(-d)
    for rank, k in enumerate(order[:5], 1):
        r = rows[k]
        print(f"TOPDELTA1083 rank={rank} entry={p.days[r['en']]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} "
              f"sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f}")
    for rank, k in enumerate(order[-3:], 1):
        r = rows[k]
        print(f"BOTDELTA1083 rank={rank} entry={p.days[r['en']]} exit={p.days[r['x']]} delayed_exit={p.days[r['y']]} "
              f"sym={p.syms[r['i']]} orig_net={n0[k]:+.4f} delayed_net={n1[k]:+.4f} delta={d[k]:+.4f}")
    for lab, idx in [("ALL", np.arange(len(rows))), ("2026", np.array([k for k, r in enumerate(rows) if r['yr'] == 2026]))]:
        dd = np.sort(d[idx])[::-1]
        print(f"CONC1083 {lab} delta_sum={dd.sum():+.4f} top1_share={dd[0]/dd.sum():.4f} top3_share={dd[:3].sum()/dd.sum():.4f} "
              f"top5_share={dd[:5].sum()/dd.sum():.4f} ex_top3_delta_mean={dd[3:].mean():+.4f} ex_top5_delta_mean={dd[5:].mean():+.4f}")
    print("TRIALS1083 trials=1; descriptive yearly split of 1079 delay-1-day paired gain only, 0 new parameters, 0 search, "
          "no rule change; en+2 portfolio layer is 1033 post-hoc highest of 15 cells (inherited selection), "
          "historical ~15000 parameter sets; capital occupation/blocking not in event layer")
    print("NOTE1083 2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "1079 local file absent, delayed mean recomputed 0.0109 vs given 0.0110 diff -0.0001 unverified; "
          "dividends/slippage beyond fixed cost/limit-down deferral fill/delisted tail unverified. Paper only, no orders.")
    print("DONE1083")

if __name__ == "__main__":
    main()
