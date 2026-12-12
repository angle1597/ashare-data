#!/usr/bin/env python3
"""1210 epscold size-bucket split: does epscold return come only from small caps?
Descriptive only, trials=1, quintiles predeclared, zero parameter search. Paper only.
Leg frozen: eps-cold (1132 maskA & PIT epsTTM>0, 8 slots hold10 lag1 close, gate t-1),
30 seeds, costs 0.25/0.5/1%, panel 942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amt NaN, unverified), window 2021-01-04..2026-12-11.
Size: panel itself has NO market-cap/share field; float cap = liqaShare (PIT by
pubDate<=signal day t-1, cache_fin_bs.parquet, same PIT construction as epsTTM in
1203) * Cf[t-1]. liqaShare unit cross-checked vs turnover-implied float shares
(V lots*100/(turn/100)) on two dates. Bucket Q1..Q5 = quintile of float cap within
that day's elig universe (point-in-time breakpoints); candidates are elig subset.
Two views: (1) trade attribution of the frozen all-pool runs (bucket of entry t-1;
per-seed sum entcap*(r-cost) + open MTM resid == term-1, bucket share reported);
(2) restricted-pool reruns mask_eps & bucket==q (same engine/seeds/costs) - segment
description only, NOT new candidates; pool shrinkage/idle cash confounds terminal.
Anchors asserted 4dp: epscold 2.3912/1.9868/1.3652.
Requires pyarrow 14.0.2 in /tmp/pylibs (pip install --no-deps --target /tmp/pylibs
pyarrow==14.0.2). Offline: local files only."""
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
def q3(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def pit_panel(fin, col, p):
    """Verbatim 1203 PIT construction: latest pubDate<=day value per sym."""
    days_arr = np.array(p.days)
    out = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g[col].values.astype(float)
        out[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    return out, matched

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    turn_path = f"{ext}/turn_aligned_v3_ext.npz"
    for f in p.files + [fin_path, turn_path]:
        print(f"MANIFEST1210 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1210 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1210 epscold frozen 1132 (maskA&PIT_epsTTM>0, 8slot hold10 lag1 close gate t-1); "
          "floatcap_yi=liqaShare_PIT(pubDate<=t-1)*Cf[t-1]/1e8; bucket=quintile within elig[t-1] "
          "(Q1 smallest); attribution per-seed entcap*(r-cost) shares + open resid =term-1; "
          "restricted reruns mask_eps&bucket==q same engine/30seeds; trials=1 descriptive")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM', 'liqaShare'])
    for c in ('epsTTM', 'liqaShare'):
        fin[c] = pd.to_numeric(fin[c], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1210 rows={len(fin)} codes={fin['code'].nunique()} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())} liqaShare_nan={int(fin['liqaShare'].isna().sum())} "
          f"liqaShare_le0={int((fin['liqaShare']<=0).sum())}")
    eps, matched = pit_panel(fin, 'epsTTM', p)
    liqa, matched2 = pit_panel(fin, 'liqaShare', p)
    print(f"PIT1210 fin_codes_matched eps={matched} liqa={matched2} of {fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1210 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())} (1203: 8450/5287/0.6257/1143)")

    # float cap + quintile buckets within elig each day
    cap = liqa * p.Cf / 1e8  # yi yuan
    cap_ok = np.isfinite(cap) & (cap > 0)
    bucket = np.full((p.T, p.N), -1, dtype=np.int8)
    bps = []  # daily elig breakpoints 20/40/60/80
    for t in range(p.T):
        idx = np.where(p.elig[t] & cap_ok[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(cap[t, idx]))
        bucket[t, idx] = np.minimum(((o + 0.5) / len(idx) * 5).astype(int), 4)
        if a <= t <= b:
            bps.append(np.percentile(cap[t, idx], [20, 40, 60, 80]))
    bps = np.array(bps)
    print("BREAK1210 elig_floatcap_yi_breakpoint_median_over_window_days "
          + " ".join(f"p{q}={np.median(bps[:, j]):.2f}" for j, q in enumerate((20, 40, 60, 80)))
          + f" ndays={len(bps)}")
    elig_cells = p.elig[sl] & cap_ok[sl]
    print(f"SIZE1210 elig_cells={int(p.elig[sl].sum())} elig_cap_known={int(elig_cells.sum())} "
          f"known_share={elig_cells.sum()/p.elig[sl].sum():.4f} "
          f"elig_floatcap_yi_med={np.median(cap[sl][elig_cells]):.2f} "
          f"p10={np.percentile(cap[sl][elig_cells],10):.2f} p90={np.percentile(cap[sl][elig_cells],90):.2f}")
    cand = mask_eps[sl]
    cand_known = cand & cap_ok[sl]
    print(f"SIZE1210 cand_cells={int(cand.sum())} cand_cap_known={int(cand_known.sum())} "
          f"known_share={cand_known.sum()/cand.sum():.4f} "
          f"cand_floatcap_yi_med={np.median(cap[sl][cand_known]):.2f} "
          f"p10={np.percentile(cap[sl][cand_known],10):.2f} p90={np.percentile(cap[sl][cand_known],90):.2f}")
    for qi in range(5):
        cells = int((cand & (bucket[sl] == qi)).sum())
        days_q = int(((mask_eps[sl] & (bucket[sl] == qi)).sum(1) > 0).sum())
        print(f"CAND1210 Q{qi+1} cells={cells} cell_share_of_known={cells/max(int(cand_known.sum()),1):.4f} "
              f"signal_days_with_cand={days_q} cells_per_signal_day={cells/max(days_q,1):.2f}")
    print(f"CAND1210 unknown_bucket_cells={int((cand & (bucket[sl] < 0)).sum())}")

    # liqaShare unit cross-check vs turnover-implied float shares
    turn = np.load(turn_path)['turn']
    for d in ('2023-06-30', '2026-11-30'):
        t = p.di[d]
        implied = p.V[t] * 100 / (turn[t] / 100)
        m = cap_ok[t] & np.isfinite(implied) & (implied > 0) & p.traded[t] & (liqa[t] > 0)
        r = liqa[t][m] / implied[m]
        print(f"CHECK1210 {d} n={int(m.sum())} liqa_over_turnover_implied "
              f"p10={np.percentile(r,10):.4f} med={np.median(r):.4f} p90={np.percentile(r,90):.4f} "
              f"log_corr={np.corrcoef(np.log(liqa[t][m]), np.log(implied[m]))[0,1]:.4f}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1210 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")

    exp_eps = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    for cost in eng.COSTS:
        p.maskA = mask_eps
        eqs, all_tr = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eqs.append(eq); all_tr.append(tr)
            pnl = sum(tc[4] * (tc[3] - cost) for tc in tr)
            resid = (eq[-1] - 1) - pnl  # open positions at b (exd>b) MTM, not in trades
            assert abs(resid) < 0.2, (cost, sd, pnl, eq[-1], resid)
        eqs = np.array(eqs); store[cost] = (eqs, all_tr)
        tm, t10, t90 = q3(eqs[:, -1])
        assert abs(tm - exp_eps[cost]) < 5e-5, (cost, tm)
        print(f"ANCHOR1210 epscold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"expected={exp_eps[cost]:.4f} mdd_med={med([eng.mdd(e) for e in eqs]):.4f} "
              f"ntr_med={np.median([len(t) for t in all_tr]):.1f}")
        resid_all = [(eqs[sd,-1]-1) - sum(tc[4]*(tc[3]-cost) for tc in all_tr[sd]) for sd in range(30)]
        print(f"OPEN1210 cost={cost:.3%} open_mtm_resid_med={np.median(resid_all):.4f} "
              f"resid_share_of_term_minus1_med={np.median([resid_all[sd]/(eqs[sd,-1]-1) for sd in range(30)]):.4f}")
        # trade attribution by bucket of signal day (entry-1)
        for qi in list(range(5)) + [-1]:
            pooled_r, pooled_cap, per_seed_pnl, per_seed_share, per_seed_n = [], [], [], [], []
            per_seed_share_closed = []
            seg_r = {0: [], 1: []}  # entry yr<=2023 / >=2024, net
            for sd in range(30):
                trs = [tc for tc in all_tr[sd] if int(bucket[tc[0]-1, tc[2]]) == qi]
                pnl_q = sum(tc[4] * (tc[3] - cost) for tc in trs)
                per_seed_pnl.append(pnl_q)
                per_seed_share.append(pnl_q / (eqs[sd, -1] - 1))
                closed = sum(tc[4] * (tc[3] - cost) for tc in all_tr[sd])
                per_seed_share_closed.append(pnl_q / closed)
                per_seed_n.append(len(trs))
                for tc in trs:
                    pooled_r.append(tc[3]); pooled_cap.append(cap[tc[0]-1, tc[2]])
                    seg_r[0 if int(p.days[tc[0]][:4]) <= 2023 else 1].append(tc[3] - cost)
            pooled_r = np.array(pooled_r)
            nm = f"Q{qi+1}" if qi >= 0 else "UNK"
            if len(pooled_r) == 0:
                print(f"ATTR1210 {nm} cost={cost:.3%} n_pooled=0")
                continue
            sm, s10, s90 = q3(per_seed_share)
            print(f"ATTR1210 {nm} cost={cost:.3%} n_pooled={len(pooled_r)} "
                  f"n_per_seed_med={np.median(per_seed_n):.1f} "
                  f"gross_mean={pooled_r.mean():.4f} gross_med={np.median(pooled_r):.4f} "
                  f"net_mean={pooled_r.mean()-cost:.4f} win_gross={np.mean(pooled_r>0):.4f} "
                  f"floatcap_yi_med={np.nanmedian(pooled_cap):.2f} "
                  f"pnl_per_seed_med={np.median(per_seed_pnl):.4f} "
                  f"share_of_term_minus1_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} "
                  f"share_of_closed_pnl_med={np.median(per_seed_share_closed):.4f} "
                  f"net_mean_21_23={np.mean(seg_r[0]) if seg_r[0] else float('nan'):.4f}(n={len(seg_r[0])}) "
                  f"net_mean_24_26={np.mean(seg_r[1]) if seg_r[1] else float('nan'):.4f}(n={len(seg_r[1])})")
        # cumulative small shares per seed
        for label, qs in (("Q1", [0]), ("Q1Q2", [0, 1]), ("Q4Q5", [3, 4]), ("Q5", [4])):
            shares = []
            for sd in range(30):
                pnl_q = sum(tc[4] * (tc[3] - cost) for tc in all_tr[sd]
                            if int(bucket[tc[0]-1, tc[2]]) in qs)
                shares.append(pnl_q / (eqs[sd, -1] - 1))
            sm, s10, s90 = q3(shares)
            print(f"CUM1210 {label} cost={cost:.3%} share_of_term_minus1_med={sm:.4f} "
                  f"p10={s10:.4f} p90={s90:.4f}")
    print("ASSERT1210 epscold 0.25/0.5/1% = 2.3912/1.9868/1.3652 match 4dp; "
          "bucket pnl + open MTM resid = term-1 per seed")

    # restricted-pool reruns per quintile
    for qi in range(5):
        mask_q = mask_eps & (bucket == qi)
        cells = int(mask_q[sl].sum())
        for cost in eng.COSTS:
            p.maskA = mask_q
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
            eqs = np.array(eqs)
            tm, t10, t90 = q3(eqs[:, -1])
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            print(f"RESTR1210 Q{qi+1} cost={cost:.3%} cells={cells} term_med={tm:.4f} "
                  f"p10={t10:.4f} p90={t90:.4f} mdd_med={med([eng.mdd(e) for e in eqs]):.4f} "
                  f"ntr_med={np.median(ntrs):.1f} zero_ret_day_share_med={med((rets==0).mean(axis=1)):.4f} "
                  f"seeds_ge2={int((eqs[:,-1]>=2).sum())}/30")
            if cost == 0.005:
                eng.summarize(f"restrQ{qi+1} cost=0.500%", eqs, dates, ret_yrs, ew_w)
    p.maskA = mask_orig
    # all-pool + EW + random control summaries at 0.5%
    eng.summarize("epscold-all cost=0.500%", store[0.005][0], dates, ret_yrs, ew_w)
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)
    eqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
    req = np.array(eqs)
    tm, t10, t90 = q3(req[:, -1])
    print(f"RAND1210 rand-cold-elig cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={med([eng.mdd(e) for e in req]):.4f}")
    eng.summarize("rand-cold cost=0.500%", req, dates, ret_yrs, ew_w)

    print("TRIALS1210 trials=1; descriptive size-quintile segmentation only (5 predeclared "
          "buckets), 0 new parameters, 0 search, restricted pools are segments not candidates, "
          "no rule/filter change; eps filter frozen 1132, engine 981, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1210 float cap uses liqaShare PIT pubDate<=signal day (same-day pub intraday "
          "timing unverified; share changes between filings unverified; liqaShare<=0/nan = "
          "unknown bucket, excluded from restricted pools); quintile breakpoints within elig "
          "universe that day, not whole market incl ST/<3/illiquid (unverified alternative); "
          "restricted terminal confounded by pool shrinkage/idle cash (zero-ret share reported) "
          "and same 8 slots chasing fewer candidates - per-trade attribution is primary; "
          "bucket pnl share uses entcap weighting (compounding path-dependent), medians across "
          "seeds not additive; trades within seed overlap (10d holds, 8 slots) not independent; "
          "legs selected knowing 2021-2026 in-sample/pseudo-OOS, true OOS unverified; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted "
          "final-crash completeness unverified; dividend adjustment unverified; slippage "
          "beyond fixed cost unverified, esp small caps; 2021 from 01-04, 2026 to 12-11 "
          "incomplete. Paper only, no orders.")
    print("DONE1210")

if __name__ == "__main__":
    main()
