#!/usr/bin/env python3
"""1334 turnover & holding-period distribution of frozen cold_A (paper only).
Engine: helper981 Panel/run_cold verbatim (maskA lag1, gate above MA20 at t-1,
8 slots, hold10 close exit, sealed-LU excluded, LD/suspension defer, roundtrip
cost c deducted at exit as cap*=1+r-c). Panel helper942 ext to 2026-12-11.
Costs 0 (gross reference) / 0.25 / 0.5 / 1%, 30 seeds; random control (elig
pool, same gate/slots/hold, paired seeds) at 3 net tiers for P2 weekly t.
Baseline assert: 0.5% terminal median 1.9978, EW 1.3572. Trade lists asserted
identical across cost tiers per seed (cost does not feed selection).

Definitions (declared, descriptive only, 0 new parameters):
- holding days = exit_idx - entry_idx (trading days); nominal 10, >10 =
  deferral (blocker days in [entry+10, exit): not-traded vs sealed limit-down
  dnS, per engine exit condition), <10 only end-of-window truncation at b.
- occupancy: position counts on days [entry, exit) (entry close MTM in eq,
  exit day is cash after sale); slot utilisation = occupied slot-days/(8*ndays);
  invested weight = sum_active entcap*P[t]/P[entry] / eq[t] (0.5% tier).
- turnover: buy amount = entcap (slot cash fully invested, no lot rounding);
  sell gross = entcap*(1+r), sell net = entcap*(1+r-c). Yearly buy turnover =
  sum buys (entry year)/mean daily eq that year; sell turnover analogously by
  exit year; double-sided = buy+sell_gross over same mean eq. Annualised =
  period turnover * 252/ndays_in_year (2021 starts 01-04, 2026 ends 12-11,
  both partial). Overall annualised = total/(mean eq * ndays/252).
- cost share of gross profit, main log method per paired seed:
  drag = ln(gross_term/net_term), gross log profit = ln(gross_term),
  share = drag/ln(gross_term). Alternatives: simple (gross-net)/(gross-1);
  cash method sum(entcap*c)/sum(entcap*r) on the net path (compounding and
  capital-base differences make these differ; all reported).
- gate-open share: entry days t in [a,b-1] with above[t-1], by entry year.
Offline, local npz only."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, weekly_log, mdd, stats = h.Panel, h.run_cold, h.weekly_log, h.mdd, h.stats
TIERS = [0.0, 0.0025, 0.005, 0.01]
MAIN = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(10, 25, 50, 75, 90)):
    v = np.asarray(v, float); return {p: float(np.percentile(v, p)) for p in ps}
def fmtq(v, nd=4):
    d = q(v); return " ".join(f"p{p}={d[p]:.{nd}f}" for p in (10, 25, 50, 75, 90))

def cell_stats(eqs, dates, ret_yrs, ew_w, rand_eqs=None):
    eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te, tr = [], [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        if rand_eqs is not None:
            rw = weekly_log(rand_eqs[k], dates)
            df2 = pd.concat([lw, rw], axis=1, join='inner').dropna()
            d2 = (df2.iloc[:, 0]-df2.iloc[:, 1]).values
            tr.append(d2.mean()/(d2.std(ddof=1)/np.sqrt(len(d2))))
    med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
    roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
    return dict(term=tm, p10=t10, p90=t90, mdd=dm, mdd10=d10, mdd90=d90, seg=seg, yrs=yrs,
                t_self=float(np.median(ts)), t_ew=float(np.median(te)),
                t_rand=float(np.median(tr)) if tr else float('nan'), roll=roll, nweeks=len(ew_w))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; nd = b-a+1
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    yrs_all = np.array([int(x[:4]) for x in dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={nd} years_equiv_252={nd/252:.4f}")
    print("CONV1334 frozen cold_A 8slot hold10 lag1 close maskA gate aboveMA20 t-1; costs 0/0.25/0.5/1% roundtrip deducted at exit cap*=1+r-c; "
          "holding=exit-entry trading days, occupancy days [entry,exit), utilisation=occupied slot-days/(8*ndays); "
          "buy=entcap(entry year) sell_gross=entcap*(1+r)(exit year), yearly turnover=amount/mean daily eq that year, double=buy+sell_gross, annualised x252/ndays_year; "
          "cost share main log: ln(gross_term/net_term)/ln(gross_term) paired seeds, plus simple and cash alternatives; "
          "gate share=entry days t in [a,b-1] with above[t-1] by entry year; panel 942 ext, 12-09..11 placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates); ew_rets = ew[1:]/ew[:-1]-1
    ew_seg = {nm: float(np.prod(1+ew_rets[m])) for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    ew_yrs = {y: float(np.prod(1+ew_rets[ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1334 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} seg21-23={ew_seg['21-23']:.4f} seg24-26={ew_seg['24-26']:.4f} "
          + " ".join(f"yr{y}={ew_yrs[y]:.4f}" for y in range(2021, 2027)))

    eqs_by, tr_by, rand_by = {}, {}, {}
    sig0 = {}
    for c in TIERS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, c, sd)
            eqs.append(eq); trs.append(tr)
            sig = tuple((x[0], x[1], x[2]) for x in tr)
            if sd in sig0: assert sig == sig0[sd], (c, sd)
            else: sig0[sd] = sig
        eqs_by[c] = np.array(eqs); tr_by[c] = trs
        if c in MAIN:
            reqs = [run_cold(p, a, b, c, sd, rand=True)[0] for sd in range(30)]
            rand_by[c] = np.array(reqs)
    base = float(np.median(eqs_by[0.005][:, -1]))
    assert abs(base-1.9978) < 5e-5, base
    assert abs(float(ew[-1])-1.3572) < 5e-5
    print(f"ASSERT1334 baseline0.5% term_med={base:.4f} expected=1.9978 EW={ew[-1]:.4f} expected=1.3572 "
          f"trade_lists_identical_across_4_cost_tiers_per_seed=1 ntr_med={np.median([len(t) for t in tr_by[0.005]]):.1f} "
          f"ntr_min={min(len(t) for t in tr_by[0.005])} ntr_max={max(len(t) for t in tr_by[0.005])}")
    for c in TIERS:
        s = cell_stats(eqs_by[c], dates, ret_yrs, ew_w, rand_by.get(c))
        print(f"CELL1334 cost={c:.3%} term_med={s['term']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"mdd_med={s['mdd']:.4f} mdd_p10={s['mdd10']:.4f} mdd_p90={s['mdd90']:.4f} "
              f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              + " ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} vsRAND_t_med={s['t_rand']:.2f} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in s['roll'].items()) + f" nweeks={s['nweeks']}")
        if c in MAIN:
            rs = cell_stats(rand_by[c], dates, ret_yrs, ew_w)
            print(f"RAND1334 cost={c:.3%} term_med={rs['term']:.4f} p10={rs['p10']:.4f} p90={rs['p90']:.4f} mdd_med={rs['mdd']:.4f} "
                  f"seg21-23={rs['seg']['21-23']:.4f} seg24-26={rs['seg']['24-26']:.4f} weekly_t_self_med={rs['t_self']:.2f} vsEW_t_med={rs['t_ew']:.2f}")

    # ---- holding / occupancy (trade identity cost-invariant; use 0.5% trades) ----
    trs = tr_by[0.005]
    pooled_hold, pooled_r = [], []
    per_seed = []
    occ_all = []  # (30, nd) occupied count
    for sd, tr in enumerate(trs):
        hold = np.array([x[1]-x[0] for x in tr]); r = np.array([x[3] for x in tr])
        pooled_hold += list(hold); pooled_r += list(r)
        occ = np.zeros(nd, int)
        for en, ex, i, rr, ec in tr: occ[en-a:ex-a] += 1
        assert occ.sum() == hold.sum() and occ.max() <= 8
        occ_all.append(occ)
        per_seed.append(dict(n=len(tr), hold_mean=hold.mean(), hold_med=np.median(hold),
                             ext_share=(hold > 10).mean(), trunc=int((hold < 10).sum()),
                             util=occ.sum()/(8*nd), occ_mean=occ.mean(),
                             empty_day=(occ == 0).mean(), full_day=(occ == 8).mean(),
                             r_mean=r.mean(), r_med=np.median(r), win=(r > 0).mean()))
    occ_all = np.array(occ_all); pooled_hold = np.array(pooled_hold); pooled_r = np.array(pooled_r)
    cnt = Counter(pooled_hold.tolist())
    print(f"HOLD1334 pooled30seeds n={len(pooled_hold)} mean={pooled_hold.mean():.4f} {fmtq(pooled_hold,1)} max={pooled_hold.max()} "
          f"share_eq10={(pooled_hold==10).mean():.4f} share_gt10={(pooled_hold>10).mean():.4f} share_lt10_trunc={(pooled_hold<10).mean():.4f} "
          f"per_seed_mean_med={np.median([d['hold_mean'] for d in per_seed]):.4f} per_seed_ext_share_med={np.median([d['ext_share'] for d in per_seed]):.4f} "
          f"trunc_per_seed_med={np.median([d['trunc'] for d in per_seed]):.1f}")
    print("HOLDDIST1334 " + " ".join(f"d{k}={cnt[k]}({cnt[k]/len(pooled_hold):.4f})" for k in sorted(cnt)))
    # extension blockers
    blk_notraded = blk_dn = ext_tr = ext_any_nt = ext_any_dn = ext_both = forced_b = 0
    ext_r, norm_r = [], []
    for tr in trs:
        for en, ex, i, rr, ec in tr:
            if ex-en > 10:
                ext_tr += 1; ext_r.append(rr)
                nt = dn = 0
                for d in range(en+10, ex):
                    if not p.traded[d, i]: nt += 1
                    elif p.dnS[d, i]: dn += 1
                    else: raise AssertionError((en, ex, d))  # engine would have exited
                blk_notraded += nt; blk_dn += dn
                ext_any_nt += nt > 0; ext_any_dn += dn > 0; ext_both += (nt > 0 and dn > 0)
                if ex == b: forced_b += 1
            elif ex-en == 10:
                norm_r.append(rr)
    print(f"EXT1334 extended_trades_pooled={ext_tr} blocker_days_notraded={blk_notraded} blocker_days_sealedLD={blk_dn} "
          f"ext_with_notraded={ext_any_nt} ext_with_sealedLD={ext_any_dn} ext_with_both={ext_both} ext_forced_exit_at_window_end={forced_b} "
          f"ext_gross_r_mean={np.mean(ext_r):.4f} ext_gross_r_med={np.median(ext_r):.4f} norm10_gross_r_mean={np.mean(norm_r):.4f} norm10_gross_r_med={np.median(norm_r):.4f}")
    print(f"OCC1334 util_med={np.median([d['util'] for d in per_seed]):.4f} util_p10={np.percentile([d['util'] for d in per_seed],10):.4f} "
          f"util_p90={np.percentile([d['util'] for d in per_seed],90):.4f} occ_mean_med={np.median([d['occ_mean'] for d in per_seed]):.4f} "
          f"empty_day_share_med={np.median([d['empty_day'] for d in per_seed]):.4f} full8_day_share_med={np.median([d['full_day'] for d in per_seed]):.4f} "
          f"empty_slotday_share_med={1-np.median([d['util'] for d in per_seed]):.4f}")
    occdist = np.median([(occ_all[sd] == k).mean() for sd in range(30)] for k in range(9)) if False else None
    print("OCCDIST1334 median_share_of_days_by_occupied_slots " +
          " ".join(f"k{k}={np.median([(occ_all[sd]==k).mean() for sd in range(30)]):.4f}" for k in range(9)))
    # invested weight 0.5%
    inv_w = []
    for sd, tr in enumerate(trs):
        val = np.zeros(nd)
        for en, ex, i, rr, ec in tr:
            val[en-a:ex-a] += ec * p.P[en:ex, i]/p.P[en, i]
        inv_w.append(val/eqs_by[0.005][sd])
    inv_w = np.array(inv_w)
    print(f"INVESTED1334 cost=0.500% invested_weight_mean_med={np.median(inv_w.mean(1)):.4f} invested_weight_day_med_of_seed_medians={np.median(np.median(inv_w,1)):.4f} "
          f"cash_weight_mean_med={1-np.median(inv_w.mean(1)):.4f} days_invested_lt50pct_share_med={np.median((inv_w<0.5).mean(1)):.4f}")
    # capital-weighted holding 0.5%
    cw = [np.sum([x[4]*(x[1]-x[0]) for x in tr])/np.sum([x[4] for x in tr]) for tr in trs]
    print(f"HOLDCW1334 capital_weighted_holding_days_med={np.median(cw):.4f} p10={np.percentile(cw,10):.4f} p90={np.percentile(cw,90):.4f}")

    # ---- single-trade gross return distribution ----
    print(f"TRADE_R1334 pooled30seeds n={len(pooled_r)} gross_mean={pooled_r.mean():.4f} gross_sd={pooled_r.std(ddof=1):.4f} {fmtq(pooled_r)} "
          f"win_share={(pooled_r>0).mean():.4f} share_gt10pct={(pooled_r>0.10).mean():.4f} share_gt20pct={(pooled_r>0.20).mean():.4f} "
          f"share_lt_minus10pct={(pooled_r<-0.10).mean():.4f} min={pooled_r.min():.4f} max={pooled_r.max():.4f} "
          f"per_seed_mean_med={np.median([d['r_mean'] for d in per_seed]):.4f} per_seed_med_med={np.median([d['r_med'] for d in per_seed]):.4f} "
          f"per_seed_win_med={np.median([d['win'] for d in per_seed]):.4f}")
    for c in MAIN:
        net = pooled_r - c
        print(f"TRADE_NET1334 cost={c:.3%} net_mean={net.mean():.4f} net_med={np.median(net):.4f} win_share={(net>0).mean():.4f} "
              f"cost_over_mean_gross_r={c/pooled_r.mean():.4f}")

    # ---- gate share by year ----
    for y in range(2021, 2027):
        ts_ = [t for t in range(a, b) if int(p.days[t][:4]) == y]
        open_ = [t for t in ts_ if p.above[t-1]]
        cand = [int((p.maskA[t-1] & p.traded[t] & ~p.luS[t]).sum()) for t in open_]
        print(f"GATE1334 yr{y} entry_days={len(ts_)} gate_open={len(open_)} gate_open_share={len(open_)/len(ts_):.4f} "
              f"cand_on_open_days_med={np.median(cand) if cand else float('nan'):.1f} cand_min={min(cand) if cand else -1} cand_max={max(cand) if cand else -1}")
    ts_ = list(range(a, b)); open_ = [t for t in ts_ if p.above[t-1]]
    print(f"GATE1334 ALL entry_days={len(ts_)} gate_open={len(open_)} gate_open_share={len(open_)/len(ts_):.4f}")

    # ---- yearly occupancy + turnover per tier ----
    for y in range(2021, 2027):
        m = yrs_all == y
        print(f"OCCYEAR1334 yr{y} ndays={int(m.sum())} util_med={np.median(occ_all[:, m].sum(1)/(8*m.sum())):.4f} "
              f"occ_mean_med={np.median(occ_all[:, m].mean(1)):.4f} empty_day_share_med={np.median((occ_all[:, m]==0).mean(1)):.4f} "
              f"full8_share_med={np.median((occ_all[:, m]==8).mean(1)):.4f} invested_wt_mean_med={np.median(inv_w[:, m].mean(1)):.4f}")
    for c in TIERS:
        rows = {y: [] for y in range(2021, 2027)}; overall = []
        for sd, tr in enumerate(tr_by[c]):
            eq = eqs_by[c][sd]
            for y in range(2021, 2027):
                m = yrs_all == y; avg = eq[m].mean()
                buy = sum(x[4] for x in tr if int(p.days[x[0]][:4]) == y)
                sellg = sum(x[4]*(1+x[3]) for x in tr if int(p.days[x[1]][:4]) == y)
                nent = sum(1 for x in tr if int(p.days[x[0]][:4]) == y)
                nexit = sum(1 for x in tr if int(p.days[x[1]][:4]) == y)
                costamt = sum(x[4]*c for x in tr if int(p.days[x[1]][:4]) == y)
                rows[y].append(dict(nent=nent, nexit=nexit, avg=avg, buy_t=buy/avg, sell_t=sellg/avg,
                                    dbl_t=(buy+sellg)/avg, cost_drag=costamt/avg))
            avg = eq.mean(); buy = sum(x[4] for x in tr); sellg = sum(x[4]*(1+x[3]) for x in tr)
            overall.append(dict(buy_ann=buy/(avg*nd/252), sell_ann=sellg/(avg*nd/252),
                                dbl_ann=(buy+sellg)/(avg*nd/252), n=len(tr),
                                trades_per_year=len(tr)/(nd/252), avg=avg,
                                cost_drag_ann=sum(x[4]*c for x in tr)/(avg*nd/252)))
        print(f"TURNALL1334 cost={c:.3%} buy_turnover_ann_med={np.median([d['buy_ann'] for d in overall]):.4f} "
              f"buy_ann_p10={np.percentile([d['buy_ann'] for d in overall],10):.4f} buy_ann_p90={np.percentile([d['buy_ann'] for d in overall],90):.4f} "
              f"sell_gross_turnover_ann_med={np.median([d['sell_ann'] for d in overall]):.4f} "
              f"double_sided_ann_med={np.median([d['dbl_ann'] for d in overall]):.4f} "
              f"trades_per_year_med={np.median([d['trades_per_year'] for d in overall]):.2f} "
              f"cost_drag_pct_avgNAV_per_year_med={np.median([d['cost_drag_ann'] for d in overall]):.4f}")
        for y in range(2021, 2027):
            rr = rows[y]; ndy = int((yrs_all == y).sum()); ann = 252/ndy
            print(f"TURNYEAR1334 cost={c:.3%} yr{y} ndays={ndy} n_entry_med={np.median([d['nent'] for d in rr]):.1f} "
                  f"n_entry_min={min(d['nent'] for d in rr)} n_entry_max={max(d['nent'] for d in rr)} n_exit_med={np.median([d['nexit'] for d in rr]):.1f} "
                  f"avgNAV_med={np.median([d['avg'] for d in rr]):.4f} buy_turn_period_med={np.median([d['buy_t'] for d in rr]):.4f} "
                  f"sell_gross_turn_period_med={np.median([d['sell_t'] for d in rr]):.4f} double_period_med={np.median([d['dbl_t'] for d in rr]):.4f} "
                  f"buy_turn_ann_med={np.median([d['buy_t'] for d in rr])*ann:.4f} double_ann_med={np.median([d['dbl_t'] for d in rr])*ann:.4f} "
                  f"cost_drag_period_med={np.median([d['cost_drag'] for d in rr]):.4f}")

    # ---- cost share of gross profit ----
    gross_term = eqs_by[0.0][:, -1]
    for c in MAIN:
        net_term = eqs_by[c][:, -1]
        drag = np.log(gross_term/net_term); gl = np.log(gross_term)
        share_log = drag/gl
        share_simple = (gross_term-net_term)/(gross_term-1)
        cash = []
        for tr in tr_by[c]:
            gp = sum(x[4]*x[3] for x in tr); ca = sum(x[4]*c for x in tr)
            cash.append((ca/gp if gp > 0 else np.nan, ca, gp))
        print(f"COSTSHARE1334 cost={c:.3%} gross_term_med={np.median(gross_term):.4f} net_term_med={np.median(net_term):.4f} "
              f"log_drag_med={np.median(drag):.4f} log_drag_p10={np.percentile(drag,10):.4f} log_drag_p90={np.percentile(drag,90):.4f} "
              f"gross_log_profit_med={np.median(gl):.4f} net_log_profit_med={np.median(np.log(net_term)):.4f} "
              f"share_log_med={np.median(share_log):.4f} share_log_p10={np.percentile(share_log,10):.4f} share_log_p90={np.percentile(share_log,90):.4f} "
              f"share_simple_med={np.median(share_simple):.4f} share_cash_cost_over_grossPnL_med={np.median([x[0] for x in cash]):.4f} "
              f"sum_cost_amt_med={np.median([x[1] for x in cash]):.4f} sum_grossPnL_amt_med={np.median([x[2] for x in cash]):.4f} "
              f"log_drag_per_year_med={np.median(drag)/(nd/252):.4f}")
    print("TRIALS1334 trials=1 descriptive turnover/holding accounting; 4 cost tiers (0=gross ref) + 3 random controls for P2, "
          "0 new picking parameters, 0 search; rule frozen inherited, hist ~15000 param sets (LESSONS) not counted here")
    print("NOTE1334 pooled trades across 30 seeds overlap (same market days, correlated picks) - pooled distribution is descriptive, not 30x independent sample; "
          "buy amount assumes slot cash fully invested at close, no 100-share lot rounding / partial fill (unverified); "
          "turnover denominator mean daily eq includes cash days, so gate-closed idle periods dilute turnover; "
          "cost deducted on entry capital (cap*=1+r-c), not on sell proceeds - cash cost amounts follow engine convention; "
          "pseudo-OOS (rule selected knowing 2021-2026 outcomes), rolling 24m are median-curve slices not true OOS; "
          "2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "slippage/impact beyond fixed tier unverified; medians across seeds not additive. Paper only, no orders.")
    print("DONE1334")

if __name__ == "__main__":
    main()
