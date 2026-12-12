#!/usr/bin/env python3
"""811 W4 two consecutive negative halves scale composition (based on 806/801/796/786/766 frozen W4). Paper only, no orders, no new search.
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


# ===== 811 W4 two consecutive negative halves scale composition (descriptive only) =====
# Frozen from 801/806: k=1 single-signal-day, hi=[0.965,0.970], lo=[0.960,0.965).
# Question: 2026H1+H2 hi (n=22) vs sole prior hi negative half 2024H2 (n=4):
# monthly composition + within-band open-ratio landing, vs 2021-25 positive hi halves.
# Descriptive bins only (calendar month; 0.001-wide op bins; fixed return buckets):
# no threshold search, no filter, no new parameter. Gross event returns unless net05.
print('---811---')
ev811=[]
for en,idxs in sig.items():
    k=len(idxs)
    for i in idxs:
        x=exit_day(en,i)
        if x and x>en:
            op=float(O[en,i]/Cf[en-1,i]); yr=int(yrs[en]); m=int(days[en][5:7])
            ev811.append(dict(en=en,i=i,r=float(C[x,i]/O[en,i]-1),yr=yr,m=m,k=k,op=op,
                              half=('hi' if op>=0.965 else 'lo'),hy=yr*2+(0 if m<=6 else 1),
                              ym=days[en][:7]))
k1=[z for z in ev811 if z['k']==1]; hi=[z for z in k1 if z['half']=='hi']
def hylab(hy): return f"{hy//2}H{hy%2+1}"
def st(rows,label):
    if not rows: print(f'S811 {label} n=0'); return None
    r=np.array([z['r'] for z in rows]); op=np.array([z['op'] for z in rows])
    sd=r.std(ddof=1) if len(r)>1 else 0.0; se=sd/np.sqrt(len(r)) if len(r)>1 else 0.0
    print(f"S811 {label} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} "
          f"bigloss5={np.mean(r<=-0.05):.3f} bigwin10={np.mean(r>=0.10):.3f} sd={sd:.4f} se={se:.4f} "
          f"t_vs0={r.mean()/se if se>0 else float('nan'):.2f} sum={r.sum():.4f} net05={r.mean()-0.005:.4f} "
          f"op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_p25={np.percentile(op,25):.4f} "
          f"op_p75={np.percentile(op,75):.4f} op_min={op.min():.4f} op_max={op.max():.4f}")
    return r
HYS=list(range(2021*2,2026*2+2))
half_rows={hy:[z for z in hi if z['hy']==hy] for hy in HYS}
half_mean={hy:(np.mean([z['r'] for z in half_rows[hy]]) if half_rows[hy] else np.nan) for hy in HYS}
pos_hys=[hy for hy in HYS if hy<2026*2 and half_rows[hy] and half_mean[hy]>=0]
neg_prior=[hy for hy in HYS if hy<2026*2 and half_rows[hy] and half_mean[hy]<0]
print(f"HALVES811 hi pos_2021_25={[hylab(h) for h in pos_hys]} n_pos_halves={len(pos_hys)} "
      f"neg_prior={[hylab(h) for h in neg_prior]} 2026H1_mean={half_mean[2026*2]:.4f} 2026H2_mean={half_mean[2026*2+1]:.4f}")
GROUPS={
 'precedent_2024H2':[z for z in hi if z['hy']==2024*2+1],
 '2026H1':[z for z in hi if z['hy']==2026*2],
 '2026H2':[z for z in hi if z['hy']==2026*2+1],
 '2026_two_neg':[z for z in hi if z['hy'] in (2026*2,2026*2+1)],
 'pos_halves_2021_25_pooled':[z for hy in pos_hys for z in half_rows[hy]],
 'prior_hi_2021_25_all':[z for z in hi if z['yr']<=2025],
}
for lab,rows in GROUPS.items(): st(rows,'ANCHOR_'+lab)
a=GROUPS['2026_two_neg']; p=GROUPS['precedent_2024H2']; q=GROUPS['pos_halves_2021_25_pooled']
print(f"SCALE811 n_2026={len(a)} n_precedent={len(p)} n_ratio={len(a)/len(p):.2f} "
      f"sum_2026={sum(z['r'] for z in a):.4f} sum_precedent={sum(z['r'] for z in p):.4f} "
      f"sum_ratio={sum(z['r'] for z in a)/sum(z['r'] for z in p):.2f} "
      f"mean_diff_pp_vs_precedent={(np.mean([z['r'] for z in a])-np.mean([z['r'] for z in p]))*100:.2f} "
      f"mean_diff_pp_vs_pos_pooled={(np.mean([z['r'] for z in a])-np.mean([z['r'] for z in q]))*100:.2f} "
      f"n_pos_pooled={len(q)} n_per_pos_half={[len(half_rows[h]) for h in pos_hys]} "
      f"pos_half_mean_range={min(half_mean[h] for h in pos_hys):.4f}..{max(half_mean[h] for h in pos_hys):.4f}")
# --- monthly composition ---
def monthly(rows,label,yms):
    tot_n=len(rows); tot_s=sum(z['r'] for z in rows); active=0; negm=0; posm=0; maxshare=0.0
    for ym in yms:
        mr=[z for z in rows if z['ym']==ym]
        if mr:
            active+=1; r=np.array([z['r'] for z in mr]); op=np.array([z['op'] for z in mr])
            if r.mean()<0: negm+=1
            elif r.mean()>0: posm+=1
            maxshare=max(maxshare,len(mr)/tot_n if tot_n else 0)
            print(f"MONTH811 {label} ym={ym} n={len(mr)} share_n={len(mr)/tot_n:.3f} mean={r.mean():.4f} "
                  f"med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f} "
                  f"share_sum={r.sum()/tot_s if tot_s!=0 else float('nan'):.3f} op_mean={op.mean():.4f} op_med={np.median(op):.4f}")
        else:
            print(f"MONTH811 {label} ym={ym} n=0")
    print(f"MONTHSUM811 {label} months_in_window={len(yms)} active_months={active} neg_mean_months={negm} "
          f"pos_mean_months={posm} max_month_n_share={maxshare:.3f} n={tot_n} sum={tot_s:.4f}")
monthly(GROUPS['2026H1'],'2026H1',[f'2026-{m:02d}' for m in range(1,7)])
monthly(GROUPS['2026H2'],'2026H2',[f'2026-{m:02d}' for m in range(7,12)])  # entry to 2026-11-30; Dec not in window
monthly(GROUPS['2026_two_neg'],'2026_two_neg',[f'2026-{m:02d}' for m in range(1,12)])
monthly(p,'precedent_2024H2',[f'2024-{m:02d}' for m in range(7,13)])
# positive halves: pooled by calendar month (descriptive; years pooled, not a seasonal claim)
for m in range(1,13):
    mr=[z for z in q if z['m']==m]
    if mr:
        r=np.array([z['r'] for z in mr])
        print(f"CALMONTH811 pos_pooled month={m:02d} n={len(mr)} share_n={len(mr)/len(q):.3f} mean={r.mean():.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
    else:
        print(f"CALMONTH811 pos_pooled month={m:02d} n=0")
# per positive half active-month / concentration summary
for hy in pos_hys:
    rows=half_rows[hy]; yms=sorted({z['ym'] for z in rows})
    cnts=[sum(1 for z in rows if z['ym']==ym) for ym in yms]
    print(f"POSHALF811 {hylab(hy)} n={len(rows)} mean={half_mean[hy]:.4f} active_months={len(yms)} "
          f"max_month_n={max(cnts)} max_month_share={max(cnts)/len(rows):.3f} months={yms}")
# --- within-band landing: 0.001-wide descriptive bins in [0.965,0.970] ---
BINS=[(0.965,0.966),(0.966,0.967),(0.967,0.968),(0.968,0.969),(0.969,0.9700001)]
for lab,rows in GROUPS.items():
    if lab=='prior_hi_2021_25_all': continue
    for lo_,hi_ in BINS:
        br=[z for z in rows if lo_<=z['op']<hi_]
        if br:
            r=np.array([z['r'] for z in br])
            print(f"OPBIN811 {lab} bin=[{lo_:.3f},{min(hi_,0.970):.3f}{']' if hi_>0.970 else ')'} n={len(br)} "
                  f"share={len(br)/len(rows):.3f} mean={r.mean():.4f} med={np.median(r):.4f} win={np.mean(r>0):.3f} sum={r.sum():.4f}")
        else:
            print(f"OPBIN811 {lab} bin=[{lo_:.3f},{min(hi_,0.970):.3f}{']' if hi_>0.970 else ')'} n=0 share=0.000")
    op=np.array([z['op'] for z in rows]); r=np.array([z['r'] for z in rows])
    corr=float(np.corrcoef(op,r)[0,1]) if len(rows)>2 and op.std()>0 and r.std()>0 else float('nan')
    print(f"OPDIST811 {lab} n={len(rows)} op_mean={op.mean():.4f} op_med={np.median(op):.4f} op_sd={op.std(ddof=1) if len(op)>1 else 0:.4f} "
          f"dist_to_0965_mean={op.mean()-0.965:.4f} dist_to_0970_mean={0.970-op.mean():.4f} "
          f"share_top_bin_0969_0970={np.mean(op>=0.969):.3f} share_bottom_bin_0965_0966={np.mean(op<0.966):.3f} "
          f"corr_op_r={corr:.3f} (descriptive, non-independent events)")
# --- return-bucket composition ---
RB=[('<-5%',lambda r:r<-0.05),('-5..0%',lambda r:-0.05<=r<0),('0..5%',lambda r:0<=r<0.05),
    ('5..10%',lambda r:0.05<=r<0.10),('>=10%',lambda r:r>=0.10)]
for lab,rows in GROUPS.items():
    if lab=='prior_hi_2021_25_all': continue
    for blab,f in RB:
        br=[z for z in rows if f(z['r'])]
        print(f"RBUCKET811 {lab} bucket={blab} n={len(br)} share={len(br)/len(rows) if rows else 0:.3f} "
              f"sum={sum(z['r'] for z in br):.4f}")
    rs=sorted((z['r'] for z in rows)); tot=sum(rs)
    worst3=sum(rs[:3]); best3=sum(rs[-3:]) if rs else 0
    print(f"CONC811 {lab} n={len(rows)} sum={tot:.4f} worst1={rs[0]:.4f} worst3_sum={worst3:.4f} "
          f"worst3_share_of_sum={worst3/tot if tot!=0 else float('nan'):.3f} best1={rs[-1]:.4f} best3_sum={best3:.4f} "
          f"neg_n={sum(1 for x in rs if x<0)} pos_n={sum(1 for x in rs if x>0)} zero_n={sum(1 for x in rs if x==0)}")
# constituent trades of the two negative halves + precedent (dates only, no symbols needed)
for lab in ('precedent_2024H2','2026H1','2026H2'):
    for z in sorted(GROUPS[lab],key=lambda z:z['en']):
        print(f"DAY811 {lab} date={days[z['en']]} r={z['r']:.4f} op={z['op']:.4f}")
# all-k sensitivity anchor (same bins, not k=1): sign/scale only
for lab,rows in [('allk_2024H2_hi',[z for z in ev811 if z['hy']==2024*2+1 and z['half']=='hi']),
                 ('allk_2026H1_hi',[z for z in ev811 if z['hy']==2026*2 and z['half']=='hi']),
                 ('allk_2026H2_hi',[z for z in ev811 if z['hy']==2026*2+1 and z['half']=='hi']),
                 ('allk_2026_hi',[z for z in ev811 if z['yr']==2026 and z['half']=='hi'])]:
    st(rows,lab)
print('TRIALS811 descriptive only: frozen k1-hi groups (2026H1/2026H2/combined vs 2024H2 precedent vs 2021-25 positive halves pooled) x calendar-month + 0.001 op bins + return buckets + all-k anchor; zero new parameters, no scan, no filter, W4 frozen from 806/801/796/786/766')
print('NOTE811 event layer gross unless net05; sums are arithmetic event-return sums, not portfolio compounding; 2026H2 partial (entry to 2026-11-30, Dec not in window); op/return bins are descriptive partitions, not tradable thresholds; events non-independent, corr/t are magnitude references only.')
print('DONE811')
