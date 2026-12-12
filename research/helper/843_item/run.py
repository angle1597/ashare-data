#!/usr/bin/env python3
"""843 W4 single-side slippage stress: 0.5%/1%/1.5% per side.

Engine/signal/exit copied verbatim from 831 (which copied 826/824/819):
center lo=0.960 hi=0.970 rp60<=0.50 (primary), wide1 lo=0.952 hi=0.976
rp60<=0.50 (neighbourhood). Signal: prior-day limit-up R>=9.5%, no limit-up
at t-2, main board, point-in-time isST excluded at t-1, prior close>=3,
rp60<=0.50, entry open/prior close in [lo,hi]. Buy entry open, sell next-day
close (T+1); deferred exit if close missing (suspension) or limit-down close.
30 seeds, single stock, CAP=10000 lot rounding, occupancy unchanged by cost.

COST CONVENTIONS (the point of this item):
- OLD (831 P2): round-trip cost c_rt deducted ONCE per trade:
    factor = 1 + f*(r - c_rt),  c_rt in {0.25%,0.5%,1%}.
  So old "0.5% cost" = 0.5% TOTAL round trip, NOT 0.5% per side.
- NEW primary (slip_only): single-side slippage s on BOTH legs, replacing
  the old round-trip deduction (all-in friction = slippage only):
    buy price = O*(1+s), sell price = C_exit*(1-s)
    r_s = (1+r)*(1-s)/(1+s) - 1,  factor = 1 + f_s*r_s,
    f_s = lot fraction at slipped buy price O*(1+s).
  Equivalent round-trip drag vs gross r (at r=0): 2s/(1+s):
    s=0.5% -> 0.9950% (~old 1% column), s=1% -> 1.9802%, s=1.5% -> 2.9557%.
  Plugging s into the old engine as c_rt would understate drag ~2x.
- NEW secondary (slip_plus_base): same slippage PLUS old 0.5% round-trip
  base on top: factor = 1 + f_s*(r_s - 0.005). More conservative stress;
  equivalent drag at r=0 approx 2s/(1+s)+0.5%.
No new signal parameter; s grid fixed by task. Paper only.
Data cache_full5_v2+bs_aligned_v2; W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT843 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA843 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW843 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (831 loop verbatim)')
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
print(f'FUNNEL843 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG843 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()}')

# trade lists per seed: identical selection/occupancy across all cost modes
# (831 run() first pass verbatim); only per-trade factor changes.
def trade_lists(sig, seeds=range(30)):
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
            trades.append(dict(en=en, x=x, i=i, bp=float(bp),
                               r=float(C[x,i]/bp-1), f=float(f),
                               yr=int(yrs[en]), deferred=int(x>en+1)))
            free2 = x+1
        out.append(trades)
    return out

def factor(tr, mode, val):
    """mode: 'rt' old round-trip c_rt=val; 'slip' s=val per side only;
    'slip_base' s=val per side + 0.5% round-trip base."""
    if mode == 'rt':
        return 1 + tr['f']*(tr['r'] - val)
    s = val
    f_s = lot_frac(tr['bp']*(1+s))
    r_s = (1+tr['r'])*(1-s)/(1+s) - 1
    if mode == 'slip':
        return 1 + f_s*r_s
    if mode == 'slip_base':
        return 1 + f_s*(r_s - 0.005)
    raise ValueError(mode)

def summ(lists, mode, val):
    terms, dds = [], []
    for trades in lists:
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= factor(tr, mode, val); curve.append(eq)
        terms.append(eq)
        cv = np.array(curve); dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)))
    terms = np.array(terms)
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.nanmedian([float(np.prod([factor(t, mode, val) for t in trades if m(t['yr'])] or [np.nan])) for trades in lists]))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([factor(t, mode, val) for t in trades if t['yr'] == y] or [np.nan])) for trades in lists]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd_med=float(np.median(dds)),
                dd_p10=float(np.percentile(dds,10)), dd_worst=float(np.min(dds)),
                seg=seg, yr=yr,
                ntr=int(np.median([len(t) for t in lists])),
                def_med=float(np.median([sum(t['deferred'] for t in trades) for trades in lists])),
                frac_below1=float(np.mean(terms < 1.0)))

for s in (0.005, 0.01, 0.015):
    print(f'CONV843 s_per_side={s:.3%} equiv_roundtrip_drag_at_r0={2*s/(1+s):.4%} '
          f'plus_base0.5pct_drag_at_r0={2*s/(1+s)+0.005:.4%} '
          f'price_ratio_factor={(1-s)/(1+s):.6f}')

lists = {tag: trade_lists(sigs[tag]) for tag in sigs}
# old anchors: must reproduce 831 COST831 exactly
for tag in ('center','wide1'):
    for c in (0.0025, 0.005, 0.01):
        s_ = summ(lists[tag], 'rt', c)
        print(f"ANCHOR843 {tag} roundtrip_cost={c:.3%} med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} "
              f"dd_median30={s_['dd_med']:.4f} seg21-23={s_['seg']['21-23']:.4f} seg24-26={s_['seg']['24-26']:.4f} "
              f"ntr={s_['ntr']} yr={json.dumps(s_['yr'])}")
# zero-friction reference
for tag in ('center','wide1'):
    s_ = summ(lists[tag], 'slip', 0.0)
    print(f"GROSS843 {tag} s=0 med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} dd_median30={s_['dd_med']:.4f} "
          f"seg21-23={s_['seg']['21-23']:.4f} seg24-26={s_['seg']['24-26']:.4f} ntr={s_['ntr']} yr={json.dumps(s_['yr'])}")
# primary + secondary slippage panels
for mode in ('slip','slip_base'):
    for tag in ('center','wide1'):
        for s in (0.005, 0.01, 0.015):
            s_ = summ(lists[tag], mode, s)
            print(f"SLIP843 mode={mode} {tag} s_per_side={s:.3%} med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} "
                  f"dd_median30={s_['dd_med']:.4f} dd_p10={s_['dd_p10']:.4f} dd_worst30={s_['dd_worst']:.4f} "
                  f"seg21-23={s_['seg']['21-23']:.4f} seg24-26={s_['seg']['24-26']:.4f} "
                  f"ntr={s_['ntr']} deferred_med={s_['def_med']:.1f} seeds_below1={s_['frac_below1']:.3f} yr={json.dumps(s_['yr'])}")

# event layer (gross, cost-free; 831 verbatim) for P2 weekly t
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1), int(x>t+1)))
cr = np.array([r for _,r,_ in cev]); wk = {}
for t, r, _ in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT843 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'deferred={sum(d for _,_,d in cev)} weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
# per-trade net mean at each slippage (event layer, center)
for s in (0.005, 0.01, 0.015):
    rs = (1+cr)*(1-s)/(1+s)-1
    print(f'EVENTSLIP843 center s_per_side={s:.3%} net_mean={rs.mean():.4f} net_median={np.median(rs):.4f} win={np.mean(rs>0):.3f}')

ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW843 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')
print('TRIALS843 pools=2(center,wide1) old_rt_anchors=3 gross=1 slip_only=3 slip_plus_base=3 '
      '=> 2x(3+1+3+3)=20 portfolio cells, zero new signal parameters, s grid fixed by task')
