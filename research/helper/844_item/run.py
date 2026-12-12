#!/usr/bin/env python3
"""844 W4 capacity: terminal value by capital tier under a 5%-of-turnover cap.

Question: W4 (center lo=0.960 hi=0.970 rp60<=0.50; wide1 0.952/0.976 as
reference) with position size capped at 5% of turnover, capital tiers
10k/100k/1M yuan, lot rounding (100 shares) included. Paper only.

Frozen W4 definitions copied verbatim from 831/826/824/819: signal = prior-day
limit-up R>=9.5%, no limit-up at t-2, main board, point-in-time isST excluded
at t-1, prior close>=3, rp60<=0.50, entry open/prior close in [lo,hi]; buy
entry open, sell next-day close (T+1), deferred exit_day verbatim (suspension
or limit-down close). 30 seeds, same random pick sequence across tiers/caps
(selection generated once per seed, sizing applied after).

Capacity rule (predeclared, no scan): shares =
floor(min(equity_at_entry, 0.05*amt[t-1]) / (open*100))*100, where amt is
bs_aligned_v2 'amt' = daily_bs.parquet amount in yuan (03_align_bs.py).
Prior-day amount is used because it is known before the entry open; using
entry-day full-day amount at the open would be lookahead, so entry-day amt is
printed only as a labelled lookahead diagnostic. Uncapped variant (lot+equity
only) isolates the cap effect. Equity compounds in yuan; invested fraction
f=shares*open/equity; per-trade equity multiplier 1+f*(r-cost), cost on
invested part only (831 engine form). shares==0 -> trade skipped, cash held,
does not block later signals (831 free2 semantics). Exit-side capacity is
checked descriptively (shares*exit_close vs 5% of exit-day amt) but NOT
enforced in the primary path. Anchor: 831 fixed-CAP=10k lot_frac engine
reproduced for the P2 table. Data cache_full5_v2+bs_aligned_v2; W4_DATA_DIR
overrides base dir.
"""
import os, json, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT844 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
AMT = b['amt'].astype(float)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA844 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} '
      f'amt_field=bs_aligned_v2.amt(daily_bs.amount,yuan) amt_finite={np.isfinite(AMT).mean():.4f} '
      f'amt_median_finite={np.nanmedian(AMT):.0f}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW844 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (831 loop verbatim)')
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)

_exit = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit: return _exit[key]
    x = en+1
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x,i]) else None
    _exit[key] = res; return res

cand = {}; funnel = dict(base=0, rp50=0)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx = np.where(base)[0]; funnel['base'] += len(idx)
    if len(idx):
        op = O[t, idx]/Cf[t-1, idx]
        m = rp60[t-1, idx] <= 0.50
        funnel['rp50'] += int(m.sum())
        if m.any(): cand[t] = (idx[m], op[m])
print(f'FUNNEL844 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG844 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()}')

# signal-pool turnover context (prior-day amt of every signal)
for tag, sig in sigs.items():
    a_prev = np.array([AMT[t-1, i] for t, v in sig.items() for i in v], dtype=float)
    a_entry = np.array([AMT[t, i] for t, v in sig.items() for i in v], dtype=float)
    for nm, a in (('amt_prev', a_prev), ('amt_entry', a_entry)):
        fin = a[np.isfinite(a)]
        print(f'AMT844 {tag} {nm} n={len(a)} finite={len(fin)} nan={len(a)-len(fin)} '
              f'p10={np.percentile(fin,10):.0f} p25={np.percentile(fin,25):.0f} median={np.median(fin):.0f} '
              f'p75={np.percentile(fin,75):.0f} p90={np.percentile(fin,90):.0f} min={fin.min():.0f} '
              f'cap5pct_median={0.05*np.median(fin):.0f} cap5pct_p10={0.05*np.percentile(fin,10):.0f}')

# selection sequences per seed (831 engine): list of (en, x, i), cap-independent
def select(sig, seed):
    rng = np.random.default_rng(seed); tl = []; free = S
    for en in sorted(sig):
        if en < S or en >= E or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en,i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    return tl

# anchor: 831 fixed CAP=10k lot_frac engine
CAP = 10_000.0
def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

def run_anchor(sig, cost):
    out = []
    for sd in range(30):
        trades, free2 = [], S
        for en, x, i in select(sig, sd):
            if en < free2: continue
            f = lot_frac(O[en,i])
            if f <= 0: continue
            trades.append(dict(en=en, r=float(C[x,i]/O[en,i]-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs]); dds = []
    for r in runs:
        cv = np.array(r['curve']); dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)))
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.nanmedian([float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan])) for r in runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd_med=float(np.median(dds)),
                seg=seg, yr=yr, ntr=int(np.median([len(r['trades']) for r in runs])))

for tag in ('center', 'wide1'):
    for cost in (0.0025, 0.005, 0.01):
        s = summ(run_anchor(sigs[tag], cost), cost)
        print(f"ANCHOR844 {tag} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"dd_median30={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"ntr={s['ntr']} yr={json.dumps(s['yr'])} (831 fixed10k lot_frac)")

# capacity engine: equity in yuan, lot rounding, optional 5% cap
def run_cap(sig, cost, cap0, cap_frac=None, amt_lag=1):
    """cap_frac None = uncapped (lot+equity only). amt_lag 1 = prior-day amt
    (primary, known at open); 0 = entry-day amt (lookahead diagnostic)."""
    out = []
    for sd in range(30):
        eq = float(cap0); curve = [1.0]; trades = []; free2 = S
        n_bind = n_skip = n_amt_nan = n_exit_exceed = n_exit_amt_nan = 0
        fs, cap_ratios = [], []
        for en, x, i in select(sig, sd):
            if en < free2: continue
            bp = float(O[en,i])
            budget = eq
            if cap_frac is not None:
                a = AMT[en-amt_lag, i]
                if not np.isfinite(a):
                    n_amt_nan += 1; n_skip += 1; continue
                cap_yuan = cap_frac*float(a)
                cap_ratios.append(cap_yuan/eq)
                if cap_yuan < eq: n_bind += 1
                budget = min(eq, cap_yuan)
            sh = int(budget//(bp*100))*100
            if sh <= 0:
                n_skip += 1; continue
            f = sh*bp/eq; fs.append(f)
            r = float(C[x,i]/bp-1)
            # exit-side descriptive check vs 5% of exit-day amt (not enforced)
            ax = AMT[x, i]
            if np.isfinite(ax):
                if sh*float(C[x,i]) > 0.05*float(ax): n_exit_exceed += 1
            else:
                n_exit_amt_nan += 1
            trades.append(dict(en=en, r=r, f=float(f), yr=int(yrs[en])))
            eq *= 1+f*(r-cost); curve.append(eq/cap0); free2 = x+1
        out.append(dict(term=eq/cap0, final_yuan=eq, trades=trades, curve=curve,
                        n_bind=n_bind, n_skip=n_skip, n_amt_nan=n_amt_nan,
                        n_exit_exceed=n_exit_exceed, n_exit_amt_nan=n_exit_amt_nan,
                        f_med=float(np.median(fs)) if fs else float('nan'),
                        cap_ratio_med=float(np.median(cap_ratios)) if cap_ratios else float('nan')))
    return out

def cap_line(tag, label, runs, cost):
    s = summ(runs, cost)
    med = lambda k: float(np.median([r[k] for r in runs]))
    print(f"CAP844 {tag} {label} cost={cost:.3%} term_med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
          f"final_yuan_med={med('final_yuan'):.0f} dd_median30={s['dd_med']:.4f} "
          f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} ntr_med={s['ntr']} "
          f"bind_med={med('n_bind'):.1f} skip_med={med('n_skip'):.1f} amt_nan_skip_med={med('n_amt_nan'):.1f} "
          f"f_median_of_medians={float(np.median([r['f_med'] for r in runs])):.4f} "
          f"cap_over_equity_median_of_medians={float(np.median([r['cap_ratio_med'] for r in runs])):.4f} "
          f"exit_exceed5pct_med={med('n_exit_exceed'):.1f} exit_amt_nan_med={med('n_exit_amt_nan'):.1f} "
          f"yr={json.dumps(s['yr'])}")
    return s

TIERS = [(10_000, '10k'), (100_000, '100k'), (1_000_000, '1M')]
for tag in ('center', 'wide1'):
    for cap0, tname in TIERS:
        for cost in (0.0025, 0.005, 0.01):
            cap_line(tag, f'tier={tname} cap5pct_amt_prev', run_cap(sigs[tag], cost, cap0, 0.05, 1), cost)
        cap_line(tag, f'tier={tname} uncapped_lot_only', run_cap(sigs[tag], 0.005, cap0, None), 0.005)
        cap_line(tag, f'tier={tname} cap5pct_amt_entry_LOOKAHEAD_diag', run_cap(sigs[tag], 0.005, cap0, 0.05, 0), 0.005)

# event layer + weekly t + equal-weight control (831 verbatim, for P2)
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1)))
cr = np.array([r for _, r in cev]); wk = {}
for t, r in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT844 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW844 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

print('TRIALS844 tiers=3(10k/100k/1M) cap=5pct_fixed costs_x3 center+wide1 uncapped_control=1 '
      'amt_entry_lookahead_diag=1 no_cap_fraction_scan=1 no_parameter_selected=1')
print('NOTE844 paper only; capacity description, no new candidate, exit-side cap checked not enforced')
print('DONE844')
