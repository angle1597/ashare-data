#!/usr/bin/env python3
"""826 W4 big-k day deferred-exit composition. Paper only, descriptive, no new candidate.

Question (from 824): on 2026-07-13 (wide1 k=10) 2 of 10 signals deferred exit
to -19.16% / -28.78%. Historically, on k>=8 single days, what share of signals
defer exit and what do deferred signals return, vs ordinary signal days?

Frozen definitions copied from 824/819: wide1 (lo=0.952 hi=0.976 rp60<=0.50)
is the primary k pool; center (0.960,0.970,0.50) subset flagged. Signal:
prior-day limit-up R>=9.5%, no limit-up at t-2, main board, point-in-time
isST excluded at t-1, prior close>=3, rp60<=0.50, entry open/prior close in
[lo,hi]. Event gross return = buy entry open, sell next-day close (T+1);
deferred = exit_day > t+1 because t+1.. close is missing (suspension) or
limit-down close (R<=-9.5%), 768/819/824 exit_day verbatim. No cost, no lot
rounding at event layer. k>=8 threshold given by task, not scanned.
Counterfactual r_t1 = C[t+1]/open-1 for deferred signals is NOT executable
(limit-down/suspended close cannot be sold); printed only to decompose how
much of the final loss accrued before vs during deferral.
No parameter scan, no filter/candidate. Data cache_full5_v2+bs_aligned_v2;
W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT826 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA826 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW826 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (819/824 loop verbatim)')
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
print(f'FUNNEL826 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG826 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()} '
          f'days_kge8={int((ks>=8).sum())} sig_on_kge8={int(ks[ks>=8].sum())} '
          f'k_2026-07-13={len(sig.get(didx["2026-07-13"],[]))}')

# portfolio anchors center+wide1 (819/824 engine verbatim, for P2 table)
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
            trades.append(dict(en=en, r=float(C[x,i]/bp-1), f=float(f), yr=int(yrs[en]),
                               deferred=int(x>en+1)))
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
                seg=seg, yr=yr, ntr=int(np.median([len(r['trades']) for r in runs])),
                def_trades_med=float(np.median([sum(t['deferred'] for t in r['trades']) for r in runs])))

for tag in ('center','wide1'):
    for cost in (0.0025, 0.005, 0.01):
        s = summ(run(sigs[tag], cost), cost)
        print(f"COST826 {tag} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"dd_median30={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"ntr={s['ntr']} deferred_trades_median30={s['def_trades_med']:.1f} yr={json.dumps(s['yr'])}")

# ---- event layer wide1 with deferral detail ----
center_set = {(t,i) for t,v in sigs['center'].items() for i in v}
day_rows, dropped = [], 0
for t in sorted(sigs['wide1']):
    evs = []
    for i in sigs['wide1'][t]:
        x = exit_day(t, i)
        if x and x > t and np.isfinite(O[t,i]):
            # reason at first blocked day t+1 (only if deferred)
            reason = 'none'
            if x > t+1:
                reason = 'susp' if not np.isfinite(C[t+1,i]) else 'limitdown'
            evs.append(dict(t=t, date=days[t], i=i, sym=syms[i],
                            op=float(O[t,i]/Cf[t-1,i]), r=float(C[x,i]/O[t,i]-1),
                            r_t1=float(C[t+1,i]/O[t,i]-1) if np.isfinite(C[t+1,i]) else float('nan'),
                            cen=(t,i) in center_set, exit=days[x], x=x,
                            deferred=int(x>t+1), extra=int(x-(t+1)), reason=reason))
        else:
            dropped += 1
    if evs:
        day_rows.append(dict(t=t, date=days[t], k=len(sigs['wide1'][t]), evs=evs,
                             mean=float(np.mean([e['r'] for e in evs]))))
all_ev = [e for d in day_rows for e in d['evs']]
print(f'EVENT826 wide1 signal_days={len(day_rows)} events={len(all_ev)} dropped_no_exit={dropped} '
      f'deferred_total={sum(e["deferred"] for e in all_ev)}')
# center anchor weekly t + EW control (824 verbatim)
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1), int(x>t+1)))
cr = np.array([r for _,r,_ in cev]); wk = {}
for t, r, _ in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT826 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'deferred={sum(d for _,_,d in cev)} weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW826 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

big = [d for d in day_rows if d['k'] >= 8]
ordinary = [d for d in day_rows if d['k'] < 8]

def defer_stats(rows, label):
    evs = [e for d in rows for e in d['evs']]
    df = [e for e in evs if e['deferred']]; nd = [e for e in evs if not e['deferred']]
    weeks = {(date.fromisoformat(d['date']).isocalendar()[0],
              date.fromisoformat(d['date']).isocalendar()[1]) for d in rows}
    def st(es):
        if not es: return 'n=0'
        r = np.array([e['r'] for e in es])
        return (f'n={len(es)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} '
                f'min={r.min():.4f} max={r.max():.4f}')
    extra = [e['extra'] for e in df]
    print(f'DEFER826 {label} days={len(rows)} indep_weeks={len(weeks)} signals={len(evs)} '
          f'deferred_n={len(df)} deferred_share={len(df)/len(evs) if evs else float("nan"):.4f} '
          f'days_with_deferred={sum(1 for d in rows if any(e["deferred"] for e in d["evs"]))} '
          f'days_with_deferred_share={np.mean([any(e["deferred"] for e in d["evs"]) for d in rows]) if rows else float("nan"):.4f} '
          f'max_deferred_one_day={max([sum(e["deferred"] for e in d["evs"]) for d in rows], default=0)}')
    print(f'DEFER826 {label} deferred_ret {st(df)}')
    print(f'DEFER826 {label} nondeferred_ret {st(nd)}')
    print(f'DEFER826 {label} all_ret {st(evs)}')
    if df:
        rt1 = np.array([e['r_t1'] for e in df]); rf = np.array([e['r'] for e in df])
        print(f'DEFER826 {label} deferred_extra_days mean={np.mean(extra):.2f} max={max(extra)} '
              f'dist={ {k: extra.count(k) for k in sorted(set(extra))} } '
              f'reason_limitdown={sum(e["reason"]=="limitdown" for e in df)} '
              f'reason_susp={sum(e["reason"]=="susp" for e in df)} '
              f'center_deferred={sum(e["cen"] for e in df)} extra_deferred={sum(not e["cen"] for e in df)}')
        print(f'DEFER826 {label} deferred_decomp r_t1_nonexec_mean={np.nanmean(rt1):.4f} '
              f'r_t1_med={np.nanmedian(rt1):.4f} final_mean={rf.mean():.4f} '
              f'deferral_leg_mean={(rf-rt1).mean():.4f} (final minus t+1 close, pp, descriptive only)')
        # pool mean if deferred leg removed (non-executable bookkeeping)
        print(f'DEFER826 {label} pool_mean_actual={np.mean([e["r"] for e in evs]):.4f} '
              f'pool_mean_if_exit_at_t1close_nonexec={np.nanmean([e["r_t1"] if e["deferred"] else e["r"] for e in evs]):.4f}')

defer_stats(big, 'kge8')
defer_stats([d for d in big if d['date'] != '2026-07-13'], 'kge8_excl_20260713')
defer_stats(ordinary, 'ordinary_k1_7')
defer_stats(day_rows, 'all_wide1')
for label, rows in [('k1',[d for d in day_rows if d['k']==1]),('k2',[d for d in day_rows if d['k']==2]),
                    ('k3_4',[d for d in day_rows if 3<=d['k']<=4]),('k5_7',[d for d in day_rows if 5<=d['k']<=7])]:
    defer_stats(rows, label)

print('BIGDAY826 per-day deferral detail:')
for d in big:
    df = [e for e in d['evs'] if e['deferred']]
    print(f"BIGDAY826 {d['date']} k={d['k']} pool_mean={d['mean']:.4f} deferred_n={len(df)} "
          f"deferred_share={len(df)/d['k']:.4f} "
          f"deferred_rets={[round(e['r'],4) for e in df]} exits={[e['exit'] for e in df]}")
    for e in df:
        print(f"  DEFERRED826 {d['date']} sym={e['sym']} op={e['op']:.4f} center={int(e['cen'])} "
              f"r_t1_nonexec={e['r_t1']:.4f} final_r={e['r']:.4f} exit={e['exit']} extra_days={e['extra']} reason={e['reason']}")

# ordinary-day deferred extremes + yearly/segment splits
odf = sorted([e for d in ordinary for e in d['evs'] if e['deferred']], key=lambda e: e['r'])
print(f'ORDDEF826 ordinary deferred n={len(odf)} worst5={[(e["date"],e["sym"],round(e["r"],4),e["exit"],e["extra"]) for e in odf[:5]]} '
      f'best3={[(e["date"],e["sym"],round(e["r"],4),e["exit"],e["extra"]) for e in odf[-3:]]}')
for y in range(2021, 2027):
    rows = [d for d in day_rows if int(d['date'][:4]) == y]
    bg = [d for d in rows if d['k'] >= 8]
    evs = [e for d in rows for e in d['evs']]; bev = [e for d in bg for e in d['evs']]
    print(f'YEAR826 {y} signal_days={len(rows)} signals={len(evs)} deferred={sum(e["deferred"] for e in evs)} '
          f'deferred_share={sum(e["deferred"] for e in evs)/len(evs) if evs else float("nan"):.4f} '
          f'days_kge8={len(bg)} bigk_signals={len(bev)} bigk_deferred={sum(e["deferred"] for e in bev)}')
for nm, rows in [('seg21-23',[d for d in day_rows if int(d['date'][:4])<=2023]),
                 ('seg24-26',[d for d in day_rows if int(d['date'][:4])>=2024])]:
    defer_stats([d for d in rows if d['k']>=8], f'{nm}_kge8')
    defer_stats([d for d in rows if d['k']<8], f'{nm}_ordinary')

# share difference descriptive (no t claim on 5 days; print raw counts only)
print('TRIALS826 cells_fixed_from_824=center+wide1 primary_k=wide1 costs_x3 bigk_threshold_given=8 '
      'groups=kge8/ordinary/k_buckets no_grid_rescan=1 no_parameter_selected=1 no_shuffle_this_item=1')
print('NOTE826 paper only; descriptive deferred-exit composition, any deferral-avoidance/filter rule as new candidate is banned')
print('DONE826')
