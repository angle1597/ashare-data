#!/usr/bin/env python3
"""1250 eps-cold 2024 big-pool cluster composition. Descriptive, trials=1, 0 new params, no filter.
Context: 1245 found 2024 gate-open raw pool (maskA & PIT epsTTM>0 at signal t-1) mean=8.1933,
median=2.0, max=64 over 119 gate-open entry days, pulled up by a 2024-03/04 big-pool cluster
(top-10 pool days all entry 2024-03-15..2024-04-10, raw 42-64). Question: what is that cluster
made of -- its share of the annual pool-sum/mean, its picks, pick concentration and trade
contribution, versus small-pool days in the same year? Description only, no filter proposed.
Frozen leg (981 engine via 1235/1245): eps-cold = maskA & PIT epsTTM>0 (pubDate<=signal day t-1),
8 slots, hold10, lag1 close entry, gate above[t-1] (mainboard EW > MA20), panel 942 ext to
2026-12-11, 30 seeds. Anchors asserted first: POOL cells 8450/5287 kept 0.6257 signal days
1235/1143; 3-cost terminal medians 2.3912/1.9868/1.3652; 2024 gate-open days=119 raw mean
8.1933 median 2.0 max 64 le8 share 0.7815 (1245 YEARPOOL); instrumented run_cold_diag eq+trades
identical to engine for all 30 seeds at 0.5%.
Presentation bins only (not parameters, not a filter): raw pool 0 / 1-3 / 4-8 / 9-20 / 21+,
and the le8 vs gt8, le20 vs gt20 splits reused from 1245; periods 2024-03, 2024-04, 2024-03/04
combined, rest-of-2024, 2024-08. Ex-cluster means are arithmetic decomposition of the annual
mean, NOT a counterfactual backtest and NOT a proposed exclusion.
Trade contribution (1242 definition): contrib = entcap*(gross_r - cost), norm = contrib/eq at
entry day; sums over a group are not an exact identity for year factor (unrealised marks and
intra-period compounding), labelled unverified as identity. 30 seeds share the same pool and
overlap: pooled counts/HHI are not independent samples; per-seed medians shown alongside.
Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float('nan')
def pct(v, p):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')

def run_cold_diag(p, a, b, cost, seed):
    """Verbatim copy of eng.run_cold plus selection-event recording (no behaviour change, as 1245)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; events = []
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
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                events.append(dict(seed=seed, t=t, entry=p.days[t], signal=p.days[t - 1],
                                   n_exec=int(len(cand)), n_cl=len(cl), n_free=len(free),
                                   n_pick=len(pick), binding=bool(len(cl) > len(free)),
                                   picks=[int(i) for i in pick], cl=list(cl)))
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades, events

def conc(counter):
    tot = sum(counter.values())
    if tot == 0: return dict(n=0, distinct=0, hhi=float('nan'), eff_n=float('nan'),
                              max_share=float('nan'), max_code='', top5_share=float('nan'))
    shares = sorted((c / tot for c in counter.values()), reverse=True)
    hhi = sum(s * s for s in shares)
    mc, mcnt = max(counter.items(), key=lambda kv: kv[1])
    return dict(n=tot, distinct=len(counter), hhi=hhi, eff_n=1.0 / hhi,
                max_share=mcnt / tot, max_code=mc, top5_share=sum(shares[:5]))

def raw_bin(n):
    if n == 0: return '0'
    if n <= 3: return '1-3'
    if n <= 8: return '4-8'
    if n <= 20: return '9-20'
    return '21+'

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1250 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1250 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} entry_days_t_in_[a,b)={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1250 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
          "raw_pool=|maskA&eps at signal t-1| on gate-open entry days t in [a,b); "
          "exec_pool=raw & traded[t] & ~luS[t]; cl=exec minus held (seed-dependent); "
          "binding=|cl|>free_slots nonbinding=|cl|<=free (all cl taken); "
          "bins raw 0/1-3/4-8/9-20/21+ and le8/gt8 le20/gt20 are presentation only; "
          "ex-cluster mean = arithmetic decomposition, not counterfactual backtest, not a filter; "
          "contrib=entcap*(gross_r-cost) norm=contrib/eq_entry (1242 def, not exact identity unverified); "
          "pooled30seeds overlap not independent; trials=1 descriptive 0 new params no filter")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1250 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1250 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    sd0 = int((mask_orig[sl].sum(1) > 0).sum()); sd1 = int((mask_eps[sl].sum(1) > 0).sum())
    print(f"POOL1250 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={sd0} signal_days_eps={sd1}")
    assert (n0, n1, sd0, sd1) == (8450, 5287, 1235, 1143), (n0, n1, sd0, sd1)

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1250 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1250 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1250 anchors epscold 2.3912/1.9868/1.3652 all match 4dp (1245)")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1250 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    # ---- daily pool frame (as 1245) ----
    rows = []
    for t in range(a, b):
        s = t - 1
        rows.append(dict(t=t, entry=p.days[t], signal=p.days[s], entry_year=int(p.days[t][:4]),
                         entry_month=p.days[t][:7], gate_open=bool(p.above[s]),
                         n_maskA=int(mask_orig[s].sum()), n_raw=int(mask_eps[s].sum()),
                         n_exec=int((mask_eps[s] & p.traded[t] & ~p.luS[t]).sum())))
    daily = pd.DataFrame(rows)
    raw_by_t = dict(zip(daily.t, daily.n_raw))
    g24 = daily[(daily.entry_year == 2024) & daily.gate_open].copy()
    d24 = daily[daily.entry_year == 2024]
    assert len(g24) == 119 and int(g24.n_raw.max()) == 64
    assert abs(g24.n_raw.mean() - 8.1933) < 5e-5 and g24.n_raw.median() == 2.0
    assert abs((g24.n_raw <= 8).mean() - 0.7815) < 5e-5
    print(f"ANCHOR1250 year=2024 entry_days={len(d24)} gate_open={len(g24)} gate_share={len(g24)/len(d24):.4f} "
          f"raw_sum={int(g24.n_raw.sum())} raw_mean={g24.n_raw.mean():.4f} expected1245=8.1933 "
          f"raw_med={g24.n_raw.median():.1f} raw_p90={np.percentile(g24.n_raw,90):.1f} raw_max={int(g24.n_raw.max())} "
          f"le8_days={int((g24.n_raw<=8).sum())} le8_share={(g24.n_raw<=8).mean():.4f} "
          f"zero_days={int((g24.n_raw==0).sum())}")
    print("ASSERT1250 2024 pool anchors gate119/mean8.1933/med2.0/max64/le8_0.7815 match 1245")

    # ---- monthly decomposition of 2024 (all 12 months incl. gate-closed months) ----
    tot_sum = int(g24.n_raw.sum()); tot_days = len(g24)
    m_rows = []
    for m in range(1, 13):
        mth = f"2024-{m:02d}"
        dm = d24[d24.entry_month == mth]; gm = g24[g24.entry_month == mth]
        row = dict(month=mth, entry_days=len(dm), gate_open=len(gm),
                   raw_sum=int(gm.n_raw.sum()) if len(gm) else 0,
                   sum_share=(gm.n_raw.sum() / tot_sum) if len(gm) else 0.0,
                   mean_contrib=(gm.n_raw.sum() / tot_days) if len(gm) else 0.0,
                   raw_mean=gm.n_raw.mean() if len(gm) else np.nan,
                   raw_med=gm.n_raw.median() if len(gm) else np.nan,
                   raw_max=int(gm.n_raw.max()) if len(gm) else 0,
                   le8_days=int((gm.n_raw <= 8).sum()) if len(gm) else 0,
                   gt8_days=int((gm.n_raw > 8).sum()) if len(gm) else 0,
                   gt20_days=int((gm.n_raw > 20).sum()) if len(gm) else 0,
                   maskA_sum=int(gm.n_maskA.sum()) if len(gm) else 0,
                   exec_sum=int(gm.n_exec.sum()) if len(gm) else 0)
        row['eps_keep'] = row['raw_sum'] / row['maskA_sum'] if row['maskA_sum'] else np.nan
        row['exec_ratio'] = row['exec_sum'] / row['raw_sum'] if row['raw_sum'] else np.nan
        m_rows.append(row)
        print(f"MONTH1250 month={mth} entry_days={row['entry_days']} gate_open={row['gate_open']} "
              f"raw_sum={row['raw_sum']} sum_share={row['sum_share']:.4f} mean_contrib={row['mean_contrib']:.4f} "
              f"raw_mean={row['raw_mean']:.4f} raw_med={row['raw_med']:.1f} raw_max={row['raw_max']} "
              f"le8_days={row['le8_days']} gt8_days={row['gt8_days']} gt20_days={row['gt20_days']} "
              f"maskA_sum={row['maskA_sum']} eps_keep={row['eps_keep']:.4f} exec_ratio={row['exec_ratio']:.4f}")
    mdf = pd.DataFrame(m_rows)
    assert int(mdf.raw_sum.sum()) == tot_sum and int(mdf.gate_open.sum()) == tot_days

    # period groups: cluster months vs rest; arithmetic decomposition only
    def period_mask(df, name):
        if name == '2024-03': return df.entry_month == '2024-03'
        if name == '2024-04': return df.entry_month == '2024-04'
        if name == '2024-03/04': return df.entry_month.isin(['2024-03', '2024-04'])
        if name == 'rest2024_ex0304': return ~df.entry_month.isin(['2024-03', '2024-04'])
        if name == '2024-08': return df.entry_month == '2024-08'
        if name == '2024all': return pd.Series(True, index=df.index)
        raise ValueError(name)
    periods = ['2024all', '2024-03', '2024-04', '2024-03/04', 'rest2024_ex0304', '2024-08']
    for name in periods:
        gm = g24[period_mask(g24, name)]
        print(f"PERIOD1250 period={name} gate_days={len(gm)} day_share={len(gm)/tot_days:.4f} "
              f"raw_sum={int(gm.n_raw.sum())} sum_share={gm.n_raw.sum()/tot_sum:.4f} "
              f"mean_contrib_to_annual={gm.n_raw.sum()/tot_days:.4f} raw_mean={gm.n_raw.mean():.4f} "
              f"raw_med={gm.n_raw.median():.1f} raw_max={int(gm.n_raw.max())} "
              f"le8_share={(gm.n_raw<=8).mean():.4f} gt20_days={int((gm.n_raw>20).sum())} "
              f"maskA_mean={gm.n_maskA.mean():.4f} eps_keep={gm.n_raw.sum()/gm.n_maskA.sum():.4f} "
              f"exec_ratio={gm.n_exec.sum()/gm.n_raw.sum():.4f}")
    # top-k concentration of the annual pool-sum
    srt = g24.sort_values('n_raw', ascending=False).reset_index(drop=True)
    for k in (1, 5, 10, 13, 25):
        topk = srt.head(k)
        print(f"TOPK1250 k={k} raw_sum={int(topk.n_raw.sum())} sum_share={topk.n_raw.sum()/tot_sum:.4f} "
              f"day_share={k/tot_days:.4f} entry_range={topk.entry.min()}..{topk.entry.max()} "
              f"min_raw_in_topk={int(topk.n_raw.min())} months={','.join(sorted(topk.entry_month.unique()))}")
    for _, r in srt.head(15).iterrows():
        print(f"TOPDAY1250 entry={r.entry} signal={r.signal} n_raw={int(r.n_raw)} n_exec={int(r.n_exec)} n_maskA={int(r.n_maskA)}")
    # gate-day bins
    g24['bin'] = g24.n_raw.map(raw_bin)
    for lab in ['0', '1-3', '4-8', '9-20', '21+']:
        gm = g24[g24.bin == lab]
        if not len(gm):
            print(f"GATEBIN1250 bin={lab} gate_days=0"); continue
        print(f"GATEBIN1250 bin={lab} gate_days={len(gm)} day_share={len(gm)/tot_days:.4f} "
              f"raw_sum={int(gm.n_raw.sum())} sum_share={gm.n_raw.sum()/tot_sum:.4f} "
              f"mean_contrib_to_annual={gm.n_raw.sum()/tot_days:.4f} raw_mean={gm.n_raw.mean():.4f} "
              f"raw_med={gm.n_raw.median():.1f} raw_max={int(gm.n_raw.max())} "
              f"months={','.join(f'{m}:{c}' for m, c in gm.entry_month.value_counts().sort_index().items())} "
              f"eps_keep={gm.n_raw.sum()/gm.n_maskA.sum() if gm.n_maskA.sum() else float('nan'):.4f} "
              f"exec_ratio={gm.n_exec.sum()/gm.n_raw.sum() if gm.n_raw.sum() else float('nan'):.4f}")
    for lab, gm in [('le8', g24[g24.n_raw <= 8]), ('gt8', g24[g24.n_raw > 8]),
                    ('le20', g24[g24.n_raw <= 20]), ('gt20', g24[g24.n_raw > 20])]:
        print(f"GATESPLIT1250 split={lab} gate_days={len(gm)} day_share={len(gm)/tot_days:.4f} "
              f"raw_sum={int(gm.n_raw.sum())} sum_share={gm.n_raw.sum()/tot_sum:.4f} "
              f"mean_contrib_to_annual={gm.n_raw.sum()/tot_days:.4f} raw_mean={gm.n_raw.mean():.4f} "
              f"raw_med={gm.n_raw.median():.1f} raw_max={int(gm.n_raw.max())}")

    # pool-member composition by period (gate-open raw pools)
    def pool_sets(df):
        sets = []
        for _, r in df.iterrows():
            sets.append(set(int(i) for i in np.where(mask_eps[int(r.t) - 1])[0]))
        return sets
    member = {}
    for name in periods:
        gm = g24[period_mask(g24, name)]
        appear = Counter()
        for s in pool_sets(gm):
            for i in s: appear[p.syms[i]] += 1
        cc = conc(appear); member[name] = set(appear)
        vals = np.array(list(appear.values()), float) if appear else np.array([0.0])
        print(f"MEMBER1250 period={name} gate_days={len(gm)} appearances={cc['n']} distinct_codes={cc['distinct']} "
              f"appear_per_code_mean={vals.mean():.4f} med={np.median(vals):.1f} max={vals.max():.0f} "
              f"max_code={cc['max_code']} max_share={cc['max_share']:.4f} top5_share={cc['top5_share']:.4f} "
              f"HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} codes_once={int((vals==1).sum())} "
              f"share_once={(vals==1).mean():.4f}")
        if name in ('2024-03/04', 'rest2024_ex0304'):
            for code, c in appear.most_common(10):
                print(f"MEMBERTOP1250 period={name} code={code} appearances={c} share={c/cc['n']:.4f}")
    clu, rest, mar, apr = member['2024-03/04'], member['rest2024_ex0304'], member['2024-03'], member['2024-04']
    print(f"OVERLAP1250 cluster_distinct={len(clu)} rest_distinct={len(rest)} intersect={len(clu & rest)} "
          f"cluster_only={len(clu - rest)} cluster_only_share_of_cluster={len(clu-rest)/len(clu):.4f} "
          f"jaccard_cluster_rest={len(clu & rest)/len(clu | rest):.4f} "
          f"mar_distinct={len(mar)} apr_distinct={len(apr)} mar_apr_intersect={len(mar & apr)} "
          f"jaccard_mar_apr={len(mar & apr)/len(mar | apr):.4f}")

    # ---- selection events + trades, 30 seeds (instrumented == engine) ----
    all_events = []
    for sd in range(30):
        eq2, tr2, ev = run_cold_diag(p, a, b, 0.005, sd)
        assert np.allclose(eq2, eqs[sd]) and tr2 == trades[sd], sd
        seen = set()
        for e in ev:
            e['n_raw'] = raw_by_t[e['t']]; e['bin'] = raw_bin(e['n_raw'])
            e['repeat_flags'] = []
            for i in e['picks']:
                code = p.syms[i]
                e['repeat_flags'].append(code in seen); seen.add(code)
        all_events.extend(ev)
    print("ASSERT1250 instrumented run_cold_diag eq+trades identical to engine for all 30 seeds (cost=0.500%)")
    ev24 = [e for e in all_events if e['entry'][:4] == '2024']
    tot_ev, tot_pk = len(ev24), sum(e['n_pick'] for e in ev24)
    per_seed_ev = [sum(1 for e in ev24 if e['seed'] == sd) for sd in range(30)]
    per_seed_pk = [sum(e['n_pick'] for e in ev24 if e['seed'] == sd) for sd in range(30)]
    print(f"EVENT2024_1250 pooled_events={tot_ev} pooled_picks={tot_pk} "
          f"events_per_seed_med={np.median(per_seed_ev):.1f} picks_per_seed_med={np.median(per_seed_pk):.1f} "
          f"gate_days=119 note=events_only_when_free_slots_and_cl_nonempty pooled_overlap_not_independent")

    def group_of_event(e, kind):
        if kind == 'bin': return e['bin']
        if kind == 'split8': return 'le8' if e['n_raw'] <= 8 else 'gt8'
        if kind == 'split20': return 'le20' if e['n_raw'] <= 20 else 'gt20'
        if kind == 'period':
            m = e['entry'][:7]
            return '2024-03/04' if m in ('2024-03', '2024-04') else 'rest2024_ex0304'
        raise ValueError(kind)

    group_rows = []
    for kind, labels in [('bin', ['1-3', '4-8', '9-20', '21+']),
                         ('split8', ['le8', 'gt8']), ('split20', ['le20', 'gt20']),
                         ('period', ['2024-03/04', 'rest2024_ex0304'])]:
        for lab in labels:
            ev = [e for e in ev24 if group_of_event(e, kind) == lab]
            cnt = Counter(); rep = 0; pk = 0
            for e in ev:
                for i, rf in zip(e['picks'], e['repeat_flags']):
                    cnt[p.syms[i]] += 1; pk += 1; rep += int(rf)
            cc = conc(cnt)
            seed_pk_share = []
            for sd in range(30):
                denom = per_seed_pk[sd]
                seed_pk_share.append(sum(e['n_pick'] for e in ev if e['seed'] == sd) / denom if denom else np.nan)
            row = dict(kind=kind, group=lab, events=len(ev), event_share=len(ev) / tot_ev,
                       picks=pk, pick_share=pk / tot_pk,
                       pick_share_per_seed_med=med(seed_pk_share),
                       picks_per_event=pk / len(ev) if ev else np.nan,
                       cl_mean=np.mean([e['n_cl'] for e in ev]) if ev else np.nan,
                       cl_sum=sum(e['n_cl'] for e in ev),
                       pick_rate_per_cl=pk / sum(e['n_cl'] for e in ev) if ev else np.nan,
                       free_mean=np.mean([e['n_free'] for e in ev]) if ev else np.nan,
                       bind_share=np.mean([e['binding'] for e in ev]) if ev else np.nan,
                       distinct=cc['distinct'], hhi=cc['hhi'], eff_n=cc['eff_n'],
                       max_code=cc['max_code'], max_share=cc['max_share'],
                       top5_share=cc['top5_share'], repeat_share=rep / pk if pk else np.nan)
            group_rows.append(row)
            print(f"GROUP1250 kind={kind} group={lab} events={row['events']} event_share={row['event_share']:.4f} "
                  f"picks={pk} pick_share={row['pick_share']:.4f} pick_share_per_seed_med={row['pick_share_per_seed_med']:.4f} "
                  f"picks_per_event={row['picks_per_event']:.4f} cl_mean={row['cl_mean']:.4f} cl_sum={row['cl_sum']} "
                  f"pick_rate_per_cl={row['pick_rate_per_cl']:.4f} free_mean={row['free_mean']:.4f} "
                  f"bind_share={row['bind_share']:.4f} distinct={cc['distinct']} HHI={cc['hhi']:.4f} "
                  f"effN={cc['eff_n']:.1f} max_code={cc['max_code']} max_share={cc['max_share']:.4f} "
                  f"top5_share={cc['top5_share']:.4f} repeat_share={row['repeat_share']:.4f}")

    # trades entered in 2024 by same groups (closed trades, 0.5%)
    tr_rows = []
    for sd in range(30):
        for (ent, ex, i, r, entcap) in trades[sd]:
            if p.days[ent][:4] != '2024': continue
            contrib = entcap * (r - 0.005)
            tr_rows.append(dict(seed=sd, entry=p.days[ent], exit=p.days[ex], code=p.syms[i],
                                n_raw=raw_by_t[ent], bin=raw_bin(raw_by_t[ent]),
                                month=p.days[ent][:7], gross_r=r, entcap=entcap,
                                contrib=contrib, norm=contrib / eqs[sd][ent - a]))
    tdf = pd.DataFrame(tr_rows)
    print(f"TRADE2024_1250 pooled_closed_trades_entry2024={len(tdf)} "
          f"per_seed_med={tdf.groupby('seed').size().median():.1f} "
          f"gross_mean={tdf.gross_r.mean():.4f} gross_med={tdf.gross_r.median():.4f} "
          f"win_share_gross_gt_cost={(tdf.gross_r>0.005).mean():.4f} "
          f"contrib_sum_pooled={tdf.contrib.sum():.4f} norm_sum_pooled={tdf.norm.sum():.4f} "
          f"note=pooled_overlap_not_independent contrib_not_exact_identity_unverified")
    def trade_group(df, kind, lab):
        if kind == 'bin': return df[df.bin == lab]
        if kind == 'split8': return df[df.n_raw <= 8] if lab == 'le8' else df[df.n_raw > 8]
        if kind == 'split20': return df[df.n_raw <= 20] if lab == 'le20' else df[df.n_raw > 20]
        if kind == 'period':
            m = df.month.isin(['2024-03', '2024-04'])
            return df[m] if lab == '2024-03/04' else df[~m]
        raise ValueError(kind)
    trade_rows = []
    for kind, labels in [('bin', ['1-3', '4-8', '9-20', '21+']),
                         ('split8', ['le8', 'gt8']), ('split20', ['le20', 'gt20']),
                         ('period', ['2024-03/04', 'rest2024_ex0304'])]:
        for lab in labels:
            g = trade_group(tdf, kind, lab)
            seed_norm = [trade_group(tdf[tdf.seed == sd], kind, lab).norm.sum() for sd in range(30)]
            seed_n = [len(trade_group(tdf[tdf.seed == sd], kind, lab)) for sd in range(30)]
            row = dict(kind=kind, group=lab, trades=len(g), trade_share=len(g) / len(tdf),
                       trades_per_seed_med=float(np.median(seed_n)),
                       gross_mean=g.gross_r.mean(), gross_med=g.gross_r.median(),
                       win_share=(g.gross_r > 0.005).mean(),
                       capw_gross=(g.entcap * g.gross_r).sum() / g.entcap.sum(),
                       contrib_sum=g.contrib.sum(), norm_sum=g.norm.sum(),
                       norm_share_of_2024=g.norm.sum() / tdf.norm.sum(),
                       norm_per_seed_med=med(seed_norm),
                       norm_pos=g.loc[g.norm > 0, 'norm'].sum(),
                       norm_neg=g.loc[g.norm < 0, 'norm'].sum())
            trade_rows.append(row)
            print(f"TRADEGROUP1250 kind={kind} group={lab} trades={row['trades']} trade_share={row['trade_share']:.4f} "
                  f"trades_per_seed_med={row['trades_per_seed_med']:.1f} gross_mean={row['gross_mean']:.4f} "
                  f"gross_med={row['gross_med']:.4f} win_share={row['win_share']:.4f} capw_gross={row['capw_gross']:.4f} "
                  f"contrib_sum={row['contrib_sum']:.4f} norm_sum={row['norm_sum']:.4f} "
                  f"norm_share_of_2024={row['norm_share_of_2024']:.4f} norm_per_seed_med={row['norm_per_seed_med']:.4f} "
                  f"norm_pos={row['norm_pos']:.4f} norm_neg={row['norm_neg']:.4f}")

    g24.drop(columns=['t', 'bin']).to_csv(os.path.join(here, "daily_2024_gate.csv"), index=False, float_format="%.6f")
    mdf.to_csv(os.path.join(here, "monthly_2024.csv"), index=False, float_format="%.6f")
    pd.DataFrame(group_rows).to_csv(os.path.join(here, "group_picks_concentration.csv"), index=False, float_format="%.6f")
    pd.DataFrame(trade_rows).to_csv(os.path.join(here, "group_trades_contrib.csv"), index=False, float_format="%.6f")
    print(f"CSV1250 wrote daily_2024_gate.csv rows={len(g24)} monthly_2024.csv rows={len(mdf)} "
          f"group_picks_concentration.csv rows={len(group_rows)} group_trades_contrib.csv rows={len(trade_rows)}")
    print("TRIALS1250 trials=1; descriptive 2024 big-pool cluster composition only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; bins presentation only; eps filter frozen 1132, engine 981 via 1245, "
          "panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1250 ex-cluster/rest means are arithmetic decomposition of the 2024 annual mean, not a "
          "counterfactual backtest and not a proposed exclusion/filter; raw pool counts maskA&eps at signal "
          "day regardless of entry-day tradability, exec/cl additionally require traded[t] & ~luS[t] and cl "
          "excludes held (seed-dependent slot state), so gate-day, selection-event and trade populations "
          "differ; 30 seeds share the same pool and overlap, pooled pick/trade counts, HHI and contribution "
          "sums are not independent samples (per-seed medians shown); contrib/norm sums are not an exact "
          "identity for the 2024 factor (unverified); repeat_share depends on pick order within seed since "
          "2021; stock names unverified (panel codes only); fin PIT pubDate<=t-1 same-day timing unverified; "
          "2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash and slippage beyond "
          "fixed cost unverified. Descriptive only, no filter, paper only, no orders.")
    print("DONE1250")

if __name__ == "__main__":
    main()
