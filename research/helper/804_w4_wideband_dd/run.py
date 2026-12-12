#!/usr/bin/env python3
"""804 W4 wide-band drawdown composition. Paper only, descriptive.

799: churn-out 4 wide cells max-DD (median-terminal seed) median -57.61%
vs center -31.11%. 804 only describes DD period / trade density / losing
streak composition and the mechanical source (thin drift x more trades x
same per-trade vol). Ban: no picking best cell, no new candidate/rule.
Method predeclared: cells fixed verbatim from 799 (center + churn-out 4,
no grid rescan), exact 768/799 engine, 30 seeds, cost 0.5% main (+0.25/1%
tiers). DD diagnostics per seed + median-terminal seed; mechanical
counterfactuals on realized trade log-returns (descriptive, not tradable):
 (a) equal-n: wide trades subsampled w/o replacement to k=150 keeping
     chronological order, B=1000 per seed;
 (b) drift-lift: each wide trade log-return shifted by (center g - wide g)
     of same seed, order/n unchanged;
 (c) both (a)+(b);
 (d) order-shuffle: permute trade order B=1000 per seed (clustering check);
 (e) center drift-cut to wide g (symmetric check).
Trials: 5 cells x 3 costs + 1 random control + counterfactual paths
(5 cells x 30 seeds x 1000 x variants, nested, not independent trials).
No parameter selected. Data cache_full5_v2 + bs_aligned_v2; W4_DATA_DIR.
"""
import os, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date
from collections import Counter

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA804 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0
CELLS = [('center', 0.960, 0.970, 0.50),
         ('wide1', 0.952, 0.976, 0.50), ('wide2', 0.960, 0.976, 0.50),
         ('wide3', 0.952, 0.976, 0.55), ('wide4', 0.956, 0.976, 0.55)]
B = 1000; K_EQ = 150
print(f'CELLS804 fixed_from_799={CELLS} B_counterfactual={B} k_eq={K_EQ} (no grid rescan)')

_exit_cache = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit_cache: return _exit_cache[key]
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x, i]) else None
    _exit_cache[key] = res
    return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

cand_by_rp, pool = {0.50: {}, 0.55: {}}, {}
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx_all = np.where(base)[0]
    if len(idx_all):
        op_all = O[t, idx_all]/Cf[t-1, idx_all]
        for rp in (0.50, 0.55):
            m = rp60[t-1, idx_all] <= rp
            if m.any(): cand_by_rp[rp][t] = (idx_all[m], op_all[m])
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]

def build(lo, hi, rp):
    sig = {}
    for t, (idx, op) in cand_by_rp[rp].items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

def run(sig, cost=0.005, seeds=range(30), seed0=0, entry_days=None):
    out = []
    for sd in seeds:
        rng = np.random.default_rng(seed0+sd); tl = []; free = S
        for en in sorted(entry_days if entry_days is not None else sig):
            if en < S or en >= E or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, x=x, i=i, r=float(C[x, i]/bp-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs])
    med = runs[int(np.argsort(terms)[len(terms)//2])]
    curve = np.array(med['curve']); dd = float(np.min(curve/np.maximum.accumulate(curve)-1))
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan]))
                for r in runs]
        seg[nm] = float(np.nanmedian(vals))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan]))
                for r in runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd_medseed=dd, seg=seg, yr=yr,
                ntr=int(np.median([len(r['trades']) for r in runs])), terms=terms)

def dd_of_logs(lg):
    """max DD (fraction, negative) of exp(cumsum(lg)) incl. start 1.0; also peak/trough trade idx."""
    cum = np.concatenate([[0.0], np.cumsum(lg)])
    runmax = np.maximum.accumulate(cum)
    ddlog = cum - runmax
    tr = int(np.argmin(ddlog)); pk = int(np.argmax(cum[:tr+1])) if tr > 0 else 0
    return float(np.exp(ddlog[tr])-1), float(ddlog[tr]), pk, tr  # pk/tr are cum indices; trades pk..tr-1

def streaks(lg):
    """losing streaks (lg<0): longest, counts >=3/5/8, streak list lengths."""
    lens, cur = [], 0
    for v in lg:
        if v < 0: cur += 1
        elif cur: lens.append(cur); cur = 0
    if cur: lens.append(cur)
    return lens

cells = {}
for tag, lo, hi, rp in CELLS:
    sig = build(lo, hi, rp)
    cells[tag] = dict(tag=tag, lo=lo, hi=hi, rp=rp, sig=sig,
                      signals=sum(len(v) for v in sig.values()), signal_days=len(sig))
    for cost in (0.0025, 0.005, 0.01):
        s = summ(run(sig, cost), cost)
        print(f"COST804 {tag} lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} cost={cost:.3%} med={s['med']:.4f} "
              f"p10={s['p10']:.4f} p90={s['p90']:.4f} dd_medseed={s['dd_medseed']:.4f} "
              f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr={s['ntr']} yr={json.dumps(s['yr'])}")
    runs = run(sig, 0.005)
    cells[tag]['runs'] = runs
    cells[tag]['logs'] = [np.array([np.log1p(t['f']*(t['r']-0.005)) for t in r['trades']]) for r in runs]
    cells[tag]['summ'] = summ(runs, 0.005)
    cells[tag]['g'] = float(np.median([x.mean() for x in cells[tag]['logs']]))
    cells[tag]['sd'] = float(np.median([x.std(ddof=1) for x in cells[tag]['logs']]))

# center event layer + EW + random control (P2 context, 799 replication)
sig_c = cells['center']['sig']
ev = []
for en, idxs in sig_c.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for _, r in ev]); wk = {}
for en, r in ev:
    y, w, _ = date.fromisoformat(days[en]).isocalendar(); wk.setdefault((y, w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT804 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S, E)])
ew_yrs = yrs[S:E]
print(f"EW804 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = cells['center']['summ']['terms'] - rc['terms']
print(f"CTRL804 center w4_med={cells['center']['summ']['med']:.4f} rand_med={rc['med']:.4f} "
      f"diff_med={cells['center']['summ']['med']-rc['med']:.4f} paired_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds not independent)")

# ---- DD composition per cell (30 seeds + median-terminal seed) ----
WIN_TDAYS = E - S
for tag, lo, hi, rp in CELLS:
    c = cells[tag]; runs, logs = c['runs'], c['logs']
    terms = np.array([r['term'] for r in runs])
    med_seed = int(np.argsort(terms)[len(terms)//2])
    per = []
    for sd, (r, lg) in enumerate(zip(runs, logs)):
        dd, ddlog, pk, tr = dd_of_logs(lg)
        win = lg[pk:tr]  # trades inside max-DD window
        lens = streaks(lg); wlens = streaks(win)
        trs = r['trades']
        hold_days = sum(t['x']-t['en']+1 for t in trs)
        gaps = [trs[k+1]['en']-trs[k]['x']-1 for k in range(len(trs)-1)]
        per.append(dict(sd=sd, dd=dd, ddlog=ddlog, pk=pk, tr=tr, n=len(lg),
                        win_n=len(win), win_g=float(win.mean()) if len(win) else np.nan,
                        win_winrate=float(np.mean(win > 0)) if len(win) else np.nan,
                        win_loss_share=float(np.mean(win < 0)) if len(win) else np.nan,
                        win_top1=float(np.min(win)/ddlog) if len(win) and ddlog < 0 else np.nan,
                        win_top3=float(np.sort(win)[:3].sum()/ddlog) if len(win) and ddlog < 0 else np.nan,
                        win_top5=float(np.sort(win)[:5].sum()/ddlog) if len(win) and ddlog < 0 else np.nan,
                        win_longest_streak=max(wlens) if wlens else 0,
                        longest_streak=max(lens) if lens else 0,
                        streak_ge3=sum(1 for x in lens if x >= 3), streak_ge5=sum(1 for x in lens if x >= 5),
                        streak_ge8=sum(1 for x in lens if x >= 8),
                        loss_share=float(np.mean(lg < 0)), winrate=float(np.mean(lg > 0)),
                        mean_win=float(lg[lg > 0].mean()), mean_loss=float(lg[lg < 0].mean()),
                        worst=float(lg.min()), neg_sum=float(lg[lg < 0].sum()), pos_sum=float(lg[lg > 0].sum()),
                        g=float(lg.mean()), sd_l=float(lg.std(ddof=1)),
                        pk_en=trs[pk]['en'] if pk < len(trs) else None,
                        tr_en=trs[tr-1]['en'] if tr >= 1 else None,
                        tr_x=trs[tr-1]['x'] if tr >= 1 else None,
                        dd_cal_tdays=(trs[tr-1]['x']-trs[pk]['en']+1) if pk < len(trs) and tr >= 1 else None,
                        hold_days=hold_days, gap_med=float(np.median(gaps)) if gaps else np.nan,
                        gap_mean=float(np.mean(gaps)) if gaps else np.nan,
                        nyr={y: sum(1 for t in trs if t['yr'] == y) for y in range(2021, 2027)},
                        win_nyr={y: sum(1 for t in trs[pk:tr] if t['yr'] == y) for y in range(2021, 2027)}))
    c['per'] = per; c['med_seed'] = med_seed
    med = lambda k: float(np.nanmedian([p[k] for p in per]))
    pct = lambda k, q: float(np.nanpercentile([p[k] for p in per], q))
    pk_years = Counter(days[p['pk_en']][:4] for p in per if p['pk_en'] is not None)
    tr_years = Counter(days[p['tr_x']][:4] for p in per if p['tr_x'] is not None)
    mp = per[med_seed]
    print(f"DD804 {tag} lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} signals={c['signals']} signal_days={c['signal_days']} "
          f"ntr_med={med('n'):.0f} trades_per_year={med('n')/5.92:.1f} g={c['g']:.5f} sd_l={c['sd']:.4f} "
          f"g_over_sd={c['g']/c['sd']:.4f} dd_medseed={mp['dd']:.4f} dd_across_seeds_med={med('dd'):.4f} "
          f"dd_p10={pct('dd',10):.4f} dd_p90={pct('dd',90):.4f} ddlog_med={med('ddlog'):.4f} "
          f"win_n_med={med('win_n'):.0f} win_n_share_of_n={med('win_n')/med('n'):.3f} win_g_med={med('win_g'):.5f} "
          f"win_winrate_med={med('win_winrate'):.3f} win_top1_share_ddlog={med('win_top1'):.3f} "
          f"win_top3_share={med('win_top3'):.3f} win_top5_share={med('win_top5'):.3f} "
          f"dd_cal_tdays_med={med('dd_cal_tdays'):.0f} exposure_hold_share={med('hold_days')/WIN_TDAYS:.3f} "
          f"gap_med={med('gap_med'):.1f} gap_mean={med('gap_mean'):.2f}")
    print(f"DDWIN804 {tag} medseed={med_seed} peak_entry={days[mp['pk_en']]} trough_entry={days[mp['tr_en']]} "
          f"trough_exit={days[mp['tr_x']]} dd={mp['dd']:.4f} win_n={mp['win_n']} win_g={mp['win_g']:.5f} "
          f"win_winrate={mp['win_winrate']:.3f} win_top3_share={mp['win_top3']:.3f} "
          f"peak_year_counts30={dict(sorted(pk_years.items()))} trough_year_counts30={dict(sorted(tr_years.items()))} "
          f"win_nyr_medseed={mp['win_nyr']} nyr_medseed={mp['nyr']}")
    print(f"STREAK804 {tag} loss_share_med={med('loss_share'):.3f} winrate_med={med('winrate'):.3f} "
          f"mean_win_med={med('mean_win'):.4f} mean_loss_med={med('mean_loss'):.4f} worst_med={med('worst'):.4f} "
          f"neg_over_pos_sum={med('neg_sum')/med('pos_sum'):.3f} longest_streak_med={med('longest_streak'):.0f} "
          f"longest_streak_max30={max(p['longest_streak'] for p in per)} streak_ge3_med={med('streak_ge3'):.0f} "
          f"streak_ge5_med={med('streak_ge5'):.0f} streak_ge8_med={med('streak_ge8'):.0f} "
          f"win_longest_streak_med={med('win_longest_streak'):.0f} "
          f"expected_longest_streak_iid_approx={np.log(med('n'))/np.log(1/med('loss_share')):.2f} (iid approx, descriptive)")

# ---- mechanical counterfactuals ----
ctr_g_seed = np.array([x.mean() for x in cells['center']['logs']])
for tag, lo, hi, rp in CELLS:
    c = cells[tag]
    res = {k: [] for k in ('actual', 'eqn150', 'driftlift', 'eqn150_driftlift', 'shuffle', 'driftcut_to_wideg_med')}
    wide_g_med = np.median([cells[t]['g'] for t in ('wide1', 'wide2', 'wide3', 'wide4')])
    for sd, lg in enumerate(c['logs']):
        rng = np.random.default_rng(804_000_000 + CELLS.index((tag, lo, hi, rp))*10000 + sd)
        res['actual'].append(dd_of_logs(lg)[0])
        lift = ctr_g_seed[sd] - lg.mean()
        res['driftlift'].append(dd_of_logs(lg + lift)[0])
        res['driftcut_to_wideg_med'].append(dd_of_logs(lg + (wide_g_med - lg.mean()))[0])
        eq, eqd, sh = [], [], []
        for _ in range(B):
            idx = np.sort(rng.choice(len(lg), size=min(K_EQ, len(lg)), replace=False))
            eq.append(dd_of_logs(lg[idx])[0]); eqd.append(dd_of_logs(lg[idx] + lift)[0])
            sh.append(dd_of_logs(rng.permutation(lg))[0])
        res['eqn150'].append(float(np.median(eq))); res['eqn150_driftlift'].append(float(np.median(eqd)))
        res['shuffle'].append(float(np.median(sh)))
    c['cf'] = {k: float(np.median(v)) for k, v in res.items()}
    print(f"CF804 {tag} ntr={c['summ']['ntr']} g={c['g']:.5f} sd={c['sd']:.4f} " +
          " ".join(f"{k}_dd_med={c['cf'][k]:.4f}" for k in res) +
          f" lift_to_center_g_med={np.median(ctr_g_seed)-c['g']:.5f} (counterfactuals on realized logs, not tradable)")

wide_tags = ('wide1', 'wide2', 'wide3', 'wide4')
for label, tags in (('wide4', wide_tags), ('center', ('center',))):
    f = lambda k: float(np.median([cells[t]['per'][cells[t]['med_seed']]['dd'] if k == 'dd_medseed'
                                   else np.median([p[k] for p in cells[t]['per']]) for t in tags]))
    print(f"GROUP804 {label} n_cells={len(tags)} ntr_med={np.median([cells[t]['summ']['ntr'] for t in tags]):.0f} "
          f"g_med={np.median([cells[t]['g'] for t in tags]):.5f} sd_med={np.median([cells[t]['sd'] for t in tags]):.4f} "
          f"g_over_sd_med={np.median([cells[t]['g']/cells[t]['sd'] for t in tags]):.4f} "
          f"dd_medseed_med={f('dd_medseed'):.4f} dd_across_seeds_med={f('dd'):.4f} win_n_med={f('win_n'):.0f} "
          f"win_g_med={f('win_g'):.5f} win_winrate_med={f('win_winrate'):.3f} win_top3_med={f('win_top3'):.3f} "
          f"dd_cal_tdays_med={f('dd_cal_tdays'):.0f} exposure_med={f('hold_days')/WIN_TDAYS:.3f} "
          f"loss_share_med={f('loss_share'):.3f} longest_streak_med={f('longest_streak'):.0f} "
          f"streak_ge5_med={f('streak_ge5'):.0f} mean_loss_med={f('mean_loss'):.4f} mean_win_med={f('mean_win'):.4f} "
          f"cf_eqn150_med={np.median([cells[t]['cf']['eqn150'] for t in tags]):.4f} "
          f"cf_driftlift_med={np.median([cells[t]['cf']['driftlift'] for t in tags]):.4f} "
          f"cf_eqn150_driftlift_med={np.median([cells[t]['cf']['eqn150_driftlift'] for t in tags]):.4f} "
          f"cf_shuffle_med={np.median([cells[t]['cf']['shuffle'] for t in tags]):.4f} "
          f"cf_actual_med={np.median([cells[t]['cf']['actual'] for t in tags]):.4f}")
print(f"TRIALS804 cells_fixed_from_799=5 costs_x3 counterfactual_paths_per_variant=5x30x{B} "
      f"variants=eqn150/driftlift/eqn150+driftlift/shuffle/driftcut random_control=1 no_grid_rescan=1 no_parameter_selected=1")
print('NOTE804 paper only; DD composition descriptive, picking any wide/center cell as new candidate is banned')
print('DONE804')
