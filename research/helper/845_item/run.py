#!/usr/bin/env python3
"""845 W4 terminal after removing best 3 months / best 5 trades (anti-luck).

Paper only, descriptive ex-post stress. Frozen W4 definitions copied verbatim
from 831/826/824/819: center (lo=0.960 hi=0.970 rp60<=0.50) primary cell,
wide1 (0.952,0.976,0.50) companion; signal prior-day limit-up R>=9.5%, no
limit-up at t-2, main board, point-in-time isST excluded at t-1, prior
close>=3, entry open/prior close in [lo,hi], buy entry open, sell next-day
close (T+1), deferred exit_day verbatim (suspension / limit-down close).
Portfolio engine verbatim: CAP=10000 lot rounding, one position, sequential
non-overlap, 30 seeds (0-29) random pick among same-day signals, costs
0.25%/0.5%/1% round-trip deducted per trade as f*(r-cost).

Exclusion definitions fixed before running (no scan):
- Per seed path, trade multiplier m_j = 1 + f_j*(r_j - cost).
- excl_best5: drop the 5 executed trades with largest m_j in that seed.
- excl_best3mo: group executed trades by entry calendar month (YYYY-MM),
  month factor = prod m_j in month; drop ALL trades in the 3 months with
  largest month factor in that seed.
- excl_both: union of the two dropped sets.
Dropped trades are replaced by cash (multiplier 1); the path is NOT re-run,
freed capital is NOT redeployed and no substitute signal is taken. This is an
ex-post luck-concentration stress, not a tradable rule and not a filter.
Data cache_full5_v2+bs_aligned_v2; W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT845 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA845 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW845 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (819/824/826/831 loop verbatim)')
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0

_exit = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit: return _exit[key]
    x = en+1
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x,i]) else None
    _exit[key] = res; return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

cand = {}; funnel = dict(base=0, rp50=0)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx = np.where(base)[0]; funnel['base'] += len(idx)
    if len(idx):
        op = O[t, idx]/Cf[t-1, idx]
        m = rp60[t-1, idx] <= 0.50
        funnel['rp50'] += int(m.sum())
        if m.any(): cand[t] = (idx[m], op[m])
print(f'FUNNEL845 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG845 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()} '
          f'days_kge8={int((ks>=8).sum())} sig_on_kge8={int(ks[ks>=8].sum())}')

# portfolio engine verbatim from 831 (extra bookkeeping fields only)
def run(sig, cost, seeds=range(30)):
    out = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = S
        for en in sorted(sig):
            if en < S or en >= E or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en,i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, x=x, i=i, sym=syms[i], date=days[en],
                               month=days[en][:7], r=float(C[x,i]/bp-1), f=float(f),
                               yr=int(yrs[en]), deferred=int(x>en+1)))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def variant_terms(runs, cost, variant):
    """Return per-seed dicts with terminal/dd/seg/yr after exclusion."""
    out = []
    for r in runs:
        trs = r['trades']
        mult = np.array([1+t['f']*(t['r']-cost) for t in trs])
        drop = set()
        if variant in ('excl_best5', 'excl_both'):
            drop |= set(np.argsort(-mult)[:5].tolist())
        if variant in ('excl_best3mo', 'excl_both'):
            mf = defaultdict(float); cnt = Counter()
            for j, t in enumerate(trs):
                mf[t['month']] += np.log(mult[j]); cnt[t['month']] += 1
            top3 = sorted(mf, key=lambda mo: -mf[mo])[:3]
            drop |= {j for j, t in enumerate(trs) if t['month'] in top3}
        keep = [j for j in range(len(trs)) if j not in drop]
        eq, curve = 1.0, [1.0]
        for j in keep:
            eq *= mult[j]; curve.append(eq)
        cv = np.array(curve)
        seg = {}
        for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = [mult[j] for j in keep if m(trs[j]['yr'])]
            seg[nm] = float(np.prod(vals)) if vals else float('nan')
        yr = {}
        for y in range(2021, 2027):
            vals = [mult[j] for j in keep if trs[j]['yr'] == y]
            yr[y] = float(np.prod(vals)) if vals else float('nan')
        out.append(dict(term=eq, dd=float(np.min(cv/np.maximum.accumulate(cv)-1)),
                        seg=seg, yr=yr, n_drop=len(drop), n_keep=len(keep),
                        drop_idx=sorted(drop)))
    return out

def summ_var(base_runs, var_runs):
    terms = np.array([r['term'] for r in var_runs])
    base = np.array([r['term'] for r in base_runs])
    ratio = terms/base
    logshare = 1 - np.log(terms)/np.log(base)  # share of log terminal removed
    seg = {nm: float(np.nanmedian([r['seg'][nm] for r in var_runs])) for nm in ('21-23','24-26')}
    yr = {}
    for y in range(2021, 2027):
        vals = [r['yr'][y] for r in var_runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),
                dd_med=float(np.median([r['dd'] for r in var_runs])),
                seg=seg, yr=yr, ratio_med=float(np.median(ratio)),
                ratio_p10=float(np.percentile(ratio,10)),
                logshare_med=float(np.median(logshare)),
                n_drop_med=float(np.median([r['n_drop'] for r in var_runs])),
                frac_gt1=float(np.mean(terms > 1)), frac_gt2=float(np.mean(terms > 2)))

VARIANTS = ('baseline', 'excl_best5', 'excl_best3mo', 'excl_both')
for tag in ('center', 'wide1'):
    for cost in (0.0025, 0.005, 0.01):
        runs = run(sigs[tag], cost)
        for variant in VARIANTS:
            vr = variant_terms(runs, cost, variant)
            s = summ_var(runs, vr)
            print(f"EXCL845 {tag} cost={cost:.3%} variant={variant} med={s['med']:.4f} "
                  f"p10={s['p10']:.4f} p90={s['p90']:.4f} dd_median30={s['dd_med']:.4f} "
                  f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
                  f"ratio_to_base_med={s['ratio_med']:.4f} ratio_p10={s['ratio_p10']:.4f} "
                  f"logshare_removed_med={s['logshare_med']:.4f} "
                  f"n_drop_median30={s['n_drop_med']:.1f} frac_seeds_term_gt1={s['frac_gt1']:.4f} "
                  f"frac_seeds_term_gt2={s['frac_gt2']:.4f} yr={json.dumps(s['yr'])}")

# composition at 0.5% cost: which months / trades get dropped
for tag in ('center', 'wide1'):
    cost = 0.005
    runs = run(sigs[tag], cost)
    mo_counter = Counter(); mo_factor = defaultdict(list); mo_ntr = defaultdict(list)
    best5_r, best5_sym, best5_date, best5_month = [], Counter(), Counter(), Counter()
    n_months = []
    for r in runs:
        trs = r['trades']
        mult = np.array([1+t['f']*(t['r']-cost) for t in trs])
        mf = defaultdict(float); cnt = Counter()
        for j, t in enumerate(trs):
            mf[t['month']] += np.log(mult[j]); cnt[t['month']] += 1
        n_months.append(len(mf))
        for mo in sorted(mf, key=lambda mo: -mf[mo])[:3]:
            mo_counter[mo] += 1; mo_factor[mo].append(float(np.exp(mf[mo]))); mo_ntr[mo].append(cnt[mo])
        for j in np.argsort(-mult)[:5]:
            t = trs[int(j)]; best5_r.append(t['r']); best5_sym[t['sym']] += 1
            best5_date[t['date']] += 1; best5_month[t['month']] += 1
    print(f'COMP845 {tag} cost=0.500% distinct_entry_months_median30={float(np.median(n_months)):.1f} '
          f'distinct_top3_months_across_seeds={len(mo_counter)} top3_slots=90')
    for mo, c in mo_counter.most_common(12):
        print(f'  TOPMO845 {tag} month={mo} in_top3_seeds={c}/30 '
              f'month_factor_median_when_top3={float(np.median(mo_factor[mo])):.4f} '
              f'trades_in_month_median={float(np.median(mo_ntr[mo])):.1f}')
    br = np.array(best5_r)
    print(f'COMP845 {tag} best5_slots=150 best5_gross_r mean={br.mean():.4f} median={np.median(br):.4f} '
          f'min={br.min():.4f} max={br.max():.4f} distinct_syms={len(best5_sym)} '
          f'distinct_entry_dates={len(best5_date)} distinct_months={len(best5_month)}')
    print(f'  BEST5MO845 {tag} by_month_top={best5_month.most_common(8)}')
    print(f'  BEST5SYM845 {tag} by_sym_top={best5_sym.most_common(8)}')

# event layer anchors for P2 (831 verbatim fields, center)
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1), int(x>t+1)))
cr = np.array([r for _, r, _ in cev]); wk = {}
for t, r, _ in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y, w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT845 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'deferred={sum(d for _,_,d in cev)} weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S, E)])
ewy = yrs[S:E]
print(f'EW845 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')
# EW anti-luck reference: drop its best 3 calendar months (daily-rebalanced path)
ew_month = defaultdict(float)
for k, t in enumerate(range(S, E)):
    ew_month[days[t][:7]] += np.log1p(ew[k])
top3ew = sorted(ew_month, key=lambda mo: -ew_month[mo])[:3]
ew_excl = float(np.exp(sum(v for mo, v in ew_month.items() if mo not in top3ew)))
print(f'EW845 excl_best3mo term={ew_excl:.4f} top3_months={[(mo, round(float(np.exp(ew_month[mo])),4)) for mo in top3ew]} '
      f'distinct_months={len(ew_month)}')

print('TRIALS845 cells_fixed_from_831=center+wide1 costs_x3 variants=baseline+excl_best5+excl_best3mo+excl_both_union '
      'exclusion_sizes_fixed_by_item=3mo/5trades no_grid_rescan=1 no_parameter_selected=1 ex_post_only_not_tradable=1 no_shuffle_this_item=1')
print('NOTE845 paper only; ex-post removal stress, dropped trades replaced by cash, no redeployment, no filter/candidate may be drawn')
print('DONE845')
