#!/usr/bin/env python3
"""836 W4 deferred-exit single-day clustering composition. Paper only, descriptive.

Question (from 831): 2024-02-27 had 5 wide1 signals and all 5 deferred.
Compare it with every entry day in the whole pool whose deferred count d>=2
(days / trades / returns), and with d=1 and d=0 entry days. Descriptive only;
d is known only after t+1, so no day/k/deferral-avoidance filter or candidate
may be drawn from this.

Frozen definitions copied verbatim from 831/826/824/819: wide1 (lo=0.952
hi=0.976 rp60<=0.50) primary pool; center (0.960,0.970,0.50) subset flagged.
Signal: prior-day limit-up R>=9.5%, no limit-up at t-2, main board,
point-in-time isST excluded at t-1, prior close>=3, rp60<=0.50, entry
open/prior close in [lo,hi]. Event gross return = buy entry open, sell
next-day close (T+1); deferred = exit_day > t+1 because t+1.. close missing
(suspension) or limit-down close (R<=-9.5%), exit_day verbatim. No cost, no
lot rounding at event layer. Day categories d=0 / d=1 / d>=2 are fixed by the
task (d>=2), not scanned. Data cache_full5_v2+bs_aligned_v2; W4_DATA_DIR
overrides base dir.
"""
import os, json, warnings, hashlib
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT836 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA836 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW836 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (819/824/826 loop verbatim)')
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
print(f'FUNNEL836 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG836 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()} '
          f'days_kge8={int((ks>=8).sum())} sig_on_kge8={int(ks[ks>=8].sum())}')

# portfolio anchors center+wide1 (819/824/826 engine verbatim, for P2 table)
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
        print(f"COST836 {tag} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"dd_median30={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"ntr={s['ntr']} deferred_trades_median30={s['def_trades_med']:.1f} yr={json.dumps(s['yr'])}")

# ---- event layer wide1 with deferral detail (826 verbatim fields) ----
center_set = {(t,i) for t,v in sigs['center'].items() for i in v}
day_rows, dropped = [], 0
for t in sorted(sigs['wide1']):
    evs = []
    for i in sigs['wide1'][t]:
        x = exit_day(t, i)
        if x and x > t and np.isfinite(O[t,i]):
            reason = 'none'
            if x > t+1:
                reason = 'susp' if not np.isfinite(C[t+1,i]) else 'limitdown'
            evs.append(dict(t=t, date=days[t], yr=int(days[t][:4]), mo=int(days[t][5:7]),
                            i=i, sym=syms[i], k=len(sigs['wide1'][t]),
                            op=float(O[t,i]/Cf[t-1,i]), r=float(C[x,i]/O[t,i]-1),
                            r_t1=float(C[t+1,i]/O[t,i]-1) if np.isfinite(C[t+1,i]) else float('nan'),
                            cen=(t,i) in center_set, exit=days[x], x=x,
                            blocked=days[t+1],
                            deferred=int(x>t+1), extra=int(x-(t+1)), reason=reason))
        else:
            dropped += 1
    if evs:
        day_rows.append(dict(t=t, date=days[t], yr=int(days[t][:4]), mo=int(days[t][5:7]),
                             k=len(sigs['wide1'][t]), evs=evs,
                             mean=float(np.mean([e['r'] for e in evs]))))
all_ev = [e for d in day_rows for e in d['evs']]
all_def = [e for e in all_ev if e['deferred']]
print(f'EVENT836 wide1 signal_days={len(day_rows)} events={len(all_ev)} dropped_no_exit={dropped} '
      f'deferred_total={len(all_def)} deferred_share={len(all_def)/len(all_ev):.4f}')
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1), int(x>t+1)))
cr = np.array([r for _,r,_ in cev]); wk = {}
for t, r, _ in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT836 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'deferred={sum(d for _,_,d in cev)} weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW836 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

# ---- 836 analysis: entry-day deferred-count categories d=0 / d=1 / d>=2 ----
def st(es):
    if not es: return 'n=0'
    r = np.array([e['r'] for e in es])
    return (f'n={len(es)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} '
            f'min={r.min():.4f} max={r.max():.4f}')

for drow in day_rows:
    drow['d'] = sum(e['deferred'] for e in drow['evs'])

all_ev = [e for d in day_rows for e in d['evs']]
all_def = [e for e in all_ev if e['deferred']]
print(f'POOL836 signal_days={len(day_rows)} signals={len(all_ev)} deferred={len(all_def)} '
      f'days_with_deferred={sum(1 for d in day_rows if d["d"]>=1)} '
      f'd_dist={dict(sorted(Counter(d["d"] for d in day_rows).items()))} '
      f'd_dist_nonzero={dict(sorted(Counter(d["d"] for d in day_rows if d["d"]>=1).items()))}')
print(f'POOL836 all_ret {st(all_ev)}')
print(f'POOL836 deferred_ret {st(all_def)}')
print(f'POOL836 nondeferred_ret {st([e for e in all_ev if not e["deferred"]])}')

def cat_agg(rows, label):
    evs = [e for d in rows for e in d['evs']]
    df = [e for e in evs if e['deferred']]
    nd = [e for e in evs if not e['deferred']]
    ks = np.array([d['k'] for d in rows]) if rows else np.array([])
    print(f'CAT836 {label} days={len(rows)} day_share_of_signal_days={len(rows)/len(day_rows):.4f} '
          f'signals={len(evs)} signal_share={len(evs)/len(all_ev):.4f} '
          f'deferred={len(df)} deferred_share_of_pool_deferred={len(df)/len(all_def) if all_def else float("nan"):.4f} '
          f'deferred_rate_within={len(df)/len(evs) if evs else float("nan"):.4f} '
          f'k_mean={ks.mean() if len(ks) else float("nan"):.2f} k_med={np.median(ks) if len(ks) else float("nan"):.1f} '
          f'k_max={int(ks.max()) if len(ks) else 0} '
          f'center_signals={sum(e["cen"] for e in evs)} center_deferred={sum(e["cen"] for e in df)}')
    print(f'CAT836 {label} all_ret {st(evs)}')
    print(f'CAT836 {label} deferred_ret {st(df)}')
    print(f'CAT836 {label} nondeferred_ret {st(nd)}')
    if rows:
        dm = np.array([d['mean'] for d in rows])
        print(f'CAT836 {label} day_equal_weight_pool_mean mean={dm.mean():.4f} med={np.median(dm):.4f} '
              f'min={dm.min():.4f} max={dm.max():.4f}')
    if df:
        print(f'CAT836 {label} deferred_extra_days mean={np.mean([e["extra"] for e in df]):.2f} '
              f'max={max(e["extra"] for e in df)} dist={dict(sorted(Counter(e["extra"] for e in df).items()))} '
              f'reason_limitdown={sum(e["reason"]=="limitdown" for e in df)} '
              f'reason_susp={sum(e["reason"]=="susp" for e in df)} '
              f'r_t1_nonexec_mean={np.nanmean([e["r_t1"] for e in df]):.4f}')
    return evs, df

cats = {}
for label, pred in [('d0', lambda d: d['d'] == 0), ('d1', lambda d: d['d'] == 1),
                    ('dge2', lambda d: d['d'] >= 2), ('dge1', lambda d: d['d'] >= 1),
                    ('all_days', lambda d: True)]:
    cats[label] = [d for d in day_rows if pred(d)]
    cat_agg(cats[label], label)

# the 2024-02-27 day vs other d>=2 days
focus = [d for d in day_rows if d['date'] == '2024-02-27']
assert len(focus) == 1 and focus[0]['d'] == 5 and focus[0]['k'] == 5, focus
cat_agg(focus, 'focus_2024-02-27')
cat_agg([d for d in cats['dge2'] if d['date'] != '2024-02-27'], 'dge2_excl_focus')
cat_agg([d for d in cats['dge2'] if d['yr'] != 2024], 'dge2_non2024')
cat_agg([d for d in cats['dge2'] if d['yr'] == 2024], 'dge2_2024')
cat_agg([d for d in day_rows if d['date'] != '2024-02-27'], 'all_excl_focus')

# every d>=2 day, chronological, full detail
print('DGE2DAYS836 chronological:')
for drow in cats['dge2']:
    df = [e for e in drow['evs'] if e['deferred']]
    nd = [e for e in drow['evs'] if not e['deferred']]
    print(f"DAY836 {drow['date']} yr={drow['yr']} k={drow['k']} d={drow['d']} "
          f"d_share_of_day={drow['d']/drow['k']:.4f} blocked_t1={days[drow['t']+1]} "
          f"pool_mean={drow['mean']:.4f} pool_med={np.median([e['r'] for e in drow['evs']]):.4f} "
          f"deferred_mean={np.mean([e['r'] for e in df]):.4f} "
          f"nondeferred_n={len(nd)} nondeferred_mean={np.mean([e['r'] for e in nd]) if nd else float('nan'):.4f} "
          f"center_signals={sum(e['cen'] for e in drow['evs'])} center_deferred={sum(e['cen'] for e in df)} "
          f"extra_days={[e['extra'] for e in df]} reasons={[e['reason'] for e in df]}")
    for e in sorted(drow['evs'], key=lambda e: e['sym']):
        print(f"  EV836 {drow['date']} sym={e['sym']} deferred={e['deferred']} center={int(e['cen'])} "
              f"op={e['op']:.4f} exit={e['exit']} r={e['r']:.4f} r_t1_nonexec={e['r_t1']:.4f} extra={e['extra']}")

# every d=1 day (compact) for the whole-pool contrast
print('D1DAYS836 chronological:')
for drow in cats['d1']:
    df = [e for e in drow['evs'] if e['deferred']]
    nd = [e for e in drow['evs'] if not e['deferred']]
    e = df[0]
    print(f"DAY1_836 {drow['date']} k={drow['k']} d=1 d_share_of_day={1/drow['k']:.4f} "
          f"pool_mean={drow['mean']:.4f} deferred_sym={e['sym']} deferred_r={e['r']:.4f} "
          f"nondeferred_n={len(nd)} nondeferred_mean={np.mean([x['r'] for x in nd]) if nd else float('nan'):.4f}")

# per-year d>=2 / d=1 / d=0 day counts and deferred concentration
print('YEAR836 day_categories_by_year:')
for y in range(2021, 2027):
    rows = [d for d in day_rows if d['yr'] == y]
    evs = [e for d in rows for e in d['evs']]
    df = [e for e in evs if e['deferred']]
    g2 = [d for d in rows if d['d'] >= 2]
    print(f'YEAR836 {y} signal_days={len(rows)} signals={len(evs)} deferred={len(df)} '
          f'd0_days={sum(1 for d in rows if d["d"]==0)} d1_days={sum(1 for d in rows if d["d"]==1)} '
          f'dge2_days={len(g2)} dge2_dates={[d["date"] for d in g2]} '
          f'deferred_in_dge2={sum(d["d"] for d in g2)} '
          f'deferred_in_dge2_share_of_year_deferred={sum(d["d"] for d in g2)/len(df) if df else float("nan"):.4f} '
          f'max_d={max([d["d"] for d in rows], default=0)}')
for label, pred in [('seg21-23', lambda y: y <= 2023), ('seg24-26', lambda y: y >= 2024)]:
    rows = [d for d in day_rows if pred(d['yr'])]
    evs = [e for d in rows for e in d['evs']]
    df = [e for e in evs if e['deferred']]
    g2 = [d for d in rows if d['d'] >= 2]
    print(f'SEG836 {label} signal_days={len(rows)} signals={len(evs)} deferred={len(df)} '
          f'dge2_days={len(g2)} deferred_in_dge2={sum(d["d"] for d in g2)} '
          f'deferred_in_dge2_share={sum(d["d"] for d in g2)/len(df) if df else float("nan"):.4f} '
          f'd1_days={sum(1 for d in rows if d["d"]==1)}')

# blocked-day (t+1) grouping check: same d>=2 shape?
for key, kl in [('date', 'entry_day'), ('blocked', 'blocked_day_t1'), ('exit', 'exit_day')]:
    cnt = Counter(e[key] for e in all_def)
    g2 = {k2: v for k2, v in sorted(cnt.items()) if v >= 2}
    print(f'GROUP836 by_{kl} distinct_days={len(cnt)} counts_desc={sorted(cnt.values(), reverse=True)} '
          f'dge2_days={len(g2)} deferred_in_dge2={sum(g2.values())} detail_dge2={g2}')

# focus day shares (descriptive arithmetic)
f = focus[0]
print(f'FOCUS836 2024-02-27 k={f["k"]} d={f["d"]} all_deferred={int(f["d"]==f["k"])} '
      f'share_of_pool_deferred={f["d"]}/{len(all_def)}={f["d"]/len(all_def):.4f} '
      f'share_of_dge2_deferred={f["d"]}/{sum(d["d"] for d in cats["dge2"])}'
      f'={f["d"]/sum(d["d"] for d in cats["dge2"]):.4f} '
      f'share_of_pool_signals={f["k"]}/{len(all_ev)}={f["k"]/len(all_ev):.4f} '
      f'pool_mean={f["mean"]:.4f}')
# only day in pool with d==k>=2? and d==k any k
full = [d for d in day_rows if d['d'] == d['k'] and d['d'] >= 1]
print(f'FULL836 days_all_signals_deferred d=k>=1 n_days={len(full)} '
      f'detail={[(d["date"], d["k"], d["d"]) for d in full]}')
full2 = [d for d in day_rows if d['d'] == d['k'] and d['d'] >= 2]
print(f'FULL836 days_all_signals_deferred d=k>=2 n_days={len(full2)} '
      f'detail={[(d["date"], d["k"], d["d"]) for d in full2]}')

print('TRIALS836 cells_fixed_from_831=center+wide1 costs_x3 day_categories=d0/d1/dge2_fixed_by_task '
      'no_grid_rescan=1 no_parameter_selected=1 no_day_or_k_filter=1 no_shuffle_this_item=1')
print('NOTE836 paper only; descriptive single-day deferred clustering, d is ex-post (known after t+1), '
      'any day/k/deferral-avoidance filter as new candidate is banned')
print('DONE836')
