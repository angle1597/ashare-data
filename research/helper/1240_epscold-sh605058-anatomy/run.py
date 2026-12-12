#!/usr/bin/env python3
"""1240 eps-cold 2026-09 sh605058 single-ticket anatomy. Descriptive, trials=1, 0 new params, no filter.
Reproduces 1235 anchors first (eps-cold = maskA & PIT epsTTM>0 pubDate<=t-1, 8 slots hold10 lag1 close,
gate t-1, 30 seeds, panel 942 ext to 2026-12-11): full-period 3-tier medians 2.3912/1.9868/1.3652,
2026 factor med 1.1661, Sep factor med 1.0921, Sep HHI med 0.7183, max single pos contrib med 0.2400,
max ticket sh605058 in 30/30 seeds with entry 2026-09-08 x23 / 09-10 x6 / 09-04 x1.
Then anatomy of that one ticket only: entry-date distribution across seeds; holding-period daily price
path for each of the three entry variants (signal day + entry..exit closes, OHLC, daily R, cum gross vs
entry close, volume V, amount AMT, luS/dnS/LU/LD/traded/isST flags from panel); contribution decomposition
contrib=entcap*(r-cost)=entcap*r - entcap*cost and shares of Sep pos_sum / net_sum across seeds
(net share also split by net_sum>0 because denominator can be <=0), ex-ticket arithmetic remainder;
signal-day (t-1) candidate-pool position (elig/maskA/maskA&eps counts, gate, epsTTM value + latest fin
pubDate/statDate, eps and r20 ranks within pool). contrib is absolute equity PnL, start=1, cost=0.5% main.
Seeds share the same pool and overlap -- cross-seed frequencies are NOT independent samples.
Paper only, offline, no orders, no filter/rule proposed."""
import os, sys, hashlib, warnings, importlib.util
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
TARGET = "sh605058"

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float('nan')
def pct(v, p):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')
def dist(name, v, fmt=".4f"):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    print(f"DIST1240 {name} n={len(v)} med={np.median(v):{fmt}} p10={np.percentile(v,10):{fmt}} "
          f"p90={np.percentile(v,90):{fmt}} min={v.min():{fmt}} max={v.max():{fmt}} mean={v.mean():{fmt}}")
    return dict(metric=name, n=len(v), med=float(np.median(v)), p10=float(np.percentile(v,10)),
                p90=float(np.percentile(v,90)), min=float(v.min()), max=float(v.max()),
                mean=float(v.mean()))

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1240 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    months_arr = np.array([x[:7] for x in ret_dates])
    print(f"WINDOW1240 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} focus_month=2026-09 ndays_sep={int((months_arr=='2026-09').sum())} "
          f"target={TARGET} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1240 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
          "group=entry_month=2026-09 closed_trades_only; contrib_i=entcap_i*(r_i-cost)=entcap_i*r_i-entcap_i*cost "
          "abs equity PnL start=1 cost=0.5% main; share_pos=contrib/pos_sum share_net=contrib/net_sum "
          "(net_sum can be <=0, split reported); path=signal_day(t-1)+entry..exit OHLC/R/cum_vs_entry_close/V/AMT/"
          "luS/dnS/LU/LD/traded/isST from panel; seeds overlap same pool, frequencies not independent; "
          "trials=1 descriptive 0 new params no filter")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'statDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin['statDate'] = fin['statDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1240 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1240 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1240 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1240 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    p.maskA = mask_eps
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm = med(eqs[:, -1]); assert abs(tm - exp[cost]) < 5e-5, (cost, tm)
        print(f"LEG1240 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1240 anchors epscold 2.3912/1.9868/1.3652 all match 4dp (1235)")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1240 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs[:, idx26[-1] + 1] / eqs[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    sep_factor = np.prod(1 + rets[:, months_arr == "2026-09"], axis=1)
    print(f"YEAR1240 yr2026_epscold_med={med(yr26):.4f} expected1235=1.1661 p10={pct(yr26,10):.4f} "
          f"p90={pct(yr26,90):.4f} min={yr26.min():.4f} max={yr26.max():.4f} seeds_neg={int((yr26<1).sum())}/30")
    for cost in (0.0025, 0.01):
        e2 = store[cost][0]; y2 = e2[:, idx26[-1] + 1] / e2[:, idx26[0]]
        print(f"YEARTIER1240 cost={cost:.3%} yr2026_epscold_med={med(y2):.4f} p10={pct(y2,10):.4f} p90={pct(y2,90):.4f}")
    print(f"SEPFACTOR1240 month=2026-09 factor_med={med(sep_factor):.4f} p10={pct(sep_factor,10):.4f} "
          f"p90={pct(sep_factor,90):.4f} min={sep_factor.min():.4f} max={sep_factor.max():.4f} "
          f"seeds_neg={int((sep_factor<1).sum())}/30 expected1235_med=1.0921")
    assert abs(med(sep_factor) - 1.0921) < 5e-5

    # ---- Sep per-seed + target ticket ----
    cost = 0.005
    ti = sym_idx[TARGET]
    seed_rows, tgt_rows = [], []
    max_counter = Counter()
    for sd, trs in enumerate(trades):
        sel = [tr for tr in trs if p.days[tr[0]][:7] == "2026-09"]
        items = []
        for tr in sel:
            items.append(dict(ent_idx=int(tr[0]), exit_idx=int(tr[1]), code_idx=int(tr[2]),
                              ent=p.days[tr[0]], exit=p.days[tr[1]], code=p.syms[tr[2]],
                              gross_r=float(tr[3]), net_r=float(tr[3] - cost),
                              entcap=float(tr[4]), contrib=float(tr[4] * (tr[3] - cost))))
        pos = sorted([x for x in items if x['contrib'] > 0], key=lambda x: -x['contrib'])
        neg = [x for x in items if x['contrib'] < 0]
        pos_sum = sum(x['contrib'] for x in pos); neg_sum = sum(x['contrib'] for x in neg)
        net_sum = pos_sum + neg_sum
        assert abs(net_sum - sum(x['contrib'] for x in items)) < 1e-12
        hhi = sum((x['contrib'] / pos_sum) ** 2 for x in pos) if pos else float('nan')
        mx = pos[0] if pos else None
        if mx: max_counter[mx['code']] += 1
        seed_rows.append(dict(seed=sd, n_entry=len(items), distinct=len(set(x['code'] for x in items)),
                              n_pos=len(pos), n_neg=len(neg), hhi=hhi, pos_sum=pos_sum,
                              neg_sum=neg_sum, net_sum=net_sum,
                              max_code=mx['code'] if mx else '',
                              max_pos_contrib=mx['contrib'] if mx else float('nan'),
                              max_pos_share=mx['contrib'] / pos_sum if mx else float('nan'),
                              second_pos_contrib=pos[1]['contrib'] if len(pos) > 1 else float('nan'),
                              sep_factor=float(sep_factor[sd])))
        tgt = [x for x in items if x['code'] == TARGET]
        assert len(tgt) == 1, (sd, len(tgt))
        x = tgt[0]
        gross_contrib = x['entcap'] * x['gross_r']; cost_drag = x['entcap'] * cost
        assert abs(gross_contrib - cost_drag - x['contrib']) < 1e-12
        assert mx is not None and mx['code'] == TARGET
        pos_ex = pos_sum - x['contrib']; net_ex = net_sum - x['contrib']
        pos_others = [y['contrib'] for y in pos if y is not x]
        hhi_ex = sum((c / pos_ex) ** 2 for c in pos_others) if pos_ex > 0 else float('nan')
        tgt_rows.append(dict(
            seed=sd, entry=x['ent'], exit=x['exit'], ent_idx=x['ent_idx'], exit_idx=x['exit_idx'],
            hold_trading_days=x['exit_idx'] - x['ent_idx'],
            gross_r=x['gross_r'], net_r=x['net_r'], entcap=x['entcap'],
            gross_contrib=gross_contrib, cost_drag=cost_drag, contrib=x['contrib'],
            pos_sum=pos_sum, neg_sum=neg_sum, net_sum=net_sum,
            share_pos=x['contrib'] / pos_sum,
            share_net=(x['contrib'] / net_sum if net_sum != 0 else float('nan')),
            contrib_over_abs_neg=(x['contrib'] / abs(neg_sum) if neg_sum != 0 else float('nan')),
            pos_sum_ex=pos_ex, net_sum_ex=net_ex, hhi=hhi, hhi_ex=hhi_ex,
            second_pos_contrib=pos[1]['contrib'] if len(pos) > 1 else float('nan'),
            n_entry=len(items), n_pos=len(pos)))
    sdf = pd.DataFrame(seed_rows); tdf = pd.DataFrame(tgt_rows)
    assert abs(med(sdf.hhi) - 0.7183) < 5e-5, med(sdf.hhi)
    assert abs(med(sdf.max_pos_contrib) - 0.2400) < 5e-5, med(sdf.max_pos_contrib)
    assert max_counter[TARGET] == 30 and len(max_counter) == 1
    print(f"ASSERT1240 sep anchors yr2026=1.1661 sep_factor=1.0921 hhi_med={med(sdf.hhi):.4f} expected=0.7183 "
          f"max_pos_contrib_med={med(sdf.max_pos_contrib):.4f} expected=0.2400 "
          f"max_code={TARGET} seeds_is_max=30/30 target_entries_per_seed=1/1 all match 1235")

    # entry-date distribution
    print(f"ENTRY1240 target={TARGET} total_entries_pooled30seeds={len(tdf)} distinct_entry_dates={tdf.entry.nunique()} "
          f"distinct_exit_dates={tdf.exit.nunique()}")
    for (ent, ex), sub in sorted(tdf.groupby(['entry', 'exit'])):
        print(f"ENTRY1240 entry={ent} exit={ex} seeds={len(sub)}/30 share={len(sub)/30:.4f} "
              f"hold_td={int(sub.hold_trading_days.iloc[0])} gross_r_med={med(sub.gross_r):.4f} "
              f"gross_r_min={sub.gross_r.min():.4f} gross_r_max={sub.gross_r.max():.4f} "
              f"net_r_med={med(sub.net_r):.4f} entcap_med={med(sub.entcap):.4f} "
              f"entcap_p10={pct(sub.entcap,10):.4f} entcap_p90={pct(sub.entcap,90):.4f} "
              f"entcap_min={sub.entcap.min():.4f} entcap_max={sub.entcap.max():.4f} "
              f"contrib_med={med(sub.contrib):.4f} contrib_min={sub.contrib.min():.4f} "
              f"contrib_max={sub.contrib.max():.4f} share_pos_med={med(sub.share_pos):.4f} "
              f"seeds={','.join(str(int(s)) for s in sub.seed)}")
    assert sorted(tdf.groupby(['entry']).size().values, reverse=True) == [23, 6, 1]

    # contribution decomposition distributions across seeds
    dist_rows = []
    for name in ['gross_r', 'net_r', 'entcap', 'gross_contrib', 'cost_drag', 'contrib',
                 'share_pos', 'share_net', 'contrib_over_abs_neg',
                 'pos_sum', 'neg_sum', 'net_sum', 'pos_sum_ex', 'net_sum_ex',
                 'hhi', 'hhi_ex', 'second_pos_contrib']:
        dist_rows.append(dist(f"target_{name}", tdf[name].values))
    pos_net = tdf[tdf.net_sum > 0]; nonpos_net = tdf[tdf.net_sum <= 0]
    print(f"COUNT1240 seeds_net_sum_pos={len(pos_net)}/30 seeds_net_sum_le0={len(nonpos_net)}/30 "
          f"seeds_share_pos_gt0.5={int((tdf.share_pos>0.5).sum())}/30 "
          f"seeds_share_pos_gt0.8={int((tdf.share_pos>0.8).sum())}/30 "
          f"seeds_net_sum_ex_neg={int((tdf.net_sum_ex<0).sum())}/30 "
          f"seeds_contrib_gt_abs_neg={int((tdf.contrib_over_abs_neg>1).sum())}/30")
    if len(pos_net):
        dist_rows.append(dist("target_share_net_netpos_only", pos_net.share_net.values))
    if len(nonpos_net):
        dist_rows.append(dist("target_share_net_netle0_only", nonpos_net.share_net.values))
    # identity check in medians is not exact (medians of products); report per-seed identity max err
    err = (tdf.gross_contrib - tdf.cost_drag - tdf.contrib).abs().max()
    print(f"DECOMP1240 identity contrib=entcap*r-entcap*cost max_abs_err={err:.3e} "
          f"cost_drag_over_gross_contrib_med={med(tdf.cost_drag/tdf.gross_contrib):.4f} "
          f"cost_over_gross_r_med={med(cost/tdf.gross_r):.4f}")

    # ---- holding paths, one per entry variant ----
    path_rows = []
    variants = sorted(tdf.groupby(['entry', 'exit', 'ent_idx', 'exit_idx']).size().index.tolist())
    for ent, ex, ei, xi in variants:
        ei, xi = int(ei), int(xi)
        gross_engine = float(tdf[(tdf.entry == ent)].gross_r.iloc[0])
        cum_exit = float(p.P[xi, ti] / p.P[ei, ti] - 1)
        close_ratio = float(p.Cf[xi, ti] / p.Cf[ei, ti] - 1)
        assert abs(cum_exit - gross_engine) < 1e-9, (ent, cum_exit, gross_engine)
        hold = range(ei + 1, xi + 1)
        print(f"PATHSUM1240 entry={ent} exit={ex} entry_close={p.Cf[ei,ti]:.4f} exit_close={p.Cf[xi,ti]:.4f} "
              f"gross_r_engine={gross_engine:.4f} cum_P_exit={cum_exit:.4f} close_ratio_exit={close_ratio:.4f} "
              f"max_close_hold={max(p.Cf[t,ti] for t in range(ei,xi+1)):.4f} "
              f"max_close_date={p.days[max(range(ei,xi+1), key=lambda t: p.Cf[t,ti])]} "
              f"min_close_hold={min(p.Cf[t,ti] for t in range(ei,xi+1)):.4f} "
              f"luS_days_hold_ex_entry={int(sum(bool(p.luS[t,ti]) for t in hold))} "
              f"LU_days_hold_ex_entry={int(sum(bool(p.LU[t,ti]) for t in hold))} "
              f"dnS_days_hold_ex_entry={int(sum(bool(p.dnS[t,ti]) for t in hold))} "
              f"LD_days_hold_ex_entry={int(sum(bool(p.LD[t,ti]) for t in hold))} "
              f"entry_luS={bool(p.luS[ei,ti])} traded_all_signal_to_exit={bool(all(p.traded[t,ti] for t in range(ei-1,xi+1)))}")
        for t in range(ei - 1, xi + 1):
            off = t - ei
            cum = float(p.P[t, ti] / p.P[ei, ti] - 1) if t >= ei else float('nan')
            row = dict(entry_variant=ent, exit_variant=ex, date=p.days[t], offset=off,
                       role=('signal' if off == -1 else 'entry' if off == 0 else 'exit' if t == xi else 'hold'),
                       open=float(p.O[t, ti]), high=float(p.H[t, ti]), low=float(p.L[t, ti]),
                       close=float(p.C[t, ti]), close_f=float(p.Cf[t, ti]),
                       daily_R=float(p.R[t, ti]), cum_gross_vs_entry=cum,
                       volume=float(p.V[t, ti]), amount=float(p.AMT[t, ti]),
                       luS=bool(p.luS[t, ti]), dnS=bool(p.dnS[t, ti]),
                       LU=bool(p.LU[t, ti]), LD=bool(p.LD[t, ti]),
                       traded=bool(p.traded[t, ti]), isST=bool(p.ISST[t, ti]))
            path_rows.append(row)
            print(f"PATH1240 entry={ent} date={row['date']} off={off:+d} role={row['role']} "
                  f"O={row['open']:.4f} H={row['high']:.4f} L={row['low']:.4f} C={row['close']:.4f} "
                  f"R={row['daily_R']:.4f} cum={cum:.4f} V={row['volume']:.0f} AMT={row['amount']:.0f} "
                  f"luS={int(row['luS'])} dnS={int(row['dnS'])} LU={int(row['LU'])} LD={int(row['LD'])} "
                  f"traded={int(row['traded'])} isST={int(row['isST'])}")
    pdf = pd.DataFrame(path_rows)

    # ---- signal-day candidate pool position ----
    fin_tgt = fin[fin['code'].str.replace('.', '', regex=False) == TARGET].copy()
    sig_rows = []
    for ent, ex, ei, xi in variants:
        ei = int(ei); s = ei - 1
        cand_eps = np.where(mask_eps[s])[0]; cand_a = np.where(mask_orig[s])[0]
        cand_elig = np.where(p.elig[s])[0]
        eps_t = float(eps[s, ti]); r20_t = float(p.r20[s, ti])
        def rank_desc(vals, v):
            vals = np.asarray(vals, float); vals = vals[np.isfinite(vals)]
            return int(1 + np.sum(vals > v)), int(len(vals))
        eps_rank, eps_n = rank_desc(eps[s, cand_eps], eps_t)
        r20_rank_eps, _ = rank_desc(p.r20[s, cand_eps], r20_t)
        r20_rank_elig, _ = rank_desc(p.r20[s, cand_elig], r20_t)
        latest = fin_tgt[fin_tgt['pubDate'] <= p.days[s]].tail(1)
        pub = latest['pubDate'].iloc[0] if len(latest) else 'NA'
        stat = latest['statDate'].iloc[0] if len(latest) else 'NA'
        eps_fin = float(latest['epsTTM'].iloc[0]) if len(latest) else float('nan')
        row = dict(entry=ent, signal_date=p.days[s], gate_above=bool(p.above[s]),
                   n_elig=int(len(cand_elig)), n_maskA=int(len(cand_a)), n_maskA_eps=int(len(cand_eps)),
                   target_in_elig=bool(p.elig[s, ti]), target_in_maskA=bool(mask_orig[s, ti]),
                   target_in_maskA_eps=bool(mask_eps[s, ti]),
                   epsTTM=eps_t, eps_fin_latest=eps_fin, fin_pubDate=pub, fin_statDate=stat,
                   eps_rank_desc_in_maskA_eps=eps_rank, eps_rank_pct=eps_rank / eps_n if eps_n else float('nan'),
                   r20=r20_t, r20_rank_desc_in_maskA_eps=r20_rank_eps,
                   r20_rank_desc_in_elig=r20_rank_elig,
                   signal_close=float(p.Cf[s, ti]), entry_close=float(p.Cf[ei, ti]),
                   entry_day_R=float(p.R[ei, ti]), entry_luS=bool(p.luS[ei, ti]),
                   seeds_with_this_entry=int((tdf.entry == ent).sum()))
        sig_rows.append(row)
        print(f"SIGNAL1240 entry={ent} signal={row['signal_date']} gate_above={row['gate_above']} "
              f"n_elig={row['n_elig']} n_maskA={row['n_maskA']} n_maskA_eps={row['n_maskA_eps']} "
              f"target_in_elig={row['target_in_elig']} target_in_maskA={row['target_in_maskA']} "
              f"target_in_maskA_eps={row['target_in_maskA_eps']} epsTTM={eps_t:.6f} "
              f"fin_pubDate={pub} fin_statDate={stat} eps_fin_latest={eps_fin:.6f} "
              f"eps_rank_desc_in_maskA_eps={eps_rank}/{eps_n} eps_rank_pct={row['eps_rank_pct']:.4f} "
              f"r20={r20_t:.4f} r20_rank_desc_in_maskA_eps={r20_rank_eps}/{len(cand_eps)} "
              f"r20_rank_desc_in_elig={r20_rank_elig}/{len(cand_elig)} "
              f"signal_close={row['signal_close']:.4f} entry_close={row['entry_close']:.4f} "
              f"entry_day_R={row['entry_day_R']:.4f} entry_luS={row['entry_luS']} "
              f"seeds_with_this_entry={row['seeds_with_this_entry']}/30")
    sigdf = pd.DataFrame(sig_rows)

    tdf_out = tdf.drop(columns=['ent_idx', 'exit_idx'])
    tdf_out.to_csv(os.path.join(here, "sh605058_per_seed.csv"), index=False, float_format="%.6f")
    pdf.to_csv(os.path.join(here, "sh605058_paths.csv"), index=False, float_format="%.6f")
    sigdf.to_csv(os.path.join(here, "sh605058_signal_pool.csv"), index=False, float_format="%.6f")
    pd.DataFrame(dist_rows).to_csv(os.path.join(here, "sh605058_distributions.csv"),
                                   index=False, float_format="%.6f")
    print(f"CSV1240 wrote sh605058_per_seed.csv rows={len(tdf_out)} sh605058_paths.csv rows={len(pdf)} "
          f"sh605058_signal_pool.csv rows={len(sigdf)} sh605058_distributions.csv rows={len(dist_rows)}")
    print("TRIALS1240 trials=1; descriptive single-ticket anatomy only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, engine 981 via 1235, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1240 closed trades only by entry month 2026-09; 30 seeds draw from same candidate pool and overlap, "
          "cross-seed entry frequencies/contrib levels are not independent samples and entcap mixes equity scale "
          "with ticket return (gross_r/entcap reported separately); share_net denominator net_sum<=0 in some seeds "
          "so share_net is split by sign and not a bounded share there; ex-ticket pos/net/HHI is arithmetic remainder "
          "of the same realised trades, not a re-run without the ticket (slots would refill, unverified); "
          "path prices are panel OHLC/Cf as stored, adjustment/dividend basis unverified, V/AMT units as stored "
          "unverified; fin PIT pubDate<=t-1 same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN "
          "unverified; delisted final-crash and slippage beyond fixed cost unverified. "
          "Descriptive only, no filter, paper only, no orders.")
    print("DONE1240")

if __name__ == "__main__":
    main()
