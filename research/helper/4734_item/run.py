#!/usr/bin/env python3
"""4734 R1 pool-split stratified by listing age (<3y / 3-10y / >10y), diagnostic only.
Mechanism (one line, pre-registered): young listings have unsettled float / less
overhead supply, old listings carry thick trapped-holder supply, so the sell
pressure R1 buys into at t+2 open after a t+1 limit-up may differ by listing age;
if every stratum still dies, R1 falsification is not a survivorship/age artifact.
R1 already falsified (1996 anchor term_med 0.0037 @0.5%); no parameter search,
no new rule selected: frozen S9A engine verbatim from 1996_task/run.py
(Fri close pool main-board C>=3 PIT non-ST R[t]<9.5% LU40>=6 r20>=0 C[t+10]
finite [frozen lookahead disclosed]; t+1 limit-up -> buy t+2 open rel in
(-9.5%,+9.5%), 10k lot100; sell en+5 close, missing/limit-down deferred <=60d;
30 seeds single ticket). Only change: candidate pool additionally restricted to
one listing-age stratum at pool Friday t, age=(t-ipoDate)/365.25 from
~/workspace/18w-work/data/meta.csv (real ipoDate, NOT panel-first-trade proxy).
Codes absent from meta.csv -> stratum 'unknown', counted, never imputed.
Controls: main-board EW gross + stratum-matched random (same Fridays/timing/
hold/cost, uniform from BASE pool of same stratum, 30 seeds).
Five lines (canonical, helper-run-20261211-1427): L1 term_med@0.5%>1.44;
 L2 seg21-23>1 and seg24-26>1; L3 p10@0.5%>1.0;
 L4 random increment (term_med - stratum-matched random term_med @0.5%)>0.2;
 L5 resample p10>1.0 (here: bootstrap over 30 seed terminals, 1000 draws,
 median-of-draw p10; exact historical resample unit unverified, disclosed).
formal_pass=1 only if a stratum passes 5/5 full AND both code-last-digit
odd/even halves pass 5/5 each (292 gate); otherwise 0. Paper only, no orders.
Panel helper942 *_v3_ext to 2026-12-11 (12-09..11 isST placeholder unverified).
"""
import os, hashlib, math, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import datetime, date
ITEM = 4734
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, mdd, stats, weekly_log = h.Panel, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float('nan'), float('nan')
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a))))

STRATA = ["lt3", "3to10", "gt10", "unknown"]

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    meta_path = os.path.expanduser('~/workspace/18w-work/data/meta.csv')
    print(f"MANIFEST {meta_path} sha256={sha(meta_path)} bytes={os.path.getsize(meta_path)}")
    meta = pd.read_csv(meta_path)
    meta['key'] = meta['code'].str.replace('.', '', regex=False)
    ipo = dict(zip(meta['key'], meta['ipoDate']))
    outd = dict(zip(meta['key'], meta['outDate']))
    ipo_ord = np.full(p.N, np.nan); has_out = np.zeros(p.N, bool)
    for i, s in enumerate(p.syms):
        v = ipo.get(s)
        if isinstance(v, str) and len(v) >= 10:
            ipo_ord[i] = date.fromisoformat(v[:10]).toordinal()
        ov = outd.get(s)
        has_out[i] = isinstance(ov, str) and len(ov) >= 10
    print(f"META rows={len(meta)} panel_N={p.N} ipo_covered={int(np.isfinite(ipo_ord).sum())} "
          f"ipo_missing={int((~np.isfinite(ipo_ord)).sum())} meta_outDate_present_in_panel={int(has_out.sum())} "
          f"meta_snapshot_date=unverified")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates); ew_rets = ew[1:] / ew[:-1] - 1
    print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} "
          f"seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
          + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))
    C, O, Cf, R, isST = p.C, p.O, p.Cf, p.R, p.ISST
    T, N = C.shape; yrs = np.array([int(x[:4]) for x in p.days])
    fri = [t for t, x in enumerate(p.days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
    entries = [t for t in fri if t >= 250 and t + 20 < T]
    ent = np.array(entries); W = len(entries)
    # listing age (years) at each pool Friday; NaN if ipo missing
    fri_ord = np.array([date.fromisoformat(p.days[t]).toordinal() for t in entries], float)
    age = (fri_ord[:, None] - ipo_ord[None, :]) / 365.25   # W x N
    stratum_mask = {
        "lt3": np.isfinite(age) & (age >= 0) & (age < 3),
        "3to10": np.isfinite(age) & (age >= 3) & (age <= 10),
        "gt10": np.isfinite(age) & (age > 10),
        "unknown": ~np.isfinite(age),
    }
    print(f"AGE negative_age_cells_preIPO_universe={int((age < 0).sum())} "
          f"age_at_first_friday_median_covered={np.nanmedian(age[0]):.2f} "
          f"age_at_last_friday_median_covered={np.nanmedian(age[-1]):.2f}")
    lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
    buyable = np.zeros((W, N), bool)
    for w, f in enumerate(entries):
        thr = np.where(isST[f-40:f], 0.048, 0.095)
        lu40[w] = (R[f-40:f] >= thr).sum(axis=0); ret20[w] = Cf[f] / Cf[f-20] - 1
        buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
    BASE = buyable & (R[ent] < 0.095)
    S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
    t1_lu = R[ent+1] >= np.where(isST[ent+1], 0.048, 0.095)
    jdx = np.arange(N)
    def defer_close(ex):
        ex = ex.copy()
        for _ in range(60):
            bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
            if not bad.any(): break
            ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
        return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
    def build(pool):
        cand = {}; fun = dict(sig=0, noopen=0, limdown=0, limup=0, lot0=0, exitvoid=0)
        for w, t in enumerate(entries):
            en = t + 2
            sig = np.where(pool[w] & np.isfinite(C[t+1]) & t1_lu[w])[0]
            fun['sig'] += len(sig); lst = []
            if len(sig):
                o = O[en]; rel = o / C[t+1] - 1
                entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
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
                                    yr=int(yrs[t]), fri=t, rel_open=float(rel[i]),
                                    age=float(age[w, i]) if np.isfinite(age[w, i]) else float('nan')))
            cand[t] = lst
        return cand, fun
    def build_random(pool):
        cand = {}
        for w, t in enumerate(entries):
            en = t + 2; lst = []
            sig = np.where(pool[w] & np.isfinite(C[t+1]))[0]
            if len(sig):
                o = O[en]; rel = o / C[t+1] - 1
                entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
                ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32)); ok &= entry_ok
                for i in sig[ok[sig]]:
                    ep = O[en, i]; sh = int(10_000 // (ep * 100)) * 100
                    if sh <= 0: continue
                    lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(sh * ep / 10_000),
                                    r_entry=float(C[ex[i], i] / ep - 1), yr=int(yrs[t]), fri=t,
                                    rel_open=float(rel[i]), age=float('nan')))
            cand[t] = lst
        return cand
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
    def summarize(tag, cand, cost, seeds=range(30)):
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
        print(f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yr[y]:.4f}" for y in yr)
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
                f"ntr_med={np.median(ntrs):.1f}")
        return dict(eqs=eqs, tm=tm, t10=t10, t90=t90, dm=dm, seg=seg, yr=yr,
                    vsEW_t=float(np.median(te)), ntr=float(np.median(ntrs)))
    def event_stats(tag, cand, cost=0.005):
        ev = [tr for v in cand.values() for tr in v]
        if not ev:
            print(f"{tag} events=0 indep_weeks=0 net_mean=nan net_median=nan winrate=nan weekly_mean=nan weekly_t=nan")
            return ev
        wk = {t: np.mean([tr['r_entry'] - cost for tr in cand[t]])
              for t in sorted({tr['fri'] for tr in ev})}
        n, mu, tv = tstat(list(wk.values()))
        net = np.array([tr['r_entry'] - cost for tr in ev])
        print(f"{tag} events={len(ev)} indep_weeks={n} net_mean={net.mean():.4f} "
              f"net_median={np.median(net):.4f} winrate={np.mean(net>0):.4f} "
              f"weekly_mean={mu:.4f} weekly_t={tv:.2f}")
        return ev
    def five(tag, s, rand_tm):
        if s['ntr'] == 0:
            print(f"FIVE {tag} score=NA_empty_stratum_no_trades")
            return 0
        rng = np.random.default_rng(4734)
        terms = s['eqs'][:, -1]
        boot_med = np.median(rng.choice(terms, size=(1000, len(terms)), replace=True), axis=1)
        boot_p10 = float(np.percentile(boot_med, 10))
        incr = s['tm'] - rand_tm
        lines = [s['tm'] > 1.44, s['seg']['21-23'] > 1 and s['seg']['24-26'] > 1,
                 s['t10'] > 1.0, incr > 0.2, boot_p10 > 1.0]
        print(f"FIVE {tag} L1_term>1.44={int(lines[0])} L2_bothseg>1={int(lines[1])} "
              f"L3_p10>1={int(lines[2])} L4_rand_incr>0.2={int(lines[3])} incr={incr:.4f} "
              f"L5_resample_p10>1={int(lines[4])} resample_p10={boot_p10:.4f} score={sum(lines)}/5")
        return sum(lines)
    # dead proxy (as 1996): last finite close >20d before panel end
    fin = np.isfinite(C); last = np.full(N, -1)
    for i in range(N):
        idx = np.where(fin[:, i])[0]
        if len(idx): last[i] = idx[-1]
    dead = (last >= 0) & (last < b - 20)
    print(f"DELIST universe={N} no_rows={int((last<0).sum())} dead_proxy={int(dead.sum())} "
          f"dead_proxy_ipo_missing={int((dead & ~np.isfinite(ipo_ord)).sum())} "
          f"dead_proxy_ipo_covered={int((dead & np.isfinite(ipo_ord)).sum())} "
          f"ipo_missing_total={int((~np.isfinite(ipo_ord)).sum())} "
          f"ipo_missing_dead_share={float(dead[~np.isfinite(ipo_ord)].mean()):.4f} "
          f"ipo_covered_dead_share={float(dead[np.isfinite(ipo_ord)].mean()):.4f}")
    # composition: BASE vs S9 stock-weeks by stratum
    for nm in STRATA:
        m = stratum_mask[nm]
        print(f"COMPO {nm} base_stockweeks={int((BASE & m).sum())} base_share={float((BASE & m).sum()/BASE.sum()):.4f} "
              f"s9_stockweeks={int((S9 & m).sum())} s9_share={float((S9 & m).sum()/S9.sum()):.4f}")
    print(f"AGE negative_age_in_BASE={int((BASE & (age < 0)).sum())} negative_age_in_S9={int((S9 & (age < 0)).sum())} "
          f"ipo_missing_no_rows={int(((last<0) & ~np.isfinite(ipo_ord)).sum())} "
          f"ipo_missing_with_rows={int(((last>=0) & ~np.isfinite(ipo_ord)).sum())}")
    print(f"COMPO total base_stockweeks={int(BASE.sum())} s9_stockweeks={int(S9.sum())} pool_fridays={W} "
          f"{p.days[entries[0]]}..{p.days[entries[-1]]}")
    last_digit = np.array([int(s[-1]) for s in p.syms])
    results = {}
    # anchor: full R1 (must reproduce 0.0037 @0.5%)
    cand_all, fun_all = build(S9)
    ev_all = event_stats("ANCHOR_ALL", cand_all)
    print(f"ANCHOR_ALL signals={fun_all['sig']} buyable={len(ev_all)} skip noopen={fun_all['noopen']} "
          f"limdown={fun_all['limdown']} limup={fun_all['limup']} lot0={fun_all['lot0']} exitvoid={fun_all['exitvoid']}")
    anchor = summarize("ANCHOR_ALL", cand_all, 0.005)
    print(f"ANCHOR_CHECK term_med@0.5%={anchor['tm']:.4f} expected_1996=0.0037 "
          f"match={int(abs(anchor['tm']-0.0037) < 0.00005)}")
    formal = 0
    for nm in STRATA:
        cand, fun = build(S9 & stratum_mask[nm])
        ev = event_stats(f"EV_{nm}", cand)
        ages = np.array([t['age'] for t in ev], float)
        ev_idx = np.array(sorted({t['i'] for t in ev})) if ev else np.array([], int)
        print(f"FUNNEL_{nm} signals={fun['sig']} buyable={len(ev)} skip noopen={fun['noopen']} "
              f"limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
              f"event_stocks={len(ev_idx)} "
              f"age_med={np.nanmedian(ages) if len(ages) and np.isfinite(ages).any() else float('nan'):.2f} "
              f"age_min={np.nanmin(ages) if len(ages) and np.isfinite(ages).any() else float('nan'):.2f} "
              f"age_max={np.nanmax(ages) if len(ages) and np.isfinite(ages).any() else float('nan'):.2f} "
              f"dead_proxy_events={int(sum(1 for t in ev if dead[t['i']]))} "
              f"dead_proxy_stocks={int(dead[ev_idx].sum()) if len(ev_idx) else 0} "
              f"meta_outDate_stocks={int(has_out[ev_idx].sum()) if len(ev_idx) else 0} "
              f"entry_range={p.days[min(t['en'] for t in ev)] if ev else 'none'}..{p.days[max(t['en'] for t in ev)] if ev else 'none'}")
        sums = {}
        for cost in (0.0025, 0.005, 0.01):
            sums[cost] = summarize(f"R1_{nm}", cand, cost)
            event_stats(f"EV_{nm}@{cost:.3%}", cand, cost)
        # stratum-matched random control
        rcand = build_random(BASE & stratum_mask[nm])
        print(f"RAND_{nm} cand_total={sum(len(v) for v in rcand.values())} "
              f"weeks_with_cand={sum(1 for v in rcand.values() if v)}")
        rand_sums = {}
        for cost in (0.0025, 0.005, 0.01):
            rs = summarize(f"RAND_{nm}", rcand, cost); rand_sums[cost] = rs
            dts = []
            for k in range(30):
                lw = weekly_log(sums[cost]['eqs'][k], dates); rw = weekly_log(rs['eqs'][k], dates)
                df = pd.concat([lw, rw], axis=1, join='inner').dropna()
                dts.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
            print(f"RAND_{nm} cost={cost:.3%} vsRAND_weekly_diff_t_med={np.median(dts):.2f}")
        # rolling pseudo-OOS @0.5% (frozen rule, not true OOS)
        eqs = sums[0.005]['eqs']; rets = eqs[:, 1:] / eqs[:, :-1] - 1; parts = []
        for y in (2024, 2025, 2026):
            f = np.array([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])
            parts.append(f)
            print(f"ROLL_{nm} cost=0.500% train{y-3}-{y-1} test{y} factor_med={np.median(f):.4f} "
                  f"p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f}")
        cum = parts[0] * parts[1] * parts[2]
        print(f"ROLL_{nm} cost=0.500% test2024-26_cum_med={np.median(cum):.4f} "
              f"p10={np.percentile(cum,10):.4f} p90={np.percentile(cum,90):.4f} note=frozen-rule pseudo-OOS, not true OOS")
        full5 = five(f"FULL_{nm}", sums[0.005], rand_sums[0.005]['tm'])
        # code-last-digit odd/even split-half, each half full engine @0.5%
        half5 = {}
        for hn, hm in (("odd", last_digit % 2 == 1), ("even", last_digit % 2 == 0)):
            hcand, hfun = build(S9 & stratum_mask[nm] & hm[None, :])
            hev = event_stats(f"EV_{nm}_{hn}", hcand)
            print(f"FUNNEL_{nm}_{hn} signals={hfun['sig']} buyable={len(hev)}")
            hs = summarize(f"R1_{nm}_{hn}", hcand, 0.005)
            hrcand = build_random(BASE & stratum_mask[nm] & hm[None, :])
            hrs = summarize(f"RAND_{nm}_{hn}", hrcand, 0.005)
            half5[hn] = five(f"{nm}_{hn}", hs, hrs['tm'])
        fp = int(full5 == 5 and half5['odd'] == 5 and half5['even'] == 5)
        formal = max(formal, fp)
        print(f"FORMAL_{nm} full={full5}/5 odd={half5['odd']}/5 even={half5['even']}/5 formal_pass={fp}")
        results[nm] = dict(ev=len(ev), sig=fun['sig'], sums=sums, full5=full5, half5=half5)
    # checks
    tot_sig = sum(results[nm]['sig'] for nm in STRATA)
    tot_ev = sum(results[nm]['ev'] for nm in STRATA)
    checks = [
        ("anchor_0.0037_reproduced", abs(anchor['tm'] - 0.0037) < 0.00005),
        ("strata_signals_partition_all", tot_sig == fun_all['sig']),
        ("strata_events_partition_all", tot_ev == len(ev_all)),
        ("ipo_coverage_plus_missing_eq_N",
         int(np.isfinite(ipo_ord).sum()) + int((~np.isfinite(ipo_ord)).sum()) == N),
        ("no_negative_age_in_BASE_S9", int((BASE & (age < 0)).sum()) == 0 and int((S9 & (age < 0)).sum()) == 0),
        ("cost_monotonic_each_stratum",
         all(results[nm]['sums'][0.0025]['tm'] >= results[nm]['sums'][0.005]['tm'] >= results[nm]['sums'][0.01]['tm']
             for nm in STRATA)),
    ]
    for nm_, ok in checks: print(f"CHECK4734 {nm_}={'PASS' if ok else 'FAIL'}")
    print(f"CHECKS4734 {sum(ok for _, ok in checks)}/{len(checks)} PASS")
    assert all(ok for _, ok in checks)
    print(f"FORMAL_PASS={formal}")
    print("TRIALS4734 0 new parameters selected; 3 pre-registered age strata + unknown bucket, "
          "frozen S9A; historical selection of S9A on same sample applies; not OOS; diagnostic only")
    print("NOTE4734 buyable def requires C[t+10] finite (frozen lookahead, survivorship tilt disclosed); "
          "meta.csv snapshot date unverified, ipo_missing codes not imputed; "
          "2026-12-09..11 isST placeholder unverified; delisted final-crash, dividend adjustment, "
          "minute-level fill unverified. Paper only, no orders.")
    print("DONE4734")

if __name__ == "__main__":
    main()
