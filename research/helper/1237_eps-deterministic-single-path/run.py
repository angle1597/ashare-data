#!/usr/bin/env python3
"""1237 eps deterministic rule (1232) historical single-path vs 30-seed distribution.
Frozen eps-cold as 1235/1230: maskA & PIT epsTTM>0 (pubDate<=signal t-1), 8 slots hold10
lag1 close entry, gate t-1, panel 942 ext to 2026-12-11, engine helper981 run_cold.
Anchors asserted first (random 30 seeds): terminal medians 2.3912/1.9868/1.3652 at
0.25/0.5/1% cost, 2026 factor med 1.1661 at 0.5%.
Deterministic path: engine run_cold does not support injecting selection, so
run_cold_det below copies run_cold verbatim except the single pick line:
  random: pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
  det   : cl sorted by (sha256('eps_twoleg_det_v1|eps_cold|{signal_date}|{code}') hex, code)
          ascending (1232 rule v1; signal_date=days[t-1], code=syms[i]), take first len(free);
          if len(cl)<=len(free) take all cl in that hash order (1232: take min(free,pool),
          assign to free slots by slot index asc -- slot assignment order differs from
          engine's cand-index order in this branch, which only permutes slot labels,
          cap per slot may differ so path can differ; this is the 1232 text, not a tweak).
Everything else (exit rule, gate, candidate pool, held exclusion, cap/eq accounting)
identical. Random-anchor assertion above proves the copied engine context unchanged.
Descriptive only: trials=1, 0 new params, no selection among rules, no real candidate.
Paper only, offline, no orders."""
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

def run_cold_det(p, a, b, cost):
    """Verbatim copy of eng.run_cold with only the pick line replaced (see docstring).
    Returns eq, trades, diag dict (selection-day counts)."""
    K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []
    diag = dict(sel_days=0, bind_days=0, pool_le_free_days=0, pool_sum=0, pool_max=0, picks=0)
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
                signal_date = p.days[t - 1]
                ordered = sorted(cl, key=lambda i: (
                    hashlib.sha256(f"eps_twoleg_det_v1|eps_cold|{signal_date}|{p.syms[i]}".encode("utf-8")).hexdigest(),
                    p.syms[i]))
                pick = ordered[:len(free)]
                diag['sel_days'] += 1; diag['pool_sum'] += len(cl)
                diag['pool_max'] = max(diag['pool_max'], len(cl)); diag['picks'] += len(pick)
                if len(cl) > len(free): diag['bind_days'] += 1
                else: diag['pool_le_free_days'] += 1
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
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
    print(f"RANK1237 {name} det={det_val:{fmt}} seed_med={np.median(sv):{fmt}} "
          f"seed_p10={np.percentile(sv,10):{fmt}} seed_p90={np.percentile(sv,90):{fmt}} "
          f"seed_min={sv.min():{fmt}} seed_max={sv.max():{fmt}} "
          f"det_minus_med={det_val-np.median(sv):+.4f} below={below}/30 equal={equal} emp_pctile={emp:.1f}")
    return below, emp

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1237 {f} sha256={sha_file(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1237 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1237 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1; random=30seeds rng.choice; "
          "det=1232 sha256('eps_twoleg_det_v1|eps_cold|signal_date(t-1)|code') hex asc tie code asc, "
          "take min(free,pool) assign free slots asc; engine run_cold copied verbatim except pick line; "
          "trials=1 descriptive 0 new params no rule selection no real candidate")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1237 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1237 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1237 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_f = factors(ew, ret_yrs); ew_t, _, nweeks = weekly_ts(ew, dates, ew_w)
    print(f"EW1237 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={nweeks} weekly_t_self={ew_t:.2f} "
          f"seg21-23={ew_f['seg21-23']:.4f} seg24-26={ew_f['seg24-26']:.4f} " +
          " ".join(f"yr{y}={ew_f[f'yr{y}']:.4f}" for y in range(2021, 2027)))

    # ---- random 30 seeds, three costs, anchor assert (1235) ----
    exp = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    p.maskA = mask_eps
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm = med(eqs[:, -1]); assert abs(tm - exp[cost]) < 5e-5, (cost, tm)
        print(f"LEG1237 epscold_random cost={cost:.3%} term_med={tm:.4f} expected1235={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"term_min={eqs[:,-1].min():.4f} term_max={eqs[:,-1].max():.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1237 anchors epscold_random 2.3912/1.9868/1.3652 all match 4dp (random engine unchanged)")
    eqs05 = store[0.005][0]
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs05[:, idx26[-1] + 1] / eqs05[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    print(f"ASSERT1237 yr2026_random_med={med(yr26):.4f} expected1235=1.1661 match 4dp")

    # ---- deterministic single path, three costs (+ rerun identity at 0.5%) ----
    det_store = {}
    for cost in eng.COSTS:
        eq, tr, diag = run_cold_det(p, a, b, cost)
        det_store[cost] = (eq, tr, diag)
        print(f"DET1237 cost={cost:.3%} term={eq[-1]:.4f} mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} "
              f"sel_days={diag['sel_days']} bind_days_pool_gt_free={diag['bind_days']} "
              f"pool_le_free_days={diag['pool_le_free_days']} pool_mean={diag['pool_sum']/max(diag['sel_days'],1):.2f} "
              f"pool_max={diag['pool_max']} picks={diag['picks']}")
    eq2, tr2, _ = run_cold_det(p, a, b, 0.005)
    assert np.array_equal(eq2, det_store[0.005][0]) and tr2 == det_store[0.005][1]
    print("ASSERT1237 det rerun identical eq+trades at cost=0.500% (same input same output)")

    # ---- det vs 30-seed distribution: terminal / mdd / segments / yearly, per cost ----
    for cost in eng.COSTS:
        eqs = store[cost][0]; det_eq = det_store[cost][0]
        print(f"COMPARE1237 cost={cost:.3%}")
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
        print(f"WEEKLYT1237 cost={cost:.3%} nweeks={nw} det_t_self={det_ts:.2f} det_t_vsEW={det_tv:.2f} "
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
    print(f"RAND1237 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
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
        print(f"ROLL1237 {name} cost=0.500% " + " ".join(parts) + " pseudo_oos_true_oos_unverified")

    # det trade-level summary 0.5% (descriptive)
    tr = det_store[0.005][1]; gross = np.array([x[3] for x in tr])
    print(f"DETTRADES1237 cost=0.500% n_closed={len(tr)} gross_mean={gross.mean():.4f} gross_med={np.median(gross):.4f} "
          f"win_share_gross_gt_cost={float((gross>0.005).mean()):.4f} max_gross={gross.max():.4f} min_gross={gross.min():.4f} "
          f"seed_ntr_med={np.median([len(t) for t in store[0.005][1]]):.1f}")
    print("TRIALS1237 trials=1 descriptive single-path-vs-distribution only, 0 new parameters, 0 search, "
          "rule frozen 1232 (not selected by return), eps filter frozen 1132, engine 981 via 1235, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1237 single deterministic path is one draw from the seed distribution under hash-uniformity "
          "assumption (unverified); its percentile position describes this history only and does not upgrade "
          "the leg, prove equivalence to 30-seed median, or generate a real candidate; slot-assignment order "
          "in pool<=free branch follows 1232 text (hash order) vs engine cand-index order; fin PIT pubDate<=t-1 "
          "same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted "
          "final-crash, dividend adjustment, slippage beyond fixed cost unverified. Paper only, no orders.")
    print("DONE1237")

if __name__ == "__main__":
    main()
