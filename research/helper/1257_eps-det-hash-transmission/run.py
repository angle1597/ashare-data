#!/usr/bin/env python3
"""1257 eps det hash-order transmission decomposition: hash order -> assignment
ordinal -> cap order/share, bind (pool>free) vs le (pool<=free) branches, by
entry year + full period; extends 1252 (hash order-share corr 0.0984 below 30/30).
Frozen eps-cold/det rule/engine/panel as 1252. Descriptive only: trials=1,
0 new params, no rule change, no real candidate. Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha_file(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float('nan')
def pct(v, p):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')


def run_cold_meta(p, a, b, cost, mode, seed=0):
    """Copy of eng.run_cold (1237 run_cold_det lineage) with pick line by mode and
    per-trade/selection metadata recorded. mode='random': engine rng.choice line verbatim
    (rng consumed only when pool>free, as engine); mode='det': 1232 sha256 order.
    trades tuples: (ent, exit, i, gross_r, entcap, bind_pool_gt_free, pool_n, free_n).
    diag['sel']: (entry_t, bind, pool_n, free_n, picks_n); diag['open']: positions at b."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    entmeta = [None] * K; entslot=[-1]*K
    eq = np.zeros(b - a + 1); trades = []
    diag = dict(sel_days=0, bind_days=0, pool_le_free_days=0, pool_sum=0, pool_max=0, picks=0, sel=[], open=[], slotwealth_yearend={}, slot_daily=[])
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                bind, pool_n, free_n, hfrac, hrank, aord, caprank, cappct = entmeta[j]
                trades.append((ent[j], t, i, float(r), float(entcap[j]), bind, pool_n, free_n, j,
                               hfrac, hrank, aord, caprank, cappct)); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                bind = len(cl) > len(free)
                signal_date = p.days[t - 1]
                hashes = {i: hashlib.sha256(f"eps_twoleg_det_v1|eps_cold|{signal_date}|{p.syms[i]}".encode("utf-8")).hexdigest() for i in cl}
                ordered = sorted(cl, key=lambda i: (hashes[i], p.syms[i]))
                hrank_map = {i: k for k, i in enumerate(ordered)}
                if mode == 'det':
                    pick = ordered[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if bind else list(cl)
                diag['sel_days'] += 1; diag['pool_sum'] += len(cl)
                diag['pool_max'] = max(diag['pool_max'], len(cl)); diag['picks'] += len(pick)
                if bind: diag['bind_days'] += 1
                else: diag['pool_le_free_days'] += 1
                diag['sel'].append((t, bind, len(cl), len(free), len(pick)))
                free_caps = [cap[j] for j in free]
                cap_order = sorted(range(len(free)), key=lambda k: free_caps[k])
                caprank_map = {free[cap_order[k]]: k for k in range(len(free))}
                for aord, (j, i) in enumerate(zip(free, pick)):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
                    cr = caprank_map[j]
                    entmeta[j] = (bind, len(cl), len(free), int(hashes[i][:8], 16) / 2**32,
                                  hrank_map[i], aord, cr,
                                  cr / (len(free) - 1) if len(free) > 1 else 0.5); entslot[j]=j
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum(); diag['slotwealth_yearend'][p.days[t][:4]] = v.copy(); diag['slot_daily'].append(v.copy())
    for j in range(K):
        if hold[j] >= 0:
            bind, pool_n, free_n = entmeta[j][:3]
            diag['open'].append((ent[j], hold[j], float(p.P[b, hold[j]] / p.P[ent[j], hold[j]] - 1),
                                 float(entcap[j]), bind, pool_n, free_n))
    return eq, trades, diag


def factors(eq, ret_yrs):
    rets = eq[1:] / eq[:-1] - 1
    out = {}
    out['seg21-23'] = float(np.prod(1 + rets[ret_yrs <= 2023]))
    out['seg24-26'] = float(np.prod(1 + rets[ret_yrs >= 2024]))
    for y in range(2021, 2027):
        out[f'yr{y}'] = float(np.prod(1 + rets[ret_yrs == y]))
    return out

def weekly_ts(eq, dates, ew_w):
    lw = eng.weekly_log(eq, dates)
    t_self = lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw)))
    df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
    t_vs = diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff)))
    return float(t_self), float(t_vs), len(lw)

def rankline(name, det_val, seed_vals, fmt=".4f"):
    sv = np.asarray(seed_vals, float)
    below = int((sv < det_val).sum()); equal = int((sv == det_val).sum())
    emp = (below + 0.5 * equal) / len(sv) * 100
    print(f"RANK1257 {name} det={det_val:{fmt}} seed_med={np.median(sv):{fmt}} "
          f"seed_p10={np.percentile(sv,10):{fmt}} seed_p90={np.percentile(sv,90):{fmt}} "
          f"seed_min={sv.min():{fmt}} seed_max={sv.max():{fmt}} "
          f"det_minus_med={det_val-np.median(sv):+.4f} below={below}/30 equal={equal} emp_pctile={emp:.1f}")
    return below, emp

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1257 {f} sha256={sha_file(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1257 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1257 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1; random=30seeds rng.choice; "
          "det=1232 sha256('eps_twoleg_det_v1|eps_cold|signal_date(t-1)|code') hex asc tie code asc, "
          "take min(free,pool) assign free slots asc; engine run_cold copied verbatim except pick line; "
          "trials=1 descriptive 0 new params no rule selection no real candidate")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1257 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1257 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1257 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_f = factors(ew, ret_yrs); ew_t, _, nweeks = weekly_ts(ew, dates, ew_w)
    print(f"EW1257 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={nweeks} weekly_t_self={ew_t:.2f} "
          f"seg21-23={ew_f['seg21-23']:.4f} seg24-26={ew_f['seg24-26']:.4f} " +
          " ".join(f"yr{y}={ew_f[f'yr{y}']:.4f}" for y in range(2021, 2027)))

    # ---- random 30 seeds, three costs, anchor assert (1235) ----
    exp = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    p.maskA = mask_eps
    for cost in eng.COSTS:
        eqs, trs, diags = [], [], []
        for sd in range(30):
            eq, tr, dg = run_cold_meta(p, a, b, cost, 'random', sd)
            eqs.append(eq); trs.append(tr); diags.append(dg)
        eqs = np.array(eqs); store[cost] = (eqs, trs, diags)
        tm = med(eqs[:, -1]); assert abs(tm - exp[cost]) < 5e-5, (cost, tm)
        print(f"LEG1257 epscold_random cost={cost:.3%} term_med={tm:.4f} expected1235={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"term_min={eqs[:,-1].min():.4f} term_max={eqs[:,-1].max():.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1257 anchors epscold_random 2.3912/1.9868/1.3652 all match 4dp (random engine unchanged)")
    eqs05 = store[0.005][0]
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs05[:, idx26[-1] + 1] / eqs05[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    print(f"ASSERT1257 yr2026_random_med={med(yr26):.4f} expected1235=1.1661 match 4dp")

    # ---- deterministic single path, three costs (+ rerun identity at 0.5%) ----
    det_store = {}
    for cost in eng.COSTS:
        eq, tr, diag = run_cold_meta(p, a, b, cost, 'det')
        det_store[cost] = (eq, tr, diag)
        print(f"DET1257 cost={cost:.3%} term={eq[-1]:.4f} mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} "
              f"sel_days={diag['sel_days']} bind_days_pool_gt_free={diag['bind_days']} "
              f"pool_le_free_days={diag['pool_le_free_days']} pool_mean={diag['pool_sum']/max(diag['sel_days'],1):.2f} "
              f"pool_max={diag['pool_max']} picks={diag['picks']}")
    eq2, tr2, _ = run_cold_meta(p, a, b, 0.005, 'det')
    assert np.array_equal(eq2, det_store[0.005][0]) and tr2 == det_store[0.005][1]
    print("ASSERT1257 det rerun identical eq+trades at cost=0.500% (same input same output)")
    _idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    _det26 = det_store[0.005][0][_idx26[-1] + 1] / det_store[0.005][0][_idx26[0]]
    assert abs(_det26 - 1.0654) < 5e-5, _det26
    print(f"ASSERT1257 det yr2026 factor={_det26:.4f} expected1237=1.0654 match 4dp; seed yr2026 med=1.1661 asserted above")
    _eq_eng, _ = eng.run_cold(p, a, b, 0.005, 0)
    assert np.array_equal(_eq_eng, store[0.005][0][0])
    print("ASSERT1257 meta random seed0 eq identical to eng.run_cold seed0 at cost=0.500% (metadata copy faithful)")

    # ---- det vs 30-seed distribution: terminal / mdd / segments / yearly, per cost ----
    for cost in eng.COSTS:
        eqs = store[cost][0]; det_eq = det_store[cost][0]
        print(f"COMPARE1257 cost={cost:.3%}")
        rankline(f"term_cost{cost:.3%}", float(det_eq[-1]), eqs[:, -1])
        rankline(f"mdd_cost{cost:.3%}", eng.mdd(det_eq), [eng.mdd(e) for e in eqs])
        seed_f = [factors(e, ret_yrs) for e in eqs]; det_f = factors(det_eq, ret_yrs)
        for k in ['seg21-23', 'seg24-26'] + [f'yr{y}' for y in range(2021, 2027)]:
            rankline(f"{k}_cost{cost:.3%}", det_f[k], [f[k] for f in seed_f])
        # weekly t
        det_ts, det_tv, nw = weekly_ts(det_eq, dates, ew_w)
        seed_ts, seed_tv = [], []
        for e in eqs:
            s_, v_, _ = weekly_ts(e, dates, ew_w); seed_ts.append(s_); seed_tv.append(v_)
        print(f"WEEKLYT1257 cost={cost:.3%} nweeks={nw} det_t_self={det_ts:.2f} det_t_vsEW={det_tv:.2f} "
              f"seed_t_self_med={np.median(seed_ts):.2f} seed_t_vsEW_med={np.median(seed_tv):.2f} ew_t_self={ew_t:.2f}")
        rankline(f"weekly_t_self_cost{cost:.3%}", det_ts, seed_ts, fmt=".2f")
        rankline(f"weekly_t_vsEW_cost{cost:.3%}", det_tv, seed_tv, fmt=".2f")

    # ---- controls: random cold (elig pool, no maskA/eps) 0.5% 30 seeds, as 1235 ----
    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    rf = [factors(e, ret_yrs) for e in reqs]
    r_ts = [weekly_ts(e, dates, ew_w) for e in reqs]
    print(f"RAND1257 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f} "
          f"seg21-23_med={med([f['seg21-23'] for f in rf]):.4f} seg24-26_med={med([f['seg24-26'] for f in rf]):.4f} "
          f"yr2026_med={med([f['yr2026'] for f in rf]):.4f} "
          f"weekly_t_self_med={np.median([x[0] for x in r_ts]):.2f} weekly_t_vsEW_med={np.median([x[1] for x in r_ts]):.2f}")
    p.maskA = mask_eps

    # ---- rolling 24m pseudo-OOS (median curve seeds vs det single curve), 0.5% ----
    for name, curve in (("seed_median_curve", np.median(eqs05, axis=0)),
                        ("det_single_curve", det_store[0.005][0])):
        r = curve[1:] / curve[:-1] - 1; parts = []
        for y0 in range(2021, 2025):
            m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
            parts.append(f"roll{y0}-{y0+1}={np.prod(1+r[m]):.4f}")
        print(f"ROLL1257 {name} cost=0.500% " + " ".join(parts) + " pseudo_oos_true_oos_unverified")

    # det trade-level summary 0.5% (descriptive)
    tr = det_store[0.005][1]; gross = np.array([x[3] for x in tr])
    print(f"DETTRADES1257 cost=0.500% n_closed={len(tr)} gross_mean={gross.mean():.4f} gross_med={np.median(gross):.4f} "
          f"win_share_gross_gt_cost={float((gross>0.005).mean()):.4f} max_gross={gross.max():.4f} min_gross={gross.min():.4f} "
          f"seed_ntr_med={np.median([len(t) for t in store[0.005][1]]):.1f}")

    # ---- 1257 hash-order transmission: hash order -> assignment ordinal -> cap order/share ----
    # bind = pool>free (hash truncates the pool), le = pool<=free (whole pool enters).
    # Definitions identical to 1252: hash_rank_frac = hash rank in pool/max(pool_n-1,1)
    # (0 = first hash), assign_ord = position in pick order assigned to free slots asc by
    # slot index, ord_frac = assign_ord/max(min(pool_n,free_n)-1,1),
    # cap_pct_free = rank of assigned slot cap among that day's free-slot caps asc/(free_n-1)
    # (0 = smallest free cap, 0.5 if free_n=1), slotshare = entcap/eq on entry day.
    # det identities (asserted below): assign_ord == hash rank in pool for every det trade
    # (bind: picks are the first free_n of the hash order; le: whole pool in hash order);
    # hence in le, ord_frac == hash_rank_frac exactly (same numerator and denominator),
    # while in bind the fractions differ only by denominator (pool_n-1 vs free_n-1, which
    # vary by day, so the pooled correlation is <1 even though the mapping is exact).
    # Random seeds do not use hash in picking; their assign_ord is rng.choice order (bind)
    # or candidate-index order (le), so seed values are the no-hash-link reference
    # distribution and below = #{seeds < det}/30 exactly as in 1252. A below of 30/30 on
    # the hash->ordinal link is therefore mechanical (identity vs no link), not evidence.
    # Pooled correlations mix within-day assignment with between-day composition (pool/free
    # counts and cap levels vary by day, single-pick days contribute ord=0 points), so we
    # also report (i) within-entry-day demeaned correlations (wcorr_; single-pick days
    # contribute zeros) and (ii) pooled correlations restricted to multi-pick entry days
    # (mcorr_; picks that day >=2 among closed trades in the group). chain_product =
    # corr(hash,ord)*corr(ord,cap) is a descriptive comparison only: correlations do not
    # multiply into a mediation share in general, and no causal claim is made.
    cost = 0.005
    eqs = store[cost][0]; seed_trs = store[cost][1]; seed_diags = store[cost][2]
    det_eq, det_tr, det_diag = det_store[cost]
    print("ANATOMY1257 basis: trades grouped by ENTRY year (2026 partial, det open excluded); bind=pool>free, le=pool<=free, "
          "all=both (reference, ties to 1252 hash-share corr 0.0984); hash_rank_frac=hash_rank_in_pool/max(pool_n-1,1), "
          "assign_ord=pick-order position assigned to free slots asc by slot index, ord_frac=assign_ord/max(min(pool_n,free_n)-1,1), "
          "cap_pct_free=rank of assigned slot cap among free-slot caps asc/(free_n-1) (0.5 if free_n=1), slotshare=entcap/eq_entry_day; "
          "wcorr=within-entry-day demeaned Pearson, mcorr=pooled Pearson on multi-pick entry days only, "
          "chain_product=corr(hash,ord)*corr(ord,cap) descriptive only (correlations do not multiply into mediation); "
          "random seeds: hash not used in picking, assign_ord=rng.choice order (bind) or candidate-index order (le), "
          "below=#{seeds<det}/30 as 1252; hash->ordinal below is mechanical identity vs no-link, not evidence")

    def corr(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        if len(x) < 3 or x.std() == 0 or y.std() == 0: return float('nan')
        return float(np.corrcoef(x, y)[0, 1])

    def arrays(trs, filt, eq):
        sel = [x for x in trs if filt(x)]
        if not sel: return None
        d = dict(
            ent=np.array([x[0] for x in sel]),
            gross=np.array([x[3] for x in sel]),
            share=np.array([x[4] for x in sel]) / np.array([eq[x[0] - a] for x in sel]),
            bind=np.array([bool(x[5]) for x in sel]),
            pool=np.array([x[6] for x in sel], float),
            free=np.array([x[7] for x in sel], float),
            slot=np.array([x[8] for x in sel], float),
            hfrac=np.array([x[9] for x in sel]),
            hrank=np.array([x[10] for x in sel], float),
            aord=np.array([x[11] for x in sel], float),
            cappct=np.array([x[13] for x in sel]))
        d['hrankf'] = d['hrank'] / np.maximum(d['pool'] - 1, 1)
        d['ordf'] = d['aord'] / np.maximum(np.minimum(d['pool'], d['free']) - 1, 1)
        return d

    def demean_by_day(v, ent):
        out = np.array(v, float).copy(); groups = {}
        for idx, e in enumerate(ent): groups.setdefault(int(e), []).append(idx)
        for idxs in groups.values(): out[idxs] -= out[idxs].mean()
        return out

    def trans_stats(trs, filt, eq):
        d = arrays(trs, filt, eq)
        if d is None: return dict(n=0)
        ent = d['ent']
        days, counts = np.unique(ent, return_counts=True)
        multi_days = set(days[counts >= 2].tolist())
        m = np.array([int(e) in multi_days for e in ent])
        dm = {k: (v[m] if isinstance(v, np.ndarray) and len(v) == len(ent) else v)
              for k, v in d.items()}
        w = {k: demean_by_day(d[k], ent) for k in
             ('hrankf', 'ordf', 'aord', 'cappct', 'share', 'slot')}
        r_ho = corr(d['hrankf'], d['ordf'])
        r_oc = corr(d['ordf'], d['cappct']); r_os = corr(d['ordf'], d['share'])
        r_hc = corr(d['hrankf'], d['cappct']); r_hs = corr(d['hrankf'], d['share'])
        return dict(
            n=len(ent), entry_days=len(days), multi_days=len(multi_days), multi_n=int(m.sum()),
            pool_mean=float(d['pool'].mean()), free_mean=float(d['free'].mean()),
            picks_per_day=float(len(ent) / len(days)),
            # link 1: hash order -> assignment ordinal
            corr_hash_ordf=r_ho, corr_hash_aord=corr(d['hrankf'], d['aord']),
            corr_hrank_aord=corr(d['hrank'], d['aord']),
            wcorr_hash_ordf=corr(w['hrankf'], w['ordf']),
            mcorr_hash_ordf=corr(dm['hrankf'], dm['ordf']),
            max_abs_hrankf_minus_ordf=float(np.abs(d['hrankf'] - d['ordf']).max()),
            frac_aord_eq_hrank=float((d['aord'] == d['hrank']).mean()),
            # link 2: assignment ordinal -> cap order / share (via slot index)
            corr_ordf_cappct=r_oc, corr_ordf_share=r_os,
            corr_aord_cappct=corr(d['aord'], d['cappct']),
            corr_aord_share=corr(d['aord'], d['share']),
            corr_ord_slot=corr(d['aord'], d['slot']),
            corr_slot_cappct=corr(d['slot'], d['cappct']),
            corr_slot_share=corr(d['slot'], d['share']),
            wcorr_ordf_cappct=corr(w['ordf'], w['cappct']),
            wcorr_ordf_share=corr(w['ordf'], w['share']),
            wcorr_ord_slot=corr(w['aord'], w['slot']),
            wcorr_slot_cappct=corr(w['slot'], w['cappct']),
            wcorr_slot_share=corr(w['slot'], w['share']),
            mcorr_ordf_cappct=corr(dm['ordf'], dm['cappct']),
            mcorr_ordf_share=corr(dm['ordf'], dm['share']),
            # end to end: hash order -> cap order / share
            corr_hash_cappct=r_hc, corr_hash_share=r_hs,
            wcorr_hash_cappct=corr(w['hrankf'], w['cappct']),
            wcorr_hash_share=corr(w['hrankf'], w['share']),
            mcorr_hash_cappct=corr(dm['hrankf'], dm['cappct']),
            mcorr_hash_share=corr(dm['hrankf'], dm['share']),
            # descriptive chain comparison (not a mediation decomposition)
            chain_product_cappct=r_ho * r_oc, chain_diff_cappct=r_hc - r_ho * r_oc,
            chain_product_share=r_ho * r_os, chain_diff_share=r_hs - r_ho * r_os,
            # levels, for context
            cappct_mean=float(d['cappct'].mean()), share_mean=float(d['share'].mean()),
            hrankf_mean=float(d['hrankf'].mean()), ordf_mean=float(d['ordf'].mean()))

    # det identity assertions + 1252 anchors
    dall = arrays(det_tr, lambda x: True, det_eq)
    assert (dall['aord'] == dall['hrank']).all()
    dle = arrays(det_tr, lambda x: not x[5], det_eq)
    assert np.abs(dle['hrankf'] - dle['ordf']).max() < 1e-12
    _all_full = trans_stats(det_tr, lambda x: True, det_eq)
    assert abs(_all_full['corr_hash_share'] - 0.0984) < 5e-5, _all_full['corr_hash_share']
    assert abs(_all_full['corr_hash_cappct'] - 0.0866) < 5e-5, _all_full['corr_hash_cappct']
    assert abs(_all_full['corr_slot_share'] - 0.4080) < 5e-5, _all_full['corr_slot_share']
    print(f"ASSERT1257 det assign_ord==hash_rank_in_pool for all {len(det_tr)} closed trades; "
          f"le max|hash_rank_frac-ord_frac|={np.abs(dle['hrankf'] - dle['ordf']).max():.2e} (identity); "
          f"all-full corr_hash_share={_all_full['corr_hash_share']:.4f} corr_hash_cappct={_all_full['corr_hash_cappct']:.4f} "
          f"corr_slot_share={_all_full['corr_slot_share']:.4f} match 1252 anchors 0.0984/0.0866/0.4080")

    periods = [('full', None)] + [(str(y), y) for y in range(2021, 2027)]
    for pname, y in periods:
        for gname, gf in (('bind', lambda x: x[5]), ('le', lambda x: not x[5]),
                          ('all', lambda x: True)):
            def filt(x, y=y, gf=gf):
                return gf(x) and (y is None or p.days[x[0]].startswith(str(y) + '-'))
            ds = trans_stats(det_tr, filt, det_eq)
            ss = [trans_stats(t, filt, eqs[i]) for i, t in enumerate(seed_trs)]
            for k, v in ds.items():
                sv = np.array([x.get(k, np.nan) for x in ss], float); sv = sv[np.isfinite(sv)]
                if not np.isfinite(v) or len(sv) == 0:
                    print(f"TRANS1257 period={pname} group={gname} {k} det={v} seed_n={len(sv)} unverified"); continue
                below = int((sv < v).sum())
                print(f"TRANS1257 period={pname} group={gname} {k} det={v:.4f} seed_med={np.median(sv):.4f} "
                      f"seed_p10={np.percentile(sv, 10):.4f} seed_p90={np.percentile(sv, 90):.4f} below={below}/{len(sv)}")

    print(f"OPEN1257 det_open_n={len(det_diag['open'])} seed_open_n_med={np.median([len(d['open']) for d in seed_diags]):.1f} "
          f"det_closed={len(det_tr)} picks={det_diag['picks']}")
    print("TRIALS1257 trials=1 descriptive hash-order transmission decomposition only (bind vs pool<=free, "
          "hash order -> assignment ordinal -> cap order/share, by entry year + full, pooled/within-day/multi-pick-day), "
          "0 new parameters, 0 search, no rule/filter/weight change; rule frozen 1232, eps filter frozen 1132, "
          "engine 981 via 1235/1247/1252, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1257 transmission describes this history only; link 1 is an exact identity in det (assign_ord=hash rank; "
          "le fractions identical, bind fractions differ only by day-varying denominator), so its below=30/30 vs no-hash-link "
          "seeds is mechanical and not evidence of an effect; pooled correlations mix within-day assignment with between-day "
          "composition, within-day/multi-pick variants are the cleaner descriptive reads; chain_product is not a mediation "
          "share; single deterministic path is one draw under hash-uniformity assumption (unverified); yearly branch cells are "
          "small (bind 27-50/yr) and many cells are compared without correction, descriptive only; do not change hash "
          "salt/order/slot assignment/reweighting on this basis (return-selected, needs own trials); slot-assignment order in "
          "pool<=free branch follows 1232 text (hash order) vs engine cand-index order; fin PIT pubDate<=t-1 same-day timing "
          "unverified; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash, dividend adjustment, "
          "slippage beyond fixed cost unverified. Paper only, no orders, no passing candidate.")
    print("DONE1257")

if __name__ == "__main__":
    main()
