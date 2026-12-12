#!/usr/bin/env python3
"""801 W4 single-signal-day upper-half flip by year/month (based on 791/786/766 frozen W4). Paper only, no orders, no new search.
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


# ===== 801 single-signal-day (k=1) in-band halves by year/month (descriptive only) =====
# Halves frozen from 786/796: lo=[0.960,0.965), hi=[0.965,0.970]. No new bins, no filter.
print('---801---')
ev=[]
for en,idxs in sig.items():
    k=len(idxs)
    for i in idxs:
        x=exit_day(en,i)
        if x and x>en:
            op=float(O[en,i]/Cf[en-1,i])
            ev.append(dict(en=en,i=i,r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en]),m=int(days[en][5:7]),k=k,
                           op=op,half=('hi' if op>=0.965 else 'lo')))
k1=[z for z in ev if z['k']==1]
def stats801(rows,label):
    if not rows: print(f'S801 {label} n=0'); return None
    r=np.array([z['r'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0
    se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S801 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"bigloss5={np.mean(r<=-0.05):.3f} bigwin10={np.mean(r>=0.10):.3f} sd={sd:.4f} se={se:.4f} "
          f"t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} net05={r.mean()-0.005:.4f} "
          f"p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f}")
    return r
# anchors vs 796 band table
for lab,rows in [('2026_k1_lo',[z for z in k1 if z['yr']==2026 and z['half']=='lo']),
                 ('2026_k1_hi',[z for z in k1 if z['yr']==2026 and z['half']=='hi']),
                 ('prior_k1_lo',[z for z in k1 if z['yr']<=2025 and z['half']=='lo']),
                 ('prior_k1_hi',[z for z in k1 if z['yr']<=2025 and z['half']=='hi']),
                 ('2026_k1_all',[z for z in k1 if z['yr']==2026]),
                 ('prior_k1_all',[z for z in k1 if z['yr']<=2025])]:
    stats801(rows,'ANCHOR_'+lab)
prior_hi=np.mean([z['r'] for z in k1 if z['yr']<=2025 and z['half']=='hi'])
prior_lo=np.mean([z['r'] for z in k1 if z['yr']<=2025 and z['half']=='lo'])
# yearly halves
for y in range(2021,2027):
    rows=[z for z in k1 if z['yr']==y]
    lo=[z for z in rows if z['half']=='lo']; hi=[z for z in rows if z['half']=='hi']
    print(f"YEAR801 year={y} k1_n={len(rows)} lo_n={len(lo)} hi_n={len(hi)} hi_share={len(hi)/len(rows):.3f} "
          f"hi_minus_lo={(np.mean([z['r'] for z in hi])-np.mean([z['r'] for z in lo])) if lo and hi else float('nan'):.4f} "
          f"hi_gap_vs_prior_hi={(np.mean([z['r'] for z in hi])-prior_hi) if hi else float('nan'):.4f} "
          f"lo_gap_vs_prior_lo={(np.mean([z['r'] for z in lo])-prior_lo) if lo else float('nan'):.4f}")
    stats801(lo,f'year{y}_lo'); stats801(hi,f'year{y}_hi'); stats801(rows,f'year{y}_all')
# half-year by year (H1/H2 within each year)
for y in range(2021,2027):
    for lab,ms in [('H1',range(1,7)),('H2',range(7,13))]:
        rows=[z for z in k1 if z['yr']==y and z['m'] in ms]
        if not rows: continue
        lo=[z for z in rows if z['half']=='lo']; hi=[z for z in rows if z['half']=='hi']
        print(f"HALF801 {y}{lab} k1_n={len(rows)} lo_n={len(lo)} hi_n={len(hi)}")
        stats801(lo,f'{y}{lab}_lo'); stats801(hi,f'{y}{lab}_hi')
# 2026 monthly halves + prior same calendar month pooled
for m in range(1,13):
    rows=[z for z in k1 if z['yr']==2026 and z['m']==m]
    pri=[z for z in k1 if z['yr']<=2025 and z['m']==m]
    if not rows and not pri: continue
    print(f"MONTH801 calmonth={m:02d} 2026_k1_n={len(rows)} prior_k1_n={len(pri)}")
    stats801([z for z in rows if z['half']=='lo'],f'2026-{m:02d}_lo')
    stats801([z for z in rows if z['half']=='hi'],f'2026-{m:02d}_hi')
    stats801([z for z in pri if z['half']=='lo'],f'prior_calmonth{m:02d}_lo')
    stats801([z for z in pri if z['half']=='hi'],f'prior_calmonth{m:02d}_hi')
# full year-month series k1 halves (nonempty only): sign/noise census
ym=[]
for y in range(2021,2027):
    for m in range(1,13):
        rows=[z for z in k1 if z['yr']==y and z['m']==m]
        if not rows: continue
        lo=[z['r'] for z in rows if z['half']=='lo']; hi=[z['r'] for z in rows if z['half']=='hi']
        ym.append((y,m,len(lo),np.mean(lo) if lo else np.nan,len(hi),np.mean(hi) if hi else np.nan))
        print(f"YM801 {y}-{m:02d} lo_n={len(lo)} lo_mean={np.mean(lo) if lo else float('nan'):.4f} hi_n={len(hi)} hi_mean={np.mean(hi) if hi else float('nan'):.4f}")
for lab,sel in [('prior2021-25',lambda y:y<=2025),('2026',lambda y:y==2026)]:
    for half,idx_n,idx_m in [('lo',2,3),('hi',4,5)]:
        cells=[c for c in ym if sel(c[0]) and c[idx_n]>0]
        cells2=[c for c in cells if c[idx_n]>=2]
        print(f"CENSUS801 {lab}_{half} months_with_n={len(cells)} neg_months={sum(1 for c in cells if c[idx_m]<0)} "
              f"neg_share={np.mean([c[idx_m]<0 for c in cells]):.3f} months_n_ge2={len(cells2)} "
              f"neg_months_n_ge2={sum(1 for c in cells2 if c[idx_m]<0)} "
              f"neg_share_n_ge2={np.mean([c[idx_m]<0 for c in cells2]) if cells2 else float('nan'):.3f} "
              f"worst_month_mean={min(c[idx_m] for c in cells):.4f} best_month_mean={max(c[idx_m] for c in cells):.4f}")
# leave-one-year-out prior pooled hi/lo (stability of the +2.38% base)
for y in range(2021,2026):
    stats801([z for z in k1 if z['yr']<=2025 and z['yr']!=y and z['half']=='hi'],f'prior_hi_drop{y}')
    stats801([z for z in k1 if z['yr']<=2025 and z['yr']!=y and z['half']=='lo'],f'prior_lo_drop{y}')
# 2026 hi sensitivity: drop worst/best single trade (descriptive, not a rule)
hi26=sorted([z for z in k1 if z['yr']==2026 and z['half']=='hi'],key=lambda z:z['r'])
stats801(hi26[1:],'2026_hi_drop_worst1'); stats801(hi26[2:],'2026_hi_drop_worst2')
stats801(hi26[:-1],'2026_hi_drop_best1')
lo26=sorted([z for z in k1 if z['yr']==2026 and z['half']=='lo'],key=lambda z:z['r'])
stats801(lo26[:-1],'2026_lo_drop_best1'); stats801(lo26[1:],'2026_lo_drop_worst1')
for z in hi26:
    print(f"HI26DAY801 date={days[z['en']]} r={z['r']:.4f} op={z['op']:.4f}")
print('TRIALS801 descriptive only: k1 halves (786/796 frozen bins) x year/half-year/month/year-month census + leave-one-year-out + drop-1 sensitivity; no parameter search, no filter, W4 frozen from 796/791/786/766')
print('NOTE801 event layer gross unless net05; monthly cells tiny, direction only; single-stock portfolio P2 unchanged.')
print('DONE801')
