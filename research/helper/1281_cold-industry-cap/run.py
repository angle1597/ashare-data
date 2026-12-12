#!/usr/bin/env python3
"""1281 cold-pool v2 industry concentration cap (single industry <=30% = <=2 of 8 slots).
Frozen anchor: 62 maskA, main-board 3446 incl delisted, PIT isST excl, price>=3,
listed>=120d, bad60==0; elig r20 pct>0.6 & off60<=0.2 & amt20<=0.2; gate t-1,
t close entry, 8 slots hold10, sealed-LU excl / LD defer, random pick (981 engine).
Industry: local Sina snapshot csv (helper-45/sina_industry_members.csv, 48 industries
excl cixingu; cache_bk_members.pkl NOT unpickled, cf 444). Snapshot is current-only,
NOT PIT, survivorship-biased; Shenwan PIT coverage <90% (462: 0.8831 stock).
Coverage here <90% => DOWNGRADED: cap applies only to mapped industries, unmapped
candidates exempt (unknown), results describe covered subset only, no industry verdict.
Cap rule (fixed): random permutation of candidates, greedy fill free slots, skip a
candidate whose mapped industry already holds 2 slots (held + picked this round);
unfilled slots stay cash until next gate day. Anchor concentration from end-of-day
holdings snapshots (0.5%, 30 seeds). Descriptive, trials=1 cap grid (30% pre-set by
title), no search, frozen rule unchanged. Offline. Paper only, no orders."""
import os, sys, csv, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from collections import Counter
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

IND_CSV = os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv')
BK_PKL = os.path.expanduser('~/workspace/ashare-data/research/data/cache_bk_members.pkl')

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def load_industry(syms):
    rows = list(csv.DictReader(open(IND_CSV)))
    by = {}
    for r in rows: by.setdefault(r['code'], []).append(r['sector_name'])
    dup = {k: v for k, v in by.items() if len(set(v)) > 1}
    mapping = {}
    for code, secs in by.items():
        s = secs[0]  # first row wins for 5 conflicting codes (declared)
        if s != '次新股': mapping[code] = s
    ind = [mapping.get(s[-6:]) for s in syms]
    secs = sorted(set(mapping.values()))
    print(f"IND1281 source=sina_industry_members.csv sha256={sha(IND_CSV)} bytes={os.path.getsize(IND_CSV)} "
          f"rows={len(rows)} uniq_codes={len(by)} conflict_codes={len(dup)} industries_excl_cixingu={len(secs)} "
          f"bk_pkl_exists={os.path.exists(BK_PKL)} bk_pkl_bytes={os.path.getsize(BK_PKL) if os.path.exists(BK_PKL) else 0} bk_pkl_NOT_unpickled")
    print("IND1281 snapshot=current-only NOT_PIT survivorship_bias=yes shenwan_PIT_coverage_462=0.8831_stock/0.8543_strictPIT(<90%) "
          "cixingu_treated_unmapped first_row_wins_conflicts")
    return ind, mapping

def run_log(p, a, b, cost, seed, ind=None, cap2=False):
    """run_cold copy + holdings snapshot/entry log; cap2 adds industry<=2 greedy skip."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []; snaps = []
    skipped = 0; bind_days = 0; unfilled = 0
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                if cap2:
                    cnt = Counter(ind[h] for h in held if ind[h] is not None)
                    order = [cl[k] for k in rng.permutation(len(cl))]
                    pick = []; sk = 0
                    for i in order:
                        if len(pick) >= len(free): break
                        s = ind[i]
                        if s is not None and cnt[s] >= 2: sk += 1; continue
                        pick.append(i)
                        if s is not None: cnt[s] += 1
                    skipped += sk; bind_days += int(sk > 0)
                    unfilled += max(0, min(len(free), len(cl)) - len(pick))  # cap-caused only
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]; entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum(); snaps.append(tuple(h for h in hold if h >= 0))
    return eq, trades, entries, snaps, dict(skipped=skipped, bind_days=bind_days, unfilled=unfilled)

def conc_stats(snaps, ind):
    """Per-seed concentration over days with >=1 held. Shares: of 8 slots and of held."""
    maxc, max8, maxh, hhi, hhi_map, nheld, unmap_share = [], [], [], [], [], [], []
    for snap in snaps:
        if not snap: continue
        c = Counter(ind[i] if ind[i] is not None else 'UNMAPPED' for i in snap)
        cm = Counter(ind[i] for i in snap if ind[i] is not None)
        n = len(snap); nheld.append(n)
        mc = max(cm.values()) if cm else 0
        maxc.append(mc); max8.append(mc / 8); maxh.append(mc / n)
        hhi.append(sum((v / n) ** 2 for v in c.values()))            # unmapped as one bucket
        nm = sum(cm.values())
        hhi_map.append(sum((v / nm) ** 2 for v in cm.values()) if nm else np.nan)
        unmap_share.append(c.get('UNMAPPED', 0) / n)
    maxc = np.array(maxc, float)
    return dict(days=len(nheld), nheld_med=float(np.median(nheld)),
        frac_maxc_ge3=float((maxc >= 3).mean()), frac_maxc_ge2=float((maxc >= 2).mean()),
        maxc_max=float(maxc.max()), max8_mean=float(np.mean(max8)), max8_p90=float(np.percentile(max8, 90)),
        maxh_mean=float(np.mean(maxh)), hhi_mean=float(np.mean(hhi)), hhi_med=float(np.median(hhi)),
        hhi_map_mean=float(np.nanmean(hhi_map)), unmap_share_mean=float(np.mean(unmap_share)))

def curve_stats(eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {}; seg10 = {}; seg90 = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        v = [np.prod(1 + rets[k, m]) for k in range(len(eqs))]
        seg[nm], seg10[nm], seg90[nm] = stats(v)
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna(); diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1; roll = {}
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    return dict(tm=tm, t10=t10, t90=t90, tmin=float(eqs[:, -1].min()), tmax=float(eqs[:, -1].max()),
                dm=dm, d10=d10, d90=d90, seg=seg, seg10=seg10, seg90=seg90, yrs=yrs,
                ts=float(np.median(ts)), te=float(np.median(te)), roll=roll)

def fmt(name, cost, s, ntr):
    return (f"CURVE1281 {name} cost={cost:.3%} term_med={s['tm']:.4f} p10={s['t10']:.4f} p90={s['t90']:.4f} "
            f"min={s['tmin']:.4f} max={s['tmax']:.4f} mdd_med={s['dm']:.4f} mdd_p10={s['d10']:.4f} mdd_p90={s['d90']:.4f} "
            f"seg21-23={s['seg']['21-23']:.4f} seg21-23_p10={s['seg10']['21-23']:.4f} seg21-23_p90={s['seg90']['21-23']:.4f} "
            f"seg24-26={s['seg']['24-26']:.4f} seg24-26_p10={s['seg10']['24-26']:.4f} seg24-26_p90={s['seg90']['24-26']:.4f} "
            + " ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021, 2027))
            + f" weekly_t_self_med={s['ts']:.2f} vsEW_t_med={s['te']:.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} "
            + " ".join(f"roll{k}={v:.4f}" for k, v in s['roll'].items()))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1281 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1281 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1281 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; "
          "cap=mapped industry<=2 slots (30% of 8=2.4 floor2), random-permutation greedy skip over-cap, unmapped exempt, unfilled=cash; "
          "conc=end-of-day holdings, maxshare8=max mapped count/8, HHI over held shares (unmapped one bucket) + mapped-only HHI; trials=1")
    ind, mapping = load_industry(p.syms)
    mapped = np.array([x is not None for x in ind])
    print(f"COV1281 panel_main_mapped={int((mapped & p.main).sum())}/{int(p.main.sum())}={(mapped & p.main).sum()/p.main.sum():.4f} "
          f"panel_all_mapped={int(mapped.sum())}/{p.N}={mapped.mean():.4f}")
    # candidate stock-day coverage (gate-open entry days, maskA t-1 tradable t not sealed)
    cand_tot = cand_map = 0; cand_stocks = set(); cand_stocks_map = set()
    for t in range(a, b):
        if not p.above[t - 1]: continue
        cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
        cand_tot += len(cand); cand_map += int(mapped[cand].sum())
        cand_stocks.update(int(i) for i in cand); cand_stocks_map.update(int(i) for i in cand if mapped[i])
    print(f"COV1281 candidate_stockdays_mapped={cand_map}/{cand_tot}={cand_map/max(cand_tot,1):.4f} "
          f"candidate_stocks_mapped={len(cand_stocks_map)}/{len(cand_stocks)}={len(cand_stocks_map)/max(len(cand_stocks),1):.4f}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1281 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    anchor, capd = {}, {}
    for cost in COSTS:
        eqs, ntr = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntr.append(len(tr))
        anchor[cost] = (np.array(eqs), ntr)
        print(fmt("anchor_nocap", cost, curve_stats(eqs, dates, ret_yrs, ew_w), ntr))
        ceqs, cntr, metas = [], [], []
        for sd in range(30):
            eq, tr, en, sn, meta = run_log(p, a, b, cost, sd, ind=ind, cap2=True)
            ceqs.append(eq); cntr.append(len(tr)); metas.append(meta)
            if cost == 0.005:
                cs = conc_stats(sn, ind); assert cs['maxc_max'] <= 2
        capd[cost] = (np.array(ceqs), cntr, metas)
        print(fmt("cap2_mappedonly", cost, curve_stats(ceqs, dates, ret_yrs, ew_w), cntr))
        print(f"CAPMETA1281 cost={cost:.3%} skipped_med={np.median([m['skipped'] for m in metas]):.1f} skipped_max={max(m['skipped'] for m in metas)} skipped_total30={sum(m['skipped'] for m in metas)} "
              f"bind_days_med={np.median([m['bind_days'] for m in metas]):.1f} bind_days_max={max(m['bind_days'] for m in metas)} cap_unfilled_med={np.median([m['unfilled'] for m in metas]):.1f} cap_unfilled_max={max(m['unfilled'] for m in metas)} "
              f"entries_vs_anchor_ntr_diff_med={np.median(np.array(cntr)-np.array(ntr)):.1f}")
    tm = float(np.median(anchor[0.005][0][:, -1]))
    print(f"ANCHOR1281 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_seed0={anchor[0.005][1][0]} expected~687")
    assert abs(tm - 1.9978) < 5e-5 and anchor[0.005][1][0] == 687
    # anchor log copy identity + concentration + entry coverage (0.5%)
    concs, ent_tot, ent_map = [], 0, 0
    for sd in range(30):
        eq2, tr2, en2, sn2, _ = run_log(p, a, b, 0.005, sd)
        eq1, tr1 = run_cold(p, a, b, 0.005, sd)
        assert np.array_equal(eq1, eq2) and tr1 == tr2
        concs.append(conc_stats(sn2, ind))
        ent_tot += len(en2); ent_map += sum(1 for _, i in en2 if mapped[i])
    print(f"COV1281 anchor_entries_mapped={ent_map}/{ent_tot}={ent_map/ent_tot:.4f} logcopy_assert=eq+trades identical 30/30 seeds")
    for k in concs[0]:
        v = np.array([c[k] for c in concs], float)
        print(f"CONC1281 anchor {k} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f}")
    # cap concentration (0.5%)
    cconcs = []
    for sd in range(30):
        _, _, _, sn, _ = run_log(p, a, b, 0.005, sd, ind=ind, cap2=True)
        cconcs.append(conc_stats(sn, ind))
    for k in cconcs[0]:
        v = np.array([c[k] for c in cconcs], float)
        print(f"CONC1281 cap2 {k} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f}")
    # paired diff cap-anchor per seed, each cost
    for cost in COSTS:
        d = capd[cost][0][:, -1] - anchor[cost][0][:, -1]
        ratio = capd[cost][0][:, -1] / anchor[cost][0][:, -1]
        wdiff_t = []
        for sd in range(30):
            lw1 = weekly_log(capd[cost][0][sd], dates); lw0 = weekly_log(anchor[cost][0][sd], dates)
            df = pd.concat([lw1, lw0], axis=1, join='inner').dropna(); diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            wdiff_t.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))) if diff.std(ddof=1) > 0 else 0.0)
        dm = np.array([mdd(e) for e in capd[cost][0]]) - np.array([mdd(e) for e in anchor[cost][0]])
        print(f"PAIR1281 cost={cost:.3%} term_diff_med={np.median(d):+.4f} p10={np.percentile(d,10):+.4f} p90={np.percentile(d,90):+.4f} "
              f"ratio_med={np.median(ratio):.4f} frac_cap_gt_anchor={(d>0).mean():.4f} mdd_diff_med={np.median(dm):+.4f} "
              f"weekly_logdiff_t_med={np.median(wdiff_t):.2f} weekly_logdiff_t_p10={np.percentile(wdiff_t,10):.2f} p90={np.percentile(wdiff_t,90):.2f}")
    # random-elig control 0.5%
    reqs, rntr = [], []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq); rntr.append(len(tr))
    print(fmt("rand_elig_control", 0.005, curve_stats(reqs, dates, ret_yrs, ew_w), rntr))
    print("TRIALS1281 trials=1 cap grid (<=30% pre-set by title, <=2/8 slots); 0 search over cap level; frozen 62 maskA/981/942; "
          "hist ~15000 param-set selection bias not removed; coverage<90% downgraded covered-subset only")
    print("NOTE1281 industry=Sina current snapshot not PIT, survivorship bias (delisted mostly unmapped), Shenwan PIT missing (462); "
          "unmapped exempt from cap so true single-industry share incl unmapped unverified; cap random-permutation greedy differs in RNG stream from anchor choice, paired diff includes reshuffle noise; "
          "2026-12-09..11 isST placeholder/amount missing unverified; delisted final-crash/dividend/slippage unverified. Paper only, no orders.")
    print("DONE1281")

if __name__ == "__main__":
    main()
