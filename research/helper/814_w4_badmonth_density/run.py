#!/usr/bin/env python3
"""814 W4 wide-band bad-month density composition. Paper only, descriptive.

809: wide-band 2026 downside concentrated in 2026-05..07 (monthly group-median
sum-log about -0.626 vs center about -0.219; medians not additive).
814 only describes those three fixed bad months: executed-trade density,
signal density, exposure share and per-trade g, wide 4 cells vs center in
the same months. Ban: no picking best cell, no month rule, no new
candidate, no upgrade to paper tracking.
Method predeclared: bad months fixed verbatim from 809 (2026-05/06/07, not
reselected); cells fixed verbatim from 799/804/809 (center + wide 4, no
grid rescan), same W4 engine as 768/799/804/809 (prior-day limit-up
R>=9.5%, no limit-up at t-2, next-day open in [lo,hi] of prior close,
rp60 cap, point-in-time isST, price>=3, main board, buy at open, sell
next-day close T+1, suspension/limit-down close deferred, 10k single
ticket 100-share lots, two-stage pick), 30 seeds, cost 0.5% main
(+0.25/1% tiers for P2). No shuffle this item.
Density definitions (fixed): denominator = panel trading days in window
(entry-eligible range); density = executed entries per 10 trading days;
signal density = candidate signals per 10 trading days and signal-day
share; exposure share = trading days in window covered by a held trade
(entry..exit inclusive, clipped to window) / window trading days;
g = mean log1p(f*(r-cost)) over window trades. Windows: each bad month,
BAD3 combined, REST26 (other 2026 months), Y26, PRE26, MAYJUL21_25
(same calendar months 2021-2025), ALL. Paired-by-seed wide-minus-center
exact decomposition per seed: dsum = dn*g_center + n_wide*dg (density
part + depth part; medians of parts need not add to median dsum).
Trials: 5 cells x 3 costs + 1 random control + fixed-window descriptive
layer. No parameter selected. Data cache_full5_v2 + bs_aligned_v2;
W4_DATA_DIR overrides base dir.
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
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
print(f'DATA814 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
print(f'CELLS814 fixed_from_799_804={CELLS} B_shuffle={B} (no grid rescan)')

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
            trades.append(dict(en=en, x=x, i=i, r=float(C[x, i]/bp-1), f=float(f), yr=int(yrs[en]),
                               ym=days[en][:7]))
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
    cum = np.concatenate([[0.0], np.cumsum(lg)])
    ddlog = cum - np.maximum.accumulate(cum)
    tr = int(np.argmin(ddlog)); pk = int(np.argmax(cum[:tr+1])) if tr > 0 else 0
    return float(np.exp(ddlog[tr])-1), float(ddlog[tr]), pk, tr

def streaks(lg):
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
        print(f"COST814 {tag} lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} cost={cost:.3%} med={s['med']:.4f} "
              f"p10={s['p10']:.4f} p90={s['p90']:.4f} dd_medseed={s['dd_medseed']:.4f} "
              f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr={s['ntr']} yr={json.dumps(s['yr'])}")
    runs = run(sig, 0.005)
    cells[tag]['runs'] = runs
    cells[tag]['logs'] = [np.array([np.log1p(t['f']*(t['r']-0.005)) for t in r['trades']]) for r in runs]
    cells[tag]['summ'] = summ(runs, 0.005)
    cells[tag]['g'] = float(np.median([x.mean() for x in cells[tag]['logs']]))
    cells[tag]['sd'] = float(np.median([x.std(ddof=1) for x in cells[tag]['logs']]))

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
print(f'EVENT814 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S, E)])
ew_yrs = yrs[S:E]
print(f"EW814 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = cells['center']['summ']['terms'] - rc['terms']
print(f"CTRL814 center w4_med={cells['center']['summ']['med']:.4f} rand_med={rc['med']:.4f} "
      f"diff_med={cells['center']['summ']['med']-rc['med']:.4f} paired_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds not independent)")


# ---- 814 bad-month density: BAD months fixed verbatim from 809 (2026-05..07) ----
BAD = ['2026-05', '2026-06', '2026-07']
def win_pred(name):
    if name in BAD: return lambda ym, yr: ym == name
    if name == 'BAD3': return lambda ym, yr: ym in BAD
    if name == 'REST26': return lambda ym, yr: yr == 2026 and ym not in BAD
    if name == 'Y26': return lambda ym, yr: yr == 2026
    if name == 'PRE26': return lambda ym, yr: yr < 2026
    if name == 'MAYJUL21_25': return lambda ym, yr: yr < 2026 and ym[5:7] in ('05','06','07')
    if name == 'ALL': return lambda ym, yr: True
    raise ValueError(name)
WINS = BAD + ['BAD3', 'REST26', 'Y26', 'PRE26', 'MAYJUL21_25', 'ALL']
win_tdays, win_mask_pref = {}, {}
for name in WINS:
    p = win_pred(name)
    td = [t for t in range(S, E) if p(days[t][:7], yrs[t])]
    win_tdays[name] = td
    mask = np.zeros(T); mask[td] = 1
    win_mask_pref[name] = np.concatenate([[0.0], np.cumsum(mask)])
    print(f"WINDAYS814 {name} trading_days={len(td)} first={days[td[0]]} last={days[td[-1]]}")

def win_metrics(c, name):
    p = win_pred(name); td = win_tdays[name]; pref = win_mask_pref[name]
    sig_n = sum(len(c['sig'].get(t, [])) for t in td)
    sig_days = sum(1 for t in td if t in c['sig'])
    per = []
    for r, lg in zip(c['runs'], c['logs']):
        idx = [k for k, t in enumerate(r['trades']) if p(t['ym'], t['yr'])]
        v = lg[idx]; trs = [r['trades'][k] for k in idx]
        exp_days = float(sum(pref[t['x']+1]-pref[t['en']] for t in trs))
        gaps = [trs[k+1]['en']-trs[k]['x']-1 for k in range(len(trs)-1)]
        per.append(dict(n=len(v), density10=len(v)/len(td)*10, exp_share=exp_days/len(td),
                        g=float(v.mean()) if len(v) else np.nan, sum=float(v.sum()),
                        loss_share=float(np.mean(v < 0)) if len(v) else np.nan,
                        mean_win=float(v[v > 0].mean()) if (v > 0).any() else np.nan,
                        mean_loss=float(v[v < 0].mean()) if (v < 0).any() else np.nan,
                        longest=max(streaks(v)) if streaks(v) else 0,
                        gap_med=float(np.median(gaps)) if gaps else np.nan,
                        term=float(np.exp(v.sum())) if len(v) else np.nan))
    med = lambda f: float(np.nanmedian([f(q) for q in per]))
    agg = {k: med(lambda q, k=k: q[k]) for k in per[0]}
    agg.update(sig_n=sig_n, sig_days=sig_days, sig_density10=sig_n/len(td)*10,
               sig_day_share=sig_days/len(td), tdays=len(td),
               n_per_sigday=agg['n']/sig_days if sig_days else np.nan)
    return per, agg

for tag, lo, hi, rp in CELLS:
    c = cells[tag]
    c['dd_med'] = float(np.median([dd_of_logs(lg)[0] for lg in c['logs']]))
    c['win'] = {}
    for name in WINS:
        per, agg = win_metrics(c, name)
        c['win'][name] = (per, agg)
        print(f"WIN814 {tag} {name} tdays={agg['tdays']} signals={agg['sig_n']} signal_days={agg['sig_days']} "
              f"sig_density_per10d={agg['sig_density10']:.2f} sig_day_share={agg['sig_day_share']:.3f} "
              f"n_med={agg['n']:.0f} density_per10d_med={agg['density10']:.2f} n_per_sigday_med={agg['n_per_sigday']:.3f} "
              f"exposure_share_med={agg['exp_share']:.3f} gap_med={agg['gap_med']:.1f} "
              f"g_med={agg['g']:.5f} sumlog_med={agg['sum']:.4f} term_med={agg['term']:.4f} "
              f"loss_share_med={agg['loss_share']:.3f} mean_win_med={agg['mean_win']:.4f} "
              f"mean_loss_med={agg['mean_loss']:.4f} longest_streak_med={agg['longest']:.0f}")
    a26 = c['win']['Y26'][1]; abad = c['win']['BAD3'][1]
    print(f"SHARE814 {tag} bad3_n_share_of_2026_med={abad['n']/a26['n']:.3f} "
          f"bad3_sumlog_med={abad['sum']:.4f} y26_sumlog_med={a26['sum']:.4f} "
          f"dd_actual_med={c['dd_med']:.4f} g_all_med={c['g']:.5f} signals={c['signals']} signal_days={c['signal_days']}")

# paired-by-seed wide minus center, exact decomposition dsum = dn*g_center + n_wide*dg
for name in BAD + ['BAD3', 'REST26']:
    cper = cells['center']['win'][name][0]
    for tag in ('wide1','wide2','wide3','wide4'):
        wper = cells[tag]['win'][name][0]
        dn = np.array([w['n']-q['n'] for w, q in zip(wper, cper)], dtype=float)
        dsum = np.array([w['sum']-q['sum'] for w, q in zip(wper, cper)])
        dg = np.array([w['g']-q['g'] for w, q in zip(wper, cper)])
        dexp = np.array([w['exp_share']-q['exp_share'] for w, q in zip(wper, cper)])
        dens_part = np.array([(w['n']-q['n'])*q['g'] for w, q in zip(wper, cper)])
        depth_part = np.array([w['n']*(w['g']-q['g']) for w, q in zip(wper, cper)])
        print(f"PAIR814 {tag}-center {name} dn_med={np.median(dn):.0f} dsumlog_med={np.median(dsum):.4f} "
              f"dg_med={np.median(dg):.5f} dexposure_med={np.median(dexp):.3f} "
              f"density_part_med={np.median(dens_part):.4f} depth_part_med={np.median(depth_part):.4f} "
              f"dsum_p10={np.percentile(dsum,10):.4f} dsum_p90={np.percentile(dsum,90):.4f} "
              f"share_seeds_dsum_neg={np.mean(dsum<0):.3f} (paired seed index, pools differ, descriptive)")

wide_tags = ('wide1', 'wide2', 'wide3', 'wide4')
for label, tags in (('wide4', wide_tags), ('center', ('center',))):
    gmed = lambda f: float(np.median([f(cells[t]) for t in tags]))
    for name in WINS:
        print(f"GROUPWIN814 {label} {name} signals_med={gmed(lambda c,n=name: c['win'][n][1]['sig_n']):.0f} "
              f"signal_days_med={gmed(lambda c,n=name: c['win'][n][1]['sig_days']):.0f} "
              f"sig_density_per10d_med={gmed(lambda c,n=name: c['win'][n][1]['sig_density10']):.2f} "
              f"sig_day_share_med={gmed(lambda c,n=name: c['win'][n][1]['sig_day_share']):.3f} "
              f"n_med={gmed(lambda c,n=name: c['win'][n][1]['n']):.0f} "
              f"density_per10d_med={gmed(lambda c,n=name: c['win'][n][1]['density10']):.2f} "
              f"n_per_sigday_med={gmed(lambda c,n=name: c['win'][n][1]['n_per_sigday']):.3f} "
              f"exposure_share_med={gmed(lambda c,n=name: c['win'][n][1]['exp_share']):.3f} "
              f"gap_med={gmed(lambda c,n=name: c['win'][n][1]['gap_med']):.1f} "
              f"g_med={gmed(lambda c,n=name: c['win'][n][1]['g']):.5f} "
              f"sumlog_med={gmed(lambda c,n=name: c['win'][n][1]['sum']):.4f} "
              f"term_med={gmed(lambda c,n=name: c['win'][n][1]['term']):.4f} "
              f"loss_share_med={gmed(lambda c,n=name: c['win'][n][1]['loss_share']):.3f} "
              f"mean_win_med={gmed(lambda c,n=name: c['win'][n][1]['mean_win']):.4f} "
              f"mean_loss_med={gmed(lambda c,n=name: c['win'][n][1]['mean_loss']):.4f} "
              f"longest_streak_med={gmed(lambda c,n=name: c['win'][n][1]['longest']):.0f}")
    print(f"GROUP814 {label} dd_actual_med={gmed(lambda c: c['dd_med']):.4f} g_all_med={gmed(lambda c: c['g']):.5f} "
          f"bad3_n_share_of_2026={gmed(lambda c: c['win']['BAD3'][1]['n']/c['win']['Y26'][1]['n']):.3f}")
print("TRIALS814 cells_fixed_from_799_804_809=5 costs_x3 bad_months_fixed_from_809=2026-05..07 "
      "windows=3_single_months+BAD3+REST26+Y26+PRE26+MAYJUL21_25+ALL random_control=1 "
      "paired_decomposition=4wide_x5windows no_grid_rescan=1 no_parameter_selected=1 no_shuffle_this_item=1")
print('NOTE814 paper only; bad-month density descriptive, picking any wide/center cell or month rule as new candidate is banned')
print('DONE814')
