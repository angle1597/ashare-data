#!/usr/bin/env python3
"""1260 eps-cold 2024-04-10 single-day 87 picks composition. Descriptive, trials=1, 0 new params, no filter.
Context: 1255 found raw>20 13 days 7 zero-pick, 267 picks from 6 days (day HHI 0.2072), 2024-04-10
alone 87 picks (0.3258 of gt20) norm=-0.7214, gross med -0.0719 win 0.0805. Question: what are those
87 pooled picks made of -- distinct codes, per-code seed replication, per-code norm contribution /
concentration, return distribution -- vs that day raw pool scale (raw=48 exec=47 maskA=80)?
Description only, no filter proposed. Frozen leg/anchors/definitions as 1255/1250 (981 engine,
maskA & PIT epsTTM>0, 8 slots hold10 lag1 close, gate t-1, 30 seeds, cost 0.5% focus).
Pooled 30 seeds overlap, not independent; per-seed medians shown. Paper only, offline, no orders.
"""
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
    """Verbatim copy of eng.run_cold plus selection-event recording (no behaviour change, as 1250/1245)."""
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
        print(f"MANIFEST1260 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1260 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} entry_days_t_in_[a,b)={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1260 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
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
    print(f"FIN1260 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1260 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    sd0 = int((mask_orig[sl].sum(1) > 0).sum()); sd1 = int((mask_eps[sl].sum(1) > 0).sum())
    print(f"POOL1260 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={sd0} signal_days_eps={sd1}")
    assert (n0, n1, sd0, sd1) == (8450, 5287, 1235, 1143), (n0, n1, sd0, sd1)

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1260 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1260 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1260 anchors epscold 2.3912/1.9868/1.3652 all match 4dp (1250/1245)")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1260 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    # ---- daily pool frame (as 1250/1245) ----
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
    print(f"ANCHOR1260 year=2024 entry_days={len(d24)} gate_open={len(g24)} gate_share={len(g24)/len(d24):.4f} "
          f"raw_sum={int(g24.n_raw.sum())} raw_mean={g24.n_raw.mean():.4f} expected1250/1245=8.1933 "
          f"raw_med={g24.n_raw.median():.1f} raw_p90={np.percentile(g24.n_raw,90):.1f} raw_max={int(g24.n_raw.max())} "
          f"le8_days={int((g24.n_raw<=8).sum())} le8_share={(g24.n_raw<=8).mean():.4f} "
          f"zero_days={int((g24.n_raw==0).sum())}")
    print("ASSERT1260 2024 pool anchors gate119/mean8.1933/med2.0/max64/le8_0.7815 match 1250/1245")

    # ---- 1260 focus: 13 raw>20 days picks composition vs raw<=8, per-trade ----
    gt20_days = g24[g24.n_raw > 20].sort_values('entry')
    le8_days = g24[g24.n_raw <= 8]
    assert len(gt20_days) == 13 and int(gt20_days.n_raw.sum()) == 615
    assert len(le8_days) == 93 and int(le8_days.n_raw.sum()) == 189
    print(f"FOCUS1260 gt20_days={len(gt20_days)} raw_sum={int(gt20_days.n_raw.sum())} "
          f"entry_range={gt20_days.entry.min()}..{gt20_days.entry.max()} "
          f"months={','.join(f'{m}:{c}' for m, c in gt20_days.entry_month.value_counts().sort_index().items())} "
          f"le8_days={len(le8_days)} le8_raw_sum={int(le8_days.n_raw.sum())} "
          f"note=1250 anchors gt20 pool share 0.6308 pick share 0.1024")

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
    print("ASSERT1260 instrumented run_cold_diag eq+trades identical to engine for all 30 seeds (cost=0.500%)")
    ev24 = [e for e in all_events if e['entry'][:4] == '2024']
    tot_ev, tot_pk = len(ev24), sum(e['n_pick'] for e in ev24)
    per_seed_pk = [sum(e['n_pick'] for e in ev24 if e['seed'] == sd) for sd in range(30)]
    print(f"EVENT2024_1260 pooled_events={tot_ev} pooled_picks={tot_pk} "
          f"picks_per_seed_med={np.median(per_seed_pk):.1f} note=pooled_overlap_not_independent")
    assert tot_ev == 1320 and tot_pk == 2607

    tr_rows = []
    for sd in range(30):
        for (ent, ex, i, r, entcap) in trades[sd]:
            if p.days[ent][:4] != '2024': continue
            contrib = entcap * (r - 0.005)
            tr_rows.append(dict(seed=sd, ent_idx=ent, ex_idx=ex, hold_idx=ex - ent,
                                entry=p.days[ent], exit=p.days[ex], code=p.syms[i],
                                n_raw=raw_by_t[ent], bin=raw_bin(raw_by_t[ent]),
                                month=p.days[ent][:7], gross_r=r, entcap=entcap,
                                contrib=contrib, norm=contrib / eqs[sd][ent - a]))
    tdf = pd.DataFrame(tr_rows)
    # repeat flag per trade: same code picked earlier in seed (from events order)
    rep_map = {}
    for e in all_events:
        for i, rf in zip(e['picks'], e['repeat_flags']):
            rep_map[(e['seed'], e['t'], p.syms[i])] = rf
    tdf['repeat'] = [rep_map.get((r.seed, r.ent_idx, r.code), False) for r in tdf.itertuples()]
    print(f"TRADE2024_1260 pooled_closed_trades_entry2024={len(tdf)} "
          f"per_seed_med={tdf.groupby('seed').size().median():.1f} "
          f"gross_mean={tdf.gross_r.mean():.4f} gross_med={tdf.gross_r.median():.4f} "
          f"win_share_gross_gt_cost={(tdf.gross_r>0.005).mean():.4f} "
          f"norm_sum_pooled={tdf.norm.sum():.4f} note=pooled_overlap_not_independent "
          f"contrib_not_exact_identity_unverified")

    groups = {'gt20': tdf[tdf.n_raw > 20], 'le8': tdf[tdf.n_raw <= 8],
              'mid9_20': tdf[(tdf.n_raw > 8) & (tdf.n_raw <= 20)]}
    assert len(groups['gt20']) == 267 and len(groups['le8']) == 1920
    assert abs(groups['gt20'].norm.sum() - (-0.4234)) < 5e-5
    assert abs(groups['le8'].norm.sum() - 2.6271) < 5e-5
    print("ASSERT1260 gt20 trades=267 norm_sum=-0.4234 le8 trades=1920 norm_sum=2.6271 match 1250")

    def q(v, ps=(10, 25, 50, 75, 90)):
        v = np.asarray(v, float)
        return '/'.join(f"{np.percentile(v, x):.4f}" for x in ps)

    # ---- 1260 focus: single entry day 2024-04-10, 87 pooled picks ----
    DAY = '2024-04-10'
    drow = daily[daily.entry == DAY].iloc[0]
    ev = [e for e in ev24 if e['entry'] == DAY]
    g = tdf[tdf.entry == DAY].copy()
    assert int(drow.n_raw) == 48 and int(drow.n_exec) == 47 and int(drow.n_maskA) == 80
    assert len(ev) == 30 and sum(e['n_pick'] for e in ev) == 87 and len(g) == 87
    assert abs(g.norm.sum() - (-0.7214)) < 5e-5, g.norm.sum()
    assert abs(len(g) / 267 - 0.3258) < 5e-5
    print(f"DAY1260 entry={DAY} signal={drow.signal} gate_open={bool(drow.gate_open)} "
          f"n_raw={int(drow.n_raw)} n_exec={int(drow.n_exec)} n_maskA={int(drow.n_maskA)} "
          f"raw_share_of_maskA={int(drow.n_raw)/int(drow.n_maskA):.4f} "
          f"exec_share_of_raw={int(drow.n_exec)/int(drow.n_raw):.4f} "
          f"events={len(ev)}/30seeds picks={len(g)} pick_share_of_gt20_267={len(g)/267:.4f} "
          f"pick_share_of_2024_2607={len(g)/2607:.4f} norm_sum={g.norm.sum():.4f} "
          f"norm_share_of_gt20_abs={abs(g.norm.sum())/abs(groups['gt20'].norm.sum()):.4f} "
          f"note=1255 anchors raw48/exec47/maskA80/picks87/norm-0.7214")
    print("ASSERT1260 day anchors raw48 exec47 maskA80 events30 picks87 norm-0.7214 share0.3258 match 1255")

    # pool / candidate-list scale that day
    cl_union = set()
    cl_cnt = Counter(); pick_cnt = Counter()
    for e in ev:
        cl_union.update(p.syms[i] for i in e['cl'])
        for i in e['cl']: cl_cnt[p.syms[i]] += 1
        for i in e['picks']: pick_cnt[p.syms[i]] += 1
    exec_codes = {p.syms[i] for i in np.where(mask_eps[drow.t - 1] & p.traded[drow.t] & ~p.luS[drow.t])[0]}
    raw_codes = {p.syms[i] for i in np.where(mask_eps[drow.t - 1])[0]}
    free_dist = Counter(e['n_free'] for e in ev)
    cl_sizes = [e['n_cl'] for e in ev]
    print(f"DAYPOOL1260 raw_codes={len(raw_codes)} exec_codes={len(exec_codes)} cl_union_codes={len(cl_union)} "
          f"cl_size_mean={np.mean(cl_sizes):.4f} cl_size_med={np.median(cl_sizes):.1f} "
          f"cl_size_min={min(cl_sizes)} cl_size_max={max(cl_sizes)} "
          f"free_slots_mean={np.mean([e['n_free'] for e in ev]):.4f} "
          f"free_dist={','.join(f'{k}:{free_dist[k]}' for k in sorted(free_dist))} "
          f"binding_events={int(sum(e['binding'] for e in ev))}/30 "
          f"picked_distinct={len(pick_cnt)} picked_share_of_raw={len(pick_cnt)/len(raw_codes):.4f} "
          f"picked_share_of_exec={len(pick_cnt)/len(exec_codes):.4f} "
          f"picked_share_of_cl_union={len(pick_cnt)/len(cl_union):.4f} "
          f"never_picked_cl={len(cl_union)-len(pick_cnt)} "
          f"picks_per_raw_code_pooled={len(g)/len(raw_codes):.4f} "
          f"expected_picks_if_uniform_cl_mean={np.mean([e['n_pick']/e['n_cl'] for e in ev]):.4f}_per_cl_code_per_seed")
    # candidate availability across seeds (held-exclusion makes cl seed-dependent)
    avail = np.array([cl_cnt[c] for c in cl_union], float)
    print(f"CLAVAIL1260 cl_union={len(cl_union)} seeds_in_cl_mean={avail.mean():.4f} "
          f"seeds_in_cl_med={np.median(avail):.1f} seeds_in_cl_min={int(avail.min())} "
          f"seeds_in_cl_max={int(avail.max())} codes_in_cl_all30={int((avail==30).sum())} "
          f"codes_in_cl_lt30={int((avail<30).sum())} "
          f"exec_not_in_any_cl={len(exec_codes-cl_union)} raw_not_exec={len(raw_codes-exec_codes)}")

    # distinct codes + seed replication (one entry day: picks per code = seeds replicating it)
    cc = conc(pick_cnt)
    repl = np.array(sorted(pick_cnt.values(), reverse=True), float)
    repl_dist = Counter(int(x) for x in repl)
    print(f"REPL1260 picks=87 distinct_codes={cc['distinct']} uniq_share_of_pooled={cc['distinct']/87:.4f} "
          f"pick_HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} max_code={cc['max_code']} "
          f"max_repl={int(repl.max())} max_share={cc['max_share']:.4f} top5_share={cc['top5_share']:.4f} "
          f"repl_mean={repl.mean():.4f} repl_med={np.median(repl):.1f} repl_min={int(repl.min())} "
          f"repl_dist={','.join(f'{k}seeds:{repl_dist[k]}codes' for k in sorted(repl_dist))} "
          f"codes_repl1={repl_dist.get(1,0)} share_repl1={repl_dist.get(1,0)/cc['distinct']:.4f} "
          f"picks_in_repl1_codes={repl_dist.get(1,0)} share={repl_dist.get(1,0)/87:.4f} "
          f"codes_repl_ge5={int((repl>=5).sum())} picks_in_repl_ge5={int(repl[repl>=5].sum())} "
          f"share_ge5={repl[repl>=5].sum()/87:.4f} repeat_share={g['repeat'].mean():.4f} "
          f"repeat_picks={int(g['repeat'].sum())}")
    # replication vs availability: pick rate conditional on being in cl
    cond = {c: pick_cnt.get(c, 0) / cl_cnt[c] for c in cl_union}
    cond_pick = np.array([cond[c] for c in pick_cnt], float)
    print(f"COND1260 picked_codes_cond_pick_rate_mean={cond_pick.mean():.4f} "
          f"med={np.median(cond_pick):.4f} min={cond_pick.min():.4f} max={cond_pick.max():.4f} "
          f"never_picked_codes={int(sum(1 for c in cl_union if pick_cnt.get(c,0)==0))} "
          f"note=cond=seeds_picked/seeds_in_cl descriptive only")

    # 87-trade return / norm distribution
    print(f"DIST1260 gross_mean={g.gross_r.mean():.4f} gross_q10/25/50/75/90={q(g.gross_r)} "
          f"gross_min={g.gross_r.min():.4f} gross_max={g.gross_r.max():.4f} "
          f"share_gt0={(g.gross_r>0).mean():.4f} share_gt_cost={(g.gross_r>0.005).mean():.4f} "
          f"win_picks={int((g.gross_r>0.005).sum())}/87 "
          f"share_gt5pct={(g.gross_r>0.05).mean():.4f} share_gt10pct={(g.gross_r>0.10).mean():.4f} "
          f"share_lt_neg5pct={(g.gross_r<-0.05).mean():.4f} share_lt_neg10pct={(g.gross_r<-0.10).mean():.4f} "
          f"capw_gross={(g.entcap*g.gross_r).sum()/g.entcap.sum():.4f} "
          f"entcap_mean={g.entcap.mean():.4f} entcap_med={g.entcap.median():.4f} "
          f"entcap_min={g.entcap.min():.4f} entcap_max={g.entcap.max():.4f} "
          f"hold_idx_mean={g.hold_idx.mean():.4f} hold_idx_med={g.hold_idx.median():.1f} "
          f"hold_idx_max={int(g.hold_idx.max())} "
          f"exit_dist={','.join(f'{k}:{v}' for k,v in sorted(Counter(g.exit).items()))}")
    print(f"NORM1260 norm_sum={g.norm.sum():.4f} norm_mean={g.norm.mean():.4f} "
          f"norm_q10/25/50/75/90={q(g.norm)} norm_min={g.norm.min():.4f} norm_max={g.norm.max():.4f} "
          f"norm_pos_sum={g.loc[g.norm>0,'norm'].sum():.4f} norm_neg_sum={g.loc[g.norm<0,'norm'].sum():.4f} "
          f"norm_pos_trades={int((g.norm>0).sum())} norm_neg_trades={int((g.norm<0).sum())}")
    pos = np.sort(g.loc[g.norm > 0, 'norm'].values)[::-1]
    neg = np.sort(g.loc[g.norm < 0, 'norm'].values)
    def cum_share(arr, ks):
        tot = arr.sum()
        return '/'.join(f"{arr[:k].sum()/tot:.4f}" if tot and k <= len(arr) else 'nan' for k in ks)
    def n_to(arr, frac):
        tot = arr.sum(); c = np.cumsum(arr)
        return int(np.searchsorted(c, frac * tot) + 1) if tot else 0
    print(f"CONC1260 top1/3/5/10_pos_trade_share_of_norm_pos={cum_share(pos,(1,3,5,10))} "
          f"bottom1/3/5/10/20_neg_trade_share_of_abs_norm_neg={cum_share(-neg,(1,3,5,10,20))} "
          f"trades_to_50pct_pos={n_to(pos,0.5)} of {len(pos)} "
          f"trades_to_50pct_absneg={n_to(-neg,0.5)} of {len(neg)}")

    # distinct-code (deduplicated) return distribution: one row per code, gross_mean
    by = g.groupby('code').agg(n=('norm', 'size'), norm_sum=('norm', 'sum'),
                               gross_mean=('gross_r', 'mean'), gross_min=('gross_r', 'min'),
                               gross_max=('gross_r', 'max'),
                               win=('gross_r', lambda s: (s > 0.005).mean()),
                               entcap_mean=('entcap', 'mean'),
                               exits=('exit', 'nunique')).reset_index()
    by['abs_norm'] = by.norm_sum.abs()
    by['pick_share'] = by.n / 87
    by['abs_share'] = by.abs_norm / by.abs_norm.sum()
    by['cl_seeds'] = [cl_cnt[c] for c in by.code]
    by['cond'] = [cond[c] for c in by.code]
    print(f"DEDUP1260 distinct={len(by)} gross_mean_of_code_means={by.gross_mean.mean():.4f} "
          f"gross_med_of_code_means={by.gross_mean.median():.4f} "
          f"code_gross_q10/25/50/75/90={q(by.gross_mean)} "
          f"codes_gross_gt_cost={int((by.gross_mean>0.005).sum())}/{len(by)} "
          f"share={float((by.gross_mean>0.005).mean()):.4f} "
          f"codes_gross_lt_neg10pct={int((by.gross_mean<-0.10).sum())} "
          f"share_lt_neg10={float((by.gross_mean<-0.10).mean()):.4f} "
          f"codes_multi_exit={int((by.exits>1).sum())} "
          f"note=dedup gross uses per-code mean over its seed copies (exit may differ by seed)")
    abs_sh = by.abs_norm / by.abs_norm.sum()
    hhi_abs = float((abs_sh ** 2).sum())
    pos_by = by[by.norm_sum > 0].sort_values('norm_sum', ascending=False)
    neg_by = by[by.norm_sum < 0].sort_values('norm_sum')
    print(f"CODECONC1260 codes={len(by)} codes_norm_pos={len(pos_by)} codes_norm_neg={len(neg_by)} "
          f"code_norm_pos_sum={pos_by.norm_sum.sum():.4f} code_norm_neg_sum={neg_by.norm_sum.sum():.4f} "
          f"absnorm_HHI={hhi_abs:.4f} absnorm_effN={1/hhi_abs:.1f} "
          f"top1/3/5/10_code_share_of_absnorm="
          f"{'/'.join(f'{by.nlargest(k,'abs_norm').abs_norm.sum()/by.abs_norm.sum():.4f}' for k in (1,3,5,10))} "
          f"top1/3/5_pos_code_share_of_code_pos="
          f"{'/'.join(f'{pos_by.head(k).norm_sum.sum()/pos_by.norm_sum.sum():.4f}' if len(pos_by)>=k else 'nan' for k in (1,3,5))} "
          f"bottom1/3/5/10_neg_code_share_of_abs_code_neg="
          f"{'/'.join(f'{neg_by.head(k).norm_sum.sum()/neg_by.norm_sum.sum():.4f}' for k in (1,3,5,10))} "
          f"codes_to_50pct_absnorm={n_to(np.sort(by.abs_norm.values)[::-1],0.5)} of {len(by)}")
    # all 39 codes, sorted by norm_sum descending (full composition, no truncation)
    by_sorted = by.sort_values('norm_sum', ascending=False).reset_index(drop=True)
    cum_abs = np.cumsum(by_sorted.abs_norm.values) / by.abs_norm.sum()
    for rank, r in enumerate(by_sorted.itertuples(), 1):
        print(f"CODE1260 rank_norm={rank} code={r.code} repl_seeds={int(r.n)} pick_share={r.pick_share:.4f} "
              f"cl_seeds={int(r.cl_seeds)} cond_pick_rate={r.cond:.4f} "
              f"norm_sum={r.norm_sum:.4f} abs_share={r.abs_share:.4f} "
              f"gross_mean={r.gross_mean:.4f} gross_min={r.gross_min:.4f} gross_max={r.gross_max:.4f} "
              f"win={r.win:.4f} entcap_mean={r.entcap_mean:.4f} exits={int(r.exits)}")
    # never-picked candidate codes (in cl union, zero picks): their would-be gross is NOT computed
    never = sorted(c for c in cl_union if pick_cnt.get(c, 0) == 0)
    print(f"NEVER1260 never_picked_cl_codes={len(never)} codes={','.join(never) if never else 'none'} "
          f"note=would-be return not computed (no counterfactual, descriptive only)")

    # per-seed composition that day
    seed_rows = []
    for sd in range(30):
        gs = g[g.seed == sd]; es = [e for e in ev if e['seed'] == sd][0]
        seed_rows.append(dict(seed=sd, n=len(gs), free=es['n_free'], cl=es['n_cl'],
                              norm=gs.norm.sum(), gross_mean=gs.gross_r.mean(),
                              win=int((gs.gross_r > 0.005).sum()),
                              codes=','.join(sorted(gs.code))))
    sdf = pd.DataFrame(seed_rows)
    print(f"SEED1260 picks_per_seed_mean={sdf.n.mean():.4f} med={sdf.n.median():.1f} "
          f"min={int(sdf.n.min())} max={int(sdf.n.max())} "
          f"picks_dist={','.join(f'{k}:{v}seeds' for k,v in sorted(Counter(sdf.n).items()))} "
          f"seed_norm_mean={sdf.norm.mean():.4f} seed_norm_med={sdf.norm.median():.4f} "
          f"seed_norm_p10={pct(sdf.norm,10):.4f} seed_norm_p90={pct(sdf.norm,90):.4f} "
          f"seed_norm_min={sdf.norm.min():.4f} seed_norm_max={sdf.norm.max():.4f} "
          f"seeds_norm_pos={int((sdf.norm>0).sum())}/30 "
          f"seed_gross_mean_med={sdf.gross_mean.median():.4f} "
          f"seed_gross_mean_min={sdf.gross_mean.min():.4f} seed_gross_mean_max={sdf.gross_mean.max():.4f} "
          f"seeds_with_any_win={int((sdf.win>0).sum())}/30 total_win_picks={int(sdf.win.sum())}")
    for r in sdf.itertuples():
        print(f"SEEDROW1260 seed={int(r.seed)} picks={int(r.n)} free={int(r.free)} cl={int(r.cl)} "
              f"norm={r.norm:.4f} gross_mean={r.gross_mean:.4f} win_picks={int(r.win)} codes={r.codes}")
    # overlap between seeds' pick sets that day
    sets = [set(sdf.codes.iloc[i].split(',')) for i in range(30)]
    jac = []
    for i in range(30):
        for j in range(i + 1, 30):
            jac.append(len(sets[i] & sets[j]) / len(sets[i] | sets[j]))
    inter = [len(sets[i] & sets[j]) for i in range(30) for j in range(i + 1, 30)]
    print(f"SEEDOVERLAP1260 pairs={len(jac)} jaccard_mean={np.mean(jac):.4f} jaccard_med={np.median(jac):.4f} "
          f"shared_codes_mean={np.mean(inter):.4f} shared_med={np.median(inter):.1f} "
          f"shared_max={int(max(inter))} note=pairwise seed pick-set overlap that day")

    by_sorted.to_csv(os.path.join(here, "codes_20240410.csv"), index=False, float_format="%.6f")
    sdf.to_csv(os.path.join(here, "seeds_20240410.csv"), index=False, float_format="%.6f")
    print(f"CSV1260 wrote codes_20240410.csv rows={len(by_sorted)} seeds_20240410.csv rows={len(sdf)} "
          f"(local only, not pushed)")
    print("TRIALS1260 trials=1; descriptive 2024-04-10 single-day 87-pick composition only, "
          "0 new parameters, 0 search, no rule/filter/weight change; day selected post hoc as largest "
          "pick day in 1255 gt20 set (selection noted, not inference); eps filter frozen 1132, "
          "engine 981 via 1255/1250, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1260 single day, single 2024 cluster, confounded with calendar/slot state (free slots "
          "mean 2.9 that day vs 1.0 on most gt20 pick days, 1255); pooled 30 seeds overlap and are not "
          "independent, distinct codes=39 not 87 independent bets; contrib/norm sums are not an exact "
          "identity for the 2024 factor (unverified); repeat_share depends on pick order within seed "
          "since 2021; stock names unverified (panel codes only); fin PIT pubDate<=t-1 same-day timing "
          "unverified; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash and "
          "slippage beyond fixed cost unverified; never-picked candidates would-be return not computed. "
          "Descriptive only, no filter, paper only, no orders.")
    print("DONE1260")

if __name__ == "__main__":
    main()
