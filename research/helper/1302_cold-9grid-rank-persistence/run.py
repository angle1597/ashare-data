#!/usr/bin/env python3
"""1302 rank persistence of 9-grid gross means under yearly relative terciles, descriptive only.

Same caliber/anchors as 1297: within each entry year's pooled 30-seed selected
sample, cap terciles x amt20 terciles -> 9 cells x 6 years, gross mean per
cell-year. New descriptive layer only: adjacent-year Spearman/Kendall of the
9-cell gross ranking (5 pairs), best cell (ex-post rank1) next-year rank/gross/
excess vs next-year all-cell gross, top3 overlap and top3->next performance,
rank-transition counts (top3/mid3/bottom3), pooled 45 cell-transitions
rank_t vs rank_t+1, and a label-permutation null (shuffle cell labels within
each year independently, 20000 draws, seed 1302) for mean adjacent Spearman and
best->next mean rank. Frozen cold pool v2 = 62 maskA, engine 981, panel 942 ext,
30 seeds; anchors asserted vs 1297 (0.5% terminal median 1.9978, focal yearly
share/gross, pooled 20583). trials=5 adjacent pairs + 5 best->next + top3/
transition summaries (same 54 cell-years) + 1297 54 + historical ~15000;
0 search, NO double filter, NO parameter selection. Paper only."""
import os, sys, hashlib, warnings, itertools
warnings.filterwarnings('ignore')
try:
    import pyarrow  # noqa
except ImportError:
    if os.path.isdir('/tmp/pylibs'):
        sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
import importlib.util

ENG = os.path.expanduser('~/workspace/helper981/run.py')
spec = importlib.util.spec_from_file_location('eng981', ENG)
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
Panel, run_cold, mdd, stats, weekly_log = eng.Panel, eng.run_cold, eng.mdd, eng.stats, eng.weekly_log
COSTS = [0.0025, 0.005, 0.01]
CAPLAB = ['small', 'mid', 'large']; AMTLAB = ['low', 'mid', 'high']

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def spearman(x, y):
    rx = pd.Series(x).rank().values; ry = pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0, 1])

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    cache, bsfile = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in (cache, bsfile, fin_path):
        print(f"MANIFEST1302 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1302 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1302 cold=maskA_no_eps 8slots hold10 lag1close gate_t-1 random30seeds; rel9grid=yearly_terciles_within_entryyear_pooled30seed_selected cap(<=p33_small,<=p67_mid,else_large)xamt20(<=p33_low,(p33,p67]_mid,else_high) 1297_1291yy_caliber; rank_persistence=adjacent5_spearman_kendall+best_to_next_rank_gross_excess+top3_overlap_next+rank_transitions45+permutation_null20000_seed1302; descriptive_only_no_double_filter_no_param_selection; trials=5adjacent+5bestnext+top3_transition_same54cellyears+1297prev54+hist~15000")

    fin = pd.read_parquet(fin_path)
    fin['totalShare'] = pd.to_numeric(fin['totalShare'], errors='coerce')
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    days_arr = np.array(p.days)
    TS = np.full((p.T, p.N), np.nan); matched = 0
    for code, g in fin.groupby('code'):
        sym = str(code).replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values.astype(str), days_arr, side='right') - 1
        vals = g['totalShare'].values.astype(float)
        TS[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    CAP = p.Cf * TS
    print(f"PIT1302 fin_rows={len(fin)} fin_codes_matched={matched}/{fin['code'].nunique()} panel_without_fin={p.N-matched} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy()
    amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20 / 20

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def seg_yr(eqs):
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = [float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
        yrs = [float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)]
        return seg, yrs
    def wk_t(eqs):
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
        return float(np.median(ts)), float(np.median(te))
    seg_e, yrs_e = seg_yr(ew[None, :])
    print(f"EW1302 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs_e))
          + f" seg21-23={seg_e[0]:.4f} seg24-26={seg_e[1]:.4f}")
    store = {}
    for cost in COSTS:
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs); store[cost] = eqs
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
        med_curve = np.median(eqs, axis=0); r = med_curve[1:] / med_curve[:-1] - 1
        rolls = [float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)])) for y0 in range(2021, 2025)]
        print(f"LEG1302 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
              + f" weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} "
              + " ".join(f"roll{y0}-{y0+1}={v:.4f}" for y0, v in zip(range(2021, 2025), rolls)))
    med05 = float(np.median(store[0.005][:, -1]))
    assert abs(med05 - 1.9978) < 5e-5, med05
    eqs = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    eqs = np.array(eqs); seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
    print(f"CTRL1302 random_cold cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f}")

    rows = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        for (en, x, i, gr, ec) in tr:
            rows.append(dict(seed=sd, en=en, i=i, gross=gr, entcap=ec,
                             cap=CAP[en-1, i], amt=amt20[en-1, i], yr=int(p.days[en][:4])))
    T = pd.DataFrame(rows); T['net'] = T['gross'] - 0.005
    assert len(T) == 20583 and np.isfinite(T['cap']).all() and np.isfinite(T['amt']).all()
    print(f"TRADES1302 pooled30seeds n={len(T)} per_seed_med={T.groupby('seed').size().median():.1f} gross_mean={T['gross'].mean():.4f} win_net={float((T['net']>0).mean()):.4f} entry_year_seed_med=" + " ".join(f"{y}={T[T.yr==y].groupby('seed').size().median():.1f}" for y in range(2021, 2027)))
    print(f"ANCHOR1302 term_med={med05:.4f} expect1297=1.9978")

    # yearly relative terciles -> 9 cells
    T['cg'] = -1; T['ag'] = -1
    for y in range(2021, 2027):
        m = T.yr.values == y; dy = T[m]
        cap_y = np.nanpercentile(dy['cap'], [100/3, 200/3]); amt_y = np.quantile(dy['amt'], [1/3, 2/3])
        cg = np.where(dy['cap'].values <= cap_y[0], 0, np.where(dy['cap'].values <= cap_y[1], 1, 2))
        ag = np.where(dy['amt'].values <= amt_y[0], 0, np.where(dy['amt'].values <= amt_y[1], 1, 2))
        T.loc[m, 'cg'] = cg; T.loc[m, 'ag'] = ag
        print(f"CUTS1302 {y} cap_yi_p33={cap_y[0]/1e8:.4f} p67={cap_y[1]/1e8:.4f} amt_wan_p33={amt_y[0]/100:.1f} p67={amt_y[1]/100:.1f} "
              f"cap_marg={'/'.join(f'{float((cg==k).mean()):.4f}' for k in range(3))} amt_marg={'/'.join(f'{float((ag==k).mean()):.4f}' for k in range(3))}")

    share = {}; gross = {}; win = {}; nseed = {}
    for y in range(2021, 2027):
        dy = T[T.yr == y]
        for c in range(3):
            for a_ in range(3):
                d = dy[(dy.cg == c) & (dy.ag == a_)]
                key = (c, a_)
                share.setdefault(key, {})[y] = len(d)/len(dy)
                gross.setdefault(key, {})[y] = float(d['gross'].mean()) if len(d) else float('nan')
                win.setdefault(key, {})[y] = float((d['net'] > 0).mean()) if len(d) else float('nan')
                nseed.setdefault(key, {})[y] = len(d)/30
                print(f"CELL1302 {y} cap={CAPLAB[c]} amt={AMTLAB[a_]} share={len(d)/len(dy):.4f} n_seed_avg={len(d)/30:.1f} gross_mean={d['gross'].mean():.4f} win_net={float((d['net']>0).mean()):.4f}")
        # best / focal rank that year
        cells = [(gross[(c, a_)][y], c, a_) for c in range(3) for a_ in range(3)]
        cells_sorted = sorted(cells, reverse=True)
        focal_rank = [i for i, (_, c, a_) in enumerate(cells_sorted) if (c, a_) == (0, 1)][0] + 1
        bg, bc, ba = cells_sorted[0]; wg, wc, wa = cells_sorted[-1]
        print(f"BEST1302 {y} best=cap_{CAPLAB[bc]}xamt_{AMTLAB[ba]} gross={bg:.4f} share={share[(bc,ba)][y]:.4f} n_seed_avg={nseed[(bc,ba)][y]:.1f} "
              f"worst=cap_{CAPLAB[wc]}xamt_{AMTLAB[wa]} gross={wg:.4f} spread_best_worst={bg-wg:.4f} "
              f"focal_smallxmid_rank={focal_rank}/9 focal_gross={gross[(0,1)][y]:.4f} focal_share={share[(0,1)][y]:.4f} year_gross_all={dy['gross'].mean():.4f} n_pos_cells={sum(1 for g,_,_ in cells if g>0)}/9")

    # anchor yy focal vs 1291
    exp_sh = {2021:0.1102,2022:0.1070,2023:0.0791,2024:0.1181,2025:0.0978,2026:0.1042}
    exp_gr = {2021:-0.0082,2022:0.0210,2023:0.0124,2024:0.0771,2025:0.0208,2026:0.0068}
    for y in range(2021, 2027):
        assert abs(share[(0,1)][y] - exp_sh[y]) < 5e-5, (y, share[(0,1)][y])
        assert abs(gross[(0,1)][y] - exp_gr[y]) < 5e-5, (y, gross[(0,1)][y])
    print("ASSERT1302 focal_smallxmid yearly share/gross match1297_yy 0.1102/-0.0082 0.1070/0.0210 0.0791/0.0124 0.1181/0.0771 0.0978/0.0208 0.1042/0.0068")

    # stability per cell + pooled
    for c in range(3):
        for a_ in range(3):
            sh = np.array([share[(c,a_)][y] for y in range(2021,2027)])
            gr = np.array([gross[(c,a_)][y] for y in range(2021,2027)])
            d = T[(T.cg == c) & (T.ag == a_)]
            print(f"STAB1302 cap={CAPLAB[c]} amt={AMTLAB[a_]} share_mean={sh.mean():.4f} share_min={sh.min():.4f} share_max={sh.max():.4f} share_range={sh.max()-sh.min():.4f} share_sd={sh.std(ddof=1):.4f} share_CV={sh.std(ddof=1)/sh.mean():.4f} "
                  f"gross_years={'/'.join(f'{v:.4f}' for v in gr)} gross_pos_years={int((gr>0).sum())}/6 gross_neg_years={int((gr<0).sum())}/6 gross_range={gr.max()-gr.min():.4f} gross_sd={gr.std(ddof=1):.4f} gross_mean_years={gr.mean():.4f} "
                  f"pooled_share={len(d)/len(T):.4f} pooled_n={len(d)} pooled_gross={d['gross'].mean():.4f} pooled_win={float((d['net']>0).mean()):.4f}")
    sh_all = np.array([[share[(c,a_)][y] for y in range(2021,2027)] for c in range(3) for a_ in range(3)])
    gr_all = np.array([[gross[(c,a_)][y] for y in range(2021,2027)] for c in range(3) for a_ in range(3)])
    cvs = sh_all.std(axis=1, ddof=1)/sh_all.mean(axis=1)
    print(f"SUM1302 share_range_med={np.median(sh_all.max(axis=1)-sh_all.min(axis=1)):.4f} share_range_max={float((sh_all.max(axis=1)-sh_all.min(axis=1)).max()):.4f} share_CV_med={np.median(cvs):.4f} share_CV_max={cvs.max():.4f} "
          f"cells_gross_pos6of6={int(((gr_all>0).sum(axis=1)==6).sum())}/9 cells_gross_pos5plus={int(((gr_all>0).sum(axis=1)>=5).sum())}/9 cells_gross_neg_majority={int(((gr_all<0).sum(axis=1)>=4).sum())}/9 "
          f"gross_range_med={np.median(gr_all.max(axis=1)-gr_all.min(axis=1)):.4f} gross_range_max={float((gr_all.max(axis=1)-gr_all.min(axis=1)).max()):.4f}")
    # best-cell drift summary + rank correlations
    best_seq = []
    for y in range(2021, 2027):
        cells = sorted([(gross[(c,a_)][y], c, a_) for c in range(3) for a_ in range(3)], reverse=True)
        best_seq.append(f"{y}:cap_{CAPLAB[cells[0][1]]}xamt_{AMTLAB[cells[0][2]]}")
    print(f"BESTSEQ1302 {' '.join(best_seq)} distinct_best_cells={len(set(s.split(':')[1] for s in best_seq))}/6years focal_best_years={sum(1 for s in best_seq if s.endswith('cap_smallxamt_mid'))}/6")
    rhos = []
    for y0, y1 in itertools.combinations(range(2021,2027), 2):
        v0 = [gross[(c,a_)][y0] for c in range(3) for a_ in range(3)]
        v1 = [gross[(c,a_)][y1] for c in range(3) for a_ in range(3)]
        r = spearman(v0, v1); rhos.append(r)
        print(f"RHO1302 gross_rank_spearman {y0}vs{y1} rho={r:.4f}")
    rhos = np.array(rhos)
    adj = np.array([spearman([gross[(c,a_)][y] for c in range(3) for a_ in range(3)],
                              [gross[(c,a_)][y+1] for c in range(3) for a_ in range(3)]) for y in range(2021,2026)])
    print(f"RHOSUM1302 pairs15 rho_mean={rhos.mean():.4f} rho_med={np.median(rhos):.4f} rho_min={rhos.min():.4f} rho_max={rhos.max():.4f} rho_pos_pairs={int((rhos>0).sum())}/15 adjacent5_rho_mean={adj.mean():.4f} adjacent_rhos={'/'.join(f'{v:.4f}' for v in adj)}")
    # share rank correlation too (composition stability beyond gross)
    rhos_sh = np.array([spearman([share[(c,a_)][y0] for c in range(3) for a_ in range(3)],
                                  [share[(c,a_)][y1] for c in range(3) for a_ in range(3)])
                        for y0, y1 in itertools.combinations(range(2021,2027), 2)])
    print(f"RHOSHARE1302 pairs15 rho_mean={rhos_sh.mean():.4f} rho_med={np.median(rhos_sh):.4f} rho_min={rhos_sh.min():.4f} rho_max={rhos_sh.max():.4f} rho_pos_pairs={int((rhos_sh>0).sum())}/15")

    # ---- 1302 rank persistence layer (descriptive only) ----
    cells9 = [(c, a_) for c in range(3) for a_ in range(3)]
    def cellname(k): return f"cap_{CAPLAB[k[0]]}xamt_{AMTLAB[k[1]]}"
    G = {y: np.array([gross[k][y] for k in cells9]) for y in range(2021, 2027)}
    # rank 1 = highest gross
    RK = {y: pd.Series(G[y]).rank(ascending=False).values for y in range(2021, 2027)}
    for i, k in enumerate(cells9):
        print(f"RANKSEQ1302 {cellname(k)} ranks2021-2026={'/'.join(f'{RK[y][i]:.0f}' for y in range(2021,2027))} mean_rank={np.mean([RK[y][i] for y in range(2021,2027)]):.4f} gross2021-2026={'/'.join(f'{G[y][i]:.4f}' for y in range(2021,2027))}")
    def kendall(x, y):
        n = len(x); conc = disc = 0
        for i in range(n):
            for j in range(i+1, n):
                sgn = np.sign(x[i]-x[j]) * np.sign(y[i]-y[j])
                if sgn > 0: conc += 1
                elif sgn < 0: disc += 1
        return (conc-disc)/(n*(n-1)/2), conc, disc
    adj_rho, adj_tau, overlaps, best_next_rank, best_next_excess, best_next_gross = [], [], [], [], [], []
    top3_next_gross, rest_next_gross, top3_next_rank = [], [], []
    trans = np.zeros((3, 3), dtype=int)  # band t (top/mid/bottom) -> band t+1
    for y in range(2021, 2026):
        rho = spearman(G[y], G[y+1]); tau, conc, disc = kendall(G[y], G[y+1])
        adj_rho.append(rho); adj_tau.append(tau)
        top_t = set(np.argsort(-G[y])[:3]); top_n = set(np.argsort(-G[y+1])[:3])
        ov = len(top_t & top_n); overlaps.append(ov)
        bi = int(np.argmax(G[y])); wi = int(np.argmin(G[y]))
        all_next = float(T[T.yr == y+1]['gross'].mean())
        best_next_rank.append(RK[y+1][bi]); best_next_gross.append(G[y+1][bi])
        best_next_excess.append(G[y+1][bi] - all_next)
        t3g = float(np.mean([G[y+1][i] for i in top_t])); rg = float(np.mean([G[y+1][i] for i in range(9) if i not in top_t]))
        top3_next_gross.append(t3g); rest_next_gross.append(rg)
        top3_next_rank.append(float(np.mean([RK[y+1][i] for i in top_t])))
        for i in range(9):
            trans[int((RK[y][i]-1)//3), int((RK[y+1][i]-1)//3)] += 1
        print(f"ADJ1302 {y}->{y+1} spearman={rho:.4f} kendall_tau={tau:.4f} conc={conc} disc={disc} top3_overlap={ov}/3 "
              f"best={cellname(cells9[bi])} best_gross={G[y][bi]:.4f} best_next_rank={RK[y+1][bi]:.0f}/9 best_next_gross={G[y+1][bi]:.4f} next_year_all_gross={all_next:.4f} best_next_excess={G[y+1][bi]-all_next:.4f} "
              f"worst={cellname(cells9[wi])} worst_next_rank={RK[y+1][wi]:.0f}/9 worst_next_gross={G[y+1][wi]:.4f} "
              f"top3_next_gross_mean={t3g:.4f} rest6_next_gross_mean={rg:.4f} top3_minus_rest_next={t3g-rg:.4f} top3_next_mean_rank={top3_next_rank[-1]:.4f}")
    adj_rho = np.array(adj_rho); adj_tau = np.array(adj_tau)
    print(f"ADJSUM1302 pairs5 spearman_mean={adj_rho.mean():.4f} spearman_med={np.median(adj_rho):.4f} spearman_min={adj_rho.min():.4f} spearman_max={adj_rho.max():.4f} spearman_pos={int((adj_rho>0).sum())}/5 "
          f"kendall_mean={adj_tau.mean():.4f} kendall_med={np.median(adj_tau):.4f} top3_overlap_mean={np.mean(overlaps):.4f} top3_overlap_total={int(np.sum(overlaps))}/15 random_expect_overlap_per_pair=1.0000")
    print(f"BESTNEXT1302 transitions5 best_next_ranks={'/'.join(f'{v:.0f}' for v in best_next_rank)} best_next_rank_mean={np.mean(best_next_rank):.4f} best_next_rank_med={np.median(best_next_rank):.4f} random_expect_rank=5.0000 "
          f"best_stays_top3={int(sum(1 for v in best_next_rank if v<=3))}/5 best_stays_rank1={int(sum(1 for v in best_next_rank if v==1))}/5 "
          f"best_next_gross_mean={np.mean(best_next_gross):.4f} best_next_excess_mean={np.mean(best_next_excess):.4f} best_next_excess_med={np.median(best_next_excess):.4f} best_next_excess_pos={int(sum(1 for v in best_next_excess if v>0))}/5")
    print(f"TOP3NEXT1302 pairs5 top3_next_gross_mean_of_pairs={np.mean(top3_next_gross):.4f} rest6_next_gross_mean_of_pairs={np.mean(rest_next_gross):.4f} top3_minus_rest_mean={np.mean(np.array(top3_next_gross)-np.array(rest_next_gross)):.4f} "
          f"top3_minus_rest_pos_pairs={int(sum(1 for d in np.array(top3_next_gross)-np.array(rest_next_gross) if d>0))}/5 top3_next_mean_rank_of_pairs={np.mean(top3_next_rank):.4f} random_expect_mean_rank=5.0000")
    print(f"TRANS1302 band_top3_mid3_bottom3 rows_t_cols_tplus1 counts45 top->{'/' .join(str(int(v)) for v in trans[0])} mid->{'/' .join(str(int(v)) for v in trans[1])} bottom->{'/' .join(str(int(v)) for v in trans[2])} "
          f"top3_stay_top3={int(trans[0,0])}/15 top3_to_bottom3={int(trans[0,2])}/15 bottom3_to_top3={int(trans[2,0])}/15 bottom3_stay_bottom3={int(trans[2,2])}/15 random_expect_each_cell=5.0000")
    rt = np.concatenate([RK[y] for y in range(2021, 2026)]); rn = np.concatenate([RK[y+1] for y in range(2021, 2026)])
    gt = np.concatenate([G[y] for y in range(2021, 2026)]); gn = np.concatenate([G[y+1] for y in range(2021, 2026)])
    print(f"POOLTRANS1302 cell_transitions=45 rank_t_vs_rank_next_pearson={np.corrcoef(rt, rn)[0,1]:.4f} gross_t_vs_gross_next_pearson={np.corrcoef(gt, gn)[0,1]:.4f} gross_t_vs_gross_next_spearman={spearman(gt, gn):.4f} mean_abs_rank_change={np.mean(np.abs(rn-rt)):.4f} random_expect_mean_abs_rank_change=2.9630 rank_unchanged={int((rn==rt).sum())}/45")
    # permutation null: shuffle cell labels within each year independently
    rng = np.random.default_rng(1302); B = 20000
    null_rho_mean = np.empty(B); null_best_rank = np.empty(B); null_overlap = np.empty(B)
    base_ranks = {y: RK[y].copy() for y in range(2021, 2027)}
    for bb in range(B):
        perm_rk = {y: rng.permutation(base_ranks[y]) for y in range(2021, 2027)}
        # spearman between years from ranks: pearson of rank vectors (rank1=best both years)
        rhos_b = [np.corrcoef(perm_rk[y], perm_rk[y+1])[0, 1] for y in range(2021, 2026)]
        null_rho_mean[bb] = np.mean(rhos_b)
        # best cell in year y = cell with perm rank1; its next rank
        null_best_rank[bb] = np.mean([perm_rk[y+1][int(np.argmin(perm_rk[y]))] for y in range(2021, 2026)])
        null_overlap[bb] = np.mean([len(set(np.where(perm_rk[y] <= 3)[0]) & set(np.where(perm_rk[y+1] <= 3)[0])) for y in range(2021, 2026)])
    print(f"PERM1302 draws={B} seed=1302 null_adj_spearman_mean_mean={null_rho_mean.mean():.4f} null_sd={null_rho_mean.std(ddof=1):.4f} null_p90={np.percentile(null_rho_mean,90):.4f} null_p95={np.percentile(null_rho_mean,95):.4f} "
          f"obs_adj_spearman_mean={adj_rho.mean():.4f} perm_p_one_sided_ge_obs={float((null_rho_mean>=adj_rho.mean()).mean()):.4f} "
          f"null_best_next_rank_mean={null_best_rank.mean():.4f} obs_best_next_rank_mean={np.mean(best_next_rank):.4f} perm_p_best_rank_le_obs={float((null_best_rank<=np.mean(best_next_rank)).mean()):.4f} "
          f"null_top3_overlap_mean={null_overlap.mean():.4f} obs_top3_overlap_mean={np.mean(overlaps):.4f} perm_p_overlap_ge_obs={float((null_overlap>=np.mean(overlaps)).mean()):.4f}")
    print("NOTE1302 yearly terciles lock marginals at ~1/3 each by construction, share stability partly mechanical (joint share still free via cap-amt correlation); each year is a different stock set, relative labels != fixed basket; best-cell per year is ex-post max of 9 thin cells (n_seed_avg printed), multiple comparison uncorrected; pooled 30-seed duplicates + overlapping 10d holds not independent; PIT cap pubDate intraday/restatement unverified, Cf dividend adjustment unverified, amt20 close-vs-VWAP unverified; 2026 incomplete to 12-11, 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified; hist ~15000. Rank persistence descriptive only: adjacent pairs share years (dependent), best/top3 are ex-post selections, permutation null shuffles labels within year only and does not model thin-cell sampling noise or year effects (unverified decomposition); no double filter, no parameter selection, no rule change. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1302 trials=5 adjacent pairs + 5 best->next + top3/transition summaries on same 54 cell-years + 1297 54 cell-years/9 pooled + 1287 9 cells + 1291 4 share definitions + historical ~15000 param sets; permutation 20000 draws is a null simulation, not a parameter search; 0 new parameters, 0 search, no filter/rule/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")
    print("DONE1302")

if __name__ == '__main__':
    main()
