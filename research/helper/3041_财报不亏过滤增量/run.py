#!/usr/bin/env python3
"""3041 最近财报不亏过滤增量 (paper only, local only).
Baseline = 3035 pure cold-pool v2 D lag1 (no earnings filter), engine reused verbatim
in structure: main-board prefixes, listed>=120d, price>=3, PIT isST excluded,
no |daily ret|>25% prior 60d, candidate=r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
(eligible cross-section (rank+0.5)/n, skip eligible<300); T signal, T+1 close buy
(recheck elig/traded/not sealed limit-up), 8 slots, hold 10td close sell
(sealed limit-down/suspended defer), |R|>25% counted 0, fixed round-trip cost.
Earnings filter applied at CANDIDATE stage only (percentile ranks unchanged, as 62):
 latest fin_bs record by pubDate as of signal day; exclude if value<0;
 no record / NaN value -> KEEP (62 params_lock_v2 rule).
Variants (trials counted): A none; B epsTTM, pubDate<=signal (62口径, primary);
 C epsTTM, pubDate<signal (strict timing sensitivity); D netProfit(YTD), pubDate<=signal.
PIT caveat: pubDate/statDate present and lag plausible, but first-published vs restated
values and announcement intraday timing are UNVERIFIED locally (no revision rows,
no source manifest; parquet unreadable here, csv.gz used, equivalence unverified).
Hence numbers are conditional diagnostics; no incremental conclusion is claimed.
Window 2021-01-04..2026-11-30 (same as 3035 full period), 30 seeds, costs .25/.5/1%.
Five lines as 3035: L1 med>1.44 L2 both segs>1 L3 p10>1 L4 random incr>0.2 L5 boot p10>1.
formal_pass=0 regardless (PIT unverified + prior true-OOS/weekly-t failures)."""
import numpy as np, csv, math, datetime, gzip
from collections import defaultdict

W='/home/hatch/workspace'
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
bs=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
T,N=C.shape; idx={s:i for i,s in enumerate(syms)}
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- fin_bs audit + alignment ----------
fin=[]
with gzip.open(f'{W}/18w-work/data/fin_bs.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        fin.append(r)
print(f"FIN rows={len(fin)} cols={list(fin[0].keys())}")
codes=set(r['code'] for r in fin)
pubs=sorted(r['pubDate'] for r in fin); stats_d=sorted(r['statDate'] for r in fin)
def lag_days(r):
    return (datetime.date.fromisoformat(r['pubDate'])-datetime.date.fromisoformat(r['statDate'])).days
lags=np.array([lag_days(r) for r in fin])
seen=set(); dup=0
for r in fin:
    k=(r['code'],r['statDate'])
    if k in seen: dup+=1
    seen.add(k)
def fnum(x):
    try: return float(x)
    except: return np.nan
eps_all=np.array([fnum(r['epsTTM']) for r in fin]); npf_all=np.array([fnum(r['netProfit']) for r in fin])
print(f"FIN codes={len(codes)} pub {pubs[0]}..{pubs[-1]} stat {stats_d[0]}..{stats_d[-1]}")
print(f"FIN lag pub-stat days min={lags.min()} p10={np.percentile(lags,10):.0f} med={np.median(lags):.0f} "
      f"p90={np.percentile(lags,90):.0f} max={lags.max()} lag<0={int((lags<0).sum())}")
for m in (3,6,9,12):
    lm=np.array([lag_days(r) for r in fin if int(r['statDate'][5:7])==m])
    print(f"FIN lag stat_month={m} n={len(lm)} min={lm.min()} med={np.median(lm):.0f} max={lm.max()}")
print(f"FIN dup code+statDate={dup} (no revision rows) epsTTM nan={int(np.isnan(eps_all).sum())} "
      f"epsTTM<0 frac={np.nanmean(eps_all<0):.4f} netProfit nan={int(np.isnan(npf_all).sum())} "
      f"netProfit<0 frac={np.nanmean(npf_all<0):.4f}")
mm=np.isfinite(eps_all)&np.isfinite(npf_all)
print(f"FIN sign mismatch epsTTM vs netProfit(YTD)={int(((eps_all[mm]>0)!=(npf_all[mm]>0)).sum())}/{int(mm.sum())} "
      f"={(np.mean((eps_all[mm]>0)!=(npf_all[mm]>0))):.4f}")
in_univ=sum(1 for c in codes if c.replace('.','') in idx)
print(f"FIN codes in price universe={in_univ}/{len(codes)} universe without fin code={N-in_univ}")
print("FIN PIT note: pubDate present; first-published-vs-restated UNVERIFIED; intraday timing UNVERIFIED; "
      "parquet equivalence UNVERIFIED (no parquet engine locally, csv.gz used)")

# aligned latest-value matrices: le = pubDate<=signal, lt = pubDate<signal
def align(strict):
    EPS=np.full((T,N),np.nan); NPF=np.full((T,N),np.nan); AGE=np.full((T,N),np.nan)
    by=defaultdict(list)
    for r in fin:
        s=r['code'].replace('.','')
        if s in idx: by[idx[s]].append(r)
    day_arr=np.array(days)
    for i,rows in by.items():
        rows.sort(key=lambda r:(r['pubDate'],r['statDate']))
        for j,r in enumerate(rows):
            t0=int(np.searchsorted(day_arr,r['pubDate'],side='right' if strict else 'left'))
            t1=int(np.searchsorted(day_arr,rows[j+1]['pubDate'],side='right' if strict else 'left')) if j+1<len(rows) else T
            if t0<T and t1>t0:
                EPS[t0:t1,i]=fnum(r['epsTTM']); NPF[t0:t1,i]=fnum(r['netProfit'])
                AGE[t0:t1,i]=[(datetime.date.fromisoformat(days[t])-datetime.date.fromisoformat(r['pubDate'])).days
                              for t in range(t0,min(t1,T))]
    return EPS,NPF,AGE
EPS_LE,NPF_LE,AGE_LE=align(False)
EPS_LT,_,_=align(True)

# ---------- 3035 engine ----------
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
lastdigit=np.array([int(s[-1]) for s in syms])

keepB=~(EPS_LE<0)   # NaN/no-record -> True (keep)
keepC=~(EPS_LT<0)
keepD=~(NPF_LE<0)
MASKS={'A_none':mask,'B_epsTTM_le':mask&keepB,'C_epsTTM_lt':mask&keepC,'D_netProfit_le':mask&keepD}

def cand_lists(s,e,mk,univ=None,random=False):
    out={}
    for t in range(s,e):
        if random: mm=elig[t]&traded[t]&~luS[t]
        else: mm=mk[t-1]&traded[t]&elig[t]&~luS[t]
        if univ is not None: mm=mm&univ
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out

def run(seed,cost,s,e,cands):
    rng=np.random.default_rng(seed); K,Hd=8,10
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r,r-cost,True))
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[i for i in cands[t] if i not in held]
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s]=v.sum()
    return eq,trades

def stats(seeds,cost,s,e,cands):
    terms=[]; dds=[]; ntr=[]; curves=[]
    for sd in seeds:
        eq,tr=run(sd,cost,s,e,cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        peak=np.maximum.accumulate(eq); dds.append(np.min(eq/peak-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
                ntr=float(np.median(ntr)),curve=np.median(curves,axis=0),terms=terms)

def bootstrap_p10(trades,cost,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); out=[]; per=n//8
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per)
        out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))

s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
seeds=list(range(30))
print(f"FULL window {days[s]}..{days[e]} days={e-s+1} seeds=30")

# funnel + candidate-level age/missing (signal days s-1..e-1 approx: use s..e-1 as in 3035 cn)
for name,mk in MASKS.items():
    cn=[int(mk[t].sum()) for t in range(s,e)]
    print(f"FUNNEL {name} cand_total={sum(cn)} cand/day med={np.median(cn):.1f} mean={np.mean(cn):.2f} "
          f"zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day med={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")
print(f"DIFF B_vs_C candidate cells differing={int((MASKS['B_epsTTM_le'][s:e]!=MASKS['C_epsTTM_lt'][s:e]).sum())} "
      f"B_only={int((MASKS['B_epsTTM_le'][s:e]&~MASKS['C_epsTTM_lt'][s:e]).sum())} "
      f"C_only={int((MASKS['C_epsTTM_lt'][s:e]&~MASKS['B_epsTTM_le'][s:e]).sum())}")
base_idx=[(t,i) for t in range(s,e) for i in np.where(mask[t])[0]]
eps_c=np.array([EPS_LE[t,i] for t,i in base_idx]); age_c=np.array([AGE_LE[t,i] for t,i in base_idx])
npf_c=np.array([NPF_LE[t,i] for t,i in base_idx])
print(f"CAND_BASE n={len(base_idx)} epsTTM<0={int((eps_c<0).sum())} ({np.mean(eps_c<0):.4f}) "
      f"epsTTM_nan_or_norecord={int(np.isnan(eps_c).sum())} ({np.mean(np.isnan(eps_c)):.4f}) "
      f"netProfit<0={int((npf_c<0).sum())} ({np.mean(npf_c<0):.4f}) netProfit_nan={int(np.isnan(npf_c).sum())}")
fin_age=age_c[np.isfinite(age_c)]
print(f"CAND_BASE fin_age_days med={np.median(fin_age):.0f} p90={np.percentile(fin_age,90):.0f} max={fin_age.max():.0f} "
      f"age>200={int((fin_age>200).sum())}")

# candidate event layer: entry t+1 close (elig/traded/not lu), exit entry+10 close, gross
def event_stats(sel,label):
    rs=[]
    for (t,i),keep in zip(base_idx,sel):
        en=t+1; ex=en+10
        if keep and ex<=e and traded[en,i] and elig[en,i] and not luS[en,i]:
            rs.append(P[ex,i]/P[en,i]-1)
    rs=np.array(rs)
    if len(rs):
        print(f"EVENT {label} n={len(rs)} gross_mean={rs.mean():+.4f} gross_med={np.median(rs):+.4f} "
              f"win={(rs>0).mean():.4f} p10={np.percentile(rs,10):+.4f} p90={np.percentile(rs,90):+.4f}")
    return rs
event_stats(np.ones(len(base_idx),bool),'all_base')
event_stats(eps_c>=0,'kept_epsTTM>=0')
event_stats(eps_c<0,'removed_epsTTM<0')
event_stats(np.isnan(eps_c),'kept_missing_epsTTM')
event_stats(npf_c>=0,'kept_netProfit>=0')
event_stats(npf_c<0,'removed_netProfit<0')

# main对照
res={}
for name,mk in MASKS.items():
    cand=cand_lists(s,e,mk)
    for cost in (0.0025,0.005,0.01):
        r=stats(seeds,cost,s,e,cand); res[(name,cost)]=r
        print(f"RESULT {name} cost={cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
              f"dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
    def seg(a,b):
        ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
        return stats(seeds,0.005,ss,ee,cand_lists(ss,ee,mk))
    s1=seg('2021-01-04','2023-12-31'); s2=seg('2024-01-01','2026-11-30')
    res[(name,'seg')]=(s1,s2)
    print(f"SEG {name} 2021-23 med={s1['med']:.4f} p10={s1['p10']:.4f} | 2024-26 med={s2['med']:.4f} p10={s2['p10']:.4f}")
    yrs=[]
    for y in range(2021,2027):
        r=seg(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30'); yrs.append(r['med'])
        print(f"YEAR {name} {y} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
    res[(name,'years')]=yrs
    print(f"ROLL {name} fixed-param cum2023-26={np.prod(yrs[2:]):.4f}")

for name in ('B_epsTTM_le','C_epsTTM_lt','D_netProfit_le'):
    a=res[('A_none',0.005)]; b=res[(name,0.005)]
    diff=b['terms']-a['terms']
    print(f"PAIRED {name}-A cost=0.005 med_diff={b['med']-a['med']:+.4f} p10_diff={b['p10']-a['p10']:+.4f} "
          f"dd_diff={b['dd']-a['dd']:+.4f} seed_diff_med={np.median(diff):+.4f} seed_diff_mean={diff.mean():+.4f} "
          f"seeds_better={int((diff>0).sum())}/30 ratio_med={b['med']/a['med']:.4f}")

# benchmark + weekly t (A and B)
ew_mask=main&traded&(ISST<0.5)
ew_daily=np.array([Rc[t,ew_mask[t]].mean() if ew_mask[t].sum()>300 else 0.0 for t in range(T)])
ew_curve=np.cumprod(1+ew_daily)
print(f"BENCH main EW terminal={ew_curve[e]/ew_curve[s-1]:.4f} (no cost)")
def weekly(curve,ss,ee):
    wk={}
    for t in range(ss,ee+1):
        key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key]=curve[t-ss] if len(curve)==ee-ss+1 else curve[t]
    vals=np.array([wk[k] for k in sorted(wk)]); return np.diff(np.log(vals))
w_bench=weekly(ew_curve/ew_curve[s-1],s,e)
w={}
for name in ('A_none','B_epsTTM_le'):
    w[name]=weekly(res[(name,0.005)]['curve'],s,e)
    m=min(len(w[name]),len(w_bench)); diff=w[name][:m]-w_bench[:m]
    tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval=math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {name} n={m} excess_mean={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
m=min(len(w['A_none']),len(w['B_epsTTM_le'])); diff=w['B_epsTTM_le'][:m]-w['A_none'][:m]
tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval=math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY B-A n={m} mean={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")

# random control + five lines + halves for A and B
def five(med,sg1,sg2,p10,incr,bt):
    return [med>1.44, sg1>1 and sg2>1, p10>1, incr>0.2, bt>1]
for name in ('A_none','B_epsTTM_le'):
    mk=MASKS[name]; cand=cand_lists(s,e,mk); cand_r=cand_lists(s,e,mk,random=True)
    rnd=stats(seeds,0.005,s,e,cand_r)
    _,tr0=run(0,0.005,s,e,cand); boot=bootstrap_p10(tr0,0.005)
    s1,s2=res[(name,'seg')]
    fl=five(res[(name,0.005)]['med'],s1['med'],s2['med'],res[(name,0.005)]['p10'],
            res[(name,0.005)]['med']-rnd['med'],boot)
    print(f"FIVE {name} random_med={rnd['med']:.4f} incr={res[(name,0.005)]['med']-rnd['med']:.4f} "
          f"boot_p10={boot:.4f} lines={fl} score={sum(fl)}/5 seed0_trades={len(tr0)}")
    for hname,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
        ch=cand_lists(s,e,mk,univ=univ); chr_=cand_lists(s,e,mk,univ=univ,random=True)
        rh=stats(seeds,0.005,s,e,ch); rr=stats(seeds,0.005,s,e,chr_)
        ss1=s; ee1=max(i for i,x in enumerate(days) if x<='2023-12-31')
        ss2=days.index(next(x for x in days if x>='2024-01-01'))
        h1=stats(seeds,0.005,ss1,ee1,cand_lists(ss1,ee1,mk,univ=univ))
        h2=stats(seeds,0.005,ss2,e,cand_lists(ss2,e,mk,univ=univ))
        _,trh=run(0,0.005,s,e,ch); bh=bootstrap_p10(trh,0.005)
        lh=five(rh['med'],h1['med'],h2['med'],rh['p10'],rh['med']-rr['med'],bh)
        print(f"HALF {name} {hname} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} "
              f"seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} "
              f"boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
print("TRIALS configs=4 (A none, B epsTTM<=, C epsTTM<, D netProfit<=) frozen; no threshold scan; "
      "prior selection bias (~15000 groups, 3035) not washed out")
print("formal_pass=0")
