#!/usr/bin/env python3
"""1252 eps det winner-in-small-slot mechanism: hash order vs free-slot cap order vs
assignment ordinal, by entry year (all/bind/le), det vs 30 seeds; extends 1247
(winner mean slot share 0.1196 below 0/30). Frozen eps-cold/det rule/engine/panel
as 1247. Descriptive only: trials=1, 0 new params, no rule change, no real
candidate. Paper only, offline, no orders."""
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
    print(f"RANK1252 {name} det={det_val:{fmt}} seed_med={np.median(sv):{fmt}} "
          f"seed_p10={np.percentile(sv,10):{fmt}} seed_p90={np.percentile(sv,90):{fmt}} "
          f"seed_min={sv.min():{fmt}} seed_max={sv.max():{fmt}} "
          f"det_minus_med={det_val-np.median(sv):+.4f} below={below}/30 equal={equal} emp_pctile={emp:.1f}")
    return below, emp

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1252 {f} sha256={sha_file(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1252 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1252 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1; random=30seeds rng.choice; "
          "det=1232 sha256('eps_twoleg_det_v1|eps_cold|signal_date(t-1)|code') hex asc tie code asc, "
          "take min(free,pool) assign free slots asc; engine run_cold copied verbatim except pick line; "
          "trials=1 descriptive 0 new params no rule selection no real candidate")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1252 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1252 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1252 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_f = factors(ew, ret_yrs); ew_t, _, nweeks = weekly_ts(ew, dates, ew_w)
    print(f"EW1252 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={nweeks} weekly_t_self={ew_t:.2f} "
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
        print(f"LEG1252 epscold_random cost={cost:.3%} term_med={tm:.4f} expected1235={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"term_min={eqs[:,-1].min():.4f} term_max={eqs[:,-1].max():.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1252 anchors epscold_random 2.3912/1.9868/1.3652 all match 4dp (random engine unchanged)")
    eqs05 = store[0.005][0]
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs05[:, idx26[-1] + 1] / eqs05[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    print(f"ASSERT1252 yr2026_random_med={med(yr26):.4f} expected1235=1.1661 match 4dp")

    # ---- deterministic single path, three costs (+ rerun identity at 0.5%) ----
    det_store = {}
    for cost in eng.COSTS:
        eq, tr, diag = run_cold_meta(p, a, b, cost, 'det')
        det_store[cost] = (eq, tr, diag)
        print(f"DET1252 cost={cost:.3%} term={eq[-1]:.4f} mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} "
              f"sel_days={diag['sel_days']} bind_days_pool_gt_free={diag['bind_days']} "
              f"pool_le_free_days={diag['pool_le_free_days']} pool_mean={diag['pool_sum']/max(diag['sel_days'],1):.2f} "
              f"pool_max={diag['pool_max']} picks={diag['picks']}")
    eq2, tr2, _ = run_cold_meta(p, a, b, 0.005, 'det')
    assert np.array_equal(eq2, det_store[0.005][0]) and tr2 == det_store[0.005][1]
    print("ASSERT1252 det rerun identical eq+trades at cost=0.500% (same input same output)")
    _idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    _det26 = det_store[0.005][0][_idx26[-1] + 1] / det_store[0.005][0][_idx26[0]]
    assert abs(_det26 - 1.0654) < 5e-5, _det26
    print(f"ASSERT1252 det yr2026 factor={_det26:.4f} expected1237=1.0654 match 4dp; seed yr2026 med=1.1661 asserted above")
    _eq_eng, _ = eng.run_cold(p, a, b, 0.005, 0)
    assert np.array_equal(_eq_eng, store[0.005][0][0])
    print("ASSERT1252 meta random seed0 eq identical to eng.run_cold seed0 at cost=0.500% (metadata copy faithful)")

    # ---- det vs 30-seed distribution: terminal / mdd / segments / yearly, per cost ----
    for cost in eng.COSTS:
        eqs = store[cost][0]; det_eq = det_store[cost][0]
        print(f"COMPARE1252 cost={cost:.3%}")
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
        print(f"WEEKLYT1252 cost={cost:.3%} nweeks={nw} det_t_self={det_ts:.2f} det_t_vsEW={det_tv:.2f} "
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
    print(f"RAND1252 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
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
        print(f"ROLL1252 {name} cost=0.500% " + " ".join(parts) + " pseudo_oos_true_oos_unverified")

    # det trade-level summary 0.5% (descriptive)
    tr = det_store[0.005][1]; gross = np.array([x[3] for x in tr])
    print(f"DETTRADES1252 cost=0.500% n_closed={len(tr)} gross_mean={gross.mean():.4f} gross_med={np.median(gross):.4f} "
          f"win_share_gross_gt_cost={float((gross>0.005).mean()):.4f} max_gross={gross.max():.4f} min_gross={gross.min():.4f} "
          f"seed_ntr_med={np.median([len(t) for t in store[0.005][1]]):.1f}")

    # ---- 1252 winner-in-small-slot mechanism: hash order vs slot-cap order vs assignment ordinal (0.5%) ----
    cost = 0.005
    eqs = store[cost][0]; seed_trs = store[cost][1]; seed_diags = store[cost][2]
    det_eq, det_tr, det_diag = det_store[cost]
    here = os.path.dirname(os.path.abspath(__file__))
    print("ANATOMY1252 basis: trades grouped by ENTRY year (2026 partial, det open excluded); bind=pool>free, le=pool<=free; "
          "slotshare=entcap/eq_entry_day (1247 def); winner=gross>cost, loser=gross<=cost; "
          "hash_frac=int(sha256[:8],16)/2^32, hash_rank_frac=hash_rank_in_pool/max(pool_n-1,1) (0=first hash), "
          "assign_ord=position in pick order assigned to free slots asc by slot index (det: =hash rank among picks), "
          "ord_frac=assign_ord/max(min(pool_n,free_n)-1,1), cap_pct_free=rank of assigned slot cap among that day free-slot caps "
          "asc/(free_n-1) (0=smallest free cap, 0.5 if free_n=1); random seeds: hash not used in picking, assign_ord=rng.choice order (bind) "
          "or candidate-index order (le), so seed correlations are the no-hash-link reference distribution")

    def ranks(v):
        v = np.asarray(v, float); order = np.argsort(v); r = np.empty(len(v), float)
        r[order] = np.arange(len(v), dtype=float)
        sv = v[order]; i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and sv[j + 1] == sv[i]: j += 1
            if j > i: r[order[i:j + 1]] = r[order[i:j + 1]].mean()
            i = j + 1
        return r
    def corr(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        if len(x) < 3 or x.std() == 0 or y.std() == 0: return float('nan')
        return float(np.corrcoef(x, y)[0, 1])

    def mech_stats(trs, filt, eq):
        sel = [x for x in trs if filt(x)]
        nan = float('nan')
        if not sel:
            return dict(n=0)
        g = np.array([x[3] for x in sel]); capw = np.array([x[4] for x in sel])
        eqe = np.array([eq[x[0] - a] for x in sel]); share = capw / eqe
        slot = np.array([x[8] for x in sel], float)
        hfrac = np.array([x[9] for x in sel]); hrankf = np.array([x[10] / max(x[6] - 1, 1) for x in sel])
        aord = np.array([x[11] for x in sel], float)
        ordf = np.array([x[11] / max(min(x[6], x[7]) - 1, 1) for x in sel])
        cappct = np.array([x[13] for x in sel])
        win = g > cost
        def wm(v, m): return float(v[m].mean()) if m.sum() else nan
        return dict(
            n=len(sel), win_n=int(win.sum()), win_rate=float(win.mean()),
            ew_gross=float(g.mean()), gap=float((capw * g).sum() / capw.sum() - g.mean()),
            share_mean=float(share.mean()), win_share_mean=wm(share, win), loss_share_mean=wm(share, ~win),
            corr_share_gross=corr(share, g), spear_share_gross=corr(ranks(share), ranks(g)),
            corr_hashfrac_share=corr(hfrac, share), corr_hashfrac_gross=corr(hfrac, g),
            corr_hashrankf_share=corr(hrankf, share), corr_hashrankf_gross=corr(hrankf, g),
            corr_hashrankf_cappct=corr(hrankf, cappct),
            corr_ord_share=corr(aord, share), corr_ord_gross=corr(aord, g),
            spear_ord_gross=corr(ranks(aord), ranks(g)),
            corr_ordf_share=corr(ordf, share), corr_ordf_gross=corr(ordf, g),
            corr_ordf_cappct=corr(ordf, cappct),
            corr_cappct_share=corr(cappct, share), corr_cappct_gross=corr(cappct, g),
            corr_slot_share=corr(slot, share), corr_slot_gross=corr(slot, g),
            win_hashfrac=wm(hfrac, win), loss_hashfrac=wm(hfrac, ~win),
            win_hashrankf=wm(hrankf, win), loss_hashrankf=wm(hrankf, ~win),
            win_ord=wm(aord, win), loss_ord=wm(aord, ~win),
            win_ordf=wm(ordf, win), loss_ordf=wm(ordf, ~win),
            win_cappct=wm(cappct, win), loss_cappct=wm(cappct, ~win),
            win_slot=wm(slot, win), loss_slot=wm(slot, ~win),
            ord_mean=float(aord.mean()), cappct_mean=float(cappct.mean()),
            hashfrac_mean=float(hfrac.mean()), hashrankf_mean=float(hrankf.mean()))

    rows = []
    periods = [('full', None)] + [(str(y), y) for y in range(2021, 2027)]
    for pname, y in periods:
        for gname, gf in (('all', lambda x: True), ('bind', lambda x: x[5]), ('le', lambda x: not x[5])):
            def filt(x, y=y, gf=gf):
                return gf(x) and (y is None or p.days[x[0]].startswith(str(y) + '-'))
            ds = mech_stats(det_tr, filt, det_eq)
            ss = [mech_stats(t, filt, eqs[i]) for i, t in enumerate(seed_trs)]
            for k, v in ds.items():
                sv = np.array([x.get(k, np.nan) for x in ss], float); sv = sv[np.isfinite(sv)]
                if not np.isfinite(v) or len(sv) == 0:
                    print(f"MECH1252 period={pname} group={gname} {k} det={v} seed_n={len(sv)} unverified"); continue
                below = int((sv < v).sum())
                print(f"MECH1252 period={pname} group={gname} {k} det={v:.4f} seed_med={np.median(sv):.4f} "
                      f"seed_p10={np.percentile(sv, 10):.4f} seed_p90={np.percentile(sv, 90):.4f} below={below}/{len(sv)}")
                rows.append(dict(period=pname, group=gname, metric=k, det=v, seed_med=float(np.median(sv)),
                                 seed_p10=float(np.percentile(sv, 10)), seed_p90=float(np.percentile(sv, 90)),
                                 below=below, seed_n=len(sv)))
    pd.DataFrame(rows).to_csv(os.path.join(here, "mech_yearly.csv"), index=False)

    # 1247 anchor: full-period winner/loser mean slot share
    _full = mech_stats(det_tr, lambda x: True, det_eq)
    _seed_win = np.array([mech_stats(t, lambda x: True, eqs[i])['win_share_mean'] for i, t in enumerate(seed_trs)])
    _seed_loss = np.array([mech_stats(t, lambda x: True, eqs[i])['loss_share_mean'] for i, t in enumerate(seed_trs)])
    assert abs(_full['win_share_mean'] - 0.1196) < 5e-5, _full['win_share_mean']
    assert int((_seed_win < _full['win_share_mean']).sum()) == 0
    assert abs(_full['loss_share_mean'] - 0.1245) < 5e-5, _full['loss_share_mean']
    assert int((_seed_loss < _full['loss_share_mean']).sum()) == 17
    print(f"ASSERT1252 1247_anchor win_share_mean det={_full['win_share_mean']:.4f} seed_med={np.median(_seed_win):.4f} below=0/30; "
          f"loss_share_mean det={_full['loss_share_mean']:.4f} seed_med={np.median(_seed_loss):.4f} below=17/30 match1247")

    # assignment-ordinal buckets (full period, descriptive grouping only)
    for gname, gf in (('all', lambda x: True), ('bind', lambda x: x[5]), ('le', lambda x: not x[5])):
        for ob, of in (('ord0', lambda x: x[11] == 0), ('ord1', lambda x: x[11] == 1),
                       ('ord2', lambda x: x[11] == 2), ('ord3plus', lambda x: x[11] >= 3)):
            def filt(x, gf=gf, of=of): return gf(x) and of(x)
            ds = mech_stats(det_tr, filt, det_eq)
            ss = [mech_stats(t, filt, eqs[i]) for i, t in enumerate(seed_trs)]
            parts = []
            for k in ('n', 'ew_gross', 'win_rate', 'share_mean', 'cappct_mean', 'hashfrac_mean'):
                sv = np.array([x.get(k, np.nan) for x in ss], float); sv = sv[np.isfinite(sv)]
                parts.append(f"{k} det={ds[k]:.4f} seed_med={np.median(sv):.4f} below={int((sv < ds[k]).sum())}/{len(sv)}")
            print(f"ORDBUCKET1252 group={gname} bucket={ob} " + " ".join(parts))

    # within-entry-day decomposition + permutation null (det only): is winner-small within-day assignment
    # alignment, or between-day timing (winners entered on days whose free caps were small)?
    def day_decomp(filt):
        sel = [x for x in det_tr if filt(x)]
        g = np.array([x[3] for x in sel]); capw = np.array([x[4] for x in sel])
        share = capw / np.array([det_eq[x[0] - a] for x in sel])
        days = np.array([x[0] for x in sel])
        day_mean = np.zeros(len(sel)); groups = {}
        for idx, d in enumerate(days): groups.setdefault(int(d), []).append(idx)
        for idxs in groups.values(): day_mean[idxs] = share[idxs].mean()
        within = share - day_mean; win = g > cost
        multi = np.array([len(groups[int(d)]) > 1 for d in days])
        return sel, g, capw, share, day_mean, within, win, groups, multi
    for pname, y in periods:
        for gname, gf in (('all', lambda x: True), ('bind', lambda x: x[5]), ('le', lambda x: not x[5])):
            def filt(x, y=y, gf=gf):
                return gf(x) and (y is None or p.days[x[0]].startswith(str(y) + '-'))
            sel, g, capw, share, day_mean, within, win, groups, multi = day_decomp(filt)
            if len(sel) < 10 or win.sum() == 0 or (~win).sum() == 0:
                print(f"DAYDECOMP1252 period={pname} group={gname} n={len(sel)} unverified_small"); continue
            print(f"DAYDECOMP1252 period={pname} group={gname} n={len(sel)} entry_days={len(groups)} "
                  f"multi_pick_share={multi.mean():.4f} "
                  f"win_share={share[win].mean():.4f} win_between_daymean={day_mean[win].mean():.4f} win_within_demeaned={within[win].mean():+.4f} "
                  f"loss_share={share[~win].mean():.4f} loss_between_daymean={day_mean[~win].mean():.4f} loss_within_demeaned={within[~win].mean():+.4f} "
                  f"win_minus_loss_share={share[win].mean() - share[~win].mean():+.4f} "
                  f"between_part={day_mean[win].mean() - day_mean[~win].mean():+.4f} within_part={within[win].mean() - within[~win].mean():+.4f}")
            # permutation: shuffle entcap/share pairing within entry day, picks+gross fixed (2000 reps, rng 0)
            rng = np.random.default_rng(0)
            idx_groups = [np.array(v) for v in groups.values() if len(v) > 1]
            det_win_share = share[win].mean()
            det_gap = (capw * g).sum() / capw.sum() - g.mean()
            det_corr = corr(share, g)
            pw, pg, pc = [], [], []
            for _ in range(2000):
                sh = share.copy(); cp = capw.copy()
                for idxs in idx_groups:
                    perm = rng.permutation(idxs); sh[idxs] = share[perm]; cp[idxs] = capw[perm]
                pw.append(sh[win].mean()); pg.append((cp * g).sum() / cp.sum() - g.mean()); pc.append(corr(sh, g))
            pw, pg, pc = np.array(pw), np.array(pg), np.array(pc)
            print(f"PERM1252 period={pname} group={gname} reps=2000 within_entry_day_shuffle "
                  f"win_share det={det_win_share:.4f} perm_mean={pw.mean():.4f} perm_p5={np.percentile(pw, 5):.4f} perm_p95={np.percentile(pw, 95):.4f} "
                  f"perm_le_det_share={float((pw <= det_win_share).mean()):.4f} "
                  f"gap det={det_gap:.4f} perm_mean={pg.mean():.4f} perm_p5={np.percentile(pg, 5):.4f} perm_p95={np.percentile(pg, 95):.4f} "
                  f"perm_le_det_share={float((pg <= det_gap).mean()):.4f} "
                  f"corr_share_gross det={det_corr:.4f} perm_mean={pc.mean():.4f} perm_p5={np.percentile(pc, 5):.4f} perm_p95={np.percentile(pc, 95):.4f} "
                  f"perm_le_det_share={float((pc <= det_corr).mean()):.4f}")
    print(f"OPEN1252 det_open_n={len(det_diag['open'])} seed_open_n_med={np.median([len(d['open']) for d in seed_diags]):.1f} "
          f"det_closed={len(det_tr)} picks={det_diag['picks']}")
    print("TRIALS1252 trials=1 descriptive winner-in-small-slot mechanism only (hash order vs free-slot cap order vs assignment ordinal, "
          "by entry year, bind/le), 0 new parameters, 0 search, no rule/filter/weight change, permutation is a within-day descriptive null "
          "not a proposed assignment rule; rule frozen 1232, eps filter frozen 1132, engine 981 via 1235/1247, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1252 mechanism describes this history only; single deterministic path is one draw from the seed distribution under "
          "hash-uniformity assumption (unverified); correlations/permutation shares are not future probabilities and do not upgrade the leg, "
          "prove equivalence to 30-seed median, or generate a real candidate; do not change hash salt/order/slot assignment/reweighting on this "
          "basis (that would be return-selected, needs own trials); slot-assignment order in pool<=free branch follows 1232 text (hash order) "
          "vs engine cand-index order; fin PIT pubDate<=t-1 same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN "
          "unverified; delisted final-crash, dividend adjustment, slippage beyond fixed cost unverified. Paper only, no orders.")
    print("DONE1252")

if __name__ == "__main__":
    main()
