#!/usr/bin/env python3
"""816 W4 top-box [0.969,0.970] flip composition (based on 806/801/796/786/766 frozen W4). Paper only, no orders, no new search.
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


# ===== 816 W4 top-box flip composition (descriptive only) =====
# Frozen from 811/806: k=1 single-signal-day, hi=[0.965,0.970], 0.001-wide op bins.
# Top box = [0.969,0.970]. Question: 2026 top (811: n=7, -3.70%, win 14.3%) vs
# 2021-25 positive-half pooled top (811: n=22, +3.73%, win 77.3%): yearly/monthly
# composition of the top box + adjacent-box comparison. Descriptive only:
# no threshold search, no filter, no new parameter. Gross event returns unless net05.
print('---816---')
ev816=[]
for en,idxs in sig.items():
    k=len(idxs)
    for i in idxs:
        x=exit_day(en,i)
        if x and x>en:
            op=float(O[en,i]/Cf[en-1,i]); yr=int(yrs[en]); m=int(days[en][5:7])
            ev816.append(dict(en=en,i=i,r=float(C[x,i]/O[en,i]-1),yr=yr,m=m,k=k,op=op,
                              half=('hi' if op>=0.965 else 'lo'),hy=yr*2+(0 if m<=6 else 1),
                              ym=days[en][:7]))
k1=[z for z in ev816 if z['k']==1]; hi=[z for z in k1 if z['half']=='hi']
def hylab(hy): return f"{hy//2}H{hy%2+1}"
def st(rows,label):
    if not rows: print(f'S816 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S816 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"bigloss5={np.mean(r<=-0.05):.3f} bigwin10={np.mean(r>=0.10):.3f} sd={sd:.4f} se={se:.4f} "
          f"t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} net05={r.mean()-0.005:.4f} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
HYS=list(range(2021*2,2026*2+2))
half_rows={hy:[z for z in hi if z['hy']==hy] for hy in HYS}
half_mean={hy:(np.mean([z['r'] for z in half_rows[hy]]) if half_rows[hy] else np.nan) for hy in HYS}
pos_hys=[hy for hy in HYS if hy<2026*2 and half_rows[hy] and half_mean[hy]>=0]
neg_prior=[hy for hy in HYS if hy<2026*2 and half_rows[hy] and half_mean[hy]<0]
print(f"HALVES816 hi pos_2021_25={[hylab(h) for h in pos_hys]} neg_prior={[hylab(h) for h in neg_prior]}")
BINS=[(0.965,0.966),(0.966,0.967),(0.967,0.968),(0.968,0.969),(0.969,0.9700001)]
def inbin(z,j): return BINS[j][0]<=z['op']<BINS[j][1]
def top(rows): return [z for z in rows if z['op']>=0.969]
GROUPS={
 '2026_two_neg_hi':[z for z in hi if z['hy'] in (2026*2,2026*2+1)],
 '2026H1_hi':[z for z in hi if z['hy']==2026*2],
 '2026H2_hi':[z for z in hi if z['hy']==2026*2+1],
 'pos_halves_2021_25_hi':[z for hy in pos_hys for z in half_rows[hy]],
 'precedent_2024H2_hi':[z for z in hi if z['hy']==2024*2+1],
 'prior_2021_25_hi_all':[z for z in hi if z['yr']<=2025],
}
# anchors: hi group and its top box, share + sum contribution
for lab,rows in GROUPS.items():
    st(rows,'ANCHOR_HI_'+lab); tr=top(rows); st(tr,'ANCHOR_TOP_'+lab)
    if rows and tr:
        print(f"TOPSHARE816 {lab} top_n={len(tr)} hi_n={len(rows)} top_share_n={len(tr)/len(rows):.3f} "
              f"top_sum={sum(z['r'] for z in tr):.4f} hi_sum={sum(z['r'] for z in rows):.4f} "
              f"top_share_sum={sum(z['r'] for z in tr)/sum(z['r'] for z in rows):.3f} "
              f"nontop_n={len(rows)-len(tr)} nontop_mean={np.mean([z['r'] for z in rows if z['op']<0.969]):.4f} "
              f"nontop_win={np.mean([z['r']>0 for z in rows if z['op']<0.969]):.3f}")
a=top(GROUPS['2026_two_neg_hi']); q=top(GROUPS['pos_halves_2021_25_hi'])
print(f"FLIP816 top_2026_n={len(a)} top_2026_mean={np.mean([z['r'] for z in a]):.4f} top_2026_win={np.mean([z['r']>0 for z in a]):.3f} "
      f"top_pos_n={len(q)} top_pos_mean={np.mean([z['r'] for z in q]):.4f} top_pos_win={np.mean([z['r']>0 for z in q]):.3f} "
      f"mean_diff_pp={(np.mean([z['r'] for z in a])-np.mean([z['r'] for z in q]))*100:.2f} "
      f"win_diff_pp={(np.mean([z['r']>0 for z in a])-np.mean([z['r']>0 for z in q]))*100:.1f} "
      f"sum_2026={sum(z['r'] for z in a):.4f} sum_pos={sum(z['r'] for z in q):.4f}")
# --- yearly + half-yearly top-box composition (k=1 hi) ---
for y in range(2021,2027):
    hyr=[z for z in hi if z['yr']==y]; tr=top(hyr)
    st(tr,f'YEAR_TOP_{y}')
    if hyr:
        print(f"YEARSHARE816 year={y} hi_n={len(hyr)} hi_mean={np.mean([z['r'] for z in hyr]):.4f} "
              f"top_n={len(tr)} top_share_n={len(tr)/len(hyr) if hyr else 0:.3f} "
              f"top_sum={sum(z['r'] for z in tr):.4f} hi_sum={sum(z['r'] for z in hyr):.4f}")
for hy in HYS:
    rows=half_rows[hy]; tr=top(rows)
    st(tr,f'HALF_TOP_{hylab(hy)}')
    if rows:
        print(f"HALFSHARE816 {hylab(hy)} hi_n={len(rows)} hi_mean={half_mean[hy]:.4f} top_n={len(tr)} "
              f"top_share_n={len(tr)/len(rows):.3f} top_sum={sum(z['r'] for z in tr):.4f} hi_sum={sum(z['r'] for z in rows):.4f} "
              f"pos_half={hy in pos_hys}")
# --- monthly top-box composition ---
def monthly(rows,label,yms):
    tot_n=len(rows); tot_s=sum(z['r'] for z in rows); active=0; negm=0; posm=0
    for ym in yms:
        mr=[z for z in rows if z['ym']==ym]
        if mr:
            active+=1; r=np.array([z['r'] for z in mr])
            if r.mean()<0: negm+=1
            elif r.mean()>0: posm+=1
            print(f"MONTH816 {label} ym={ym} n={len(mr)} share_n={len(mr)/tot_n:.3f} mean={r.mean():.4f} "
                  f"med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f} "
                  f"share_sum={r.sum()/tot_s if tot_s!=0 else float('nan'):.3f}")
        else:
            print(f"MONTH816 {label} ym={ym} n=0")
    print(f"MONTHSUM816 {label} months_in_window={len(yms)} active_months={active} neg_mean_months={negm} "
          f"pos_mean_months={posm} n={tot_n} sum={tot_s:.4f}")
monthly(a,'top_2026',[f'2026-{m:02d}' for m in range(1,12)])
monthly(top(GROUPS['2026H1_hi']),'top_2026H1',[f'2026-{m:02d}' for m in range(1,7)])
monthly(top(GROUPS['2026H2_hi']),'top_2026H2',[f'2026-{m:02d}' for m in range(7,12)])
# positive halves pooled by calendar month (descriptive; years pooled, not seasonal claim)
for m in range(1,13):
    mr=[z for z in q if z['m']==m]
    if mr:
        r=np.array([z['r'] for z in mr])
        print(f"CALMONTH816 top_pos_pooled month={m:02d} n={len(mr)} share_n={len(mr)/len(q):.3f} mean={r.mean():.4f} "
              f"med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
    else:
        print(f"CALMONTH816 top_pos_pooled month={m:02d} n=0")
# positive-half top trades by year-month (only months with trades; breadth check)
qyms=sorted({z['ym'] for z in q})
print(f"TOPPOSYM816 active_ym_count={len(qyms)} yms={qyms} "
      f"max_ym_n={max(sum(1 for z in q if z['ym']==ym) for ym in qyms)}")
for ym in qyms:
    mr=[z for z in q if z['ym']==ym]; r=np.array([z['r'] for z in mr])
    print(f"TOPPOSYM816 ym={ym} n={len(mr)} mean={r.mean():.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
# --- adjacent boxes: all five 0.001 bins, 2026 vs pos pooled vs precedent ---
for lab in ('2026_two_neg_hi','2026H1_hi','2026H2_hi','pos_halves_2021_25_hi','precedent_2024H2_hi','prior_2021_25_hi_all'):
    rows=GROUPS[lab]
    for j,(lo_,hi_) in enumerate(BINS):
        br=[z for z in rows if inbin(z,j)]
        blab=f"[{lo_:.3f},{min(hi_,0.970):.3f}{']' if hi_>0.970 else ')'}"
        if br:
            r=np.array([z['r'] for z in br])
            print(f"OPBIN816 {lab} bin={blab} n={len(br)} share={len(br)/len(rows):.3f} mean={r.mean():.4f} "
                  f"med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
        else:
            print(f"OPBIN816 {lab} bin={blab} n=0 share=0.000")
# top vs adjacent [0.968,0.969) vs rest, within-period gaps and flip gaps (descriptive)
for lab in ('2026_two_neg_hi','pos_halves_2021_25_hi'):
    rows=GROUPS[lab]
    tt=top(rows); adj=[z for z in rows if inbin(z,3)]; rest=[z for z in rows if z['op']<0.968]
    upper2=[z for z in rows if z['op']>=0.968]
    for nm,rr in (('top',tt),('adj_0968_0969',adj),('rest_0965_0968',rest),('upper2_0968_0970',upper2)):
        st(rr,f'ADJ_{lab}_{nm}')
    print(f"ADJGAP816 {lab} top_minus_adj_pp={(np.mean([z['r'] for z in tt])-np.mean([z['r'] for z in adj]))*100:.2f} "
          f"top_minus_rest_pp={(np.mean([z['r'] for z in tt])-np.mean([z['r'] for z in rest]))*100:.2f} "
          f"adj_minus_rest_pp={(np.mean([z['r'] for z in adj])-np.mean([z['r'] for z in rest]))*100:.2f}")
for j in range(5):
    ra=[z for z in GROUPS['2026_two_neg_hi'] if inbin(z,j)]
    rq=[z for z in GROUPS['pos_halves_2021_25_hi'] if inbin(z,j)]
    if ra and rq:
        print(f"BINFLIP816 bin_idx={j} lo={BINS[j][0]:.3f} n_2026={len(ra)} mean_2026={np.mean([z['r'] for z in ra]):.4f} "
              f"win_2026={np.mean([z['r']>0 for z in ra]):.3f} n_pos={len(rq)} mean_pos={np.mean([z['r'] for z in rq]):.4f} "
              f"win_pos={np.mean([z['r']>0 for z in rq]):.3f} "
              f"mean_diff_pp={(np.mean([z['r'] for z in ra])-np.mean([z['r'] for z in rq]))*100:.2f}")
# --- return buckets + concentration, top box ---
RB=[('<-5%',lambda r:r<-0.05),('-5..0%',lambda r:-0.05<=r<0),('0..5%',lambda r:0<=r<0.05),
    ('5..10%',lambda r:0.05<=r<0.10),('>=10%',lambda r:r>=0.10)]
for lab,rows in [('top_2026',a),('top_2026H1',top(GROUPS['2026H1_hi'])),('top_2026H2',top(GROUPS['2026H2_hi'])),
                 ('top_pos_pooled',q),('top_precedent_2024H2',top(GROUPS['precedent_2024H2_hi']))]:
    for blab,f in RB:
        br=[z for z in rows if f(z['r'])]
        print(f"RBUCKET816 {lab} bucket={blab} n={len(br)} share={len(br)/len(rows) if rows else 0:.3f} "
              f"sum={sum(z['r'] for z in br):.4f}")
    if rows:
        rs=sorted((z['r'] for z in rows)); tot=sum(rs)
        print(f"CONC816 {lab} n={len(rows)} sum={tot:.4f} worst1={rs[0]:.4f} worst3_sum={sum(rs[:3]):.4f} "
              f"worst3_share_of_sum={sum(rs[:3])/tot if tot!=0 else float('nan'):.3f} best1={rs[-1]:.4f} "
              f"neg_n={sum(1 for x in rs if x<0)} pos_n={sum(1 for x in rs if x>0)}")
# constituent top-box trades: 2026 + precedent (dates only)
for lab,rows in [('top_2026',a),('top_precedent_2024H2',top(GROUPS['precedent_2024H2_hi']))]:
    for z in sorted(rows,key=lambda z:z['en']):
        print(f"DAY816 {lab} date={days[z['en']]} r={z['r']:.4f} op={z['op']:.4f}")
# all-k sensitivity anchor: top box without k=1 restriction (same frozen bin)
allhi=[z for z in ev816 if z['half']=='hi']
for lab,rows in [('allk_top_2026',[z for z in allhi if z['yr']==2026 and z['op']>=0.969]),
                 ('allk_top_2021_25_all',[z for z in allhi if z['yr']<=2025 and z['op']>=0.969]),
                 ('allk_top_pos_halves',[z for z in allhi if z['hy'] in pos_hys and z['op']>=0.969]),
                 ('allk_top_2024H2',[z for z in allhi if z['hy']==2024*2+1 and z['op']>=0.969])]:
    st(rows,lab)
for y in range(2021,2027):
    st([z for z in allhi if z['yr']==y and z['op']>=0.969],f'allk_top_year_{y}')
print('TRIALS816 descriptive only: frozen k1-hi top box [0.969,0.970] (2026 vs 2021-25 positive halves pooled vs 2024H2 precedent) x year/half/month + adjacent 0.001 bins + return buckets + all-k anchor; zero new parameters, no scan, no filter, W4 frozen from 811/806/801/796/786/766')
print('NOTE816 event layer gross unless net05; sums are arithmetic event-return sums, not portfolio compounding; 2026H2 partial (entry to 2026-11-30, Dec not in window); bins are descriptive partitions, not tradable thresholds; events non-independent, t is magnitude reference only.')
print('DONE816')

# ===== 821 W4 upper-two-box August cluster composition (descriptive only) =====
# Frozen from 816: k=1 single-signal-day, hi=[0.965,0.970], top=[0.969,0.970],
# adjacent=[0.968,0.969), upper2=[0.968,0.970] (op>=0.968 within hi).
# Question: 2026 top-box negatives concentrated in Aug (3 trades, 65.8% of
# arithmetic sum); upper2 2026 -3.50% vs positive halves +3.93%. Detail
# 2026-08 upper2 trades (landing/return) vs historical August same box.
# Descriptive only: no filter, no new parameter, no scan. Gross unless net.
print('---821---')
upper=[z for z in hi if z['op']>=0.968]
def st821(rows,label):
    if not rows: print(f'S821 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S821 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"sd={sd:.4f} se={se:.4f} t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} "
          f"net025={r.mean()-0.0025:.4f} net05={r.mean()-0.005:.4f} net10={r.mean()-0.01:.4f} "
          f"neg_n={int(np.sum(r<0))} neg_sum={r[r<0].sum():.4f} pos_n={int(np.sum(r>0))} pos_sum={r[r>0].sum():.4f} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
def box(z): return 'top' if z['op']>=0.969 else 'adj'
u26=[z for z in upper if z['yr']==2026]
upos=[z for z in upper if z['hy'] in pos_hys]
u2125=[z for z in upper if z['yr']<=2025]
# anchors (verify 816 numbers)
st821(u26,'ANCHOR_upper2_2026'); st821(upos,'ANCHOR_upper2_pos_halves_2021_25')
st821(u2125,'ANCHOR_upper2_2021_25_all')
st821([z for z in u26 if z['op']>=0.969],'ANCHOR_top_2026')
st821([z for z in u26 if z['op']<0.969],'ANCHOR_adj_2026')
print(f"ANCHOR821 upper2_mean_diff_pp={(np.mean([z['r'] for z in u26])-np.mean([z['r'] for z in upos]))*100:.2f} "
      f"win_diff_pp={(np.mean([z['r']>0 for z in u26])-np.mean([z['r']>0 for z in upos]))*100:.1f}")
# 2026 monthly upper2
for m in range(1,12):
    mr=[z for z in u26 if z['m']==m]
    if mr:
        r=np.array([z['r'] for z in mr])
        print(f"MONTH821 upper2_2026 ym=2026-{m:02d} n={len(mr)} share_n={len(mr)/len(u26):.3f} mean={r.mean():.4f} "
              f"med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f} "
              f"share_sum={r.sum()/sum(z['r'] for z in u26):.3f} top_n={sum(1 for z in mr if box(z)=='top')} adj_n={sum(1 for z in mr if box(z)=='adj')}")
    else:
        print(f"MONTH821 upper2_2026 ym=2026-{m:02d} n=0")
# 2026-08 detail
aug26=sorted([z for z in u26 if z['m']==8],key=lambda z:z['en'])
st821(aug26,'aug2026_upper2')
st821([z for z in aug26 if box(z)=='top'],'aug2026_top')
st821([z for z in aug26 if box(z)=='adj'],'aug2026_adj')
for z in aug26:
    print(f"DAY821 aug2026 date={days[z['en']]} box={box(z)} op={z['op']:.4f} r={z['r']:.4f} sym={syms[z['i']]}")
# all 2026 upper2 trades chronological (context)
for z in sorted(u26,key=lambda z:z['en']):
    print(f"DAY821 upper2_2026 date={days[z['en']]} box={box(z)} op={z['op']:.4f} r={z['r']:.4f}")
# August share of 2026 upper2 (arithmetic sum / negative sum / n)
tot=sum(z['r'] for z in u26); augs=sum(z['r'] for z in aug26)
negtot=sum(z['r'] for z in u26 if z['r']<0); augneg=sum(z['r'] for z in aug26 if z['r']<0)
top26=[z for z in u26 if box(z)=='top']; augtop=[z for z in aug26 if box(z)=='top']
print(f"SHARE821 aug_n={len(aug26)} upper2_2026_n={len(u26)} share_n={len(aug26)/len(u26):.3f} "
      f"aug_sum={augs:.4f} upper2_2026_sum={tot:.4f} share_sum={augs/tot:.3f} "
      f"aug_neg_sum={augneg:.4f} upper2_2026_neg_sum={negtot:.4f} share_neg_sum={augneg/negtot:.3f} "
      f"aug_top_n={len(augtop)} aug_top_sum={sum(z['r'] for z in augtop):.4f} top_2026_sum={sum(z['r'] for z in top26):.4f} "
      f"aug_top_share_top_sum={sum(z['r'] for z in augtop)/sum(z['r'] for z in top26):.3f}")
st821([z for z in u26 if z['m']!=8],'upper2_2026_ex_aug')
st821([z for z in u26 if z['m']!=8 and box(z)=='top'],'top_2026_ex_aug')
# historical August same box, by year + pooled; also top/adj split pooled
for y in range(2021,2027):
    st821([z for z in upper if z['yr']==y and z['m']==8],f'aug_upper2_{y}')
aug_hist=[z for z in upper if z['yr']<=2025 and z['m']==8]
st821(aug_hist,'aug_upper2_2021_25_pooled')
st821([z for z in aug_hist if box(z)=='top'],'aug_top_2021_25_pooled')
st821([z for z in aug_hist if box(z)=='adj'],'aug_adj_2021_25_pooled')
st821([z for z in upos if z['m']==8],'aug_upper2_pos_halves_pooled')
for z in sorted(aug_hist,key=lambda z:z['en']):
    print(f"DAY821 aug_hist date={days[z['en']]} box={box(z)} op={z['op']:.4f} r={z['r']:.4f}")
if aug26 and aug_hist:
    ra=np.array([z['r'] for z in aug26]); rh=np.array([z['r'] for z in aug_hist])
    print(f"COMPARE821 aug2026_vs_aug2021_25 n26={len(ra)} mean26={ra.mean():.4f} win26={np.mean(ra>0):.3f} "
          f"nhist={len(rh)} meanhist={rh.mean():.4f} winhist={np.mean(rh>0):.3f} "
          f"mean_diff_pp={(ra.mean()-rh.mean())*100:.2f} win_diff_pp={(np.mean(ra>0)-np.mean(rh>0))*100:.1f} "
          f"op_mean26={np.mean([z['op'] for z in aug26]):.4f} op_meanhist={np.mean([z['op'] for z in aug_hist]):.4f}")
# yearly upper2 (context) + Aug share within each year
for y in range(2021,2027):
    yr_rows=[z for z in upper if z['yr']==y]; st821(yr_rows,f'year_upper2_{y}')
    ay=[z for z in yr_rows if z['m']==8]
    if yr_rows:
        print(f"AUGYEAR821 year={y} upper2_n={len(yr_rows)} aug_n={len(ay)} share_n={len(ay)/len(yr_rows):.3f} "
              f"upper2_sum={sum(z['r'] for z in yr_rows):.4f} aug_sum={sum(z['r'] for z in ay):.4f}")
# calendar-month upper2 2021-25 pooled (descriptive breadth, not seasonal claim)
for m in range(1,13):
    mr=[z for z in u2125 if z['m']==m]
    if mr:
        r=np.array([z['r'] for z in mr])
        print(f"CALMONTH821 upper2_2021_25 month={m:02d} n={len(mr)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
    else:
        print(f"CALMONTH821 upper2_2021_25 month={m:02d} n=0")
# all-k sensitivity anchor for Aug upper2 (same frozen box, no k=1 restriction)
allupper=[z for z in ev816 if z['op']>=0.968]
st821([z for z in allupper if z['yr']==2026 and z['m']==8],'allk_aug2026_upper2')
st821([z for z in allupper if z['yr']<=2025 and z['m']==8],'allk_aug2021_25_upper2')
st821([z for z in allupper if z['yr']==2026],'allk_upper2_2026')
print('TRIALS821 descriptive only: frozen k1 upper2 [0.968,0.970] (top[0.969,0.970]+adj[0.968,0.969)) x 2026-08 detail + historical Aug 2021-25 + 2026 monthly/yearly context + all-k anchor; zero new parameters, no scan, no filter, W4 frozen from 816/811/806/766')
print('NOTE821 event layer gross unless net; sums are arithmetic event-return sums, not portfolio compounding; 2026 entry to 2026-11-30; Aug is descriptive partition, not a tradable/seasonal rule; events non-independent, t magnitude reference only.')
print('DONE821')

# ===== 829 W4 August all-k vs k=1 difference composition (descriptive only) =====
# Frozen from 821/816: upper2=[0.968,0.970] (top[0.969,0.970]+adj[0.968,0.969)),
# within W4 entry open ratio [0.96,0.97]. k = number of W4 signals on entry day.
# k=1 subset vs all-k (no k restriction), August only: identify the extra
# trade(s) in 2026-08 (821: all-k n=5/-5.90% vs k=1 n=4/-6.46%) with landing
# op/return/box/k and same-day other signals, plus historical August all-k
# same-box comparison by year/pooled. Descriptive only: no filter, no new
# parameter, no scan. Gross event returns unless net.
print('---829---')
def st829(rows,label):
    if not rows: print(f'S829 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S829 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"sd={sd:.4f} se={se:.4f} t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} "
          f"net025={r.mean()-0.0025:.4f} net05={r.mean()-0.005:.4f} net10={r.mean()-0.01:.4f} "
          f"neg_n={int(np.sum(r<0))} neg_sum={r[r<0].sum():.4f} pos_n={int(np.sum(r>0))} pos_sum={r[r>0].sum():.4f} "
          f"top_n={sum(1 for z in rows if z['op']>=0.969)} adj_n={sum(1 for z in rows if z['op']<0.969)} "
          f"k_vals={sorted(z['k'] for z in rows)} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
def box829(z): return 'top' if z['op']>=0.969 else 'adj'
allupper829=[z for z in ev816 if z['op']>=0.968]
k1upper829=[z for z in allupper829 if z['k']==1]
# anchors vs 821
aug26_k1=sorted([z for z in k1upper829 if z['yr']==2026 and z['m']==8],key=lambda z:(z['en'],z['i']))
aug26_all=sorted([z for z in allupper829 if z['yr']==2026 and z['m']==8],key=lambda z:(z['en'],z['i']))
aug_hist_k1=sorted([z for z in k1upper829 if z['yr']<=2025 and z['m']==8],key=lambda z:(z['en'],z['i']))
aug_hist_all=sorted([z for z in allupper829 if z['yr']<=2025 and z['m']==8],key=lambda z:(z['en'],z['i']))
st829(aug26_k1,'ANCHOR_k1_aug2026_upper2')
st829(aug26_all,'ANCHOR_allk_aug2026_upper2')
st829(aug_hist_k1,'ANCHOR_k1_aug2021_25_upper2')
st829(aug_hist_all,'ANCHOR_allk_aug2021_25_upper2')
st829([z for z in allupper829 if z['yr']==2026],'ANCHOR_allk_upper2_2026')
if aug26_k1 and aug26_all:
    rk=np.array([z['r'] for z in aug26_k1]); ra=np.array([z['r'] for z in aug26_all])
    print(f"DIFF829 aug2026 allk_minus_k1 dn={len(ra)-len(rk)} mean_allk={ra.mean():.4f} mean_k1={rk.mean():.4f} "
          f"mean_diff_pp={(ra.mean()-rk.mean())*100:.2f} sum_allk={ra.sum():.4f} sum_k1={rk.sum():.4f} sum_diff={ra.sum()-rk.sum():.4f} "
          f"win_allk={np.mean(ra>0):.3f} win_k1={np.mean(rk>0):.3f} "
          f"op_mean_allk={np.mean([z['op'] for z in aug26_all]):.4f} op_mean_k1={np.mean([z['op'] for z in aug26_k1]):.4f}")
# extra trades = all-k minus k=1, by (en,i)
def extra(allrows,k1rows):
    ks={(z['en'],z['i']) for z in k1rows}
    return [z for z in allrows if (z['en'],z['i']) not in ks]
extra26=extra(aug26_all,aug26_k1); extra_hist=extra(aug_hist_all,aug_hist_k1)
st829(extra26,'extra_aug2026_allk_minus_k1')
st829(extra_hist,'extra_aug2021_25_allk_minus_k1')
for z in aug26_all:
    print(f"DAY829 aug2026_allk date={days[z['en']]} box={box829(z)} op={z['op']:.4f} r={z['r']:.4f} k={z['k']} sym={syms[z['i']]} in_k1={int(z['k']==1)}")
for z in extra26:
    print(f"EXTRA829 aug2026 date={days[z['en']]} box={box829(z)} op={z['op']:.4f} r={z['r']:.4f} k={z['k']} sym={syms[z['i']]}")
    # same-day all W4 signals (why k>1): every signal that day, any op bin
    same=sorted([w for w in ev816 if w['en']==z['en']],key=lambda w:w['op'])
    print(f"SAMEDAY829 date={days[z['en']]} k={z['k']} n_ev816={len(same)}")
    for w in same:
        print(f"SAMEDAY829_ROW date={days[w['en']]} sym={syms[w['i']]} op={w['op']:.4f} r={w['r']:.4f} "
              f"half={w['half']} upper2={int(w['op']>=0.968)} is_extra={int(w['i']==z['i'])}")
for z in extra_hist:
    print(f"EXTRA829 aug_hist date={days[z['en']]} box={box829(z)} op={z['op']:.4f} r={z['r']:.4f} k={z['k']} sym={syms[z['i']]}")
# top/adj split, aug2026 both calibres + historical both
for lab,rows in [('k1_aug2026',aug26_k1),('allk_aug2026',aug26_all),
                 ('k1_aug2021_25',aug_hist_k1),('allk_aug2021_25',aug_hist_all)]:
    st829([z for z in rows if box829(z)=='top'],f'{lab}_top')
    st829([z for z in rows if box829(z)=='adj'],f'{lab}_adj')
# historical August all-k by year + k=1 by year (same box)
for y in range(2021,2027):
    st829([z for z in allupper829 if z['yr']==y and z['m']==8],f'allk_aug_upper2_{y}')
    st829([z for z in k1upper829 if z['yr']==y and z['m']==8],f'k1_aug_upper2_{y}')
for z in aug_hist_all:
    print(f"DAY829 aug_hist_allk date={days[z['en']]} box={box829(z)} op={z['op']:.4f} r={z['r']:.4f} k={z['k']} sym={syms[z['i']]} in_k1={int(z['k']==1)}")
# compare 2026-08 vs historical Aug, all-k calibre (and k=1 for reference)
for lab,a,h in [('allk',aug26_all,aug_hist_all),('k1',aug26_k1,aug_hist_k1)]:
    if a and h:
        ra=np.array([z['r'] for z in a]); rh=np.array([z['r'] for z in h])
        print(f"COMPARE829 {lab} aug2026_vs_aug2021_25 n26={len(ra)} mean26={ra.mean():.4f} win26={np.mean(ra>0):.3f} sum26={ra.sum():.4f} "
              f"nhist={len(rh)} meanhist={rh.mean():.4f} winhist={np.mean(rh>0):.3f} sumhist={rh.sum():.4f} "
              f"mean_diff_pp={(ra.mean()-rh.mean())*100:.2f} win_diff_pp={(np.mean(ra>0)-np.mean(rh>0))*100:.1f} "
              f"op_mean26={np.mean([z['op'] for z in a]):.4f} op_meanhist={np.mean([z['op'] for z in h]):.4f}")
# context: August share within 2026 upper2, all-k vs k=1; ex-Aug remainder
for lab,pool,aug in [('allk',[z for z in allupper829 if z['yr']==2026],aug26_all),
                     ('k1',[z for z in k1upper829 if z['yr']==2026],aug26_k1)]:
    tot=sum(z['r'] for z in pool); augs=sum(z['r'] for z in aug)
    negtot=sum(z['r'] for z in pool if z['r']<0); augneg=sum(z['r'] for z in aug if z['r']<0)
    print(f"SHARE829 {lab} aug_n={len(aug)} upper2_2026_n={len(pool)} share_n={len(aug)/len(pool):.3f} "
          f"aug_sum={augs:.4f} upper2_2026_sum={tot:.4f} share_sum={augs/tot if tot else float('nan'):.3f} "
          f"aug_neg_sum={augneg:.4f} upper2_2026_neg_sum={negtot:.4f} share_neg_sum={augneg/negtot if negtot else float('nan'):.3f}")
    st829([z for z in pool if z['m']!=8],f'{lab}_upper2_2026_ex_aug')
    st829(pool,f'{lab}_upper2_2026_all')
# yearly all-k upper2 + Aug share (historical breadth, descriptive)
for y in range(2021,2027):
    yr_rows=[z for z in allupper829 if z['yr']==y]; ay=[z for z in yr_rows if z['m']==8]
    st829(yr_rows,f'allk_year_upper2_{y}')
    if yr_rows:
        print(f"AUGYEAR829 allk year={y} upper2_n={len(yr_rows)} aug_n={len(ay)} share_n={len(ay)/len(yr_rows):.3f} "
              f"upper2_sum={sum(z['r'] for z in yr_rows):.4f} aug_sum={sum(z['r'] for z in ay):.4f}")
# k distribution overall upper2 August pooled all years (descriptive)
aug_all_years=[z for z in allupper829 if z['m']==8]
st829(aug_all_years,'allk_aug_upper2_2021_26_pooled')
print(f"KDIST829 aug_upper2_all_years k_counts={ {k:sum(1 for z in aug_all_years if z['k']==k) for k in sorted({z['k'] for z in aug_all_years})} }")
print('TRIALS829 descriptive only: frozen upper2 [0.968,0.970] August all-k vs k=1 difference (extra trade detail + same-day signals) + historical Aug 2021-25 all-k same box by year/pooled + 2026 share/ex-Aug context; zero new parameters, no scan, no filter, W4 frozen from 821/816/811/806/766')
print('NOTE829 event layer gross unless net; sums are arithmetic event-return sums, not portfolio compounding; 2026 entry to 2026-11-30; all-k/k=1 and August are descriptive partitions, not tradable/seasonal rules; events non-independent (same-day signals share a day), t magnitude reference only.')
print('DONE829')

# ===== 834 W4 2026-08-31 k=3 whole-pool vs historical August k>=3 days =====
# Frozen W4 centre cell from 829/821/816/766: entry open ratio [0.96,0.97],
# rp60<=0.5 (see header). Whole pool = ALL W4 signals on the entry day
# (any landing op in [0.96,0.97]), k = signals that day. Question: reproduce
# 2026-08-31's 3 trades (829 SAMEDAY829_ROW) and list every August k>=3
# signal day 2021-2026 whole-pool (date/k/per-trade op+r/day mean+win),
# compared with 2026-08-31. Descriptive only: no k/month filter, no new
# parameter, no scan. Gross event returns unless net.
print('---834---')
from collections import Counter as _Counter834
def _bin834(z):
    op=z['op']
    if op>=0.969: return 'top[0.969,0.970]'
    if op>=0.968: return 'adj[0.968,0.969)'
    if op>=0.965: return 'hi_nonupper[0.965,0.968)'
    return 'lo[0.960,0.965)'
def st834(rows,label):
    if not rows: print(f'S834 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S834 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"sd={sd:.4f} se={se:.4f} t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} "
          f"net025={r.mean()-0.0025:.4f} net05={r.mean()-0.005:.4f} net10={r.mean()-0.01:.4f} "
          f"neg_n={int(np.sum(r<0))} neg_sum={r[r<0].sum():.4f} pos_n={int(np.sum(r>0))} pos_sum={r[r>0].sum():.4f} "
          f"days={len({z['en'] for z in rows})} k_vals={sorted(z['k'] for z in rows)} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
# group whole pool by entry day
_byday834={}
for _z in ev816: _byday834.setdefault(_z['en'],[]).append(_z)
for _en in _byday834: _byday834[_en]=sorted(_byday834[_en],key=lambda z:z['op'])
_aug_days834=sorted([en for en in _byday834 if int(days[en][5:7])==8])
_kge3_days834=[en for en in _aug_days834 if len(_byday834[en])>=3]
# funnel: August signal days / trades / k distribution, by year and pooled
for _y in range(2021,2027):
    _yd=[en for en in _aug_days834 if int(days[en][:4])==_y]
    _kd=dict(sorted(_Counter834(len(_byday834[en]) for en in _yd).items()))
    print(f"FUNNEL834 aug year={_y} signal_days={len(_yd)} trades={sum(len(_byday834[en]) for en in _yd)} "
          f"k_day_counts={_kd} kge3_days={sum(1 for en in _yd if len(_byday834[en])>=3)} "
          f"kge3_trades={sum(len(_byday834[en]) for en in _yd if len(_byday834[en])>=3)}")
_kd_all=dict(sorted(_Counter834(len(_byday834[en]) for en in _aug_days834).items()))
print(f"FUNNEL834 aug pooled_2021_26 signal_days={len(_aug_days834)} trades={sum(len(_byday834[en]) for en in _aug_days834)} "
      f"k_day_counts={_kd_all} kge3_days={len(_kge3_days834)} "
      f"kge3_trades={sum(len(_byday834[en]) for en in _kge3_days834)}")
# anchor: 2026-08-31 whole pool (829: 0.9649/-6.08%, 0.9676/+1.19%, 0.9691/-3.65%)
_en831=didx['2026-08-31']; _rows831=_byday834.get(_en831,[])
print(f"ANCHOR834 date=2026-08-31 k={len(_rows831)}")
for _z in _rows831:
    print(f"ROW834 date=2026-08-31 sym={syms[_z['i']]} op={_z['op']:.4f} r={_z['r']:.4f} bin={_bin834(_z)} half={_z['half']}")
st834(_rows831,'day_2026-08-31_wholepool')
# every August k>=3 day 2021-2026, whole pool
for _en in _kge3_days834:
    _rows=_byday834[_en]; _r=np.array([z['r'] for z in _rows]); _op=np.array([z['op'] for z in _rows])
    print(f"DAY834 date={days[_en]} k={len(_rows)} mean={_r.mean():.4f} med={np.median(_r):.4f} "
          f"win={np.mean(_r>0):.3f} sum={_r.sum():.4f} neg_n={int(np.sum(_r<0))} pos_n={int(np.sum(_r>0))} "
          f"op_mean={_op.mean():.4f} op_min={_op.min():.4f} op_max={_op.max():.4f} "
          f"is_2026-08-31={int(_en==_en831)}")
    for _z in _rows:
        print(f"ROW834 date={days[_en]} sym={syms[_z['i']]} op={_z['op']:.4f} r={_z['r']:.4f} bin={_bin834(_z)} half={_z['half']}")
# pooled whole-pool trades on August k>=3 days: all / ex-8-31 / 2021-25 / 2026 / k==3 / k>3
_pool834=[z for en in _kge3_days834 for z in _byday834[en]]
_pool_ex831=[z for z in _pool834 if z['en']!=_en831]
_pool_hist=[z for z in _pool834 if z['yr']<=2025]
_pool_2026=[z for z in _pool834 if z['yr']==2026]
st834(_pool834,'aug_kge3_2021_26_pooled')
st834(_pool_ex831,'aug_kge3_ex_2026-08-31')
st834(_pool_hist,'aug_kge3_2021_25_pooled')
st834(_pool_2026,'aug_kge3_2026_pooled')
st834([z for z in _pool834 if z['k']==3],'aug_keq3_2021_26_pooled')
st834([z for z in _pool834 if z['k']>3],'aug_kgt3_2021_26_pooled')
# day-level (each k>=3 day one obs: daily mean / daily win) pooled variants
for _lab,_dens in [('all_2021_26',_kge3_days834),
                   ('ex_2026-08-31',[en for en in _kge3_days834 if en!=_en831]),
                   ('hist_2021_25',[en for en in _kge3_days834 if int(days[en][:4])<=2025]),
                   ('y2026',[en for en in _kge3_days834 if int(days[en][:4])==2026])]:
    if _dens:
        _dm=np.array([np.mean([z['r'] for z in _byday834[en]]) for en in _dens])
        _dw=np.array([np.mean([z['r']>0 for z in _byday834[en]]) for en in _dens])
        print(f"DAYLEVEL834 {_lab} days={len(_dens)} daily_mean_of_means={_dm.mean():.4f} "
              f"daily_mean_med={np.median(_dm):.4f} daily_mean_min={_dm.min():.4f} daily_mean_max={_dm.max():.4f} "
              f"neg_mean_days={int(np.sum(_dm<0))} pos_mean_days={int(np.sum(_dm>0))} "
              f"mean_daily_win={_dw.mean():.3f}")
    else:
        print(f"DAYLEVEL834 {_lab} days=0")
# comparison: 2026-08-31 vs pooled ex-itself and vs 2021-25 pooled
for _lab,_rows in [('ex_2026-08-31',_pool_ex831),('hist_2021_25',_pool_hist),('all_2021_26',_pool834)]:
    if _rows831 and _rows:
        _ra=np.array([z['r'] for z in _rows831]); _rh=np.array([z['r'] for z in _rows])
        print(f"COMPARE834 aug31_vs_{_lab} n31={len(_ra)} mean31={_ra.mean():.4f} win31={np.mean(_ra>0):.3f} sum31={_ra.sum():.4f} "
              f"npool={len(_rh)} meanpool={_rh.mean():.4f} winpool={np.mean(_rh>0):.3f} sumpool={_rh.sum():.4f} "
              f"mean_diff_pp={(_ra.mean()-_rh.mean())*100:.2f} win_diff_pp={(np.mean(_ra>0)-np.mean(_rh>0))*100:.1f} "
              f"op_mean31={np.mean([z['op'] for z in _rows831]):.4f} op_meanpool={np.mean([z['op'] for z in _rows]):.4f}")
# rarity context: August trades by k class (descriptive denominator only)
_aug_all834=[z for en in _aug_days834 for z in _byday834[en]]
for _lab,_rows in [('k1',[z for z in _aug_all834 if z['k']==1]),
                   ('k2',[z for z in _aug_all834 if z['k']==2]),
                   ('kge3',_pool834)]:
    st834(_rows,f'aug_all_2021_26_{_lab}')
print('TRIALS834 descriptive only: frozen W4 [0.96,0.97] rp60<=0.5 whole pool, 2026-08-31 k=3 detail + all August k>=3 signal days 2021-2026 whole-pool by day/trade + pooled/day-level comparison; zero new parameters, no scan, no k/month filter, W4 frozen from 829/821/816/811/806/766')
print('NOTE834 event layer gross unless net; sums are arithmetic event-return sums, not portfolio compounding; 2026 entry to 2026-11-30 (August complete in window); k>=3/August are descriptive partitions, not tradable rules; same-day trades share a day (non-independent), t magnitude reference only.')
print('DONE834')

# ===== 839 W4 August k=2 whole-pool composition vs k=1/k=3 (descriptive only) =====
# Frozen W4 from 834/829/821/816/766: entry open ratio [0.96,0.97], rp60<=0.5.
# Whole pool = ALL W4 signals on the entry day, k = signals that day.
# Question: the 3 August k=2 days / 6 trades behind 834's k=2 line
# (mean +4.62%, med +0.36%, win 50.0%, sum +27.72pp, op_mean 0.9648):
# per-day/per-trade landing op + return, vs August k=1 and k=3 whole pools.
# Descriptive only: no k/month/landing filter, no new parameter, no scan.
# Gross event returns unless net.
print('---839---')
def st839(rows,label):
    if not rows: print(f'S839 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S839 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"sd={sd:.4f} se={se:.4f} t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} "
          f"net025={r.mean()-0.0025:.4f} net05={r.mean()-0.005:.4f} net10={r.mean()-0.01:.4f} "
          f"neg_n={int(np.sum(r<0))} neg_sum={r[r<0].sum():.4f} pos_n={int(np.sum(r>0))} pos_sum={r[r>0].sum():.4f} "
          f"days={len({z['en'] for z in rows})} k_vals={sorted(z['k'] for z in rows)} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
_byday839=_byday834; _aug_days839=_aug_days834
_k2_days839=[en for en in _aug_days839 if len(_byday839[en])==2]
_k1_days839=[en for en in _aug_days839 if len(_byday839[en])==1]
_k3_days839=[en for en in _aug_days839 if len(_byday839[en])==3]
# funnel by year: August days/trades split by k class
for _y in range(2021,2027):
    _yd=[en for en in _aug_days839 if int(days[en][:4])==_y]
    _parts=[]
    for _k in (1,2,3):
        _kd=[en for en in _yd if len(_byday839[en])==_k]
        _parts.append(f"k{_k}_days={len(_kd)} k{_k}_trades={sum(len(_byday839[en]) for en in _kd)}")
    print(f"FUNNEL839 aug year={_y} signal_days={len(_yd)} trades={sum(len(_byday839[en]) for en in _yd)} " + ' '.join(_parts))
print(f"FUNNEL839 aug pooled_2021_26 signal_days={len(_aug_days839)} "
      f"trades={sum(len(_byday839[en]) for en in _aug_days839)} "
      f"k1_days={len(_k1_days839)} k2_days={len(_k2_days839)} k3_days={len(_k3_days839)} "
      f"k2_dates={[days[en] for en in _k2_days839]}")
# every August k=2 day, whole pool, per-trade landing/return
for _en in _k2_days839:
    _rows=_byday839[_en]; _r=np.array([z['r'] for z in _rows]); _op=np.array([z['op'] for z in _rows])
    print(f"DAY839 date={days[_en]} k=2 mean={_r.mean():.4f} med={np.median(_r):.4f} "
          f"win={np.mean(_r>0):.3f} sum={_r.sum():.4f} neg_n={int(np.sum(_r<0))} pos_n={int(np.sum(_r>0))} "
          f"op_mean={_op.mean():.4f} op_min={_op.min():.4f} op_max={_op.max():.4f} op_gap={_op.max()-_op.min():.4f} "
          f"r_gap_pp={(_r.max()-_r.min())*100:.2f}")
    for _z in _rows:
        print(f"ROW839 date={days[_en]} sym={syms[_z['i']]} op={_z['op']:.4f} r={_z['r']:.4f} bin={_bin834(_z)} half={_z['half']}")
# pooled k classes (anchors vs 834) + k=2 year splits
_k2=[z for en in _k2_days839 for z in _byday839[en]]
_k1=[z for en in _k1_days839 for z in _byday839[en]]
_k3=[z for en in _k3_days839 for z in _byday839[en]]
st839(_k2,'ANCHOR_aug_k2_2021_26_pooled')
st839(_k1,'ANCHOR_aug_k1_2021_26_pooled')
st839(_k3,'ANCHOR_aug_k3_2021_26_pooled')
st839(_k1+_k3,'aug_k1_plus_k3_pooled')
for _y in range(2021,2027):
    st839([z for z in _k2 if z['yr']==_y],f'aug_k2_{_y}')
st839([z for z in _k2 if z['yr']<=2025],'aug_k2_2021_25_pooled')
st839([z for z in _k2 if z['yr']==2026],'aug_k2_2026_pooled')
st839([z for z in _k1 if z['yr']<=2025],'aug_k1_2021_25_pooled')
st839([z for z in _k1 if z['yr']==2026],'aug_k1_2026_pooled')
# day-level (each signal day one obs) by k class
for _lab,_dens in [('k1',_k1_days839),('k2',_k2_days839),('k3',_k3_days839)]:
    if _dens:
        _dm=np.array([np.mean([z['r'] for z in _byday839[en]]) for en in _dens])
        _dw=np.array([np.mean([z['r']>0 for z in _byday839[en]]) for en in _dens])
        _do=np.array([np.mean([z['op'] for z in _byday839[en]]) for en in _dens])
        print(f"DAYLEVEL839 {_lab} days={len(_dens)} daily_mean_of_means={_dm.mean():.4f} "
              f"daily_mean_med={np.median(_dm):.4f} daily_mean_min={_dm.min():.4f} daily_mean_max={_dm.max():.4f} "
              f"daily_mean_sd={_dm.std(ddof=1) if len(_dm)>1 else 0.0:.4f} "
              f"neg_mean_days={int(np.sum(_dm<0))} pos_mean_days={int(np.sum(_dm>0))} "
              f"mean_daily_win={_dw.mean():.3f} mean_daily_op={_do.mean():.4f}")
    else:
        print(f"DAYLEVEL839 {_lab} days=0")
# pairwise descriptive gaps k2 vs k1 / k3 / k1+k3 (trade layer + day layer)
for _lab,_rows,_dens in [('k1',_k1,_k1_days839),('k3',_k3,_k3_days839),('k1_plus_k3',_k1+_k3,_k1_days839+_k3_days839)]:
    _ra=np.array([z['r'] for z in _k2]); _rh=np.array([z['r'] for z in _rows])
    _da=np.array([np.mean([z['r'] for z in _byday839[en]]) for en in _k2_days839])
    _dh=np.array([np.mean([z['r'] for z in _byday839[en]]) for en in _dens])
    print(f"COMPARE839 k2_vs_{_lab} n2={len(_ra)} mean2={_ra.mean():.4f} med2={np.median(_ra):.4f} win2={np.mean(_ra>0):.3f} sum2={_ra.sum():.4f} "
          f"n_other={len(_rh)} mean_other={_rh.mean():.4f} med_other={np.median(_rh):.4f} win_other={np.mean(_rh>0):.3f} sum_other={_rh.sum():.4f} "
          f"mean_diff_pp={(_ra.mean()-_rh.mean())*100:.2f} med_diff_pp={(np.median(_ra)-np.median(_rh))*100:.2f} "
          f"win_diff_pp={(np.mean(_ra>0)-np.mean(_rh>0))*100:.1f} "
          f"op_mean2={np.mean([z['op'] for z in _k2]):.4f} op_mean_other={np.mean([z['op'] for z in _rows]):.4f} "
          f"daylevel_mean2={_da.mean():.4f} daylevel_mean_other={_dh.mean():.4f} daylevel_diff_pp={(_da.mean()-_dh.mean())*100:.2f}")
# landing-bin composition by k class (834 bins)
_BINS839=['lo[0.960,0.965)','hi_nonupper[0.965,0.968)','adj[0.968,0.969)','top[0.969,0.970]']
for _lab,_rows in [('k1',_k1),('k2',_k2),('k3',_k3)]:
    for _blab in _BINS839:
        _br=[z for z in _rows if _bin834(z)==_blab]
        if _br:
            _r=np.array([z['r'] for z in _br])
            print(f"BIN839 {_lab} bin={_blab} n={len(_br)} share={len(_br)/len(_rows):.3f} mean={_r.mean():.4f} "
                  f"med={np.median(_r):.4f} win={np.mean(_r>0):.3f} sum={_r.sum():.4f}")
        else:
            print(f"BIN839 {_lab} bin={_blab} n=0 share=0.000")
# return buckets + concentration by k class
_RB839=[('<-5%',lambda r:r<-0.05),('-5..0%',lambda r:-0.05<=r<0),('0..5%',lambda r:0<=r<0.05),
        ('5..10%',lambda r:0.05<=r<0.10),('>=10%',lambda r:r>=0.10)]
for _lab,_rows in [('k1',_k1),('k2',_k2),('k3',_k3)]:
    for _blab,_f in _RB839:
        _br=[z for z in _rows if _f(z['r'])]
        print(f"RBUCKET839 {_lab} bucket={_blab} n={len(_br)} share={len(_br)/len(_rows):.3f} sum={sum(z['r'] for z in _br):.4f}")
    _rs=sorted((z['r'] for z in _rows)); _tot=sum(_rs)
    print(f"CONC839 {_lab} n={len(_rows)} sum={_tot:.4f} worst1={_rs[0]:.4f} best1={_rs[-1]:.4f} "
          f"worst1_share_of_pos_sum={_rs[0]/sum(x for x in _rs if x>0) if any(x>0 for x in _rs) else float('nan'):.3f} "
          f"best1_share_of_pos_sum={_rs[-1]/sum(x for x in _rs if x>0) if any(x>0 for x in _rs) else float('nan'):.3f} "
          f"best1_share_of_sum={_rs[-1]/_tot if _tot!=0 else float('nan'):.3f} "
          f"neg_n={sum(1 for x in _rs if x<0)} pos_n={sum(1 for x in _rs if x>0)}")
# k=2 fragility: leave-one-day-out and leave-one-trade-out (descriptive only)
for _en in _k2_days839:
    st839([z for z in _k2 if z['en']!=_en],f'aug_k2_ex_day_{days[_en]}')
for _z in sorted(_k2,key=lambda z:z['r']):
    _rest=[w for w in _k2 if not (w['en']==_z['en'] and w['i']==_z['i'])]
    _rr=np.array([w['r'] for w in _rest])
    print(f"LOO839 ex_trade date={days[_z['en']]} sym={syms[_z['i']]} op={_z['op']:.4f} r={_z['r']:.4f} "
          f"rest_n={len(_rr)} rest_mean={_rr.mean():.4f} rest_med={np.median(_rr):.4f} "
          f"rest_win={np.mean(_rr>0):.3f} rest_sum={_rr.sum():.4f}")
# rarity denominators
_aug_all839=_k1+_k2+_k3
print(f"SHARE839 aug_2021_26 days={len(_aug_days839)} trades={len(_aug_all839)} "
      f"k2_day_share={len(_k2_days839)/len(_aug_days839):.3f} k2_trade_share={len(_k2)/len(_aug_all839):.3f} "
      f"k1_day_share={len(_k1_days839)/len(_aug_days839):.3f} k1_trade_share={len(_k1)/len(_aug_all839):.3f} "
      f"k3_day_share={len(_k3_days839)/len(_aug_days839):.3f} k3_trade_share={len(_k3)/len(_aug_all839):.3f}")
print('TRIALS839 descriptive only: frozen W4 [0.96,0.97] rp60<=0.5 whole pool, August k=2 3 days/6 trades per-day/per-trade landing+return vs August k=1/k=3 whole pools (trade+day level, landing bins, return buckets, leave-one-day/trade-out); zero new parameters, no scan, no k/month/landing filter, W4 frozen from 834/829/821/816/811/806/766')
print('NOTE839 event layer gross unless net; sums are arithmetic event-return sums, not portfolio compounding; 2026 entry to 2026-11-30 (August complete in window); k classes/August/bins are descriptive partitions, not tradable rules; same-day trades share a day (non-independent), t magnitude reference only.')
print('DONE839')
