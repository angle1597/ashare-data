#!/usr/bin/env python3
"""4732 R1 pool-split (S9A frozen) 2024-25 concentration diagnostic.
Paper only, no orders. R1 already falsified repeatedly; this item only asks
whether removing the two extreme windows 2024-09 and 2025-04 changes the
terminal median / weekly t. No parameter search, no rescue attempt.

Frozen engine copied from 1996_task/run.py (prereg-43 S9A):
  Fri close pool: main-board, C>=3, PIT non-ST, R[t]<9.5%, LU40>=6, r20>=0,
  C[t+10] finite (frozen buyable def, lookahead disclosed);
  split t+1 limit-up -> buy t+2 open (rel open in (-9.5%,+9.5%), 10k, lot100);
  sell en+5 close (missing/limit-down deferred <=60d). 30 seeds single ticket.
Anchor first: full-sample term_med @0.5% must round to 0.0037 (1996).

Exclusion caliber (primary, EXCL):
  A candidate trade is excluded iff month(signal Friday t) in
  {2024-09, 2025-04} OR any trading day in holding interval [en, ex]
  falls in either month (signal-week / return-week union).
  Remaining candidates are re-run through the same sequential single-ticket
  machine with the same 30 seeds and costs; cash is flat when no trade is
  held, and substitute trades outside the excluded overlap may be taken
  (path dependence disclosed).
Secondary diagnostic (NOSUB): take each seed's full-sample taken list,
  delete excluded taken trades only, no substitution, recompute equity.
Controls: main-board EW (full; EXCL zeroes daily EW returns dated in the
  two months) and same-timing random single ticket from buyable base pool
  (same exclusion filter applied for EXCL).
Panel: ~/workspace/helper981 Panel; data ~/workspace/helper942 *_v3_ext to
2026-12-11 (12-09..11 isST placeholder/amount NaN unverified). Offline.
isST in frozen panel is bool with no missing flag, so missing-isST
fail-closed cannot be independently verified beyond the frozen panel;
labelled unverified in report, engine kept identical to reproduce anchor.
"""
import os, hashlib, math, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import datetime
ITEM = 4732
EXCL_MONTHS = {"2024-09", "2025-04"}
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
    months = [x[:7] for x in p.days]
    print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} excl_months=2024-09,2025-04")
    # EW full and EW excl (daily return zeroed when dated in excl month)
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates); ew_rets = ew[1:] / ew[:-1] - 1
    excl_day = np.array([months[t] in EXCL_MONTHS for t in range(a+1, b+1)])
    ew_x_rets = np.where(excl_day, 0.0, ew_rets)
    ew_x = np.concatenate([[1.0], np.cumprod(1 + ew_x_rets)])
    ew_x_w = weekly_log(ew_x, dates)
    for tag, e, er in (("EW_FULL", ew, ew_rets), ("EW_EXCL", ew_x, ew_x_rets)):
        print(f"{tag} term_gross={e[-1]:.4f} mdd={mdd(e):.4f} "
              f"seg21-23={np.prod(1+er[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+er[ret_yrs>=2024]):.4f} "
              + " ".join(f"yr{y}={np.prod(1+er[ret_yrs==y]):.4f}" for y in range(2021, 2027)))
    print(f"EW_EXCL excl_trading_days={int(excl_day.sum())} "
          f"sep2024_factor={np.prod(1+ew_rets[np.array([d[:7]=='2024-09' for d in dates[1:]])]) :.4f} "
          f"apr2025_factor={np.prod(1+ew_rets[np.array([d[:7]=='2025-04' for d in dates[1:]])]) :.4f}")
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
                                    yr=int(yrs[t]), fri=t, rel_open=float(rel[i])))
            cand[t] = lst
        return cand, fun
    def is_excluded(tr):
        if months[tr['fri']] in EXCL_MONTHS: return True
        return any(months[t] in EXCL_MONTHS for t in range(tr['en'], tr['ex'] + 1))
    def excl_reason(tr):
        sig = months[tr['fri']] in EXCL_MONTHS
        hold_months = {months[t] for t in range(tr['en'], tr['ex'] + 1)} & EXCL_MONTHS
        return sig, hold_months
    def filter_cand(cand):
        return {t: [tr for tr in lst if not is_excluded(tr)] for t, lst in cand.items()}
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
    def summarize(tag, cand, cost, ew_weekly, seeds=range(30)):
        eqs, ntrs = [], []
        for sd in seeds:
            tk = taken_list(cand, sd); eqs.append(equity(tk, cost)); ntrs.append(len(tk))
        return summarize_eqs(tag, np.array(eqs), ntrs, cost, ew_weekly)
    def summarize_eqs(tag, eqs, ntrs, cost, ew_weekly):
        tm, t10, t90 = stats(eqs[:, -1])
        dm, d10, d90 = stats([mdd(e) for e in eqs])
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yr = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
              for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
            df = pd.concat([lw, ew_weekly], axis=1, join='inner').dropna()
            te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
        print(f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yr[y]:.4f}" for y in yr)
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
                f"ntr_med={np.median(ntrs):.1f}")
        return eqs
    def event_stats(tag, cand, cost=0.005):
        ev = [tr for v in cand.values() for tr in v]
        wk = {}
        for t in sorted({tr['fri'] for tr in ev}):
            wk[t] = np.mean([tr['r_entry'] - cost for tr in cand[t] if tr in ev]) \
                if False else np.mean([tr['r_entry'] - cost for tr in cand[t]])
        n, mu, tv = tstat(list(wk.values()))
        net = np.array([tr['r_entry'] - cost for tr in ev]) if ev else np.array([np.nan])
        print(f"{tag} events={len(ev)} indep_weeks={n} net_mean={np.nanmean(net):.4f} "
              f"net_median={np.nanmedian(net):.4f} winrate={np.nanmean(net>0):.4f} "
              f"weekly_mean={mu:.4f} weekly_t={tv:.2f}")
        return ev

    S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
    main_cand, fun = build(S9)
    ev_full = event_stats("FUNNEL4732_FULL", main_cand)
    print(f"FUNNEL4732 signals={fun['sig']} buyable={len(ev_full)} skip noopen={fun['noopen']} "
          f"limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
          f"pool_fridays={W} {p.days[entries[0]]}..{p.days[entries[-1]]} "
          f"entry {p.days[min(t['en'] for t in ev_full)]}..{p.days[max(t['en'] for t in ev_full)]}")
    # exclusion accounting
    excl_cand = filter_cand(main_cand)
    ev_excl_remain = [tr for v in excl_cand.values() for tr in v]
    ev_removed = [tr for tr in ev_full if is_excluded(tr)]
    for m in ("2024-09", "2025-04"):
        sub = [tr for tr in ev_full
               if months[tr['fri']] == m or any(months[t] == m for t in range(tr['en'], tr['ex'] + 1))]
        net = np.array([tr['r_entry'] - 0.005 for tr in sub]) if sub else np.array([np.nan])
        print(f"EXCL_SEG {m} events={len(sub)} indep_weeks={len({tr['fri'] for tr in sub})} "
              f"net_mean@0.5%={np.nanmean(net):.4f} net_median@0.5%={np.nanmedian(net):.4f} "
              f"winrate={np.nanmean(net>0):.4f} fri_range="
              f"{p.days[min(tr['fri'] for tr in sub)] if sub else 'none'}.."
              f"{p.days[max(tr['fri'] for tr in sub)] if sub else 'none'}")
    sig_only = sum(1 for tr in ev_removed if excl_reason(tr)[0] and not excl_reason(tr)[1])
    hold_only = sum(1 for tr in ev_removed if not excl_reason(tr)[0] and excl_reason(tr)[1])
    both = sum(1 for tr in ev_removed if excl_reason(tr)[0] and excl_reason(tr)[1])
    print(f"EXCL4732 removed_events={len(ev_removed)} remain_events={len(ev_excl_remain)} "
          f"removed_share={len(ev_removed)/len(ev_full):.4f} "
          f"removed_indep_weeks={len({tr['fri'] for tr in ev_removed})} "
          f"remain_indep_weeks={len({tr['fri'] for tr in ev_excl_remain})} "
          f"sig_only={sig_only} hold_only={hold_only} sig_and_hold={both}")
    for tag, evs in (("REMOVED", ev_removed), ("REMAIN", ev_excl_remain)):
        net = np.array([tr['r_entry'] - 0.005 for tr in evs])
        print(f"EXCL4732_{tag} events={len(evs)} net_mean@0.5%={net.mean():.4f} "
              f"net_median@0.5%={np.median(net):.4f} winrate={np.mean(net>0):.4f}")

    # full vs excl at 3 costs (+ NOSUB secondary)
    eqs_full, eqs_excl = {}, {}
    for cost in (0.0025, 0.005, 0.01):
        eqs_full[cost] = summarize("R1_FULL4732", main_cand, cost, ew_w)
        event_stats(f"EVENT_FULL4732@{cost:.3%}", main_cand, cost)
        eqs_excl[cost] = summarize("R1_EXCL4732", excl_cand, cost, ew_x_w)
        event_stats(f"EVENT_EXCL4732@{cost:.3%}", excl_cand, cost)
        # NOSUB: delete excluded taken from full path, no substitution
        eqs_ns, ntrs_ns, n_removed_taken = [], [], []
        for sd in range(30):
            tk = taken_list(main_cand, sd)
            keep = [tr for tr in tk if not is_excluded(tr)]
            n_removed_taken.append(len(tk) - len(keep))
            eqs_ns.append(equity(keep, cost)); ntrs_ns.append(len(keep))
        summarize_eqs("R1_NOSUB4732", np.array(eqs_ns), ntrs_ns, cost, ew_x_w)
        print(f"NOSUB4732 cost={cost:.3%} removed_taken_med={np.median(n_removed_taken):.1f} "
              f"removed_taken_min={min(n_removed_taken)} removed_taken_max={max(n_removed_taken)}")
        print(f"CONC4732 cost={cost:.3%} term_med_full={np.median(eqs_full[cost][:,-1]):.4f} "
              f"term_med_excl={np.median(eqs_excl[cost][:,-1]):.4f} "
              f"ratio_excl_over_full={np.median(eqs_excl[cost][:,-1])/np.median(eqs_full[cost][:,-1]):.4f}")
    # random control full + excl
    rand_cand = {}
    for w, t in enumerate(entries):
        en = t + 2; lst = []
        sig = np.where(BASE[w] & np.isfinite(C[t+1]))[0]
        if len(sig):
            o = O[en]; rel = o / C[t+1] - 1
            entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
            ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32)); ok &= entry_ok
            for i in sig:
                if not ok[i]: continue
                ep = O[en, i]; sh = int(10_000 // (ep * 100)) * 100
                if sh <= 0: continue
                lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(sh * ep / 10_000),
                                r_entry=float(C[ex[i], i] / ep - 1), yr=int(yrs[t]), fri=t,
                                rel_open=float(rel[i])))
        rand_cand[t] = lst
    rand_excl = filter_cand(rand_cand)
    print(f"RAND4732 pool_fridays={W} cand_total={sum(len(v) for v in rand_cand.values())} "
          f"cand_excl_remain={sum(len(v) for v in rand_excl.values())} "
          f"weeks_with_cand={sum(1 for v in rand_cand.values() if v)}")
    for cost in (0.0025, 0.005, 0.01):
        reqs = summarize("RAND_FULL4732", rand_cand, cost, ew_w)
        dts = []
        for k in range(30):
            lw = weekly_log(eqs_full[cost][k], dates); rw = weekly_log(reqs[k], dates)
            df = pd.concat([lw, rw], axis=1, join='inner').dropna()
            dts.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
        print(f"RAND_FULL4732 cost={cost:.3%} vsRAND_weekly_diff_t_med={np.median(dts):.2f}")
        reqs_x = summarize("RAND_EXCL4732", rand_excl, cost, ew_x_w)
        dts = []
        for k in range(30):
            lw = weekly_log(eqs_excl[cost][k], dates); rw = weekly_log(reqs_x[k], dates)
            df = pd.concat([lw, rw], axis=1, join='inner').dropna()
            dts.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
        print(f"RAND_EXCL4732 cost={cost:.3%} vsRAND_weekly_diff_t_med={np.median(dts):.2f}")
    # rolling pseudo-OOS (frozen rule, not true OOS), full vs excl
    for tag, eqs_by_cost in (("FULL", eqs_full), ("EXCL", eqs_excl)):
        for cost in (0.0025, 0.005, 0.01):
            eqs = eqs_by_cost[cost]; rets = eqs[:, 1:] / eqs[:, :-1] - 1
            parts = []
            for y in (2024, 2025, 2026):
                f = np.array([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])
                parts.append(f)
                print(f"ROLL4732_{tag} cost={cost:.3%} train{y-3}-{y-1} test{y} "
                      f"factor_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f}")
            cum = parts[0] * parts[1] * parts[2]
            print(f"ROLL4732_{tag} cost={cost:.3%} test2024-26_cum_med={np.median(cum):.4f} "
                  f"p10={np.percentile(cum,10):.4f} p90={np.percentile(cum,90):.4f} "
                  f"note=frozen-rule pseudo-OOS, rule selected on full sample, not true OOS")
    # delisted funnel (same proxy as 1996)
    last = np.full(N, -1); fin = np.isfinite(C)
    for i in range(N):
        idx = np.where(fin[:, i])[0]
        if len(idx): last[i] = idx[-1]
    dead = (last >= 0) & (last < b - 20)
    print(f"DELIST4732 universe={N} main={int(p.main.sum())} no_rows={int((last<0).sum())} "
          f"last_trade_gt20d_before_end={int(dead.sum())} panel_end={dates[-1]}")
    ev_idx = np.array(sorted({t['i'] for t in ev_full}))
    print(f"DELIST4732 r1_event_stocks={len(ev_idx)} of_which_dead_by_above={int(dead[ev_idx].sum())} "
          f"r1_events_in_dead={int(sum(1 for t in ev_full if dead[t['i']]))} "
          f"note=buyable def C[t+10] finite excludes names dying within 10d of pool date; "
          f"final-crash completeness unverified")
    # checks incl. anchor reproduction
    terms_full = [float(np.median(eqs_full[c][:, -1])) for c in (0.0025, 0.005, 0.01)]
    terms_excl = [float(np.median(eqs_excl[c][:, -1])) for c in (0.0025, 0.005, 0.01)]
    checks = []
    checks.append(("anchor_term_med_0.5pct_rounds_0.0037", round(terms_full[1], 4) == 0.0037))
    checks.append(("anchor_events_648", len(ev_full) == 648))
    checks.append(("funnel_signals_eq_buyable_plus_skips",
                   fun['sig'] == len(ev_full) + fun['noopen'] + fun['limdown'] + fun['limup'] + fun['lot0'] + fun['exitvoid']))
    checks.append(("excl_removed_plus_remain_eq_full",
                   len(ev_removed) + len(ev_excl_remain) == len(ev_full)))
    checks.append(("excl_removed_nonempty_and_remain_nonempty",
                   0 < len(ev_removed) < len(ev_full)))
    checks.append(("cost_monotonic_terminal_full", terms_full[0] >= terms_full[1] >= terms_full[2]))
    checks.append(("cost_monotonic_terminal_excl", terms_excl[0] >= terms_excl[1] >= terms_excl[2]))
    checks.append(("terminal_excl_0.5pct_below_1", terms_excl[1] < 1))
    checks.append(("seeds_30_each", all(eqs_full[c].shape[0] == 30 and eqs_excl[c].shape[0] == 30
                                        for c in eqs_full)))
    for nm, ok in checks: print(f"CHECK4732 {nm}={'PASS' if ok else 'FAIL'}")
    print(f"CHECKS4732 {sum(ok for _, ok in checks)}/{len(checks)} PASS")
    assert all(ok for _, ok in checks)
    print(f"TRIALS{ITEM} 0 new parameters selected; frozen S9A + pre-specified "
          "2024-09/2025-04 exclusion diagnostic only; historical selection of "
          "S9A on same sample applies; not OOS; no split-half run because "
          "five-line pass not approached (terminal median <<1), formal_pass=0")
    print(f"NOTE{ITEM} buyable def requires C[t+10] finite (frozen lookahead); "
          "2026-12-09..11 isST placeholder/amount NaN unverified; isST missing-flag "
          "absent in frozen panel so fail-closed on missing isST unverified; "
          "delisted final-crash, dividend adjustment, minute-level fill unverified. "
          "Paper only, no orders.")
    print(f"DONE{ITEM}")

if __name__ == "__main__":
    main()
