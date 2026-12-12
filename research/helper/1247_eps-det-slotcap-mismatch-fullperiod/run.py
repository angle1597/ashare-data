#!/usr/bin/env python3
"""1247 eps det slot-cap mismatch full period: per-slot cap dispersion + selected-ticket
contribution weight mismatch by entry year (all/bind/le), det vs 30 seeds.
Extends 1242 (2026 anatomy; entry2026_all pos_contrib below=0/30, entry2026_le pos below=5/30).
Frozen eps-cold/det rule/engine/panel as 1242. Descriptive only: trials=1, 0 new params,
no rule change, no real candidate. Paper only, offline, no orders."""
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
                bind, pool_n, free_n = entmeta[j]
                trades.append((ent[j], t, i, float(r), float(entcap[j]), bind, pool_n, free_n, j)); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                bind = len(cl) > len(free)
                if mode == 'det':
                    signal_date = p.days[t - 1]
                    ordered = sorted(cl, key=lambda i: (
                        hashlib.sha256(f"eps_twoleg_det_v1|eps_cold|{signal_date}|{p.syms[i]}".encode("utf-8")).hexdigest(),
                        p.syms[i]))
                    pick = ordered[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if bind else list(cl)
                diag['sel_days'] += 1; diag['pool_sum'] += len(cl)
                diag['pool_max'] = max(diag['pool_max'], len(cl)); diag['picks'] += len(pick)
                if bind: diag['bind_days'] += 1
                else: diag['pool_le_free_days'] += 1
                diag['sel'].append((t, bind, len(cl), len(free), len(pick)))
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
                    entmeta[j] = (bind, len(cl), len(free)); entslot[j]=j
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum(); diag['slotwealth_yearend'][p.days[t][:4]] = v.copy(); diag['slot_daily'].append(v.copy())
    for j in range(K):
        if hold[j] >= 0:
            bind, pool_n, free_n = entmeta[j]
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
    print(f"RANK1247 {name} det={det_val:{fmt}} seed_med={np.median(sv):{fmt}} "
          f"seed_p10={np.percentile(sv,10):{fmt}} seed_p90={np.percentile(sv,90):{fmt}} "
          f"seed_min={sv.min():{fmt}} seed_max={sv.max():{fmt}} "
          f"det_minus_med={det_val-np.median(sv):+.4f} below={below}/30 equal={equal} emp_pctile={emp:.1f}")
    return below, emp

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1247 {f} sha256={sha_file(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1247 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1247 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1; random=30seeds rng.choice; "
          "det=1232 sha256('eps_twoleg_det_v1|eps_cold|signal_date(t-1)|code') hex asc tie code asc, "
          "take min(free,pool) assign free slots asc; engine run_cold copied verbatim except pick line; "
          "trials=1 descriptive 0 new params no rule selection no real candidate")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1247 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1247 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1247 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_f = factors(ew, ret_yrs); ew_t, _, nweeks = weekly_ts(ew, dates, ew_w)
    print(f"EW1247 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={nweeks} weekly_t_self={ew_t:.2f} "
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
        print(f"LEG1247 epscold_random cost={cost:.3%} term_med={tm:.4f} expected1235={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"term_min={eqs[:,-1].min():.4f} term_max={eqs[:,-1].max():.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1247 anchors epscold_random 2.3912/1.9868/1.3652 all match 4dp (random engine unchanged)")
    eqs05 = store[0.005][0]
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs05[:, idx26[-1] + 1] / eqs05[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    print(f"ASSERT1247 yr2026_random_med={med(yr26):.4f} expected1235=1.1661 match 4dp")

    # ---- deterministic single path, three costs (+ rerun identity at 0.5%) ----
    det_store = {}
    for cost in eng.COSTS:
        eq, tr, diag = run_cold_meta(p, a, b, cost, 'det')
        det_store[cost] = (eq, tr, diag)
        print(f"DET1247 cost={cost:.3%} term={eq[-1]:.4f} mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} "
              f"sel_days={diag['sel_days']} bind_days_pool_gt_free={diag['bind_days']} "
              f"pool_le_free_days={diag['pool_le_free_days']} pool_mean={diag['pool_sum']/max(diag['sel_days'],1):.2f} "
              f"pool_max={diag['pool_max']} picks={diag['picks']}")
    eq2, tr2, _ = run_cold_meta(p, a, b, 0.005, 'det')
    assert np.array_equal(eq2, det_store[0.005][0]) and tr2 == det_store[0.005][1]
    print("ASSERT1247 det rerun identical eq+trades at cost=0.500% (same input same output)")
    _idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    _det26 = det_store[0.005][0][_idx26[-1] + 1] / det_store[0.005][0][_idx26[0]]
    assert abs(_det26 - 1.0654) < 5e-5, _det26
    print(f"ASSERT1247 det yr2026 factor={_det26:.4f} expected1237=1.0654 match 4dp; seed yr2026 med=1.1661 asserted above")
    _eq_eng, _ = eng.run_cold(p, a, b, 0.005, 0)
    assert np.array_equal(_eq_eng, store[0.005][0][0])
    print("ASSERT1247 meta random seed0 eq identical to eng.run_cold seed0 at cost=0.500% (metadata copy faithful)")

    # ---- det vs 30-seed distribution: terminal / mdd / segments / yearly, per cost ----
    for cost in eng.COSTS:
        eqs = store[cost][0]; det_eq = det_store[cost][0]
        print(f"COMPARE1247 cost={cost:.3%}")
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
        print(f"WEEKLYT1247 cost={cost:.3%} nweeks={nw} det_t_self={det_ts:.2f} det_t_vsEW={det_tv:.2f} "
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
    print(f"RAND1247 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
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
        print(f"ROLL1247 {name} cost=0.500% " + " ".join(parts) + " pseudo_oos_true_oos_unverified")

    # det trade-level summary 0.5% (descriptive)
    tr = det_store[0.005][1]; gross = np.array([x[3] for x in tr])
    print(f"DETTRADES1247 cost=0.500% n_closed={len(tr)} gross_mean={gross.mean():.4f} gross_med={np.median(gross):.4f} "
          f"win_share_gross_gt_cost={float((gross>0.005).mean()):.4f} max_gross={gross.max():.4f} min_gross={gross.min():.4f} "
          f"seed_ntr_med={np.median([len(t) for t in store[0.005][1]]):.1f}")

    # ---- 1247 full-period slot-cap dispersion + contribution weight mismatch (0.5%) ----
    cost = 0.005
    eqs = store[cost][0]; seed_trs = store[cost][1]; seed_diags = store[cost][2]
    det_eq, det_tr, det_diag = det_store[cost]
    here = os.path.dirname(os.path.abspath(__file__))
    print("ANATOMY1247 basis: trades grouped by ENTRY year (2026 partial, 2 det open excluded); bind=pool>free, le=pool<=free; "
          "contrib=entcap*(gross-cost), norm_contrib=contrib/eq_entry_day, slotshare=entcap/eq_entry_day (1242 def, descriptive); "
          "capw_gross=entcap-weighted gross, gap=capw_gross-ew_gross_mean; corr/spearman between slotshare and gross within group; "
          "slot dispersion from daily marked slot wealth v (8 slots): CV=sd/mean, effN=1/sum(share^2), maxmin=max/min")

    def ranks(v):
        v=np.asarray(v,float); order=np.argsort(v); r=np.empty(len(v),float); r[order]=np.arange(len(v),dtype=float)
        # average ties
        sv=v[order]; i=0
        while i<len(v):
            j=i
            while j+1<len(v) and sv[j+1]==sv[i]: j+=1
            if j>i: r[order[i:j+1]]=r[order[i:j+1]].mean()
            i=j+1
        return r
    def corr(x,y):
        x=np.asarray(x,float); y=np.asarray(y,float)
        if len(x)<3 or x.std()==0 or y.std()==0: return float('nan')
        return float(np.corrcoef(x,y)[0,1])
    def disp(v):
        v=np.asarray(v,float); sh=v/v.sum()
        return dict(cv=float(v.std()/v.mean()), effN=float(1.0/(sh**2).sum()),
                    maxshare=float(sh.max()), minshare=float(sh.min()),
                    maxmin=float(v.max()/v.min()) if v.min()>0 else float('nan'))
    def daily_disp(diag, year):
        rows=[disp(v) for k,v in enumerate(diag['slot_daily']) if dates[k].startswith(str(year))]
        return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]} | dict(ndays=len(rows))
    # slot dispersion by year: daily-mean + year-end, det vs seeds
    drows=[]
    for y in range(2021,2027):
        dd=daily_disp(det_diag,y); ss=[daily_disp(d,y) for d in seed_diags]
        de=disp(det_diag['slotwealth_yearend'][str(y)]); se=[disp(d['slotwealth_yearend'][str(y)]) for d in seed_diags]
        for scope,dv,svs in (('dailymean',dd,ss),('yearend',de,se)):
            for k in ('cv','effN','maxshare','minshare','maxmin'):
                sv=np.array([x[k] for x in svs],float)
                print(f"SLOTDISP1247 year={y} scope={scope} {k} det={dv[k]:.4f} seed_med={np.median(sv):.4f} "
                      f"seed_p10={np.percentile(sv,10):.4f} seed_p90={np.percentile(sv,90):.4f} below={int((sv<dv[k]).sum())}/30")
                drows.append(dict(year=y,scope=scope,metric=k,det=dv[k],seed_med=float(np.median(sv)),
                                  seed_p10=float(np.percentile(sv,10)),seed_p90=float(np.percentile(sv,90)),
                                  below=int((sv<dv[k]).sum())))
        caps=np.sort(det_diag['slotwealth_yearend'][str(y)])
        print(f"SLOTCAP1247 yearend={y} sorted_slot_wealth det=" + ",".join(f"{x:.4f}" for x in caps) +
              f" sum={caps.sum():.4f} eq_yearend={det_eq[[k for k,x in enumerate(dates) if x.startswith(str(y))][-1]]:.4f}")
    pd.DataFrame(drows).to_csv(os.path.join(here,"slot_dispersion_yearly.csv"),index=False)

    def trade_stats(trs, filt, eq):
        sel=[x for x in trs if filt(x)]
        nan=float('nan')
        if not sel:
            return dict(n=0,ew_gross=nan,capw_gross=nan,gap=nan,corr_share_gross=nan,spear_share_gross=nan,
                        pos_norm=nan,neg_norm=nan,net_norm=nan,share_mean=nan,share_med=nan,share_cv=nan,share_p90p10=nan,
                        win_share_mean=nan,loss_share_mean=nan,bigwin_share_mean=nan,bigloss_share_mean=nan,
                        pos_from_highshare_half=nan,neg_from_highshare_half=nan,top1_pos_share=nan)
        g=np.array([x[3] for x in sel]); capw=np.array([x[4] for x in sel])
        eqe=np.array([eq[x[0]-a] for x in sel]); share=capw/eqe
        contrib=capw*(g-cost); norm=contrib/eqe
        medsh=np.median(share); hi=share>=medsh
        pos=norm[norm>0]; neg=norm[norm<0]
        def m(mask): return float(share[mask].mean()) if mask.sum() else nan
        return dict(n=len(sel),ew_gross=float(g.mean()),capw_gross=float((capw*g).sum()/capw.sum()),
                    gap=float((capw*g).sum()/capw.sum()-g.mean()),
                    corr_share_gross=corr(share,g),spear_share_gross=corr(ranks(share),ranks(g)),
                    pos_norm=float(pos.sum()),neg_norm=float(neg.sum()),net_norm=float(norm.sum()),
                    share_mean=float(share.mean()),share_med=float(np.median(share)),
                    share_cv=float(share.std()/share.mean()) if share.mean() else nan,
                    share_p90p10=float(np.percentile(share,90)/np.percentile(share,10)) if np.percentile(share,10)>0 else nan,
                    win_share_mean=m(g>cost),loss_share_mean=m(g<=cost),
                    bigwin_share_mean=m(g>=0.10),bigloss_share_mean=m(g<=-0.05),
                    pos_from_highshare_half=float(norm[hi & (norm>0)].sum()/pos.sum()) if len(pos) else nan,
                    neg_from_highshare_half=float(norm[hi & (norm<0)].sum()/neg.sum()) if len(neg) else nan,
                    top1_pos_share=float(pos.max()/pos.sum()) if len(pos) else nan)
    rows=[]
    periods=[('full',None)]+[(str(y),y) for y in range(2021,2027)]
    for pname,y in periods:
        for gname,gf in (('all',lambda x: True),('bind',lambda x: x[5]),('le',lambda x: not x[5])):
            def filt(x,y=y,gf=gf):
                return gf(x) and (y is None or p.days[x[0]].startswith(str(y)+'-'))
            ds=trade_stats(det_tr,filt,det_eq); ss=[trade_stats(t,filt,eqs[i]) for i,t in enumerate(seed_trs)]
            for k,v in ds.items():
                sv=np.array([x[k] for x in ss],float); sv=sv[np.isfinite(sv)]
                if not np.isfinite(v) or len(sv)==0:
                    print(f"MISMATCH1247 period={pname} group={gname} {k} det={v} seed_n={len(sv)} unverified"); continue
                below=int((sv<v).sum())
                print(f"MISMATCH1247 period={pname} group={gname} {k} det={v:.4f} seed_med={np.median(sv):.4f} "
                      f"seed_p10={np.percentile(sv,10):.4f} seed_p90={np.percentile(sv,90):.4f} below={below}/{len(sv)}")
                rows.append(dict(period=pname,group=gname,metric=k,det=v,seed_med=float(np.median(sv)),
                                 seed_p10=float(np.percentile(sv,10)),seed_p90=float(np.percentile(sv,90)),below=below,seed_n=len(sv)))
    pd.DataFrame(rows).to_csv(os.path.join(here,"mismatch_yearly.csv"),index=False)

    # per-slot (slot index 0-7) det full-period composition vs seeds: is mismatch a fixed slot?
    for j in range(8):
        ds=trade_stats(det_tr,lambda x,j=j: x[8]==j,det_eq)
        ss=[trade_stats(t,lambda x,j=j: x[8]==j,eqs[i]) for i,t in enumerate(seed_trs)]
        parts=[]
        for k in ('n','ew_gross','capw_gross','gap','net_norm','share_mean'):
            sv=np.array([x[k] for x in ss],float); sv=sv[np.isfinite(sv)]
            parts.append(f"{k} det={ds[k]:.4f} seed_med={np.median(sv):.4f} below={int((sv<ds[k]).sum())}/{len(sv)}")
        print(f"PERSLOT1247 slot={j} " + " ".join(parts))
    # 1242 anchor check: entry2026 pos_contrib below (all=0/30, le=5/30 in 1242)
    for gname,gf,exp_below in (('entry2026_all',lambda x: True,0),('entry2026_le',lambda x: not x[5],5),
                               ('entry2026_bind',lambda x: x[5],9)):
        def posc(trs,gf=gf):
            sel=[x for x in trs if p.days[x[0]].startswith('2026-') and gf(x)]
            c=np.array([x[4]*(x[3]-cost) for x in sel]); return float(c[c>0].sum())
        dv=posc(det_tr); sv=np.array([posc(t) for t in seed_trs])
        below=int((sv<dv).sum()); assert below==exp_below,(gname,below,exp_below)
        print(f"ASSERT1247 1242_anchor {gname} pos_contrib det={dv:.4f} seed_med={np.median(sv):.4f} below={below}/30 match1242")
    print(f"OPEN1247 det_open_n={len(det_diag['open'])} seed_open_n_med={np.median([len(d['open']) for d in seed_diags]):.1f} "
          f"det_closed={len(det_tr)} picks={det_diag['picks']}")

    print("TRIALS1247 trials=1 descriptive full-period slot-cap dispersion + contribution weight mismatch by entry year only, 0 new parameters, 0 search, no rule change, "
          "rule frozen 1232 (not selected by return), eps filter frozen 1132, engine 981 via 1235, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1247 mismatch describes this history only; gap/corr are descriptive decompositions, not a proposed reweighting rule; single deterministic path is one draw from the seed distribution under hash-uniformity "
          "assumption (unverified); its percentile position describes this history only and does not upgrade "
          "the leg, prove equivalence to 30-seed median, or generate a real candidate; slot-assignment order "
          "in pool<=free branch follows 1232 text (hash order) vs engine cand-index order; fin PIT pubDate<=t-1 "
          "same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted "
          "final-crash, dividend adjustment, slippage beyond fixed cost unverified. Paper only, no orders.")
    print("DONE1247")

if __name__ == "__main__":
    main()
