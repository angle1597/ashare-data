#!/usr/bin/env python3
"""809 W4 wide-band 2026 clustering composition. Paper only, descriptive.

804: order-shuffle max-DD wide group median -44.20% vs actual -50.92%
(clustering value 6.72pp), center -31.28% vs -32.47% (1.19pp).
809 only describes the composition of that clustering segment: trade
counts / month composition of calendar-2026 entries (804: DD troughs
27-30/30 seeds in 2026, 2026 yearly g negative in all 5 cells) and of
the max-DD window, wide 4 cells vs center. Ban: no picking best cell,
no new candidate/rule, no upgrade to paper tracking.
Method predeclared: cells fixed verbatim from 799/804 (center + churn-out
wide 4, no grid rescan), same W4 engine as 768/799/804 (prior-day
limit-up R>=9.5%, no limit-up at t-2, next-day open in [lo,hi] of prior
close, rp60 cap, point-in-time isST, price>=3, main board, buy at open,
sell next-day close T+1, suspension/limit-down close deferred, 10k
single ticket 100-share lots, two-stage pick), 30 seeds, cost 0.5% main
(+0.25/1% tiers for P2). Shuffle replication uses the identical RNG
scheme/draw order as 804 so -44.20%/-31.28% reproduce exactly.
Added descriptive layer (no new parameter selected):
 - 2026 segment vs pre-2026: n, share of n, g, loss share, win/loss
   means, sum log, share of total negative/positive log sums, longest
   losing streak inside segment, exposure share and entry gap in 2026;
 - 2026 monthly composition 2026-01..2026-11 (entry month): per-month
   n / g / loss share / sum log (30-seed medians), top-3-month n share,
   count of months with g<0, worst month g;
 - max-DD window month composition: window n, distinct entry months,
   top-month share, median-seed window month counts;
 - month-scale shuffle decomposition on realized log-returns
   (descriptive, not tradable), B=1000 per cell per seed, separate RNG:
   (i) month-block shuffle: permute contiguous entry-month blocks,
       within-month order kept; (ii) within-month shuffle: permute
       inside each month block only, month order kept. Full shuffle
       (804 replication) is the reference.
 - 2026-only segment terminal/DD and pre-2026-only DD (truncated paths,
   descriptive).
Trials: 5 cells x 3 costs + 1 random control + shuffle paths
(5 cells x 30 seeds x 1000 x 3 variants, nested, not independent).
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
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
print(f'DATA809 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
print(f'CELLS809 fixed_from_799_804={CELLS} B_shuffle={B} (no grid rescan)')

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
        print(f"COST809 {tag} lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} cost={cost:.3%} med={s['med']:.4f} "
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
print(f'EVENT809 center n={len(evr)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} '
      f'weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S, E)])
ew_yrs = yrs[S:E]
print(f"EW809 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f}")
rc = summ(run(pool, 0.005, seed0=1000, entry_days=list(sig_c)), 0.005)
diff = cells['center']['summ']['terms'] - rc['terms']
print(f"CTRL809 center w4_med={cells['center']['summ']['med']:.4f} rand_med={rc['med']:.4f} "
      f"diff_med={cells['center']['summ']['med']-rc['med']:.4f} paired_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (30 seeds not independent)")

# ---- 2026 clustering-segment composition (30 seeds, cost 0.5%) ----
MONTHS26 = [f'2026-{m:02d}' for m in range(1, 12)]
S26 = didx[[x for x in days if x >= '2026-01-01'][0]]
WIN26_TDAYS = E - S26
for tag, lo, hi, rp in CELLS:
    c = cells[tag]; runs, logs = c['runs'], c['logs']
    terms = np.array([r['term'] for r in runs])
    med_seed = int(np.argsort(terms)[len(terms)//2]); c['med_seed'] = med_seed
    per = []
    for r, lg in zip(runs, logs):
        trs = r['trades']
        m26 = np.array([t['yr'] == 2026 for t in trs])
        seg = {}
        for nm, m in (('y26', m26), ('pre26', ~m26)):
            v = lg[m]
            seg[nm] = dict(n=len(v), g=float(v.mean()) if len(v) else np.nan,
                           loss_share=float(np.mean(v < 0)) if len(v) else np.nan,
                           mean_win=float(v[v > 0].mean()) if (v > 0).any() else np.nan,
                           mean_loss=float(v[v < 0].mean()) if (v < 0).any() else np.nan,
                           sum=float(v.sum()), neg_sum=float(v[v < 0].sum()),
                           pos_sum=float(v[v > 0].sum()),
                           longest=max(streaks(v)) if streaks(v) else 0,
                           term=float(np.exp(v.sum())) if len(v) else np.nan,
                           dd=dd_of_logs(v)[0] if len(v) else np.nan)
        dd, ddlog, pk, tr = dd_of_logs(lg)
        win_months = Counter(t['ym'] for t in trs[pk:tr])
        trs26 = [t for t in trs if t['yr'] == 2026]
        gaps26 = [trs26[k+1]['en']-trs26[k]['x']-1 for k in range(len(trs26)-1)]
        mon = {}
        for ym in MONTHS26:
            v = np.array([lg[k] for k, t in enumerate(trs) if t['ym'] == ym])
            mon[ym] = dict(n=len(v), g=float(v.mean()) if len(v) else np.nan,
                           loss_share=float(np.mean(v < 0)) if len(v) else np.nan,
                           sum=float(v.sum()))
        ns = np.array([mon[ym]['n'] for ym in MONTHS26], dtype=float)
        gs = np.array([mon[ym]['g'] for ym in MONTHS26])
        per.append(dict(n=len(lg), dd=dd, seg=seg, mon=mon,
                        n26_share=float(m26.mean()),
                        neg_share26=seg['y26']['neg_sum']/(seg['y26']['neg_sum']+seg['pre26']['neg_sum']),
                        pos_share26=seg['y26']['pos_sum']/(seg['y26']['pos_sum']+seg['pre26']['pos_sum']),
                        win_n=tr-pk, win_months=win_months,
                        win_distinct_months=len(win_months),
                        win_top_month_share=(max(win_months.values())/(tr-pk)) if tr > pk else np.nan,
                        win_n26=sum(1 for t in trs[pk:tr] if t['yr'] == 2026),
                        hold26=sum(t['x']-t['en']+1 for t in trs26),
                        gap26_med=float(np.median(gaps26)) if gaps26 else np.nan,
                        top3_month_n_share=float(np.sort(ns)[-3:].sum()/ns.sum()) if ns.sum() else np.nan,
                        months_g_neg=int(np.sum(gs < 0)), months_present=int(np.sum(ns > 0)),
                        worst_month_g=float(np.nanmin(gs)) if np.isfinite(gs).any() else np.nan,
                        best_month_g=float(np.nanmax(gs)) if np.isfinite(gs).any() else np.nan))
    c['per'] = per
    med = lambda f: float(np.nanmedian([f(p) for p in per]))
    c['agg'] = dict(
        n=med(lambda p: p['n']), dd=med(lambda p: p['dd']),
        n26=med(lambda p: p['seg']['y26']['n']), n26_share=med(lambda p: p['n26_share']),
        g26=med(lambda p: p['seg']['y26']['g']), gpre=med(lambda p: p['seg']['pre26']['g']),
        loss26=med(lambda p: p['seg']['y26']['loss_share']),
        losspre=med(lambda p: p['seg']['pre26']['loss_share']),
        mean_win26=med(lambda p: p['seg']['y26']['mean_win']),
        mean_loss26=med(lambda p: p['seg']['y26']['mean_loss']),
        sum26=med(lambda p: p['seg']['y26']['sum']),
        neg_share26=med(lambda p: p['neg_share26']), pos_share26=med(lambda p: p['pos_share26']),
        longest26=med(lambda p: p['seg']['y26']['longest']),
        term26=med(lambda p: p['seg']['y26']['term']), dd26only=med(lambda p: p['seg']['y26']['dd']),
        ddpreonly=med(lambda p: p['seg']['pre26']['dd']),
        win_n=med(lambda p: p['win_n']), win_distinct_months=med(lambda p: p['win_distinct_months']),
        win_top_month_share=med(lambda p: p['win_top_month_share']),
        win_n26_share=med(lambda p: p['win_n26']/p['win_n'] if p['win_n'] else np.nan),
        exposure26=med(lambda p: p['hold26'])/WIN26_TDAYS, gap26_med=med(lambda p: p['gap26_med']),
        top3_month_n_share=med(lambda p: p['top3_month_n_share']),
        months_g_neg=med(lambda p: p['months_g_neg']), months_present=med(lambda p: p['months_present']),
        worst_month_g=med(lambda p: p['worst_month_g']), best_month_g=med(lambda p: p['best_month_g']))
    a = c['agg']; mp = per[med_seed]
    print(f"CLUSTER809 {tag} lo={lo:.3f} hi={hi:.3f} rp={rp:.2f} signals={c['signals']} signal_days={c['signal_days']} "
          f"ntr_med={a['n']:.0f} g={c['g']:.5f} sd_l={c['sd']:.4f} dd_across_seeds_med={a['dd']:.4f} "
          f"n2026_med={a['n26']:.0f} n2026_share={a['n26_share']:.3f} g2026_med={a['g26']:.5f} gpre2026_med={a['gpre']:.5f} "
          f"loss_share2026={a['loss26']:.3f} loss_share_pre2026={a['losspre']:.3f} "
          f"mean_win2026={a['mean_win26']:.4f} mean_loss2026={a['mean_loss26']:.4f} sumlog2026_med={a['sum26']:.4f} "
          f"neg_sum_share2026={a['neg_share26']:.3f} pos_sum_share2026={a['pos_share26']:.3f} "
          f"longest_streak2026_med={a['longest26']:.0f} term2026only_med={a['term26']:.4f} "
          f"dd2026only_med={a['dd26only']:.4f} dd_pre2026only_med={a['ddpreonly']:.4f} "
          f"exposure2026={a['exposure26']:.3f} gap2026_med={a['gap26_med']:.1f}")
    print(f"WINMON809 {tag} medseed={med_seed} win_n_med={a['win_n']:.0f} win_distinct_months_med={a['win_distinct_months']:.0f} "
          f"win_top_month_share_med={a['win_top_month_share']:.3f} win_n2026_share_med={a['win_n26_share']:.3f} "
          f"medseed_win_months={dict(sorted(mp['win_months'].items()))}")
    c['mon_agg'] = {}
    for ym in MONTHS26:
        ma = dict(n=med(lambda p, ym=ym: p['mon'][ym]['n']),
                  g=med(lambda p, ym=ym: p['mon'][ym]['g']),
                  loss_share=med(lambda p, ym=ym: p['mon'][ym]['loss_share']),
                  sum=med(lambda p, ym=ym: p['mon'][ym]['sum']))
        c['mon_agg'][ym] = ma
        print(f"MONTH809 {tag} {ym} n_med={ma['n']:.0f} g_med={ma['g']:.5f} "
              f"loss_share_med={ma['loss_share']:.3f} sumlog_med={ma['sum']:.4f}")
    print(f"MONCONC809 {tag} top3_month_n_share_med={a['top3_month_n_share']:.3f} "
          f"months_present_med={a['months_present']:.0f} months_g_neg_med={a['months_g_neg']:.0f} "
          f"worst_month_g_med={a['worst_month_g']:.5f} best_month_g_med={a['best_month_g']:.5f}")

# ---- shuffle: 804 replication + month-scale decomposition ----
for ci, (tag, lo, hi, rp) in enumerate(CELLS):
    c = cells[tag]
    actual, shuf, block, within = [], [], [], []
    for sd, (r, lg) in enumerate(zip(c['runs'], c['logs'])):
        actual.append(dd_of_logs(lg)[0])
        rng = np.random.default_rng(804_000_000 + ci*10000 + sd)  # identical to 804
        sh = []
        for _ in range(B):
            rng.choice(len(lg), size=min(K_EQ, len(lg)), replace=False)  # 804 draw order kept
            sh.append(dd_of_logs(rng.permutation(lg))[0])
        shuf.append(float(np.median(sh)))
        yms = [t['ym'] for t in r['trades']]
        blocks = []
        for k, ym in enumerate(yms):
            if k == 0 or ym != yms[k-1]: blocks.append([])
            blocks[-1].append(k)
        rng2 = np.random.default_rng(809_000_000 + ci*10000 + sd)
        bl, wi = [], []
        for _ in range(B):
            order = [k for bi in rng2.permutation(len(blocks)) for k in blocks[bi]]
            bl.append(dd_of_logs(lg[order])[0])
            order2 = [k for blk in blocks for k in rng2.permutation(blk)]
            wi.append(dd_of_logs(lg[order2])[0])
        block.append(float(np.median(bl))); within.append(float(np.median(wi)))
    c['cf'] = dict(actual=float(np.median(actual)), shuffle=float(np.median(shuf)),
                   block=float(np.median(block)), within=float(np.median(within)),
                   cluster_pp_med=float(np.median(np.array(shuf)-np.array(actual))),
                   cluster_pp_p10=float(np.percentile(np.array(shuf)-np.array(actual), 10)),
                   cluster_pp_p90=float(np.percentile(np.array(shuf)-np.array(actual), 90)),
                   block_pp_med=float(np.median(np.array(block)-np.array(actual))),
                   within_pp_med=float(np.median(np.array(within)-np.array(actual))))
    f = c['cf']
    print(f"SHUFFLE809 {tag} actual_dd_med={f['actual']:.4f} shuffle_dd_med={f['shuffle']:.4f} "
          f"cluster_pp_med={f['cluster_pp_med']:.4f} cluster_pp_p10={f['cluster_pp_p10']:.4f} "
          f"cluster_pp_p90={f['cluster_pp_p90']:.4f} month_block_shuffle_dd_med={f['block']:.4f} "
          f"block_pp_med={f['block_pp_med']:.4f} within_month_shuffle_dd_med={f['within']:.4f} "
          f"within_pp_med={f['within_pp_med']:.4f} (counterfactuals on realized logs, not tradable)")

wide_tags = ('wide1', 'wide2', 'wide3', 'wide4')
for label, tags in (('wide4', wide_tags), ('center', ('center',))):
    gmed = lambda f: float(np.median([f(cells[t]) for t in tags]))
    print(f"GROUP809 {label} n_cells={len(tags)} ntr_med={gmed(lambda c: c['agg']['n']):.0f} "
          f"g_med={gmed(lambda c: c['g']):.5f} dd_med={gmed(lambda c: c['agg']['dd']):.4f} "
          f"shuffle_dd_med={gmed(lambda c: c['cf']['shuffle']):.4f} cluster_pp_med={gmed(lambda c: c['cf']['cluster_pp_med']):.4f} "
          f"block_dd_med={gmed(lambda c: c['cf']['block']):.4f} block_pp_med={gmed(lambda c: c['cf']['block_pp_med']):.4f} "
          f"within_dd_med={gmed(lambda c: c['cf']['within']):.4f} within_pp_med={gmed(lambda c: c['cf']['within_pp_med']):.4f} "
          f"n2026_med={gmed(lambda c: c['agg']['n26']):.0f} n2026_share_med={gmed(lambda c: c['agg']['n26_share']):.3f} "
          f"g2026_med={gmed(lambda c: c['agg']['g26']):.5f} gpre2026_med={gmed(lambda c: c['agg']['gpre']):.5f} "
          f"loss2026_med={gmed(lambda c: c['agg']['loss26']):.3f} neg_share2026_med={gmed(lambda c: c['agg']['neg_share26']):.3f} "
          f"pos_share2026_med={gmed(lambda c: c['agg']['pos_share26']):.3f} longest2026_med={gmed(lambda c: c['agg']['longest26']):.0f} "
          f"term2026_med={gmed(lambda c: c['agg']['term26']):.4f} dd2026only_med={gmed(lambda c: c['agg']['dd26only']):.4f} "
          f"ddpreonly_med={gmed(lambda c: c['agg']['ddpreonly']):.4f} exposure2026_med={gmed(lambda c: c['agg']['exposure26']):.3f} "
          f"gap2026_med={gmed(lambda c: c['agg']['gap26_med']):.1f} win_n_med={gmed(lambda c: c['agg']['win_n']):.0f} "
          f"win_months_med={gmed(lambda c: c['agg']['win_distinct_months']):.0f} "
          f"win_top_month_share_med={gmed(lambda c: c['agg']['win_top_month_share']):.3f} "
          f"top3_month_n_share_med={gmed(lambda c: c['agg']['top3_month_n_share']):.3f} "
          f"months_g_neg_med={gmed(lambda c: c['agg']['months_g_neg']):.0f} "
          f"worst_month_g_med={gmed(lambda c: c['agg']['worst_month_g']):.5f}")
    for ym in MONTHS26:
        print(f"GROUPMONTH809 {label} {ym} n_med={gmed(lambda c, ym=ym: c['mon_agg'][ym]['n']):.0f} "
              f"g_med={gmed(lambda c, ym=ym: c['mon_agg'][ym]['g']):.5f} "
              f"loss_share_med={gmed(lambda c, ym=ym: c['mon_agg'][ym]['loss_share']):.3f} "
              f"sumlog_med={gmed(lambda c, ym=ym: c['mon_agg'][ym]['sum']):.4f}")
print(f"TRIALS809 cells_fixed_from_799_804=5 costs_x3 shuffle_paths_per_variant=5x30x{B} "
      f"variants=full_shuffle_804_replication/month_block/within_month random_control=1 "
      f"no_grid_rescan=1 no_parameter_selected=1")
print('NOTE809 paper only; 2026 clustering composition descriptive, picking any wide/center cell as new candidate is banned')
print('DONE809')
