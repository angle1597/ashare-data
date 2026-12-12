#!/usr/bin/env python3
"""1144: yearly forward-return distribution, eps-removed vs kept cold candidates
(expansion of 1140 FWD layer, esp. 2024 removed tail). Descriptive only,
trials=1 (this descriptive item), no new filter/threshold scan, paper only.
Reuses helper981 Panel+run_cold frozen engine and 1132 eps PIT construction verbatim
(mask_new = maskA & finite eps & eps>0, latest pubDate<=signal day).
Layers per year (2021-2026):
 (1) pool: signal-day stock cells mask[signal], signal in [2021-01-04,2026-12-11]
     (1132 POOL convention; sums to 8450 orig / 5287 new), by signal-date year.
 (2) entry opportunity: entry day t in [a,b), gate above[t-1] (main EW>MA20),
     executable cand = mask[t-1] & traded[t] & ~luS[t] (run_cold convention,
     before held-stock exclusion which is path-dependent), by entry-date year.
 (3) activity: 30 seeds cost 0.5%, entries & closed trades by entry year,
     slot utilisation by calendar day (replica of run_cold counting entries/
     occupancy, asserted identical eq+trades to run_cold for every seed/leg).
 (4) kept vs removed executable gate candidates: forward return P[t+10]/P[t]-1
     (engine entry t close, exit t+10 close; t+10<=b only), descriptive.
P2 anchors recomputed: both legs costs 0.25/0.5/1% 30 seeds, EW + same-engine
random-from-elig control at 0.5%. Offline. Requires pyarrow (/tmp/pylibs auto)."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
YEARS = list(range(2021, 2027))

def replica(p, a, b, cost, seed):
    """run_cold verbatim + entry/occupancy counting. Returns eq,trades,entries,occ."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []; entries = []; occ = np.zeros(b-a+1)
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {x for x in hold if x >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                    entries.append((t, int(i)))
        occ[t-a] = sum(1 for x in hold if x >= 0)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, entries, occ

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1144 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    yrs_all = np.array([int(d[:4]) for d in p.days])
    print(f"WINDOW1144 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1144 descriptive yearly fwd distribution of 1132/1140 filter only; orig=maskA, new=maskA&PIT_epsTTM>0; "
          "engine run_cold frozen 8slot hold10 gate_above[t-1] entry t close excl sealed-lu/held, "
          "exit t+10 close defer dnS/suspension; trials=1 descriptive only, no threshold scan")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"FIN1144 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    masks = {"orig": mask_orig, "new": mask_new}

    # ---- layer 1: pool by signal year, signal in [a,b] (1132 convention) ----
    for y in YEARS + [0]:
        sel = np.zeros(p.T, bool); sel[a:b+1] = True
        if y: sel &= (yrs_all == y)
        row = {}
        for tag, m in masks.items():
            cells = int(m[sel].sum()); sdays = int((m[sel].sum(1) > 0).sum())
            row[tag] = (cells, sdays)
        loss = int((mask_orig[sel] & np.isfinite(eps[sel]) & (eps[sel] <= 0)).sum())
        miss = int((mask_orig[sel] & ~np.isfinite(eps[sel])).sum())
        nd = int(sel.sum())
        print(f"POOL1144 year={y if y else 'ALL'} ndays={nd} orig_cells={row['orig'][0]} new_cells={row['new'][0]} "
              f"removed_share={1-row['new'][0]/row['orig'][0]:.4f} loss_cells={loss} eps_missing={miss} "
              f"orig_sigdays={row['orig'][1]} new_sigdays={row['new'][1]} "
              f"sigdays_lost_share={1-row['new'][1]/row['orig'][1]:.4f} "
              f"orig_cells_per_sigday={row['orig'][0]/row['orig'][1]:.2f} new_cells_per_sigday={row['new'][0]/row['new'][1]:.2f}")

    # ---- layer 2: entry opportunity by entry year, t in [a,b) ----
    entry_ts = list(range(a, b))
    gate = {t: bool(p.above[t-1]) for t in entry_ts}
    cand_n = {tag: {} for tag in masks}
    for tag, m in masks.items():
        for t in entry_ts:
            cand_n[tag][t] = int((m[t-1] & p.traded[t] & ~p.luS[t]).sum())
    for y in YEARS + [0]:
        ts = [t for t in entry_ts if y == 0 or int(p.days[t][:4]) == y]
        gt = [t for t in ts if gate[t]]
        s = f"GATE1144 year={y if y else 'ALL'} entry_days={len(ts)} gate_open_days={len(gt)} gate_open_rate={len(gt)/len(ts):.4f}"
        for tag in masks:
            cn = np.array([cand_n[tag][t] for t in gt], float)
            s += (f" {tag}_cand_cells={int(cn.sum())} {tag}_cand_days={int((cn>0).sum())} "
                  f"{tag}_zero_cand_gate_days={int((cn==0).sum())} {tag}_mean_cand_per_gate_day={cn.mean():.2f} "
                  f"{tag}_median_cand={np.median(cn):.1f} {tag}_gate_days_cand_lt8={int((cn<8).sum())} "
                  f"{tag}_share_cand_lt8={(cn<8).mean():.4f}")
        co = sum(cand_n['orig'][t] for t in gt); cnw = sum(cand_n['new'][t] for t in gt)
        s += f" exec_removed_share={1-cnw/co:.4f}"
        print(s)

    # ---- layer 4: kept vs removed forward 10d (gate-open, executable, t+10<=b) ----
    # Forward def identical to 1140 FWD: gross P[t+10]/P[t]-1, entry t close
    # (signal t-1, gate above[t-1]), exit t+10 close, NO cost deducted in FWD
    # lines; net-mean lines subtract fixed roundtrip cost arithmetically.
    # 1140 anchors (n, mean, med, p10, neg_share) asserted to 5e-5 rounding.
    ANCHOR_FWD = {
      2021: ((402,0.0109,0.0003,-0.0648,0.4925),(120,0.0073,0.0069,-0.0493,0.4500)),
      2022: ((749,0.0206,0.0135,-0.0618,0.4085),(299,0.0211,0.0113,-0.0483,0.4147)),
      2023: ((490,0.0155,0.0021,-0.0522,0.4776),(232,0.0134,0.0135,-0.0466,0.3707)),
      2024: ((950,-0.0095,-0.0111,-0.1435,0.5463),(703,-0.0282,-0.0190,-0.2048,0.5804)),
      2025: ((616,0.0299,0.0111,-0.0512,0.4188),(535,0.0193,0.0131,-0.0636,0.3925)),
      2026: ((367,0.0203,0.0082,-0.0710,0.4578),(297,0.0120,0.0051,-0.0683,0.4478)),
      0:    ((3574,0.0124,0.0044,-0.0833,0.4709),(2186,0.0020,0.0047,-0.1189,0.4643)),
    }
    def dist(v):
        q = np.percentile(v, [1,5,10,25,75,90,95,99])
        return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} sd={v.std(ddof=1):.4f} "
                f"p1={q[0]:.4f} p5={q[1]:.4f} p10={q[2]:.4f} p25={q[3]:.4f} p75={q[4]:.4f} "
                f"p90={q[5]:.4f} p95={q[6]:.4f} p99={q[7]:.4f} min={v.min():.4f} max={v.max():.4f} "
                f"le_m20={(v<=-0.20).mean():.4f} le_m10={(v<=-0.10).mean():.4f} "
                f"le_m05={(v<=-0.05).mean():.4f} neg={(v<0).mean():.4f} "
                f"ge_p10={(v>=0.10).mean():.4f} ge_p20={(v>=0.20).mean():.4f} "
                f"mean_net_c0025={v.mean()-0.0025:.4f} mean_net_c005={v.mean()-0.005:.4f} "
                f"mean_net_c01={v.mean()-0.01:.4f}")
    for y in YEARS + [0]:
        out = {}
        for name, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            vals = []
            for t in entry_ts:
                if not gate[t] or t+10 > b: continue
                if y and int(p.days[t][:4]) != y: continue
                idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
                if len(idx): vals.append(p.P[t+10, idx]/p.P[t, idx]-1)
            v = np.concatenate(vals) if vals else np.array([])
            out[name] = v
        k, r = out["kept"], out["removed"]
        for v, anch in ((k, ANCHOR_FWD[y][0]), (r, ANCHOR_FWD[y][1])):
            got = (len(v), v.mean(), np.median(v), np.percentile(v,10), (v<0).mean())
            assert got[0] == anch[0] and all(abs(g-a) < 5.1e-5 for g, a in zip(got[1:], anch[1:])), (y, got, anch)
        print(f"FWD1144 year={y if y else 'ALL'} kept_n={len(k)} kept_mean={k.mean():.4f} kept_med={np.median(k):.4f} "
              f"kept_p10={np.percentile(k,10):.4f} kept_neg_share={(k<0).mean():.4f} "
              f"removed_n={len(r)} removed_mean={r.mean():.4f} removed_med={np.median(r):.4f} "
              f"removed_p10={np.percentile(r,10):.4f} removed_neg_share={(r<0).mean():.4f} "
              f"mean_diff_kept_minus_removed={k.mean()-r.mean():+.4f}")
        print(f"DIST1144 year={y if y else 'ALL'} group=kept {dist(k)}")
        print(f"DIST1144 year={y if y else 'ALL'} group=removed {dist(r)}")
        print(f"DIFF1144 year={y if y else 'ALL'} mean_diff={k.mean()-r.mean():+.4f} "
              f"med_diff={np.median(k)-np.median(r):+.4f} p10_diff={np.percentile(k,10)-np.percentile(r,10):+.4f} "
              f"p5_diff={np.percentile(k,5)-np.percentile(r,5):+.4f} "
              f"le_m10_diff_pp={(k<=-0.10).mean()-(r<=-0.10).mean():+.4f} "
              f"le_m20_diff_pp={(k<=-0.20).mean()-(r<=-0.20).mean():+.4f} "
              f"neg_diff_pp={(k<0).mean()-(r<0).mean():+.4f} "
              f"ge_p10_diff_pp={(k>=0.10).mean()-(r>=0.10).mean():+.4f}")
    print("ANCHOR1144_FWD all years kept/removed n/mean/med/p10/neg match 1140 FWD1140 within rounding")

    # ---- engine runs: P2 anchors + activity replica at 0.5% ----
    ew_eq = np.cumprod(1 + p.mret[a:b+1]); ew_eq = ew_eq/ew_eq[0]
    ew_w = h.weekly_log(ew_eq, dates)
    print(f"EW1144 term={ew_eq[-1]:.4f} mdd={h.mdd(ew_eq):.4f} weeks={len(ew_w)}")

    def weekly_t(eqs, other_w=None):
        ts = []
        for k in range(len(eqs)):
            lw = h.weekly_log(eqs[k], dates); v = lw.values
            if other_w is not None:
                df = pd.concat([lw, other_w], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0]-df.iloc[:, 1]).values
            ts.append(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
        return float(np.median(ts)), len(v)

    def summarize(tag, eqs, ntr0, rand_eqs=None):
        eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = h.stats(eqs[:, -1]); dm, d10, d90 = h.stats([h.mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in YEARS}
        # within-year max drawdown per seed (curve slice of that calendar year), median
        ydd = {}
        for y in YEARS:
            idx = [i for i, d in enumerate(dates) if int(d[:4]) == y]
            ydd[y] = float(np.median([h.mdd(eqs[k, idx]) for k in range(len(eqs))]))
        t_self, nw = weekly_t(eqs); t_ew, _ = weekly_t(eqs, ew_w)
        extra = ""
        if rand_eqs is not None:
            diffs = []
            for k in range(len(eqs)):
                lw = h.weekly_log(eqs[k], dates); rw = h.weekly_log(rand_eqs[k], dates)
                df = pd.concat([lw, rw], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0]-df.iloc[:, 1]).values
                diffs.append(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
            extra = f" vsRAND_t_med={np.median(diffs):.2f}"
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
        # median-curve max drawdown episode + per-seed trough years
        dd = med/np.maximum.accumulate(med)-1; ti = int(np.argmin(dd))
        pi = int(np.argmax(med[:ti+1]))
        trough_yrs = []
        for k in range(len(eqs)):
            ddk = eqs[k]/np.maximum.accumulate(eqs[k])-1
            trough_yrs.append(int(dates[int(np.argmin(ddk))][:4]))
        tc = {y: trough_yrs.count(y) for y in YEARS if trough_yrs.count(y)}
        print(f"CURVE1144 {tag} ntr_seed0={ntr0} weeks={nw} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in YEARS)
              + " " + " ".join(f"ydd{y}={ydd[y]:.4f}" for y in YEARS)
              + f" weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f}{extra} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items())
              + f" medcurve_mdd={dd[ti]:.4f} peak={dates[pi]} trough={dates[ti]} trough_year_counts={tc}")
        return tm, dm

    rand_eqs, rand_ntr = [], None
    for sd in range(30):
        eq, tr = h.run_cold(p, a, b, 0.005, sd, rand=True)
        rand_eqs.append(eq); rand_ntr = len(tr) if sd == 0 else rand_ntr
    rand_eqs = np.array(rand_eqs)
    summarize("rand_elig cost=0.0050", rand_eqs, rand_ntr)

    results = {}
    for cost in (0.0025, 0.005, 0.01):
        for tag, mask in (("orig_maskA", mask_orig), ("new_eps_pos", mask_new)):
            p.maskA = mask
            eqs, ntr0, ntrs = [], None, []
            for sd in range(30):
                eq, tr = h.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
                if sd == 0: ntr0 = len(tr)
            print(f"NTR1144 {tag} cost={cost:.4f} ntr_seed0={ntr0} ntr_med={np.median(ntrs):.0f} "
                  f"ntr_min={min(ntrs)} ntr_max={max(ntrs)}")
            results[(tag, cost)] = summarize(f"{tag} cost={cost:.4f}", eqs, ntr0,
                                             rand_eqs if cost == 0.005 else None)
            if cost == 0.005:
                # activity replica, asserted identical to engine eq/trades
                ent_by = {y: [] for y in YEARS}; tr_by = {y: [] for y in YEARS}
                util_by = {y: [] for y in YEARS}; ent_tot, tr_tot, util_tot = [], [], []
                tr_ret = []  # pooled closed-trade gross returns (seed-trades, overlapping)
                for sd in range(30):
                    eq2, tr2, entries, occ = replica(p, a, b, cost, sd)
                    assert np.allclose(eq2, eqs[sd]), f"replica eq mismatch {tag} seed{sd}"
                    assert len(tr2) == ntrs[sd], f"replica trades mismatch {tag} seed{sd}"
                    ent_tot.append(len(entries)); tr_tot.append(len(tr2))
                    util_tot.append(occ.mean()/8)
                    tr_ret.extend([x[3] for x in tr2])
                    for y in YEARS:
                        ent_by[y].append(sum(1 for t, i in entries if int(p.days[t][:4]) == y))
                        tr_by[y].append(sum(1 for x in tr2 if int(p.days[x[0]][:4]) == y))
                        idx = [i for i, d in enumerate(dates) if int(d[:4]) == y]
                        util_by[y].append(occ[idx].mean()/8)
                tr_ret = np.array(tr_ret)
                print(f"ACT1144 {tag} ALL entries_med={np.median(ent_tot):.0f} entries_min={min(ent_tot)} entries_max={max(ent_tot)} "
                      f"closed_med={np.median(tr_tot):.0f} open_at_end_med={np.median(np.array(ent_tot)-np.array(tr_tot)):.0f} "
                      f"util_med={np.median(util_tot):.4f} util_min={min(util_tot):.4f} util_max={max(util_tot):.4f} "
                      f"pooled_closed_seedtrades={len(tr_ret)} trade_gross_mean={tr_ret.mean():.4f} "
                      f"trade_gross_med={np.median(tr_ret):.4f} trade_gross_p10={np.percentile(tr_ret,10):.4f} "
                      f"trade_neg_share={(tr_ret<0).mean():.4f}")
                for y in YEARS:
                    print(f"ACT1144 {tag} year={y} entries_med={np.median(ent_by[y]):.1f} entries_min={min(ent_by[y])} entries_max={max(ent_by[y])} "
                          f"closed_med={np.median(tr_by[y]):.1f} closed_min={min(tr_by[y])} closed_max={max(tr_by[y])} "
                          f"util_med={np.median(util_by[y]):.4f}")
        p.maskA = mask_orig
    o, n = results[("orig_maskA", 0.005)], results[("new_eps_pos", 0.005)]
    print(f"DELTA1144 cost=0.0050 term_med orig={o[0]:.4f} new={n[0]:.4f} diff={n[0]-o[0]:+.4f} "
          f"mdd_med orig={o[1]:.4f} new={n[1]:.4f} diff={n[1]-o[1]:+.4f}")
    assert abs(o[0]-1.9978)<5.1e-5 and abs(n[0]-1.9868)<5.1e-5 and abs(o[1]+0.2458)<5.1e-5 and abs(n[1]+0.1923)<5.1e-5, (o,n)
    print("ANCHOR1144 orig 0.5% expected1132 term_med=1.9978 mdd_med=-0.2458 ntr_seed0=687; "
          "new term_med=1.9868 mdd_med=-0.1923 ntr_seed0=613; pool orig=8450 new=5287 sigdays 1235/1143")
    print("TRIALS1144 trials=1 descriptive only, no threshold scan; descriptive yearly fwd distribution of 1132 filter only, no search")
    print("NOTE1144 pool by signal year [a,b] vs entry layer by entry year t in [a,b) signal t-1 (boundary shift noted); "
          "cand counts before held exclusion (path-dependent); closed trades exclude positions open at 2026-12-11 "
          "(entries counted separately); pooled seed-trades overlap across seeds, descriptive only; "
          "2026-12-09..11 isST placeholder False unverified, both legs alike; fin PIT same-day pub timing unverified; "
          "delisted final-crash, dividend adjustment, Cf>=3 raw-price, slippage beyond fixed cost unverified; "
          "2021 from 01-04 and 2026 to 12-11 partial years; paper only, no orders.")
    print("DONE1144")

if __name__ == "__main__":
    main()
