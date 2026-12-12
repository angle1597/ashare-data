#!/usr/bin/env python3
"""791 W4 2026 cluster dedup (based on 786/766 frozen W4). Paper only, no orders, no new search.
Exact 761/44 frozen W4: LU t-1, no LU t-2, main board, PIT non-ST t-1,
close>=3, rp60<=0.5; entry t open in [0.96,0.97]xprev close, buy open,
sell next trading day close (defer suspension/limit-down close).
Single stock 10k, 100-share lot, two-pass, 30 seeds paired across costs
0.25/0.5/1%. Yearly terminal = product of that entry-year trades per seed.
Yearly DD = max drawdown of within-year equity (start 1) per seed.
"""
import os, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date
from collections import defaultdict

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA766 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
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
COSTS = (0.0025, 0.005, 0.01)

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

sig, pool, n_cand = {}, {}, 0
cand_rows=[]  # (t,i,open_ratio,rp60,prev_close,prev_R)
for t in range(S+1, E):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    n_cand += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        for j,i in enumerate(cand):
            if np.isfinite(op[j]): cand_rows.append((t,int(i),float(op[j]),float(rp60[t-1,i]),float(Cf[t-1,i]),float(R[t-1,i])))
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
print(f'FUNNEL766 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} window={days[S]}..{days[E]}')

def run(sigmap, cost, seeds=range(30), seed0=0, lo=None, hi=None, entry_days=None):
    lo = S if lo is None else lo; hi = E if hi is None else hi
    out = []
    for sd in seeds:
        rng = np.random.default_rng(seed0+sd); tl = []; free = lo
        for en in sorted(entry_days if entry_days is not None else sigmap):
            if en < lo or en >= hi or en < free: continue
            idx = [i for i in sigmap[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], lo
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            r = C[x, i]/bp-1
            trades.append(dict(en=en, x=x, i=i, r=float(r), f=float(f), yr=int(yrs[en]),
                               fac=float(1+f*(r-cost))))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= tr['fac']; curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def dd_of(factors):
    eq, peak, mdd = 1.0, 1.0, 0.0
    for f in factors:
        eq *= f; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return mdd

def pct(a, q): return float(np.percentile(a, q))

# event layer
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i)
        if x and x > en: ev.append((en, i, x, float(C[x, i]/O[en, i]-1)))
evr = np.array([r for *_, r in ev])
weeks = sorted({date.fromisoformat(days[en]).isocalendar()[:2] for en, *_ in ev})
print(f'EVENT766 n={len(evr)} indep_weeks={len(weeks)} signal_days={len(sig)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f}')
for cost in COSTS:
    wk = defaultdict(list)
    for en, i, x, r in ev:
        wk[date.fromisoformat(days[en]).isocalendar()[:2]].append(r-cost)
    wm = np.array([np.mean(v) for v in wk.values()])
    tstat = wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'WEEKLY766 cost={cost:.3%} weekly_n={len(wm)} weekly_mean_net={wm.mean():.4f} weekly_t={tstat:.2f}')
# gross weekly too
wk = defaultdict(list)
for en, i, x, r in ev: wk[date.fromisoformat(days[en]).isocalendar()[:2]].append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f"WEEKLY766 gross weekly_n={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}")

runs_by_cost = {}
for cost in COSTS:
    runs = run(sig, cost); runs_by_cost[cost] = runs
    terms = np.array([r['term'] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2])
    dds = np.array([dd_of([t['fac'] for t in r['trades']]) for r in runs])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([t['fac'] for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]
        seg[nm] = (float(np.nanmedian(vals)), pct(vals, 10), pct(vals, 90))
    print(f"OVERALL766 cost={cost:.3%} med={np.median(terms):.4f} p10={pct(terms,10):.4f} p90={pct(terms,90):.4f} "
          f"dd_medseed={dds[med_i]:.4f} dd_med={np.median(dds):.4f} dd_p10={pct(dds,10):.4f} dd_p90={pct(dds,90):.4f} "
          f"seg21-23_med={seg['21-23'][0]:.4f} p10={seg['21-23'][1]:.4f} p90={seg['21-23'][2]:.4f} "
          f"seg24-26_med={seg['24-26'][0]:.4f} p10={seg['24-26'][1]:.4f} p90={seg['24-26'][2]:.4f} "
          f"ntr_med={int(np.median([len(r['trades']) for r in runs]))} ntr_min={min(len(r['trades']) for r in runs)} ntr_max={max(len(r['trades']) for r in runs)}")

# yearly table: all costs
for y in range(2021, 2027):
    evy = np.array([r for en, i, x, r in ev if yrs[en] == y])
    wky = len({date.fromisoformat(days[en]).isocalendar()[:2] for en, *_ in ev if yrs[en] == y})
    print(f'YEAR_EV766 year={y} events={len(evy)} indep_weeks={wky} mean_gross={evy.mean():.4f} median_gross={np.median(evy):.4f} win_gross={np.mean(evy>0):.3f} '
          + ' '.join(f'win_net_{c:.3%}={np.mean(evy>c):.3f}' for c in COSTS))
    for cost in COSTS:
        runs = runs_by_cost[cost]
        terms_y, dds_y, ns = [], [], []
        for r in runs:
            tr = [t for t in r['trades'] if t['yr'] == y]
            ns.append(len(tr))
            terms_y.append(float(np.prod([t['fac'] for t in tr])) if tr else np.nan)
            dds_y.append(dd_of([t['fac'] for t in tr]) if tr else np.nan)
        terms_all = np.array([r['term'] for r in runs]); med_i = int(np.argsort(terms_all)[15])
        print(f'YEAR766 year={y} cost={cost:.3%} term_med={np.nanmedian(terms_y):.4f} p10={np.nanpercentile(terms_y,10):.4f} p90={np.nanpercentile(terms_y,90):.4f} '
              f'ntr_med={int(np.median(ns))} ntr_min={min(ns)} ntr_max={max(ns)} '
              f'dd_medseed={dds_y[med_i]:.4f} dd_med={np.nanmedian(dds_y):.4f} dd_p10={np.nanpercentile(dds_y,10):.4f} dd_p90={np.nanpercentile(dds_y,90):.4f} dd_worstseed={np.nanmin(dds_y):.4f}')

# controls
ew = []
for t in range(S, E):
    m = main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew.append(float(np.mean(R[t, m])))
ew = np.array(ew); ew_yrs = yrs[S:E]
print(f"EW766 mainboard_eqw_dailyrebal term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ew_yrs<=2023]):.4f} seg24-26={np.prod(1+ew[ew_yrs>=2024]):.4f} "
      f"yr={json.dumps({int(y): round(float(np.prod(1+ew[ew_yrs==y])),4) for y in range(2021,2027)})}")
for cost in COSTS:
    w4 = runs_by_cost[cost]; rc = run(pool, cost, seed0=1000, entry_days=list(sig))
    wt = np.array([r['term'] for r in w4]); rt = np.array([r['term'] for r in rc])
    diff = wt-rt; tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    print(f'CTRL766 cost={cost:.3%} w4_med={np.median(wt):.4f} rand_med={np.median(rt):.4f} rand_p10={pct(rt,10):.4f} rand_p90={pct(rt,90):.4f} diff_med={np.median(wt)-np.median(rt):.4f} paired_seed_diff_t={tstat:.2f} (30 seeds, not independent)')

# rolling 24m step 12m frozen (pseudo-OOS)
for a in range(2021, 2025):
    lo = didx[f'{a}-01-04'] if f'{a}-01-04' in didx else next(i for i in range(S, E) if yrs[i] == a)
    hi = next((i for i in range(S, E) if yrs[i] == a+2), E)
    parts = []
    for cost in COSTS:
        rr = run(sig, cost, lo=lo, hi=hi); tt = np.array([r['term'] for r in rr])
        parts.append(f'cost{cost:.3%} med={np.median(tt):.4f} p10={pct(tt,10):.4f} p90={pct(tt,90):.4f} ntr={int(np.median([len(r["trades"]) for r in rr]))}')
    print(f'ROLL766 {days[lo]}..{days[hi-1]} ' + ' | '.join(parts))
print('TRIALS766 yearly6 x cost3 + overall3 + ctrl3 + roll4x3; no parameter search, W4 frozen from 44/761')
print('NOTE766 paper only; yearly split is entry-year attribution, exit may cross year-end (deferred); 2026 is partial to 2026-11-30 entry')
print('DONE766')

# ===== 791 cluster dedup (descriptive only, no parameter search) =====
print('---791---')
from collections import Counter
ev791=[]
for en,idxs in sig.items():
    for i in idxs:
        x=exit_day(en,i)
        if x and x>en:
            ev791.append(dict(en=en,i=i,x=x,r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en]),m=int(days[en][5:7]),mo=days[en][:7]))
# verify 786 anchors
r26=np.array([z['r'] for z in ev791 if z['yr']==2026])
q3=np.array([z['r'] for z in ev791 if z['yr']==2026 and z['m'] in (7,8,9)])
c26=Counter(z['en'] for z in ev791 if z['yr']==2026)
print(f"ANCHOR791 2026_n={len(r26)} mean={r26.mean():.4f} med={np.median(r26):.4f} win={np.mean(r26>0):.3f} sigdays={len(c26)} ge3days={sum(1 for v in c26.values() if v>=3)} sig_on_ge3={sum(v for v in c26.values() if v>=3)} share_ge3={sum(v for v in c26.values() if v>=3)/len(r26):.3f} Q3_n={len(q3)} Q3_mean={q3.mean():.4f}")

def dedup(rows,label,draws=20000):
    if not rows:
        print(f'DEDUP791 {label} n=0'); return None
    by=defaultdict(list)
    for z in rows: by[z['en']].append(z['r'])
    day_means=np.array([np.mean(v) for v in by.values()])
    r=np.array([z['r'] for z in rows])
    rng=np.random.default_rng(791)
    # keep-1 random per signal day; expectation equals day-equal-weight mean exactly
    picks=np.empty((draws,len(by)))
    for j,v in enumerate(by.values()):
        picks[:,j]=np.array(v)[rng.integers(0,len(v),draws)]
    k1=picks.mean(axis=1)
    wk=defaultdict(list)
    for z in rows: wk[date.fromisoformat(days[z['en']]).isocalendar()[:2]].append(z['r'])
    wk_means=np.array([np.mean(v) for v in wk.values()])
    out=dict(label=label,n=len(r),days=len(by),weeks=len(wk),raw=r.mean(),dayew=day_means.mean(),
             weekew=wk_means.mean(),k1med=np.median(k1),k1p10=np.percentile(k1,10),k1p90=np.percentile(k1,90),
             maxk=max(len(v) for v in by.values()),ge3days=sum(1 for v in by.values() if len(v)>=3),
             ge3sig=sum(len(v) for v in by.values() if len(v)>=3))
    print(f"DEDUP791 {label} n={len(r)} sigdays={len(by)} weeks={len(wk)} max_per_day={out['maxk']} ge3days={out['ge3days']} sig_on_ge3={out['ge3sig']} "
          f"raw_mean={r.mean():.4f} raw_med={np.median(r):.4f} raw_win={np.mean(r>0):.3f} raw_bigloss5={np.mean(r<=-0.05):.3f} "
          f"dayEW_mean={day_means.mean():.4f} dayEW_med_daymean={np.median(day_means):.4f} dayEW_win_days={np.mean(day_means>0):.3f} "
          f"weekEW_mean={wk_means.mean():.4f} raw_minus_dayEW={r.mean()-day_means.mean():.4f} "
          f"keep1_med={np.median(k1):.4f} keep1_p10={np.percentile(k1,10):.4f} keep1_p90={np.percentile(k1,90):.4f} keep1_share_le0={np.mean(k1<=0):.3f} "
          f"net05_raw={r.mean()-0.005:.4f} net05_dayEW={day_means.mean()-0.005:.4f} net05_keep1med={np.median(k1)-0.005:.4f}")
    return out

res={}
for y in range(2021,2027): res[f'y{y}']=dedup([z for z in ev791 if z['yr']==y],f'year{y}')
res['prior']=dedup([z for z in ev791 if z['yr']<=2025],'pool2021-25')
res['p2425']=dedup([z for z in ev791 if z['yr'] in (2024,2025)],'pool2024-25')
res['all']=dedup(ev791,'all2021-26')
for label,ms in [('2026H1',range(1,7)),('2026H2',range(7,13)),('2026Q1',range(1,4)),('2026Q2',range(4,7)),('2026Q3',range(7,10)),('2026Q4partial',range(10,13))]:
    res[label]=dedup([z for z in ev791 if z['yr']==2026 and z['m'] in ms],label)
# monthly 2026 (dedup within month; day belongs to one month so exact)
for m in range(1,13):
    rows=[z for z in ev791 if z['yr']==2026 and z['m']==m]
    if rows: dedup(rows,f'2026-{m:02d}')
# decay gap under each weighting: 2026 minus 2021-25, and share of raw gap removed by dedup
for key in ('raw','dayew','weekew','k1med'):
    gap=res['y2026'][key]-res['prior'][key]
    print(f"GAP791 weighting={key} y2026={res['y2026'][key]:.4f} prior2021-25={res['prior'][key]:.4f} gap={gap:.4f}")
raw_gap=res['y2026']['raw']-res['prior']['raw']; day_gap=res['y2026']['dayew']-res['prior']['dayew']
print(f"GAP791 raw_gap={raw_gap:.4f} dayEW_gap={day_gap:.4f} gap_removed_by_dedup={raw_gap-day_gap:.4f} share_of_raw_gap_removed={(raw_gap-day_gap)/raw_gap if raw_gap else float('nan'):.3f} (negative share = dedup widens gap)")
# cluster-size strata, 2026 and prior
for period,rows0 in [('2026',[z for z in ev791 if z['yr']==2026]),('2021-25',[z for z in ev791 if z['yr']<=2025]),('2026Q3',[z for z in ev791 if z['yr']==2026 and z['m'] in (7,8,9)])]:
    cnt=Counter(z['en'] for z in rows0)
    for lab,cond in [('k1',lambda k:k==1),('k2',lambda k:k==2),('kge3',lambda k:k>=3),('kge2',lambda k:k>=2)]:
        rows=[z for z in rows0 if cond(cnt[z['en']])]
        if rows: dedup(rows,f'{period}_{lab}')
    # contribution of ge3 days to raw sum vs dayEW sum
    ge=[z for z in rows0 if cnt[z['en']]>=3]
    by=defaultdict(list)
    for z in rows0: by[z['en']].append(z['r'])
    print(f"CONTRIB791 {period} raw_sum={sum(z['r'] for z in rows0):.4f} ge3_raw_sum={sum(z['r'] for z in ge):.4f} ge3_share_of_signals={len(ge)/len(rows0):.3f} "
          f"dayEW_sum_of_daymeans={sum(np.mean(v) for v in by.values()):.4f} ge3_daymean_sum={sum(np.mean(v) for en,v in by.items() if len(v)>=3):.4f} ge3_share_of_days={sum(1 for v in by.values() if len(v)>=3)/len(by):.3f}")
# same-day pair co-movement (descriptive): sign agreement, both big-loss
for period,rows0 in [('2026',[z for z in ev791 if z['yr']==2026]),('2021-25',[z for z in ev791 if z['yr']<=2025])]:
    by=defaultdict(list)
    for z in rows0: by[z['en']].append(z['r'])
    pairs=[(a,b) for v in by.values() for ii,a in enumerate(v) for b in v[ii+1:]]
    if pairs:
        pa=np.array(pairs)
        print(f"PAIR791 {period} same_day_pairs={len(pairs)} sign_agree={np.mean((pa[:,0]>0)==(pa[:,1]>0)):.3f} both_neg={np.mean((pa[:,0]<0)&(pa[:,1]<0)):.3f} "
              f"both_bigloss5={np.mean((pa[:,0]<=-0.05)&(pa[:,1]<=-0.05)):.3f} pair_corr={np.corrcoef(pa[:,0],pa[:,1])[0,1]:.3f} (pair order arbitrary, corr descriptive only)")
    # list ge3 days 2026
    if period=='2026':
        for en in sorted(by):
            if len(by[en])>=3:
                print(f"GE3DAY791 date={days[en]} k={len(by[en])} day_mean={np.mean(by[en]):.4f} rets={','.join(f'{x:.4f}' for x in sorted(by[en]))}")
print('TRIALS791 descriptive dedup only: raw/dayEW/weekEW/keep1-random(20000 draws,seed791) x year/month/quarter/cluster-strata; no parameter search, no filter, W4 frozen from 786/766')
print('NOTE791 keep1 expectation equals dayEW mean by construction; keep1 spread is pick-noise only. Event layer gross unless net05 stated; single-stock portfolio already holds at most 1 name (P2 table).')
print('DONE791')
