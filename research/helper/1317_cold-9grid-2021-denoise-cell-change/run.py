#!/usr/bin/env python3
"""1317 attribution of the sole 1312 cell change (2021 smallxhigh -> largexmid): counts / noise-variance shares / shrinkage composition, descriptive only, 0 new parameters, no double filter. Built on 1312 denoised-best next-year rank vs raw caliber (descriptive only), built on 1307 thin-cell noise decomposition of the low 1302 rank correlation, descriptive only.

Same caliber/anchors as 1302/1297: yearly relative cap x amt20 terciles within each
entry year's pooled 30-seed selected sample -> 9 cells x 6 years = 54 cell-years,
gross mean per cell-year; adjacent-year Spearman mean asserted 0.2133.
New descriptive layer only: per cell-year trade counts (pooled / per-seed /
unique entry-stock / entry-date-cluster effective n), within-cell gross sd and
standard errors; trade-count-weighted two-way (year + cell) variance decomposition
of cell-year means into expected sampling-noise SS vs persistent cell (alpha)
signal vs residual year-to-year drift signal, with exact expected-noise SS under
diag(se^2) via the weighted projection residual operator. Primary n_eff = unique
(entry,stock) trades with entry-date-cluster SE; sensitivities: unique-iid,
pooled-iid (duplicates as independent, optimistic), per-seed-iid (single-run,
pessimistic), equal-weight. Attenuation accounting: reliability=signal/observed,
rho_model=alpha/observed, shortfall 1-rho split into noise vs drift shares;
calibrated normal simulation (20000, seed 1307) of adjacent Spearman under
full / no-noise / no-drift / noise-only components. Frozen cold pool v2 = 62
maskA, engine 981, panel 942 ext, 30 seeds. trials = same 54 cell-years under
5 n_eff/weight variants + 1302 5 adjacent pairs + 1297 54 + historical ~15000;
simulation is not a search; 0 new parameters, NO double filter, NO selection.
Paper only."""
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
        print(f"MANIFEST1307 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1307 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1307 cold=maskA_no_eps 8slots hold10 lag1close gate_t-1 random30seeds; rel9grid=yearly_terciles_within_entryyear_pooled30seed_selected cap(<=p33_small,<=p67_mid,else_large)xamt20(<=p33_low,(p33,p67]_mid,else_high) 1302_1297_caliber; noise_decomp=54cellyears trade_count_weighted_twoway_year_plus_cell expected_noise_SS_vs_alpha_signal_vs_drift_signal primary_n_eff=unique_entry_stock_entrydate_clusterSE sensitivities=unique_iid/pooled_iid/per_seed_iid/equal_weight attenuation_reliability_rho_model_shortfall_shares calibrated_sim20000_seed1307; descriptive_only_no_double_filter_no_param_selection; trials=54cellyears_x5variants+1302_5adjacent+1297prev54+hist~15000")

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
    print(f"PIT1307 fin_rows={len(fin)} fin_codes_matched={matched}/{fin['code'].nunique()} panel_without_fin={p.N-matched} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")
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
    print(f"EW1307 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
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
        print(f"LEG1307 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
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
    print(f"CTRL1307 random_cold cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f}")

    rows = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        for (en, x, i, gr, ec) in tr:
            rows.append(dict(seed=sd, en=en, i=i, gross=gr, entcap=ec,
                             cap=CAP[en-1, i], amt=amt20[en-1, i], yr=int(p.days[en][:4])))
    T = pd.DataFrame(rows); T['net'] = T['gross'] - 0.005
    assert len(T) == 20583 and np.isfinite(T['cap']).all() and np.isfinite(T['amt']).all()
    print(f"TRADES1307 pooled30seeds n={len(T)} per_seed_med={T.groupby('seed').size().median():.1f} gross_mean={T['gross'].mean():.4f} win_net={float((T['net']>0).mean()):.4f} entry_year_seed_med=" + " ".join(f"{y}={T[T.yr==y].groupby('seed').size().median():.1f}" for y in range(2021, 2027)))
    print(f"ANCHOR1307 term_med={med05:.4f} expect1297=1.9978")

    # yearly relative terciles -> 9 cells
    T['cg'] = -1; T['ag'] = -1
    for y in range(2021, 2027):
        m = T.yr.values == y; dy = T[m]
        cap_y = np.nanpercentile(dy['cap'], [100/3, 200/3]); amt_y = np.quantile(dy['amt'], [1/3, 2/3])
        cg = np.where(dy['cap'].values <= cap_y[0], 0, np.where(dy['cap'].values <= cap_y[1], 1, 2))
        ag = np.where(dy['amt'].values <= amt_y[0], 0, np.where(dy['amt'].values <= amt_y[1], 1, 2))
        T.loc[m, 'cg'] = cg; T.loc[m, 'ag'] = ag
        print(f"CUTS1307 {y} cap_yi_p33={cap_y[0]/1e8:.4f} p67={cap_y[1]/1e8:.4f} amt_wan_p33={amt_y[0]/100:.1f} p67={amt_y[1]/100:.1f} "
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
                print(f"CELL1307 {y} cap={CAPLAB[c]} amt={AMTLAB[a_]} share={len(d)/len(dy):.4f} n_seed_avg={len(d)/30:.1f} gross_mean={d['gross'].mean():.4f} win_net={float((d['net']>0).mean()):.4f}")
        # best / focal rank that year
        cells = [(gross[(c, a_)][y], c, a_) for c in range(3) for a_ in range(3)]
        cells_sorted = sorted(cells, reverse=True)
        focal_rank = [i for i, (_, c, a_) in enumerate(cells_sorted) if (c, a_) == (0, 1)][0] + 1
        bg, bc, ba = cells_sorted[0]; wg, wc, wa = cells_sorted[-1]
        print(f"BEST1307 {y} best=cap_{CAPLAB[bc]}xamt_{AMTLAB[ba]} gross={bg:.4f} share={share[(bc,ba)][y]:.4f} n_seed_avg={nseed[(bc,ba)][y]:.1f} "
              f"worst=cap_{CAPLAB[wc]}xamt_{AMTLAB[wa]} gross={wg:.4f} spread_best_worst={bg-wg:.4f} "
              f"focal_smallxmid_rank={focal_rank}/9 focal_gross={gross[(0,1)][y]:.4f} focal_share={share[(0,1)][y]:.4f} year_gross_all={dy['gross'].mean():.4f} n_pos_cells={sum(1 for g,_,_ in cells if g>0)}/9")

    # anchor yy focal vs 1291
    exp_sh = {2021:0.1102,2022:0.1070,2023:0.0791,2024:0.1181,2025:0.0978,2026:0.1042}
    exp_gr = {2021:-0.0082,2022:0.0210,2023:0.0124,2024:0.0771,2025:0.0208,2026:0.0068}
    for y in range(2021, 2027):
        assert abs(share[(0,1)][y] - exp_sh[y]) < 5e-5, (y, share[(0,1)][y])
        assert abs(gross[(0,1)][y] - exp_gr[y]) < 5e-5, (y, gross[(0,1)][y])
    print("ASSERT1307 focal_smallxmid yearly share/gross match1297_yy 0.1102/-0.0082 0.1070/0.0210 0.0791/0.0124 0.1181/0.0771 0.0978/0.0208 0.1042/0.0068")

    # stability per cell + pooled
    for c in range(3):
        for a_ in range(3):
            sh = np.array([share[(c,a_)][y] for y in range(2021,2027)])
            gr = np.array([gross[(c,a_)][y] for y in range(2021,2027)])
            d = T[(T.cg == c) & (T.ag == a_)]
            print(f"STAB1307 cap={CAPLAB[c]} amt={AMTLAB[a_]} share_mean={sh.mean():.4f} share_min={sh.min():.4f} share_max={sh.max():.4f} share_range={sh.max()-sh.min():.4f} share_sd={sh.std(ddof=1):.4f} share_CV={sh.std(ddof=1)/sh.mean():.4f} "
                  f"gross_years={'/'.join(f'{v:.4f}' for v in gr)} gross_pos_years={int((gr>0).sum())}/6 gross_neg_years={int((gr<0).sum())}/6 gross_range={gr.max()-gr.min():.4f} gross_sd={gr.std(ddof=1):.4f} gross_mean_years={gr.mean():.4f} "
                  f"pooled_share={len(d)/len(T):.4f} pooled_n={len(d)} pooled_gross={d['gross'].mean():.4f} pooled_win={float((d['net']>0).mean()):.4f}")
    sh_all = np.array([[share[(c,a_)][y] for y in range(2021,2027)] for c in range(3) for a_ in range(3)])
    gr_all = np.array([[gross[(c,a_)][y] for y in range(2021,2027)] for c in range(3) for a_ in range(3)])
    cvs = sh_all.std(axis=1, ddof=1)/sh_all.mean(axis=1)
    print(f"SUM1307 share_range_med={np.median(sh_all.max(axis=1)-sh_all.min(axis=1)):.4f} share_range_max={float((sh_all.max(axis=1)-sh_all.min(axis=1)).max()):.4f} share_CV_med={np.median(cvs):.4f} share_CV_max={cvs.max():.4f} "
          f"cells_gross_pos6of6={int(((gr_all>0).sum(axis=1)==6).sum())}/9 cells_gross_pos5plus={int(((gr_all>0).sum(axis=1)>=5).sum())}/9 cells_gross_neg_majority={int(((gr_all<0).sum(axis=1)>=4).sum())}/9 "
          f"gross_range_med={np.median(gr_all.max(axis=1)-gr_all.min(axis=1)):.4f} gross_range_max={float((gr_all.max(axis=1)-gr_all.min(axis=1)).max()):.4f}")
    # best-cell drift summary + rank correlations
    best_seq = []
    for y in range(2021, 2027):
        cells = sorted([(gross[(c,a_)][y], c, a_) for c in range(3) for a_ in range(3)], reverse=True)
        best_seq.append(f"{y}:cap_{CAPLAB[cells[0][1]]}xamt_{AMTLAB[cells[0][2]]}")
    print(f"BESTSEQ1307 {' '.join(best_seq)} distinct_best_cells={len(set(s.split(':')[1] for s in best_seq))}/6years focal_best_years={sum(1 for s in best_seq if s.endswith('cap_smallxamt_mid'))}/6")
    rhos = []
    for y0, y1 in itertools.combinations(range(2021,2027), 2):
        v0 = [gross[(c,a_)][y0] for c in range(3) for a_ in range(3)]
        v1 = [gross[(c,a_)][y1] for c in range(3) for a_ in range(3)]
        r = spearman(v0, v1); rhos.append(r)
        print(f"RHO1307 gross_rank_spearman {y0}vs{y1} rho={r:.4f}")
    rhos = np.array(rhos)
    adj = np.array([spearman([gross[(c,a_)][y] for c in range(3) for a_ in range(3)],
                              [gross[(c,a_)][y+1] for c in range(3) for a_ in range(3)]) for y in range(2021,2026)])
    print(f"RHOSUM1307 pairs15 rho_mean={rhos.mean():.4f} rho_med={np.median(rhos):.4f} rho_min={rhos.min():.4f} rho_max={rhos.max():.4f} rho_pos_pairs={int((rhos>0).sum())}/15 adjacent5_rho_mean={adj.mean():.4f} adjacent_rhos={'/'.join(f'{v:.4f}' for v in adj)}")
    # share rank correlation too (composition stability beyond gross)
    rhos_sh = np.array([spearman([share[(c,a_)][y0] for c in range(3) for a_ in range(3)],
                                  [share[(c,a_)][y1] for c in range(3) for a_ in range(3)])
                        for y0, y1 in itertools.combinations(range(2021,2027), 2)])
    print(f"RHOSHARE1307 pairs15 rho_mean={rhos_sh.mean():.4f} rho_med={np.median(rhos_sh):.4f} rho_min={rhos_sh.min():.4f} rho_max={rhos_sh.max():.4f} rho_pos_pairs={int((rhos_sh>0).sum())}/15")

    # ---- 1302 rank persistence layer reproduced for anchor (descriptive only) ----
    cells9 = [(c, a_) for c in range(3) for a_ in range(3)]
    def cellname(k): return f"cap_{CAPLAB[k[0]]}xamt_{AMTLAB[k[1]]}"
    G = {y: np.array([gross[k][y] for k in cells9]) for y in range(2021, 2027)}
    # rank 1 = highest gross
    RK = {y: pd.Series(G[y]).rank(ascending=False).values for y in range(2021, 2027)}
    for i, k in enumerate(cells9):
        print(f"RANKSEQ1307 {cellname(k)} ranks2021-2026={'/'.join(f'{RK[y][i]:.0f}' for y in range(2021,2027))} mean_rank={np.mean([RK[y][i] for y in range(2021,2027)]):.4f} gross2021-2026={'/'.join(f'{G[y][i]:.4f}' for y in range(2021,2027))}")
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
        print(f"ADJ1307 {y}->{y+1} spearman={rho:.4f} kendall_tau={tau:.4f} conc={conc} disc={disc} top3_overlap={ov}/3 "
              f"best={cellname(cells9[bi])} best_gross={G[y][bi]:.4f} best_next_rank={RK[y+1][bi]:.0f}/9 best_next_gross={G[y+1][bi]:.4f} next_year_all_gross={all_next:.4f} best_next_excess={G[y+1][bi]-all_next:.4f} "
              f"worst={cellname(cells9[wi])} worst_next_rank={RK[y+1][wi]:.0f}/9 worst_next_gross={G[y+1][wi]:.4f} "
              f"top3_next_gross_mean={t3g:.4f} rest6_next_gross_mean={rg:.4f} top3_minus_rest_next={t3g-rg:.4f} top3_next_mean_rank={top3_next_rank[-1]:.4f}")
    adj_rho = np.array(adj_rho); adj_tau = np.array(adj_tau)
    print(f"ADJSUM1307 pairs5 spearman_mean={adj_rho.mean():.4f} spearman_med={np.median(adj_rho):.4f} spearman_min={adj_rho.min():.4f} spearman_max={adj_rho.max():.4f} spearman_pos={int((adj_rho>0).sum())}/5 "
          f"kendall_mean={adj_tau.mean():.4f} kendall_med={np.median(adj_tau):.4f} top3_overlap_mean={np.mean(overlaps):.4f} top3_overlap_total={int(np.sum(overlaps))}/15 random_expect_overlap_per_pair=1.0000")
    print(f"BESTNEXT1307 transitions5 best_next_ranks={'/'.join(f'{v:.0f}' for v in best_next_rank)} best_next_rank_mean={np.mean(best_next_rank):.4f} best_next_rank_med={np.median(best_next_rank):.4f} random_expect_rank=5.0000 "
          f"best_stays_top3={int(sum(1 for v in best_next_rank if v<=3))}/5 best_stays_rank1={int(sum(1 for v in best_next_rank if v==1))}/5 "
          f"best_next_gross_mean={np.mean(best_next_gross):.4f} best_next_excess_mean={np.mean(best_next_excess):.4f} best_next_excess_med={np.median(best_next_excess):.4f} best_next_excess_pos={int(sum(1 for v in best_next_excess if v>0))}/5")
    print(f"TOP3NEXT1307 pairs5 top3_next_gross_mean_of_pairs={np.mean(top3_next_gross):.4f} rest6_next_gross_mean_of_pairs={np.mean(rest_next_gross):.4f} top3_minus_rest_mean={np.mean(np.array(top3_next_gross)-np.array(rest_next_gross)):.4f} "
          f"top3_minus_rest_pos_pairs={int(sum(1 for d in np.array(top3_next_gross)-np.array(rest_next_gross) if d>0))}/5 top3_next_mean_rank_of_pairs={np.mean(top3_next_rank):.4f} random_expect_mean_rank=5.0000")
    print(f"TRANS1307 band_top3_mid3_bottom3 rows_t_cols_tplus1 counts45 top->{'/' .join(str(int(v)) for v in trans[0])} mid->{'/' .join(str(int(v)) for v in trans[1])} bottom->{'/' .join(str(int(v)) for v in trans[2])} "
          f"top3_stay_top3={int(trans[0,0])}/15 top3_to_bottom3={int(trans[0,2])}/15 bottom3_to_top3={int(trans[2,0])}/15 bottom3_stay_bottom3={int(trans[2,2])}/15 random_expect_each_cell=5.0000")
    rt = np.concatenate([RK[y] for y in range(2021, 2026)]); rn = np.concatenate([RK[y+1] for y in range(2021, 2026)])
    gt = np.concatenate([G[y] for y in range(2021, 2026)]); gn = np.concatenate([G[y+1] for y in range(2021, 2026)])
    print(f"POOLTRANS1307 cell_transitions=45 rank_t_vs_rank_next_pearson={np.corrcoef(rt, rn)[0,1]:.4f} gross_t_vs_gross_next_pearson={np.corrcoef(gt, gn)[0,1]:.4f} gross_t_vs_gross_next_spearman={spearman(gt, gn):.4f} mean_abs_rank_change={np.mean(np.abs(rn-rt)):.4f} random_expect_mean_abs_rank_change=2.9630 rank_unchanged={int((rn==rt).sum())}/45")
    # ---- 1307 thin-cell noise decomposition (descriptive only) ----
    assert abs(float(adj_rho.mean()) - 0.2133) < 5e-5, adj_rho.mean()
    years = list(range(2021, 2027))
    shp = (6, 9)
    n_pool = np.zeros(shp); n_uniq = np.zeros(shp); n_en = np.zeros(shp); n_stock = np.zeros(shp)
    sd_pool = np.zeros(shp); sd_uniq = np.zeros(shp); se_cl = np.zeros(shp); n_eff_cl = np.zeros(shp)
    se_mc = np.zeros(shp); sd_seedmean = np.zeros(shp); n_seeds_present = np.zeros(shp)
    mean_uniq = np.zeros(shp)
    for yi, y in enumerate(years):
        for ci, (c, a_) in enumerate(cells9):
            d = T[(T.yr == y) & (T.cg == c) & (T.ag == a_)]
            u = d.drop_duplicates(['en', 'i'])
            n_pool[yi, ci] = len(d); n_uniq[yi, ci] = len(u)
            n_en[yi, ci] = u['en'].nunique(); n_stock[yi, ci] = u['i'].nunique()
            sd_pool[yi, ci] = d['gross'].std(ddof=1); sd_uniq[yi, ci] = u['gross'].std(ddof=1)
            mean_uniq[yi, ci] = u['gross'].mean()
            resid = u['gross'].values - mean_uniq[yi, ci]
            cl = pd.Series(resid).groupby(u['en'].values).sum().values
            var_cl = float(np.sum(cl ** 2) / len(u) ** 2)
            se_cl[yi, ci] = np.sqrt(var_cl)
            n_eff_cl[yi, ci] = sd_uniq[yi, ci] ** 2 / var_cl if var_cl > 0 else np.nan
            sm = d.groupby('seed')['gross'].mean()
            n_seeds_present[yi, ci] = len(sm); sd_seedmean[yi, ci] = sm.std(ddof=1) if len(sm) > 1 else np.nan
            se_mc[yi, ci] = sd_seedmean[yi, ci] / np.sqrt(len(sm)) if len(sm) > 1 else np.nan
            print(f"CELLN1307 {y} {cellname((c, a_))} gross={G[y][ci]:.4f} rank={RK[y][ci]:.0f}/9 n_pool={len(d)} n_seed_avg={len(d)/30:.1f} n_uniq={len(u)} n_entrydates={int(n_en[yi,ci])} n_stocks={int(n_stock[yi,ci])} "
                  f"sd_pool={sd_pool[yi,ci]:.4f} sd_uniq={sd_uniq[yi,ci]:.4f} se_pool_iid={sd_pool[yi,ci]/np.sqrt(len(d)):.4f} se_uniq_iid={sd_uniq[yi,ci]/np.sqrt(len(u)):.4f} se_uniq_cluster_en={se_cl[yi,ci]:.4f} n_eff_cluster={n_eff_cl[yi,ci]:.1f} "
                  f"se_seed_iid={sd_pool[yi,ci]/np.sqrt(len(d)/30):.4f} sd_seedmean={sd_seedmean[yi,ci]:.4f} se_mc_pooled={se_mc[yi,ci]:.4f} seeds_present={int(len(sm))}/30 mean_uniq_minus_pool={mean_uniq[yi,ci]-G[y][ci]:.4f}")
    n_seed = n_pool / 30.0
    se_pool = sd_pool / np.sqrt(n_pool); se_uniq = sd_uniq / np.sqrt(n_uniq); se_seed = sd_pool / np.sqrt(n_seed)
    print(f"THINSUM1307 cells54 n_seed_avg min={n_seed.min():.1f} med={np.median(n_seed):.1f} max={n_seed.max():.1f} cells_n_seed_lt5={int((n_seed<5).sum())}/54 cells_n_seed_lt10={int((n_seed<10).sum())}/54 "
          f"n_uniq min={n_uniq.min():.0f} med={np.median(n_uniq):.0f} max={n_uniq.max():.0f} cells_n_uniq_lt100={int((n_uniq<100).sum())}/54 n_eff_cluster min={n_eff_cl.min():.1f} med={np.median(n_eff_cl):.1f} max={n_eff_cl.max():.1f} "
          f"sd_pool med={np.median(sd_pool):.4f} se_cluster med={np.median(se_cl):.4f} max={se_cl.max():.4f} se_uniq_iid med={np.median(se_uniq):.4f} se_pool_iid med={np.median(se_pool):.4f} se_seed_iid med={np.median(se_seed):.4f} max={se_seed.max():.4f} "
          f"se_mc_pooled med={np.median(se_mc):.4f} max={np.nanmax(se_mc):.4f} deff_cluster_vs_uniq_iid med={np.median((se_cl/se_uniq)**2):.4f}")
    flat = [(n_seed[yi, ci], years[yi], ci) for yi in range(6) for ci in range(9)]
    for ns, y, ci in sorted(flat)[:10]:
        yi = y - 2021
        print(f"THIN10_1307 {y} {cellname(cells9[ci])} gross={G[y][ci]:.4f} rank={RK[y][ci]:.0f}/9 n_seed_avg={ns:.1f} n_uniq={n_uniq[yi,ci]:.0f} n_eff_cluster={n_eff_cl[yi,ci]:.1f} se_cluster={se_cl[yi,ci]:.4f} se_seed_iid={se_seed[yi,ci]:.4f}")
    for yi, y in enumerate(years):
        bi = int(np.argmax(G[y])); ymean = float(T[T.yr == y]['gross'].mean())
        print(f"BESTNOISE1307 {y} best={cellname(cells9[bi])} gross={G[y][bi]:.4f} excess_over_year={G[y][bi]-ymean:.4f} n_seed_avg={n_seed[yi,bi]:.1f} n_uniq={n_uniq[yi,bi]:.0f} n_eff_cluster={n_eff_cl[yi,bi]:.1f} "
              f"se_cluster={se_cl[yi,bi]:.4f} excess_over_se_cluster={(G[y][bi]-ymean)/se_cl[yi,bi]:.4f} se_seed_iid={se_seed[yi,bi]:.4f} excess_over_se_seed={(G[y][bi]-ymean)/se_seed[yi,bi]:.4f}")

    mvec = np.array([G[y][ci] for y in years for ci in range(9)])
    def decomp(name, w2d, se2d):
        w = w2d.ravel().astype(float); se = se2d.ravel().astype(float)
        Xy = np.zeros((54, 6)); Xc = np.zeros((54, 9))
        for yi in range(6):
            for ci in range(9):
                Xy[yi * 9 + ci, yi] = 1.0; Xc[yi * 9 + ci, ci] = 1.0
        W = np.diag(w); Sig = np.diag(se ** 2)
        def ss_exp(X):
            A = np.eye(54) - X @ np.linalg.pinv(X.T @ W @ X) @ X.T @ W
            r = A @ mvec
            return float(np.sum(w * r ** 2)), float(np.trace(W @ A @ Sig @ A.T))
        ss_dem, e_dem = ss_exp(Xy)
        ss_res, e_res = ss_exp(np.hstack([Xy, Xc]))
        ss_cell, e_cell = ss_dem - ss_res, e_dem - e_res
        Wt = w.sum()
        var_obs, var_noise = ss_dem / Wt, e_dem / Wt
        alpha_sig, drift_sig = (ss_cell - e_cell) / Wt, (ss_res - e_res) / Wt
        signal = alpha_sig + drift_sig
        rel = signal / var_obs if var_obs > 0 else np.nan
        rho_true = alpha_sig / signal if signal > 0 else np.nan
        rho_model = alpha_sig / var_obs if var_obs > 0 else np.nan
        denom = 1 - rho_model
        noise_short = (1 - rel) / denom if denom != 0 else np.nan
        drift_short = (rel - rho_model) / denom if denom != 0 else np.nan
        print(f"DECOMP1307 variant={name} W={Wt:.1f} var_obs_demeaned={var_obs:.6f} sd_obs={np.sqrt(var_obs):.4f} var_noise_expect={var_noise:.6f} sd_noise={np.sqrt(var_noise):.4f} noise_share_obs={var_noise/var_obs:.4f} "
              f"alpha_signal_var={alpha_sig:.6f} sd_alpha={np.sqrt(alpha_sig) if alpha_sig>0 else float('nan'):.4f} alpha_share_obs={alpha_sig/var_obs:.4f} drift_signal_var={drift_sig:.6f} sd_drift={np.sqrt(drift_sig) if drift_sig>0 else float('nan'):.4f} drift_share_obs={drift_sig/var_obs:.4f} "
              f"signal_var={signal:.6f} reliability_signal_share={rel:.4f} rho_true_alpha_over_signal={rho_true:.4f} rho_model_alpha_over_obs={rho_model:.4f} shortfall_noise_share={noise_short:.4f} shortfall_drift_share={drift_short:.4f} "
              f"ss_dem={ss_dem:.4f} e_noise_dem={e_dem:.4f} ss_cell={ss_cell:.4f} e_noise_cell={e_cell:.4f} ss_resid={ss_res:.4f} e_noise_resid={e_res:.4f}")
        return dict(var_obs=var_obs, var_noise=var_noise, alpha=alpha_sig, drift=drift_sig,
                    signal=signal, rel=rel, rho_true=rho_true, rho_model=rho_model,
                    noise_short=noise_short, drift_short=drift_short)
    prim = decomp('primary_unique_cluster_en_w_neff', n_eff_cl, se_cl)
    uniq_d = decomp('unique_iid_w_nuniq', n_uniq, se_uniq)
    decomp('pooled_iid_w_npool_optimistic', n_pool, se_pool)
    decomp('per_seed_iid_w_nseed_single_run', n_seed, se_seed)
    eq_d = decomp('equal_weight_cluster_se', np.ones(shp), se_cl)

    # per-year weighted cross-cell variance vs expected noise (primary + per-seed)
    for yi, y in enumerate(years):
        out = []
        for nm, w2d, se2d in (('cl', n_eff_cl, se_cl), ('seed', n_seed, se_seed)):
            w = w2d[yi]; se = se2d[yi]; mm = G[y]
            mu = np.sum(w * mm) / np.sum(w)
            var_obs = np.sum(w * (mm - mu) ** 2) / np.sum(w)
            var_noise = np.sum(w * se ** 2) / np.sum(w) - np.sum((w * se) ** 2) / np.sum(w) ** 2
            out.append(f"{nm}_var_obs={var_obs:.6f} {nm}_var_noise={var_noise:.6f} {nm}_noise_share={var_noise/var_obs:.4f} {nm}_signal_var={var_obs-var_noise:.6f}")
        print(f"YEARDECOMP1307 {y} spread_best_worst={G[y].max()-G[y].min():.4f} " + " ".join(out))

    # adjacent weighted covariance (primary weights, geometric-mean pair weights)
    wprim = n_eff_cl
    dem = np.zeros(shp)
    for yi, y in enumerate(years):
        dem[yi] = G[y] - np.sum(wprim[yi] * G[y]) / np.sum(wprim[yi])
    covs, wp_all, dt_all, dn_all = [], [], [], []
    for yi in range(5):
        wp = np.sqrt(wprim[yi] * wprim[yi + 1])
        cov = np.sum(wp * dem[yi] * dem[yi + 1]) / np.sum(wp)
        vt = np.sum(wp * dem[yi] ** 2) / np.sum(wp); vn = np.sum(wp * dem[yi + 1] ** 2) / np.sum(wp)
        covs.append(cov); wp_all.append(wp); dt_all.append(dem[yi]); dn_all.append(dem[yi + 1])
        print(f"ADJCOV1307 {years[yi]}->{years[yi+1]} spearman={adj_rho[yi]:.4f} weighted_cov_demeaned={cov:.6f} weighted_pearson={cov/np.sqrt(vt*vn):.4f} var_t={vt:.6f} var_next={vn:.6f}")
    wp = np.concatenate(wp_all); dt = np.concatenate(dt_all); dn = np.concatenate(dn_all)
    cov_pool = np.sum(wp * dt * dn) / np.sum(wp)
    vt_pool = np.sum(wp * dt ** 2) / np.sum(wp); vn_pool = np.sum(wp * dn ** 2) / np.sum(wp)
    print(f"ADJCOVSUM1307 pairs5 spearman_mean={adj_rho.mean():.4f} weighted_cov_pool={cov_pool:.6f} weighted_pearson_pool={cov_pool/np.sqrt(vt_pool*vn_pool):.4f} "
          f"alpha_signal_var_primary={prim['alpha']:.6f} cov_over_alpha={cov_pool/prim['alpha'] if prim['alpha']!=0 else float('nan'):.4f} signal_var_primary={prim['signal']:.6f} "
          f"disattenuated_cov_over_signal={cov_pool/prim['signal'] if prim['signal']>0 else float('nan'):.4f} rho_true_primary={prim['rho_true']:.4f} reliability_primary={prim['rel']:.4f} rho_model_primary={prim['rho_model']:.4f}")

    # calibrated simulation of adjacent Spearman under variance components (primary)
    rng = np.random.default_rng(1307); B = 20000
    alpha_v, drift_v = max(prim['alpha'], 0.0), max(prim['drift'], 0.0)
    a_draw = rng.normal(0, np.sqrt(alpha_v), size=(B, 1, 9))
    d_draw = rng.normal(0, np.sqrt(drift_v), size=(B, 6, 9))
    e_draw = rng.normal(0, 1, size=(B, 6, 9)) * se_cl[None, :, :]
    def adj_spearman_mean(M):
        rk = np.argsort(np.argsort(-M, axis=2), axis=2).astype(float)  # 0=best
        r0 = rk[:, :-1, :] - 4.0; r1 = rk[:, 1:, :] - 4.0
        rho = np.sum(r0 * r1, axis=2) / np.sqrt(np.sum(r0 ** 2, axis=2) * np.sum(r1 ** 2, axis=2))
        return rho.mean(axis=1)
    sims = {}
    for nm, M in (('full_alpha_drift_noise', a_draw + d_draw + e_draw),
                  ('no_noise_alpha_drift', a_draw + d_draw),
                  ('no_drift_alpha_noise', a_draw + e_draw),
                  ('noise_only', e_draw), ('drift_noise_no_alpha', d_draw + e_draw)):
        v = adj_spearman_mean(M); sims[nm] = v
        print(f"SIM1307 {nm} draws={B} seed=1307 adj_spearman_mean={v.mean():.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} sd={v.std(ddof=1):.4f}")
    full = sims['full_alpha_drift_noise'].mean()
    print(f"SIMATTR1307 obs_adj_spearman_mean={adj_rho.mean():.4f} sim_full={full:.4f} sim_no_noise={sims['no_noise_alpha_drift'].mean():.4f} sim_no_drift={sims['no_drift_alpha_noise'].mean():.4f} "
          f"spearman_shortfall_noise_share={(sims['no_noise_alpha_drift'].mean()-full)/(1-full):.4f} spearman_shortfall_drift_share={(sims['no_drift_alpha_noise'].mean()-full)/(1-full):.4f} "
          f"obs_spread_mean={np.mean([G[y].max()-G[y].min() for y in years]):.4f} noise_only_spread_mean={np.mean(e_draw.max(axis=2)-e_draw.min(axis=2)):.4f} alpha_var_used={alpha_v:.6f} drift_var_used={drift_v:.6f}")

    # ---- 1312 denoised best cell next-year rank vs raw (descriptive only) ----
    # EB shrinkage under 1307 primary variance components: gross = mu_y + (alpha+drift) + noise,
    # signal_var = alpha+drift (primary), k_i = signal/(signal+se_cl^2), denoised = mu_y + k_i*(gross-mu_y),
    # mu_y = n_eff-weighted year mean of 9 cell gross (primary weights). No parameter search:
    # sensitivities are pre-specified variants only (unique-iid signal/se, alpha-only signal, equal-weight signal).
    assert abs(prim['alpha'] - 0.000111) < 5e-7 and abs(prim['drift'] - 0.000073) < 5e-7, prim
    assert abs(prim['signal'] - 0.000184) < 5e-7 and abs(prim['rel'] - 0.4719) < 5e-5, prim
    print(f"ANCHOR1312 prim_alpha={prim['alpha']:.6f} prim_drift={prim['drift']:.6f} prim_signal={prim['signal']:.6f} prim_reliability={prim['rel']:.4f} prim_rho_true={prim['rho_true']:.4f} raw_adj_spearman_mean={adj_rho.mean():.4f} raw_best_next_ranks={'/'.join(f'{v:.0f}' for v in best_next_rank)} raw_best_next_rank_mean={np.mean(best_next_rank):.4f} raw_best_next_excess_mean={np.mean(best_next_excess):.4f}")
    def denoised(signal_var, se2d):
        mu = np.array([np.sum(n_eff_cl[yi] * G[years[yi]]) / np.sum(n_eff_cl[yi]) for yi in range(6)])
        Gm = np.array([G[y] for y in years])
        K = signal_var / (signal_var + se2d ** 2)
        D = mu[:, None] + K * (Gm - mu[:, None])
        RD = np.array([pd.Series(D[yi]).rank(ascending=False).values for yi in range(6)])
        return mu, K, D, RD
    def best_next_summary(D, RD):
        Gm = np.array([G[y] for y in years])
        bseq, nrank, ndgrank, nexcess, ngross = [], [], [], [], []
        for yi in range(5):
            bi = int(np.argmax(D[yi])); bseq.append(bi)
            all_next = float(T[T.yr == years[yi+1]]['gross'].mean())
            nrank.append(float(RK[years[yi+1]][bi])); ndgrank.append(float(RD[yi+1][bi]))
            ngross.append(float(Gm[yi+1][bi])); nexcess.append(float(Gm[yi+1][bi] - all_next))
        adj_den = np.array([spearman(D[yi], D[yi+1]) for yi in range(5)])
        return bseq, np.array(nrank), np.array(ndgrank), np.array(nexcess), np.array(ngross), adj_den
    mu_y, Kprim, Dprim, RDprim = denoised(prim['signal'], se_cl)
    Gm = np.array([G[y] for y in years])
    for yi, y in enumerate(years):
        for ci, kcell in enumerate(cells9):
            print(f"DEN1312 {y} {cellname(kcell)} gross={Gm[yi,ci]:.4f} raw_rank={RK[y][ci]:.0f}/9 se_cluster={se_cl[yi,ci]:.4f} shrink_k={Kprim[yi,ci]:.4f} mu_y_w={mu_y[yi]:.4f} denoised={Dprim[yi,ci]:.4f} denoised_rank={RDprim[yi,ci]:.0f}/9 n_seed_avg={n_seed[yi,ci]:.1f} n_uniq={n_uniq[yi,ci]:.0f} n_eff_cluster={n_eff_cl[yi,ci]:.1f}")
    print(f"SHRINK1312 k_min={Kprim.min():.4f} k_med={np.median(Kprim):.4f} k_max={Kprim.max():.4f} mu_y_w={'/'.join(f'{v:.4f}' for v in mu_y)} year_all_gross={'/'.join(f"{float(T[T.yr==y]['gross'].mean()):.4f}" for y in years)}")
    for yi, y in enumerate(years):
        rb = int(np.argmax(Gm[yi])); db = int(np.argmax(Dprim[yi]))
        print(f"BESTDEN1312 {y} raw_best={cellname(cells9[rb])} raw_gross={Gm[yi,rb]:.4f} raw_best_se_cluster={se_cl[yi,rb]:.4f} raw_best_k={Kprim[yi,rb]:.4f} raw_best_denoised={Dprim[yi,rb]:.4f} raw_best_denoised_rank={RDprim[yi,rb]:.0f}/9 "
              f"den_best={cellname(cells9[db])} den_best_gross={Gm[yi,db]:.4f} den_best_raw_rank={RK[y][db]:.0f}/9 den_best_se_cluster={se_cl[yi,db]:.4f} den_best_k={Kprim[yi,db]:.4f} den_value={Dprim[yi,db]:.4f} same_best={int(rb==db)}")
    bseq, nrank, ndgrank, nexcess, ngross, adj_den = best_next_summary(Dprim, RDprim)
    raw_bseq = [int(np.argmax(Gm[yi])) for yi in range(5)]
    for yi in range(5):
        y, yn = years[yi], years[yi+1]
        rb, db = raw_bseq[yi], bseq[yi]
        all_next = float(T[T.yr == yn]['gross'].mean())
        raw_top3 = list(np.argsort(-Gm[yi])[:3]); den_top3 = list(np.argsort(-Dprim[yi])[:3])
        def top3next(idxs):
            return (float(np.mean([RK[yn][i] for i in idxs])), float(np.mean([Gm[yi+1][i] for i in idxs])),
                    float(np.mean([Gm[yi+1][i] for i in idxs]) - all_next))
        rt_r, rt_g, rt_e = top3next(raw_top3); dt_r, dt_g, dt_e = top3next(den_top3)
        print(f"TRANS1312 {y}->{yn} raw_best={cellname(cells9[rb])} raw_best_next_rank={RK[yn][rb]:.0f}/9 raw_best_next_gross={Gm[yi+1][rb]:.4f} raw_best_next_excess={Gm[yi+1][rb]-all_next:.4f} "
              f"den_best={cellname(cells9[db])} same={int(rb==db)} den_best_next_rank={nrank[yi]:.0f}/9 den_best_next_denoised_rank={ndgrank[yi]:.0f}/9 den_best_next_gross={ngross[yi]:.4f} den_best_next_excess={nexcess[yi]:.4f} next_year_all_gross={all_next:.4f} "
              f"rank_diff_den_minus_raw={nrank[yi]-RK[yn][rb]:.4f} excess_diff_den_minus_raw={nexcess[yi]-(Gm[yi+1][rb]-all_next):.4f} "
              f"raw_top3_next_mean_rank={rt_r:.4f} raw_top3_next_gross={rt_g:.4f} raw_top3_next_excess={rt_e:.4f} den_top3_next_mean_rank={dt_r:.4f} den_top3_next_gross={dt_g:.4f} den_top3_next_excess={dt_e:.4f} top3_set_overlap={len(set(raw_top3)&set(den_top3))}/3 den_adj_spearman={adj_den[yi]:.4f} raw_adj_spearman={adj_rho[yi]:.4f}")
    print(f"SUM1312 transitions5 den_best_seq={' '.join(f'{years[yi]}:{cellname(cells9[bseq[yi]])}' for yi in range(5))} raw_best_seq={' '.join(f'{years[yi]}:{cellname(cells9[raw_bseq[yi]])}' for yi in range(5))} same_best_years={int(sum(1 for yi in range(5) if bseq[yi]==raw_bseq[yi]))}/5 changed_years={'/'.join(str(years[yi]) for yi in range(5) if bseq[yi]!=raw_bseq[yi]) if any(bseq[yi]!=raw_bseq[yi] for yi in range(5)) else 'none'} "
          f"den_best_next_ranks={'/'.join(f'{v:.0f}' for v in nrank)} den_best_next_rank_mean={nrank.mean():.4f} den_best_next_rank_med={np.median(nrank):.4f} raw_best_next_rank_mean={np.mean(best_next_rank):.4f} raw_best_next_rank_med={np.median(best_next_rank):.4f} random_expect_rank=5.0000 "
          f"den_best_stays_top3={int((nrank<=3).sum())}/5 raw_best_stays_top3={int(sum(1 for v in best_next_rank if v<=3))}/5 den_best_stays_rank1={int((nrank==1).sum())}/5 raw_best_stays_rank1={int(sum(1 for v in best_next_rank if v==1))}/5 "
          f"den_best_next_gross_mean={ngross.mean():.4f} raw_best_next_gross_mean={np.mean(best_next_gross):.4f} den_best_next_excess_mean={nexcess.mean():.4f} den_best_next_excess_med={np.median(nexcess):.4f} den_best_next_excess_pos={int((nexcess>0).sum())}/5 "
          f"raw_best_next_excess_mean={np.mean(best_next_excess):.4f} raw_best_next_excess_med={np.median(best_next_excess):.4f} raw_best_next_excess_pos={int(sum(1 for v in best_next_excess if v>0))}/5 "
          f"paired_rank_diff_mean={float(np.mean(nrank-np.array(best_next_rank))):.4f} paired_excess_diff_mean={float(np.mean(nexcess-np.array(best_next_excess))):.4f} "
          f"den_best_next_denoised_ranks={'/'.join(f'{v:.0f}' for v in ndgrank)} den_best_next_denoised_rank_mean={ndgrank.mean():.4f} "
          f"den_adj_spearman_mean={adj_den.mean():.4f} den_adj_spearman_med={np.median(adj_den):.4f} den_adj_spearman_pos={int((adj_den>0).sum())}/5 raw_adj_spearman_mean={adj_rho.mean():.4f} raw_adj_spearman_med={np.median(adj_rho):.4f}")
    # top3 denoised vs raw summary + overlap of denoised top3 across years
    den_top3_nr, den_top3_ne, raw_top3_nr, raw_top3_ne, den_ov = [], [], [], [], []
    for yi in range(5):
        yn = years[yi+1]; all_next = float(T[T.yr == yn]['gross'].mean())
        for idxs, acc_r, acc_e in ((list(np.argsort(-Dprim[yi])[:3]), den_top3_nr, den_top3_ne),
                                   (list(np.argsort(-Gm[yi])[:3]), raw_top3_nr, raw_top3_ne)):
            acc_r.append(float(np.mean([RK[yn][i] for i in idxs])))
            acc_e.append(float(np.mean([Gm[yi+1][i] for i in idxs]) - all_next))
        den_ov.append(len(set(np.argsort(-Dprim[yi])[:3]) & set(np.argsort(-Dprim[yi+1])[:3])))
    print(f"TOP3DEN1312 pairs5 den_top3_next_mean_rank_of_pairs={np.mean(den_top3_nr):.4f} raw_top3_next_mean_rank_of_pairs={np.mean(raw_top3_nr):.4f} random_expect_mean_rank=5.0000 "
          f"den_top3_next_excess_mean_of_pairs={np.mean(den_top3_ne):.4f} raw_top3_next_excess_mean_of_pairs={np.mean(raw_top3_ne):.4f} den_top3_next_excess_pos_pairs={int(sum(1 for v in den_top3_ne if v>0))}/5 raw_top3_next_excess_pos_pairs={int(sum(1 for v in raw_top3_ne if v>0))}/5 "
          f"den_top3_overlap_mean={np.mean(den_ov):.4f} den_top3_overlap_total={int(np.sum(den_ov))}/15 raw_top3_overlap_mean={np.mean(overlaps):.4f} raw_top3_overlap_total={int(np.sum(overlaps))}/15 random_expect_overlap_per_pair=1.0000")
    for nm, sig, se2d in (('primary_signal_cluster', prim['signal'], se_cl),
                          ('unique_iid_signal_se', uniq_d['signal'], se_uniq),
                          ('alpha_only_primary_cluster', prim['alpha'], se_cl),
                          ('equal_weight_signal_cluster', eq_d['signal'], se_cl)):
        mu_v, K_v, D_v, RD_v = denoised(sig, se2d)
        bs_v, nr_v, ndr_v, ne_v, ng_v, adj_v = best_next_summary(D_v, RD_v)
        print(f"SENS1312 variant={nm} signal_var={sig:.6f} k_min={K_v.min():.4f} k_med={np.median(K_v):.4f} k_max={K_v.max():.4f} "
              f"best_seq={' '.join(f'{years[yi]}:{cellname(cells9[bs_v[yi]])}' for yi in range(5))} same_as_raw={int(sum(1 for yi in range(5) if bs_v[yi]==raw_bseq[yi]))}/5 "
              f"next_ranks={'/'.join(f'{v:.0f}' for v in nr_v)} next_rank_mean={nr_v.mean():.4f} next_excess_mean={ne_v.mean():.4f} next_excess_pos={int((ne_v>0).sum())}/5 adj_spearman_denoised_mean={adj_v.mean():.4f}")
    print("NOTE1312 EB shrinkage is descriptive: signal_var/se estimated on full 2021-2026 sample incl next year, mu_y/se use same-year trades, tercile baskets are relative and change yearly (cell != same stocks), only 5 transitions, one changed year can drive paired diff; next-year rank is raw gross rank (denoised next rank also printed). Not a tradable rule, no double filter, no parameter selection, no frozen-rule change. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1312 trials=primary EB (1307 primary signal/se) + 3 pre-specified sensitivities (unique-iid, alpha-only, equal-weight signal) on same 54 cell-years/5 transitions + 1307 5 n_eff variants + 1302 5 adjacent pairs + 1297 54 + historical ~15000 param sets; 0 new searched parameters, shrinkage formula fixed by 1307 variance components, no filter/rule/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")

    # ---- 1317 sole-change attribution: 2021 smallxhigh (raw best) vs largexmid (denoised best) ----
    # Descriptive arithmetic only on 1312 primary EB quantities; 0 new parameters, no double filter.
    yi17, ciA, ciB = 0, 2, 7  # 2021; cells9[2]=smallxhigh, cells9[7]=largexmid
    assert cells9[ciA] == (0, 2) and cells9[ciB] == (2, 1)
    assert int(np.argmax(Gm[yi17])) == ciA and int(np.argmax(Dprim[yi17])) == ciB
    assert abs(Gm[yi17, ciA] - 0.0894) < 5e-5 and abs(Gm[yi17, ciB] - 0.0333) < 5e-5
    assert abs(se_cl[yi17, ciA] - 0.0421) < 5e-5 and abs(se_cl[yi17, ciB] - 0.0186) < 5e-5
    assert abs(Kprim[yi17, ciA] - 0.0941) < 5e-5 and abs(Kprim[yi17, ciB] - 0.3469) < 5e-5
    assert abs(Dprim[yi17, ciA] - 0.0166) < 5e-5 and abs(Dprim[yi17, ciB] - 0.0174) < 5e-5
    assert abs(mu_y[yi17] - 0.0090) < 5e-5 and abs(nrank.mean() - 4.0000) < 5e-5
    assert abs(np.mean(best_next_rank) - 4.8000) < 5e-5 and abs(nexcess.mean() - 0.0097) < 5e-5
    assert abs(np.mean(best_next_excess) - 0.0019) < 5e-5 and abs(adj_den.mean() - 0.2000) < 5e-5
    print(f"ASSERT1317 sole_change_2021 raw_best=cap_smallxamt_high gross={Gm[yi17,ciA]:.4f} se_cluster={se_cl[yi17,ciA]:.4f} k={Kprim[yi17,ciA]:.4f} denoised={Dprim[yi17,ciA]:.4f} den_best=cap_largexamt_mid gross={Gm[yi17,ciB]:.4f} se_cluster={se_cl[yi17,ciB]:.4f} k={Kprim[yi17,ciB]:.4f} denoised={Dprim[yi17,ciB]:.4f} mu_y_w={mu_y[yi17]:.4f} same_best_years=4/5 den_next_rank_mean={nrank.mean():.4f} raw_next_rank_mean={np.mean(best_next_rank):.4f} den_next_excess_mean={nexcess.mean():.4f} raw_next_excess_mean={np.mean(best_next_excess):.4f} den_adj_spearman_mean={adj_den.mean():.4f} raw_adj_spearman_mean={adj_rho.mean():.4f}")
    noise_var17 = se_cl[yi17] ** 2
    for ci, kcell in enumerate(cells9):
        exc = Gm[yi17, ci] - mu_y[yi17]
        print(f"CELL1317 2021 {cellname(kcell)} share={share[kcell][2021]:.4f} n_pool={n_pool[yi17,ci]:.0f} n_seed_avg={n_seed[yi17,ci]:.1f} n_uniq={n_uniq[yi17,ci]:.0f} n_entrydates={n_en[yi17,ci]:.0f} n_stocks={n_stock[yi17,ci]:.0f} seeds_present={n_seeds_present[yi17,ci]:.0f}/30 "
              f"gross={Gm[yi17,ci]:.4f} raw_rank={RK[2021][ci]:.0f}/9 mean_uniq={mean_uniq[yi17,ci]:.4f} mean_uniq_minus_pool={mean_uniq[yi17,ci]-Gm[yi17,ci]:.4f} win_net={win[kcell][2021]:.4f} "
              f"sd_pool={sd_pool[yi17,ci]:.4f} sd_uniq={sd_uniq[yi17,ci]:.4f} se_cluster={se_cl[yi17,ci]:.4f} se_uniq_iid={se_uniq[yi17,ci]:.4f} deff_cluster={(se_cl[yi17,ci]/se_uniq[yi17,ci])**2:.4f} n_eff_cluster={n_eff_cl[yi17,ci]:.1f} n_eff_weight_share2021={n_eff_cl[yi17,ci]/n_eff_cl[yi17].sum():.4f} "
              f"noise_var={noise_var17[ci]:.6f} signal_var={prim['signal']:.6f} noise_over_signal={noise_var17[ci]/prim['signal']:.4f} noise_share_model={1-Kprim[yi17,ci]:.4f} signal_share_k={Kprim[yi17,ci]:.4f} noise_var_share2021sum={noise_var17[ci]/noise_var17.sum():.4f} "
              f"mu_y_w={mu_y[yi17]:.4f} excess_over_mu={exc:.4f} excess_over_se_cluster={exc/se_cl[yi17,ci]:.4f} retained_k_excess={Kprim[yi17,ci]*exc:.4f} shrink_amt={(1-Kprim[yi17,ci])*exc:.4f} shrink_share_of_excess={1-Kprim[yi17,ci]:.4f} denoised={Dprim[yi17,ci]:.4f} denoised_rank={RDprim[yi17,ci]:.0f}/9")
    excA, excB = Gm[yi17, ciA] - mu_y[yi17], Gm[yi17, ciB] - mu_y[yi17]
    retA, retB = Kprim[yi17, ciA] * excA, Kprim[yi17, ciB] * excB
    shrA, shrB = (1 - Kprim[yi17, ciA]) * excA, (1 - Kprim[yi17, ciB]) * excB
    raw_gap, den_gap = Gm[yi17, ciA] - Gm[yi17, ciB], Dprim[yi17, ciA] - Dprim[yi17, ciB]
    assert abs(raw_gap - (shrA - shrB) - den_gap) < 1e-12
    print(f"GAP1317 2021 A_smallxhigh_minus_B_largexmid raw_gap={raw_gap:.4f} excess_A={excA:.4f} excess_B={excB:.4f} excess_ratio_A_over_B={excA/excB:.4f} k_A={Kprim[yi17,ciA]:.4f} k_B={Kprim[yi17,ciB]:.4f} k_ratio_B_over_A={Kprim[yi17,ciB]/Kprim[yi17,ciA]:.4f} "
          f"retained_A={retA:.4f} retained_B={retB:.4f} retained_diff_A_minus_B={retA-retB:.4f} shrink_A={shrA:.4f} shrink_B={shrB:.4f} shrink_diff_A_minus_B={shrA-shrB:.4f} shrink_diff_over_raw_gap={(shrA-shrB)/raw_gap:.4f} denoised_A={Dprim[yi17,ciA]:.4f} denoised_B={Dprim[yi17,ciB]:.4f} denoised_gap_A_minus_B={den_gap:.4f} identity_raw_gap_minus_shrink_diff_equals_den_gap=1")
    # log decomposition of noise-variance ratio: se_cl^2 = sd_uniq^2/n_uniq * deff
    deffA = (se_cl[yi17, ciA] / se_uniq[yi17, ciA]) ** 2
    deffB = (se_cl[yi17, ciB] / se_uniq[yi17, ciB]) ** 2
    log_tot = np.log(noise_var17[ciA] / noise_var17[ciB])
    log_sd = 2 * np.log(sd_uniq[yi17, ciA] / sd_uniq[yi17, ciB])
    log_n = -np.log(n_uniq[yi17, ciA] / n_uniq[yi17, ciB])
    log_deff = np.log(deffA / deffB)
    assert abs(log_sd + log_n + log_deff - log_tot) < 1e-9
    print(f"NOISEDECOMP1317 2021 A_over_B n_pool_ratio={n_pool[yi17,ciA]/n_pool[yi17,ciB]:.4f} n_seed_avg_A={n_seed[yi17,ciA]:.1f} n_seed_avg_B={n_seed[yi17,ciB]:.1f} n_uniq_A={n_uniq[yi17,ciA]:.0f} n_uniq_B={n_uniq[yi17,ciB]:.0f} n_uniq_ratio={n_uniq[yi17,ciA]/n_uniq[yi17,ciB]:.4f} n_stocks_A={n_stock[yi17,ciA]:.0f} n_stocks_B={n_stock[yi17,ciB]:.0f} n_entrydates_A={n_en[yi17,ciA]:.0f} n_entrydates_B={n_en[yi17,ciB]:.0f} "
          f"sd_uniq_A={sd_uniq[yi17,ciA]:.4f} sd_uniq_B={sd_uniq[yi17,ciB]:.4f} sd_uniq_ratio={sd_uniq[yi17,ciA]/sd_uniq[yi17,ciB]:.4f} deff_A={deffA:.4f} deff_B={deffB:.4f} deff_ratio={deffA/deffB:.4f} se_cluster_ratio={se_cl[yi17,ciA]/se_cl[yi17,ciB]:.4f} noise_var_ratio={noise_var17[ciA]/noise_var17[ciB]:.4f} "
          f"log_noise_var_ratio={log_tot:.4f} log_contrib_sd={log_sd:.4f} share_sd={log_sd/log_tot:.4f} log_contrib_nuniq={log_n:.4f} share_nuniq={log_n/log_tot:.4f} log_contrib_deff={log_deff:.4f} share_deff={log_deff/log_tot:.4f} "
          f"noise_var_share2021sum_A={noise_var17[ciA]/noise_var17.sum():.4f} noise_var_share2021sum_B={noise_var17[ciB]/noise_var17.sum():.4f} noise_share_model_A={1-Kprim[yi17,ciA]:.4f} noise_share_model_B={1-Kprim[yi17,ciB]:.4f}")
    # tie thresholds / equal-k arithmetic (derived, not searched parameters, not a rule)
    kA_tie = retB / excA
    seA_tie = np.sqrt(prim['signal'] * (1 - kA_tie) / kA_tie)
    kB_tie = retA / excB
    seB_tie = np.sqrt(prim['signal'] * (1 - kB_tie) / kB_tie)
    print(f"THRESH1317 2021 kA_actual={Kprim[yi17,ciA]:.4f} kA_needed_tie_B={kA_tie:.4f} seA_actual={se_cl[yi17,ciA]:.4f} seA_needed_tie={seA_tie:.4f} seA_needed_over_actual={seA_tie/se_cl[yi17,ciA]:.4f} "
          f"kB_actual={Kprim[yi17,ciB]:.4f} kB_needed_tie_A={kB_tie:.4f} seB_actual={se_cl[yi17,ciB]:.4f} seB_needed_tie={seB_tie:.4f} seB_needed_over_actual={seB_tie/se_cl[yi17,ciB]:.4f} "
          f"A_at_kB_denoised={mu_y[yi17]+Kprim[yi17,ciB]*excA:.4f} B_at_kA_denoised={mu_y[yi17]+Kprim[yi17,ciA]*excB:.4f} common_k_preserves_raw_order=1_because_excess_A_gt_excess_B")
    print(f"SUM1317 sole_change=2021_smallxhigh_to_largexmid raw_gap_A_minus_B={raw_gap:.4f} shrink_diff={shrA-shrB:.4f} denoised_gap={den_gap:.4f} A_n_seed_avg={n_seed[yi17,ciA]:.1f} B_n_seed_avg={n_seed[yi17,ciB]:.1f} A_n_uniq={n_uniq[yi17,ciA]:.0f} B_n_uniq={n_uniq[yi17,ciB]:.0f} A_noise_share_model={1-Kprim[yi17,ciA]:.4f} B_noise_share_model={1-Kprim[yi17,ciB]:.4f} log_share_nuniq={log_n/log_tot:.4f} log_share_sd={log_sd/log_tot:.4f} log_share_deff={log_deff/log_tot:.4f} descriptive_only=1 new_params=0 double_filter=0 passing_candidate=0")
    print("NOTE1317 Attribution is exact descriptive arithmetic on 1312 primary EB quantities (signal/se full-sample incl next year, mu_y/se same-year, relative tercile baskets change yearly, cell != same stocks). Tie thresholds and equal-k values are derived algebra showing fragility, not searched parameters, not a filter or tradable rule. True SE beyond entry-date clusters, delisted final-crash completeness, PIT cap intraday/restatement, Cf dividend adjustment, amt20 close-vs-VWAP, slippage beyond fixed cost, 2026 placeholder and true OOS unverified. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1317 trials=1 descriptive sole-change attribution on 2021 two cells (9-cell 2021 context printed) + inherited 1312 primary EB/3 sensitivities/5 transitions + 1307 5 n_eff variants + 1302 5 adjacent pairs + 1297 54 + historical ~15000 param sets; 0 new parameters, 0 search, no double filter/rule/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")

    print("NOTE1307 primary noise = unique(entry,stock) trades, entry-date-cluster SE (overlapping 10d holds across nearby entry dates and repeated stocks still correlate beyond same-entry-date clusters: true SE larger, unverified); pooled-iid treats 30-seed duplicates as independent (optimistic bound), per-seed-iid is a single 8-slot run's cell-mean noise (pessimistic for the pooled 1302 ranks, relevant to one portfolio); seed-selection MC noise of pooled mean (se_mc) is separate and small. Variance components assume alpha persistent + drift iid across years + independent cell noise; year-demeaning, relative tercile baskets change yearly, adjacent pairs share years, 54 cell-years only, components can go negative and shares are estimates not identities. Within-cell sd includes stock/date heterogeneity. PIT cap pubDate intraday/restatement unverified, Cf dividend adjustment unverified, amt20 close-vs-VWAP unverified; 2026 incomplete to 12-11, 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified; hist ~15000. Descriptive only: no double filter, no parameter selection, no rule change. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1307 trials=same 54 cell-years under 5 n_eff/weight variants (primary unique-cluster + unique-iid + pooled-iid + per-seed-iid + equal-weight) + per-year/adjacent-cov summaries + 1302 5 adjacent pairs + 1297 54 cell-years/9 pooled + 1287 9 cells + historical ~15000 param sets; calibrated simulation 20000 draws is a component simulation, not a parameter search; 0 new parameters, 0 search, no filter/rule/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")
    print("DONE1317")

if __name__ == '__main__':
    main()
