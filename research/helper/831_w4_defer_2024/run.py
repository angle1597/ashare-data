#!/usr/bin/env python3
"""831 W4 deferred-exit 2024 concentration composition. Paper only, descriptive.

Question (from 826): wide1 deferred exits by year: 2024 11/88=12.50% is over
half of the 21 deferred in the whole pool, 2021/2023 zero. Break 2024 down by
calendar month and by trigger day (entry day t / first blocked day t+1),
against the same months in other years and full-year totals. Descriptive only.

Frozen definitions copied verbatim from 826/824/819: wide1 (lo=0.952 hi=0.976
rp60<=0.50) primary pool; center (0.960,0.970,0.50) subset flagged. Signal:
prior-day limit-up R>=9.5%, no limit-up at t-2, main board, point-in-time
isST excluded at t-1, prior close>=3, rp60<=0.50, entry open/prior close in
[lo,hi]. Event gross return = buy entry open, sell next-day close (T+1);
deferred = exit_day > t+1 because t+1.. close missing (suspension) or
limit-down close (R<=-9.5%), 768/819/824/826 exit_day verbatim. No cost, no
lot rounding at event layer. Month = entry-day calendar month (blocked-day
month also printed per deferred trade). No new parameter, no month/day
filter or candidate may be drawn from this. Data cache_full5_v2+bs_aligned_v2;
W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT831 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA831 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW831 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (819/824/826 loop verbatim)')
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
print(f'FUNNEL831 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]}')

def build(lo, hi):
    sig = {}
    for t, (idx, op) in cand.items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {'center': build(0.960, 0.970), 'wide1': build(0.952, 0.976)}
for tag, sig in sigs.items():
    ks = np.array([len(v) for v in sig.values()])
    print(f'SIG831 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()} '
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
        print(f"COST831 {tag} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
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
print(f'EVENT831 wide1 signal_days={len(day_rows)} events={len(all_ev)} dropped_no_exit={dropped} '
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
print(f'EVENT831 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'deferred={sum(d for _,_,d in cev)} weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW831 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

def st(es):
    if not es: return 'n=0'
    r = np.array([e['r'] for e in es])
    return (f'n={len(es)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} '
            f'min={r.min():.4f} max={r.max():.4f}')

def agg(evs, label):
    df = [e for e in evs if e['deferred']]; nd = [e for e in evs if not e['deferred']]
    dts = sorted({e['date'] for e in evs}); ddef = sorted({e['date'] for e in df})
    per_day = Counter(e['date'] for e in df)
    print(f'AGG831 {label} signals={len(evs)} signal_days={len(dts)} deferred={len(df)} '
          f'deferred_share={len(df)/len(evs) if evs else float("nan"):.4f} '
          f'days_with_deferred={len(ddef)} max_deferred_one_entry_day={max(per_day.values(), default=0)} '
          f'center_signals={sum(e["cen"] for e in evs)} center_deferred={sum(e["cen"] for e in df)} '
          f'extra_deferred={sum(not e["cen"] for e in df)}')
    print(f'AGG831 {label} deferred_ret {st(df)}')
    print(f'AGG831 {label} nondeferred_ret {st(nd)}')
    print(f'AGG831 {label} all_ret {st(evs)}')
    if df:
        print(f'AGG831 {label} deferred_extra_days mean={np.mean([e["extra"] for e in df]):.2f} '
              f'max={max(e["extra"] for e in df)} dist={dict(sorted(Counter(e["extra"] for e in df).items()))} '
              f'reason_limitdown={sum(e["reason"]=="limitdown" for e in df)} '
              f'reason_susp={sum(e["reason"]=="susp" for e in df)} '
              f'r_t1_nonexec_mean={np.nanmean([e["r_t1"] for e in df]):.4f}')
    return df

# 1) reproduce 826 yearly deferred counts
print('YEAR831 reproduce_826_yearly:')
for y in range(2021, 2027):
    evs = [e for e in all_ev if e['yr'] == y]
    agg(evs, f'year{y}')
agg(all_ev, 'all_years')
agg([e for e in all_ev if e['yr'] != 2024], 'non2024_pooled')
agg([e for e in all_ev if e['yr'] <= 2023], 'seg21-23')
agg([e for e in all_ev if e['yr'] >= 2024], 'seg24-26')
y24 = [e for e in all_ev if e['yr'] == 2024]
rest = [e for e in all_ev if e['yr'] != 2024]
print(f'CONC831 2024_deferred_share_of_pool_deferred={sum(e["deferred"] for e in y24)}/{len(all_def)}'
      f'={sum(e["deferred"] for e in y24)/len(all_def):.4f} '
      f'2024_signal_share_of_pool={len(y24)}/{len(all_ev)}={len(y24)/len(all_ev):.4f} '
      f'2024_deferred_rate={np.mean([e["deferred"] for e in y24]):.4f} '
      f'non2024_deferred_rate={np.mean([e["deferred"] for e in rest]):.4f} '
      f'rate_diff_pp={100*(np.mean([e["deferred"] for e in y24])-np.mean([e["deferred"] for e in rest])):.2f} '
      f'rate_ratio={np.mean([e["deferred"] for e in y24])/np.mean([e["deferred"] for e in rest]):.2f} (descriptive, no t)')

# 2) 2024 by entry month + same month other years
print('MONTH831 2024_by_entry_month (all 12 months printed, zero months included):')
for mo in range(1, 13):
    evs = [e for e in y24 if e['mo'] == mo]
    if evs:
        agg(evs, f'2024-{mo:02d}')
    else:
        print(f'AGG831 2024-{mo:02d} signals=0 signal_days=0 deferred=0 deferred_share=nan')
print('MONTH831 same_calendar_month_other_years_pooled_and_by_year:')
for mo in range(1, 13):
    evs24 = [e for e in y24 if e['mo'] == mo]
    evs_rest = [e for e in rest if e['mo'] == mo]
    by = {}
    for y in range(2021, 2027):
        if y == 2024: continue
        es = [e for e in all_ev if e['yr'] == y and e['mo'] == mo]
        by[y] = f'{sum(e["deferred"] for e in es)}/{len(es)}'
    print(f'SAMEMONTH831 month={mo:02d} 2024_deferred/signals={sum(e["deferred"] for e in evs24)}/{len(evs24)} '
          f'2024_rate={np.mean([e["deferred"] for e in evs24]) if evs24 else float("nan"):.4f} '
          f'other_years_pooled={sum(e["deferred"] for e in evs_rest)}/{len(evs_rest)} '
          f'other_rate={np.mean([e["deferred"] for e in evs_rest]) if evs_rest else float("nan"):.4f} '
          f'by_year_other={by}')
print('MONTH831 calendar_month_pooled_all_years:')
for mo in range(1, 13):
    evs = [e for e in all_ev if e['mo'] == mo]
    print(f'CALMONTH831 month={mo:02d} signals={len(evs)} deferred={sum(e["deferred"] for e in evs)} '
          f'rate={np.mean([e["deferred"] for e in evs]) if evs else float("nan"):.4f} '
          f'deferred_of_which_2024={sum(e["deferred"] for e in evs if e["yr"]==2024)}')
# calendar buckets inside 2024 (fixed calendar, not scanned)
for label, mos in [('2024_JanFeb', (1,2)), ('2024_MarDec', tuple(range(3,13))),
                   ('2024_Q1', (1,2,3)), ('2024_H1', tuple(range(1,7))), ('2024_H2', tuple(range(7,13)))]:
    agg([e for e in y24 if e['mo'] in mos], label)
agg([e for e in rest if e['mo'] in (1,2)], 'non2024_JanFeb')
agg([e for e in rest if e['mo'] >= 3], 'non2024_MarDec')

# 3) trigger-day clustering 2024: entry day t and first blocked day t+1
d24 = [e for e in y24 if e['deferred']]
print('TRIGGER831 2024_deferred_each_trade:')
for e in sorted(d24, key=lambda e: (e['date'], e['sym'])):
    print(f"  DEF831 entry={e['date']} blocked_t1={e['blocked']} exit={e['exit']} sym={e['sym']} "
          f"k={e['k']} op={e['op']:.4f} center={int(e['cen'])} r_t1_nonexec={e['r_t1']:.4f} "
          f"final_r={e['r']:.4f} extra_days={e['extra']} reason={e['reason']}")
for key, label in [('date','entry_day'), ('blocked','blocked_day_t1'), ('exit','exit_day')]:
    cnt = Counter(e[key] for e in d24)
    print(f'CLUSTER831 2024_by_{label} distinct_days={len(cnt)} counts_desc={sorted(cnt.values(), reverse=True)} '
          f'top1_share={max(cnt.values())/len(d24):.4f} top2_share={sum(sorted(cnt.values(),reverse=True)[:2])/len(d24):.4f} '
          f'detail={dict(sorted(cnt.items()))}')
entry_days24 = sorted({e['t'] for e in d24})
gaps = [entry_days24[i+1]-entry_days24[i] for i in range(len(entry_days24)-1)]
print(f'CLUSTER831 2024_deferred_entry_span first={days[entry_days24[0]]} last={days[entry_days24[-1]]} '
      f'span_trading_days={entry_days24[-1]-entry_days24[0]+1} distinct_entry_days={len(entry_days24)} '
      f'gaps_trading_days_between_entry_days={gaps}')
# per entry day in 2024 that has any deferred: day k, deferred share of that day, pool mean
print('TRIGGER831 2024_entry_days_with_deferred:')
for drow in [x for x in day_rows if x['yr'] == 2024 and any(e['deferred'] for e in x['evs'])]:
    df = [e for e in drow['evs'] if e['deferred']]
    print(f"DAY831 {drow['date']} k={drow['k']} deferred_n={len(df)} deferred_share_of_day={len(df)/drow['k']:.4f} "
          f"pool_mean={drow['mean']:.4f} deferred_mean={np.mean([e['r'] for e in df]):.4f} "
          f"nondeferred_mean={np.mean([e['r'] for e in drow['evs'] if not e['deferred']]):.4f} "
          f"syms={[e['sym'] for e in df]}")
# same clustering summary for non-2024 deferred and whole pool
for label, evs in [('non2024', [e for e in rest if e['deferred']]), ('all', all_def)]:
    for key, kl in [('date','entry_day'), ('blocked','blocked_day_t1')]:
        cnt = Counter(e[key] for e in evs)
        print(f'CLUSTER831 {label}_by_{kl} deferred={len(evs)} distinct_days={len(cnt)} '
              f'counts_desc={sorted(cnt.values(), reverse=True)} '
              f'top1_share={max(cnt.values())/len(evs) if evs else float("nan"):.4f} detail={dict(sorted(cnt.items()))}')
# weekday of entry (descriptive)
for label, evs in [('2024_deferred', d24), ('2024_all', y24),
                   ('non2024_deferred', [e for e in rest if e['deferred']])]:
    wd = Counter(date.fromisoformat(e['date']).isoweekday() for e in evs)
    print(f'WEEKDAY831 {label} n={len(evs)} iso_weekday_counts={dict(sorted(wd.items()))}')
# k on deferred vs all, 2024 vs rest
for label, evs in [('2024_deferred', d24), ('2024_all', y24), ('2024_nondeferred', [e for e in y24 if not e['deferred']]),
                   ('non2024_deferred', [e for e in rest if e['deferred']])]:
    ks = np.array([e['k'] for e in evs])
    print(f'K831 {label} n={len(evs)} k_mean={ks.mean():.2f} k_median={np.median(ks):.1f} k_max={ks.max()} '
          f'k_dist={dict(sorted(Counter(int(x) for x in ks).items()))}')
# all deferred trades chronological (context)
print('ALLDEF831 chronological:')
for e in sorted(all_def, key=lambda e: (e['date'], e['sym'])):
    print(f"  ALLDEF831 entry={e['date']} blocked_t1={e['blocked']} exit={e['exit']} sym={e['sym']} "
          f"k={e['k']} center={int(e['cen'])} final_r={e['r']:.4f} extra_days={e['extra']} reason={e['reason']}")

print('TRIALS831 cells_fixed_from_826=center+wide1 costs_x3 months=calendar12_fixed buckets=JanFeb/Q1/H1/H2_fixed '
      'no_grid_rescan=1 no_parameter_selected=1 no_month_or_day_filter=1 no_shuffle_this_item=1')
print('NOTE831 paper only; descriptive 2024 deferred concentration, any month/day/deferral-avoidance filter as new candidate is banned')
print('DONE831')
