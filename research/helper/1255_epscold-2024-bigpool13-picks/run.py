#!/usr/bin/env python3
"""1255 eps-cold 2024 raw>20 13-day picks composition vs raw<=8 per-trade. Descriptive, trials=1, 0 new params, no filter.
Context: 1250 found 2024 gate-open raw pool mean=8.1933 over 119 days; raw>20 days=13 (pool share
0.6308) but only 267/2607 pooled picks (0.1024, 8-slot truncation), norm sum -0.4234 vs raw<=8
1920 picks norm sum 2.6271. Question: what are those 267 picks made of -- per-day, per-code
contribution/concentration -- and how do they compare trade-by-trade with the raw<=8 group?
Description only, no filter proposed. Frozen leg, anchors, definitions as 1250 (981 engine,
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
        print(f"MANIFEST1255 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1255 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} entry_days_t_in_[a,b)={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1255 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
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
    print(f"FIN1255 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1255 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    sd0 = int((mask_orig[sl].sum(1) > 0).sum()); sd1 = int((mask_eps[sl].sum(1) > 0).sum())
    print(f"POOL1255 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={sd0} signal_days_eps={sd1}")
    assert (n0, n1, sd0, sd1) == (8450, 5287, 1235, 1143), (n0, n1, sd0, sd1)

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1255 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1255 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1255 anchors epscold 2.3912/1.9868/1.3652 all match 4dp (1250/1245)")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1255 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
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
    print(f"ANCHOR1255 year=2024 entry_days={len(d24)} gate_open={len(g24)} gate_share={len(g24)/len(d24):.4f} "
          f"raw_sum={int(g24.n_raw.sum())} raw_mean={g24.n_raw.mean():.4f} expected1250/1245=8.1933 "
          f"raw_med={g24.n_raw.median():.1f} raw_p90={np.percentile(g24.n_raw,90):.1f} raw_max={int(g24.n_raw.max())} "
          f"le8_days={int((g24.n_raw<=8).sum())} le8_share={(g24.n_raw<=8).mean():.4f} "
          f"zero_days={int((g24.n_raw==0).sum())}")
    print("ASSERT1255 2024 pool anchors gate119/mean8.1933/med2.0/max64/le8_0.7815 match 1250/1245")

    # ---- 1255 focus: 13 raw>20 days picks composition vs raw<=8, per-trade ----
    gt20_days = g24[g24.n_raw > 20].sort_values('entry')
    le8_days = g24[g24.n_raw <= 8]
    assert len(gt20_days) == 13 and int(gt20_days.n_raw.sum()) == 615
    assert len(le8_days) == 93 and int(le8_days.n_raw.sum()) == 189
    print(f"FOCUS1255 gt20_days={len(gt20_days)} raw_sum={int(gt20_days.n_raw.sum())} "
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
    print("ASSERT1255 instrumented run_cold_diag eq+trades identical to engine for all 30 seeds (cost=0.500%)")
    ev24 = [e for e in all_events if e['entry'][:4] == '2024']
    tot_ev, tot_pk = len(ev24), sum(e['n_pick'] for e in ev24)
    per_seed_pk = [sum(e['n_pick'] for e in ev24 if e['seed'] == sd) for sd in range(30)]
    print(f"EVENT2024_1255 pooled_events={tot_ev} pooled_picks={tot_pk} "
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
    print(f"TRADE2024_1255 pooled_closed_trades_entry2024={len(tdf)} "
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
    print("ASSERT1255 gt20 trades=267 norm_sum=-0.4234 le8 trades=1920 norm_sum=2.6271 match 1250")

    def q(v, ps=(10, 25, 50, 75, 90)):
        v = np.asarray(v, float)
        return '/'.join(f"{np.percentile(v, x):.4f}" for x in ps)

    # per-trade distribution comparison gt20 vs le8 (mid shown for completeness)
    for lab, g in groups.items():
        ev_g = [e for e in ev24 if (e['n_raw'] > 20 if lab == 'gt20' else
                e['n_raw'] <= 8 if lab == 'le8' else 8 < e['n_raw'] <= 20)]
        cnt = Counter()
        for e in ev_g:
            for i in e['picks']: cnt[p.syms[i]] += 1
        cc = conc(cnt)
        uniq = g.groupby(['entry', 'code']).size()
        seed_n = [len(g[g.seed == sd]) for sd in range(30)]
        seed_norm = [g[g.seed == sd].norm.sum() for sd in range(30)]
        seed_gross_mean = [g[g.seed == sd].gross_r.mean() if len(g[g.seed == sd]) else np.nan
                           for sd in range(30)]
        print(f"GROUP1255 group={lab} events={len(ev_g)} picks={sum(e['n_pick'] for e in ev_g)} "
              f"pick_share={len(g)/len(tdf):.4f} trades={len(g)} trades_per_seed_med={np.median(seed_n):.1f} "
              f"trades_per_seed_min={min(seed_n)} trades_per_seed_max={max(seed_n)} "
              f"distinct_codes={cc['distinct']} pick_HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} "
              f"max_code={cc['max_code']} max_share={cc['max_share']:.4f} top5_share={cc['top5_share']:.4f} "
              f"repeat_share={g['repeat'].mean():.4f} "
              f"uniq_entry_code={len(uniq)} seeds_per_uniq_mean={uniq.mean():.4f} "
              f"seeds_per_uniq_med={uniq.median():.1f} seeds_per_uniq_max={int(uniq.max())} "
              f"uniq_share_of_pooled={len(uniq)/len(g):.4f}")
        print(f"DIST1255 group={lab} gross_mean={g.gross_r.mean():.4f} gross_q10/25/50/75/90={q(g.gross_r)} "
              f"gross_min={g.gross_r.min():.4f} gross_max={g.gross_r.max():.4f} "
              f"share_gt0={(g.gross_r>0).mean():.4f} share_gt_cost={(g.gross_r>0.005).mean():.4f} "
              f"share_gt5pct={(g.gross_r>0.05).mean():.4f} share_gt10pct={(g.gross_r>0.10).mean():.4f} "
              f"share_lt_neg5pct={(g.gross_r<-0.05).mean():.4f} share_lt_neg10pct={(g.gross_r<-0.10).mean():.4f} "
              f"capw_gross={(g.entcap*g.gross_r).sum()/g.entcap.sum():.4f} "
              f"entcap_mean={g.entcap.mean():.4f} entcap_med={g.entcap.median():.4f} "
              f"hold_idx_mean={g.hold_idx.mean():.4f} hold_idx_med={g.hold_idx.median():.1f} "
              f"hold_idx_max={int(g.hold_idx.max())}")
        print(f"NORM1255 group={lab} norm_sum={g.norm.sum():.4f} norm_mean={g.norm.mean():.4f} "
              f"norm_q10/25/50/75/90={q(g.norm)} norm_min={g.norm.min():.4f} norm_max={g.norm.max():.4f} "
              f"norm_pos_sum={g.loc[g.norm>0,'norm'].sum():.4f} norm_neg_sum={g.loc[g.norm<0,'norm'].sum():.4f} "
              f"norm_pos_trades={int((g.norm>0).sum())} norm_neg_trades={int((g.norm<0).sum())} "
              f"seed_norm_med={med(seed_norm):.4f} seed_norm_p10={pct(seed_norm,10):.4f} "
              f"seed_norm_p90={pct(seed_norm,90):.4f} seeds_norm_pos={int(sum(1 for x in seed_norm if x>0))}/30 "
              f"seed_gross_mean_med={med(seed_gross_mean):.4f}")
        # contribution concentration across individual trades
        pos = np.sort(g.loc[g.norm > 0, 'norm'].values)[::-1]
        neg = np.sort(g.loc[g.norm < 0, 'norm'].values)  # most negative first
        def cum_share(arr, ks):
            tot = arr.sum()
            return '/'.join(f"{arr[:k].sum()/tot:.4f}" if tot else 'nan' for k in ks)
        def n_to(arr, frac):
            tot = arr.sum(); c = np.cumsum(arr)
            return int(np.searchsorted(c, frac * tot) + 1) if tot else 0
        print(f"CONC1255 group={lab} top1/5/10/20_pos_trade_share_of_norm_pos={cum_share(pos,(1,5,10,20))} "
              f"bottom1/5/10/20_neg_trade_share_of_abs_norm_neg={cum_share(-neg,(1,5,10,20))} "
              f"trades_to_50pct_pos={n_to(pos,0.5)} of {len(pos)} "
              f"trades_to_50pct_absneg={n_to(-neg,0.5)} of {len(neg)}")
        # per-code contribution concentration
        by = g.groupby('code').agg(n=('norm', 'size'), norm_sum=('norm', 'sum'),
                                   gross_mean=('gross_r', 'mean'),
                                   win=('gross_r', lambda s: (s > 0.005).mean()),
                                   entries=('entry', 'nunique')).reset_index()
        by['abs_norm'] = by.norm_sum.abs()
        abs_sh = by.abs_norm / by.abs_norm.sum()
        hhi_abs = float((abs_sh ** 2).sum())
        pos_by = by[by.norm_sum > 0].sort_values('norm_sum', ascending=False)
        neg_by = by[by.norm_sum < 0].sort_values('norm_sum')
        print(f"CODECONC1255 group={lab} codes={len(by)} codes_norm_pos={len(pos_by)} "
              f"codes_norm_neg={len(neg_by)} absnorm_HHI={hhi_abs:.4f} absnorm_effN={1/hhi_abs:.1f} "
              f"top1/5/10_code_share_of_absnorm="
              f"{'/'.join(f'{by.nlargest(k,'abs_norm').abs_norm.sum()/by.abs_norm.sum():.4f}' for k in (1,5,10))} "
              f"top5_pos_code_share_of_code_pos={pos_by.head(5).norm_sum.sum()/pos_by.norm_sum.sum():.4f} "
              f"bottom5_neg_code_share_of_abs_code_neg={neg_by.head(5).norm_sum.sum()/neg_by.norm_sum.sum():.4f} "
              f"codes_picked_once={int((by.n==1).sum())} share_once={(by.n==1).mean():.4f} "
              f"picks_per_code_mean={by.n.mean():.4f} picks_per_code_med={by.n.median():.1f} "
              f"picks_per_code_max={int(by.n.max())}")
        for tag, sub in [('topN', by.sort_values(['n', 'norm_sum'], ascending=False).head(10)),
                         ('topNorm', pos_by.head(10)), ('botNorm', neg_by.head(10))]:
            for r in sub.itertuples():
                print(f"CODE1255 group={lab} tag={tag} code={r.code} n={int(r.n)} "
                      f"pick_share={r.n/len(g):.4f} entries={int(r.entries)} "
                      f"norm_sum={r.norm_sum:.4f} gross_mean={r.gross_mean:.4f} win={r.win:.4f}")

    # overlap of picked codes gt20 vs le8
    s_gt, s_le = set(groups['gt20'].code), set(groups['le8'].code)
    print(f"OVERLAP1255 gt20_codes={len(s_gt)} le8_codes={len(s_le)} intersect={len(s_gt & s_le)} "
          f"gt20_only={len(s_gt - s_le)} gt20_only_share={len(s_gt-s_le)/len(s_gt):.4f} "
          f"jaccard={len(s_gt & s_le)/len(s_gt | s_le):.4f} "
          f"gt20_picks_in_intersect_codes={int(groups['gt20'].code.isin(s_gt & s_le).sum())} "
          f"share={groups['gt20'].code.isin(s_gt & s_le).mean():.4f} "
          f"le8_picks_in_intersect_codes={int(groups['le8'].code.isin(s_gt & s_le).sum())} "
          f"share={groups['le8'].code.isin(s_gt & s_le).mean():.4f}")

    # ---- the 13 days, one by one ----
    day_rows = []
    for r in gt20_days.itertuples():
        ev_d = [e for e in ev24 if e['entry'] == r.entry]
        g = groups['gt20'][groups['gt20'].entry == r.entry]
        cnt = Counter()
        for e in ev_d:
            for i in e['picks']: cnt[p.syms[i]] += 1
        cc = conc(cnt)
        seed_norm = [g[g.seed == sd].norm.sum() for sd in range(30)]
        row = dict(entry=r.entry, signal=r.signal, n_raw=int(r.n_raw), n_exec=int(r.n_exec),
                   n_maskA=int(r.n_maskA), events=len(ev_d), seeds_with_event=len({e['seed'] for e in ev_d}),
                   picks=sum(e['n_pick'] for e in ev_d),
                   picks_per_event=(sum(e['n_pick'] for e in ev_d) / len(ev_d)) if ev_d else np.nan,
                   cl_mean=np.mean([e['n_cl'] for e in ev_d]) if ev_d else np.nan,
                   free_mean=np.mean([e['n_free'] for e in ev_d]) if ev_d else np.nan,
                   distinct=cc['distinct'], hhi=cc['hhi'], max_code=cc['max_code'],
                   max_share=cc['max_share'], top5_share=cc['top5_share'],
                   trades=len(g), gross_mean=g.gross_r.mean() if len(g) else np.nan,
                   gross_med=g.gross_r.median() if len(g) else np.nan,
                   win=(g.gross_r > 0.005).mean() if len(g) else np.nan,
                   norm_sum=g.norm.sum(), norm_pos=g.loc[g.norm > 0, 'norm'].sum(),
                   norm_neg=g.loc[g.norm < 0, 'norm'].sum(),
                   seed_norm_med=med(seed_norm),
                   seeds_norm_pos=int(sum(1 for x in seed_norm if x > 0)),
                   repeat_share=g['repeat'].mean() if len(g) else np.nan)
        day_rows.append(row)
        print(f"DAY13_1255 entry={row['entry']} signal={row['signal']} n_raw={row['n_raw']} "
              f"n_exec={row['n_exec']} n_maskA={row['n_maskA']} events={row['events']}/30seeds "
              f"picks={row['picks']} pick_share_of_gt20={row['picks']/267:.4f} "
              f"picks_per_event={row['picks_per_event']:.4f} cl_mean={row['cl_mean']:.4f} "
              f"free_mean={row['free_mean']:.4f} distinct={row['distinct']} HHI={row['hhi']:.4f} "
              f"max_code={row['max_code']} max_share={row['max_share']:.4f} top5_share={row['top5_share']:.4f} "
              f"gross_mean={row['gross_mean']:.4f} gross_med={row['gross_med']:.4f} win={row['win']:.4f} "
              f"norm_sum={row['norm_sum']:.4f} norm_pos={row['norm_pos']:.4f} norm_neg={row['norm_neg']:.4f} "
              f"seed_norm_med={row['seed_norm_med']:.4f} seeds_norm_pos={row['seeds_norm_pos']}/30 "
              f"repeat_share={row['repeat_share']:.4f}")
    ddf = pd.DataFrame(day_rows)
    assert int(ddf.picks.sum()) == 267 and int(ddf.events.sum()) == 180
    pk_sh = ddf.picks / ddf.picks.sum()
    print(f"DAYCONC1255 days={len(ddf)} events_total={int(ddf.events.sum())} picks_total={int(ddf.picks.sum())} "
          f"picks_per_day_mean={ddf.picks.mean():.4f} picks_per_day_med={ddf.picks.median():.1f} "
          f"picks_per_day_min={int(ddf.picks.min())} picks_per_day_max={int(ddf.picks.max())} "
          f"day_pick_HHI={float((pk_sh**2).sum()):.4f} day_pick_effN={1/float((pk_sh**2).sum()):.1f} "
          f"top3_day_pick_share={pk_sh.nlargest(3).sum():.4f} "
          f"days_norm_pos={int((ddf.norm_sum>0).sum())} days_norm_neg={int((ddf.norm_sum<0).sum())} "
          f"best_day={ddf.loc[ddf.norm_sum.idxmax(),'entry']} best_day_norm={ddf.norm_sum.max():.4f} "
          f"worst_day={ddf.loc[ddf.norm_sum.idxmin(),'entry']} worst_day_norm={ddf.norm_sum.min():.4f} "
          f"top_pos_day_share_of_day_pos={ddf.loc[ddf.norm_sum>0,'norm_sum'].max()/ddf.loc[ddf.norm_sum>0,'norm_sum'].sum():.4f} "
          f"worst_day_share_of_abs_day_neg={ddf.norm_sum.min()/ddf.loc[ddf.norm_sum<0,'norm_sum'].sum():.4f} "
          f"corr_raw_picks={ddf.n_raw.corr(ddf.picks):.4f} corr_raw_norm={ddf.n_raw.corr(ddf.norm_sum):.4f} "
          f"note=13day_corr_descriptive_only_not_inference")
    # le8 day-level counterpart (93 days, only days with events/picks count in pick HHI)
    le_ev = [e for e in ev24 if e['n_raw'] <= 8]
    le_day_picks = Counter()
    for e in le_ev: le_day_picks[e['entry']] += e['n_pick']
    le_sh = np.array(list(le_day_picks.values()), float); le_sh = le_sh / le_sh.sum()
    le_day_norm = groups['le8'].groupby('entry').norm.sum()
    print(f"DAYCONC_LE8_1255 gate_days=93 days_with_picks={len(le_day_picks)} "
          f"picks_total={int(sum(le_day_picks.values()))} "
          f"picks_per_pickday_mean={np.mean(list(le_day_picks.values())):.4f} "
          f"picks_per_pickday_med={np.median(list(le_day_picks.values())):.1f} "
          f"day_pick_HHI={float((le_sh**2).sum()):.4f} day_pick_effN={1/float((le_sh**2).sum()):.1f} "
          f"top3_day_pick_share={np.sort(le_sh)[::-1][:3].sum():.4f} "
          f"days_norm_pos={int((le_day_norm>0).sum())} days_norm_neg={int((le_day_norm<0).sum())} "
          f"best_day={le_day_norm.idxmax()} best_day_norm={le_day_norm.max():.4f} "
          f"worst_day={le_day_norm.idxmin()} worst_day_norm={le_day_norm.min():.4f}")

    ddf.to_csv(os.path.join(here, "day13_gt20.csv"), index=False, float_format="%.6f")
    for lab, g in groups.items():
        by = g.groupby('code').agg(n=('norm', 'size'), norm_sum=('norm', 'sum'),
                                   gross_mean=('gross_r', 'mean'),
                                   entries=('entry', 'nunique')).reset_index()
        by.sort_values('norm_sum', ascending=False).to_csv(
            os.path.join(here, f"codes_{lab}.csv"), index=False, float_format="%.6f")
    print(f"CSV1255 wrote day13_gt20.csv rows={len(ddf)} codes_gt20.csv codes_le8.csv codes_mid9_20.csv "
          f"(local only, not pushed)")
    print("TRIALS1255 trials=1; descriptive 2024 raw>20 13-day picks composition vs raw<=8 per-trade only, "
          "0 new parameters, 0 search, no rule/filter/weight change; gt20/le8 split reused from 1250/1245 "
          "presentation only; eps filter frozen 1132, engine 981 via 1250, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1255 gt20 13 days are a single 2024 cluster (2024-03/04 plus 2024-08-14), confounded with "
          "calendar and slot state (free slots scarce on big-pool days, 1250); pooled 30 seeds overlap and "
          "are not independent, per-seed medians shown; uniq entry-code counts show cross-seed duplication; "
          "contrib/norm sums are not an exact identity for the 2024 factor (unverified); repeat_share "
          "depends on pick order within seed since 2021; stock names unverified (panel codes only); "
          "fin PIT pubDate<=t-1 same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN "
          "unverified; delisted final-crash and slippage beyond fixed cost unverified. "
          "Descriptive only, no filter, paper only, no orders.")
    print("DONE1255")

if __name__ == "__main__":
    main()
