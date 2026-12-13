#!/usr/bin/env python3
"""1996 R1 pool-split (S9A frozen) full P2 rerun, paper only, no orders.
ITEM selects the slice; all share the frozen prereg-43 S9A implementation
reused in 439/777/850/935/1325 (no new rule, no parameter search for selection):
  Fri close pool: main-board, C>=3, PIT non-ST, R[t]<9.5%, LU40>=6, r20>=0,
  C[t+10] finite (frozen buyable def, lookahead disclosed);
  split t+1 limit-up -> buy t+2 open (rel open in (-9.5%,+9.5%), 10k, lot100);
  sell en+5 close (missing/limit-down deferred <=60d). 30 seeds single ticket.
1393 yearly terminal/DD at 3 costs; 1394 pool-threshold neighbourhood +-20%
(LU40 6->5/8 integer equiv of 4.8/7.2; r20>=0 degenerate under scaling, shown
as -5pp/0/+5pp labelled non-scaling); 1395 extra slippage 1%/2% on top of
0.5% base (totals 1.5%/2.5%) + total-cost 1%/2% reads; 1396 capacity at 5%
of pre-entry 20d avg amount (PIT) and entry-day amount; 1397 limit-up-open
unbuyable exclusion recompute vs infeasible include-at-open counterfactual.
Panel: ~/workspace/helper981 Panel; data ~/workspace/helper942 *_v3_ext to
2026-12-11 (12-09..11 isST placeholder/amount NaN unverified). Offline.
"""
import os, hashlib, math, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import datetime
ITEM = 1996
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, mdd, stats, weekly_log = h.Panel, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float('nan'), float('nan')
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a))))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates); ew_rets = ew[1:] / ew[:-1] - 1
    print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} "
          f"seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
          + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))
    C, O, Cf, R, isST, AMT = p.C, p.O, p.Cf, p.R, p.ISST, p.AMT
    T, N = C.shape; yrs = np.array([int(x[:4]) for x in p.days])
    fri = [t for t, x in enumerate(p.days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
    entries = [t for t in fri if t >= 250 and t + 20 < T]
    ent = np.array(entries); W = len(entries)
    lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
    buyable = np.zeros((W, N), bool)
    for w, f in enumerate(entries):
        thr = np.where(isST[f-40:f], 0.048, 0.095)
        lu40[w] = (R[f-40:f] >= thr).sum(axis=0); ret20[w] = Cf[f] / Cf[f-20] - 1
        buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
    BASE = buyable & (R[ent] < 0.095)
    t1_lu = R[ent+1] >= np.where(isST[ent+1], 0.048, 0.095)
    jdx = np.arange(N)
    def defer_close(ex):
        ex = ex.copy()
        for _ in range(60):
            bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
            if not bad.any(): break
            ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
        return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
    def build(pool, include_limup=False):
        cand = {}; fun = dict(sig=0, noopen=0, limdown=0, limup=0, lot0=0, exitvoid=0)
        for w, t in enumerate(entries):
            en = t + 2
            sig = np.where(pool[w] & np.isfinite(C[t+1]) & t1_lu[w])[0]
            fun['sig'] += len(sig); lst = []
            if len(sig):
                o = O[en]; rel = o / C[t+1] - 1
                hi = 9.99 if include_limup else 0.095
                entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < hi)
                ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32)); ok &= entry_ok
                fun['noopen'] += int(np.sum(~np.isfinite(o[sig])))
                fun['limdown'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] <= -0.095)))
                fun['limup'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] >= 0.095)))
                fun['exitvoid'] += int(np.sum(entry_ok[sig] & ~ok[sig]))
                for i in sig:
                    if not ok[i]: continue
                    ep = O[en, i]; sh = int(10_000 // (ep * 100)) * 100
                    if sh <= 0:
                        fun['lot0'] += 1; continue
                    lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(sh * ep / 10_000),
                                    r_entry=float(C[ex[i], i] / ep - 1),
                                    yr=int(yrs[t]), fri=t, rel_open=float(rel[i])))
            cand[t] = lst
        return cand, fun
    def taken_list(cand, seed):
        rng = np.random.default_rng(seed); taken = []; free = entries[0]
        for t in entries:
            if t + 2 < free or t + 2 > b: continue
            c = cand.get(t, [])
            if not c: continue
            tr = dict(c[int(rng.integers(len(c)))]); taken.append(tr); free = tr['ex'] + 1
        return taken
    def equity(taken, cost):
        eq = np.ones(b - a + 1); cap = 1.0; ti = 0; cur = None
        for tt in range(a, b + 1):
            while ti < len(taken) and taken[ti]['en'] == tt:
                cur = (taken[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt <= z['ex']:
                    ep = O[z['en'], z['i']]
                    eq[tt-a] = base * (1 - z['f'] + z['f'] * Cf[tt, z['i']] / ep)
                    if tt == z['ex']:
                        cap = base * (1 + z['f'] * (z['r_entry'] - cost)); eq[tt-a] = cap; cur = None
                else:
                    cur = None; eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        return eq
    def summarize(tag, cand, cost, seeds=range(30), yearly_dd=False):
        eqs, ntrs = [], []
        for sd in seeds:
            tk = taken_list(cand, sd); eqs.append(equity(tk, cost)); ntrs.append(len(tk))
        eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:, -1])
        dm, d10, d90 = stats([mdd(e) for e in eqs])
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yr = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
              for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
        line = (f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                f"mdd_med={dm:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                + " ".join(f"yr{y}={yr[y]:.4f}" for y in yr)
                + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
                  f"ntr_med={np.median(ntrs):.1f}")
        if yearly_dd:
            ydd = {}
            for y in range(2021, 2027):
                idx = [k for k, d in enumerate(dates) if int(d[:4]) == y]
                ydd[y] = float(np.median([mdd(eqs[k, idx]) for k in range(len(eqs))]))
            line += " " + " ".join(f"yr{y}_mdd_med={ydd[y]:.4f}" for y in ydd)
        print(line)
        return eqs
    def event_stats(tag, cand, cost=0.005):
        ev = [tr for v in cand.values() for tr in v]
        wk = {}
        for t in sorted({tr['fri'] for tr in ev}):
            wk[t] = np.mean([tr['r_entry'] - cost for tr in cand[t]])
        n, mu, tv = tstat(list(wk.values()))
        net = np.array([tr['r_entry'] - cost for tr in ev])
        print(f"{tag} events={len(ev)} indep_weeks={n} net_mean={net.mean():.4f} "
              f"net_median={np.median(net):.4f} winrate={np.mean(net>0):.4f} "
              f"weekly_mean={mu:.4f} weekly_t={tv:.2f}")
        return ev
    S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
    main_cand, fun = build(S9)
    ev = event_stats(f"FUNNEL{ITEM}", main_cand)
    print(f"FUNNEL{ITEM} signals={fun['sig']} buyable={len(ev)} skip noopen={fun['noopen']} "
          f"limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
          f"pool_fridays={W} {p.days[entries[0]]}..{p.days[entries[-1]]} "
          f"entry {p.days[min(t['en'] for t in ev)]}..{p.days[max(t['en'] for t in ev)]}")

    # 1996: full P2 rerun of frozen S9A: 3 costs, segments, yearly, EW+random
    # controls, weekly t, rolling pseudo-OOS (rule frozen, no re-estimation;
    # rule was selected on full sample so NOT true OOS), delisted funnel.
    eqs_by_cost={}
    for cost in (0.0025, 0.005, 0.01):
        eqs_by_cost[cost]=summarize("R1_1996", main_cand, cost, yearly_dd=True)
        event_stats(f"EVENT1996@{cost:.3%}", main_cand, cost)
    # random control: same Fridays/timing/hold/cost, pick uniformly from
    # buyable base universe (no LU40/r20/t+1-LU split), 30 seeds, sequential
    # single ticket. build() applies t1_lu split, so build random cand manually
    # by reusing build on BASE with t1_lu forced True via pool trick is wrong;
    # instead construct directly:
    rand_cand={}
    for w,t in enumerate(entries):
        en=t+2; lst=[]
        sig=np.where(BASE[w] & np.isfinite(C[t+1]))[0]
        if len(sig):
            o=O[en]; rel=o/C[t+1]-1
            entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
            ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
            for i in sig:
                if not ok[i]: continue
                ep=O[en,i]; sh=int(10_000//(ep*100))*100
                if sh<=0: continue
                lst.append(dict(en=en,ex=int(ex[i]),i=int(i),f=float(sh*ep/10_000),
                                r_entry=float(C[ex[i],i]/ep-1),yr=int(yrs[t]),fri=t,
                                rel_open=float(rel[i])))
        rand_cand[t]=lst
    print(f"RAND1996 pool_fridays={W} cand_total={sum(len(v) for v in rand_cand.values())} "
          f"weeks_with_cand={sum(1 for v in rand_cand.values() if v)}")
    for cost in (0.0025,0.005,0.01):
        reqs=summarize("RAND1996", rand_cand, cost)
        # paired weekly diff R1 - random, same seed index
        dts=[]
        for k in range(30):
            lw=weekly_log(eqs_by_cost[cost][k],dates); rw=weekly_log(reqs[k],dates)
            df=pd.concat([lw,rw],axis=1,join='inner').dropna()
            dts.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values)[2])
        print(f"RAND1996 cost={cost:.3%} vsRAND_weekly_diff_t_med={np.median(dts):.2f}")
    # rolling pseudo-OOS: train=prior 3y, test=next year, rule frozen (no
    # parameter re-estimation exists to do); per-seed test-year factors.
    for cost in (0.0025,0.005,0.01):
        eqs=eqs_by_cost[cost]; rets=eqs[:,1:]/eqs[:,:-1]-1
        parts=[]
        for y in (2024,2025,2026):
            f=np.array([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])
            parts.append(f)
            print(f"ROLL1996 cost={cost:.3%} train{y-3}-{y-1} test{y} "
                  f"factor_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f}")
        cum=parts[0]*parts[1]*parts[2]
        print(f"ROLL1996 cost={cost:.3%} test2024-26_cum_med={np.median(cum):.4f} "
              f"p10={np.percentile(cum,10):.4f} p90={np.percentile(cum,90):.4f} "
              f"note=frozen-rule pseudo-OOS, rule selected on full sample, not true OOS")
    # delisted funnel: last finite close well before panel end
    last=np.full(N,-1)
    fin=np.isfinite(C)
    for i in range(N):
        idx=np.where(fin[:,i])[0]
        if len(idx): last[i]=idx[-1]
    dead=(last>=0)&(last<b-20)
    print(f"DELIST1996 universe={N} main={int(p.main.sum())} no_rows={int((last<0).sum())} "
          f"last_trade_gt20d_before_end={int(dead.sum())} panel_end={dates[-1]}")
    ev_idx=np.array(sorted({t['i'] for t in ev}))
    print(f"DELIST1996 r1_event_stocks={len(ev_idx)} of_which_dead_by_above={int(dead[ev_idx].sum())} "
          f"r1_events_in_dead={int(sum(1 for t in ev if dead[t['i']]))} "
          f"note=buyable def C[t+10] finite excludes names dying within 10d of pool date; "
          f"final-crash completeness unverified")
    # checks
    terms=[float(np.median(eqs_by_cost[c][:,-1])) for c in (0.0025,0.005,0.01)]
    checks=[]
    checks.append(("funnel_signals_eq_buyable_plus_skips",
                   fun['sig']==len(ev)+fun['noopen']+fun['limdown']+fun['limup']+fun['lot0']+fun['exitvoid']))
    checks.append(("cost_monotonic_terminal", terms[0]>=terms[1]>=terms[2]))
    checks.append(("terminal_0.5pct_below_1", terms[1]<1))
    checks.append(("seeds_30_each_cost", all(eqs_by_cost[c].shape[0]==30 for c in eqs_by_cost)))
    checks.append(("random_cand_nonempty", sum(len(v) for v in rand_cand.values())>0))
    checks.append(("delist_counts_sane", 0<=int(dead.sum())<=N))
    for nm,ok in checks: print(f"CHECK1996 {nm}={'PASS' if ok else 'FAIL'}")
    print(f"CHECKS1996 {sum(ok for _,ok in checks)}/{len(checks)} PASS")
    assert all(ok for _,ok in checks)
    print(f"TRIALS{ITEM} 0 new parameters selected; frozen S9A slices only; "
          "historical selection of S9A on same sample applies; not OOS")
    print(f"NOTE{ITEM} buyable def requires C[t+10] finite (frozen lookahead); "
          "2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash, "
          "dividend adjustment, minute-level fill unverified. Paper only, no orders.")
    print(f"DONE{ITEM}")

if __name__ == "__main__":
    main()
