"""4412 W4 x 62 signal overlap + merged portfolio. formal_pass=0, trial_count=1 merged weight (50/50 predeclared, no weight search).
62 frozen per 4406 (entry-day candidates strat_cands, T+1 close buy, 8 slots hold10, burst>20 skip, sealed-up no buy, limit-down/suspension defer exit, 0.5% round-trip, 30 seeds).
W4 frozen per 4410 (entry-day band signals sig, open buy in [0.96,0.97], next-close sell defer on missing/limit-down, 0.5% total deduction, 1wan lot frac, 30 seeds, two-pass occupancy).
Overlap primary = same ENTRY day + same stock (62 entry close vs W4 entry open same calendar day).
Merged = initial 50/50 capital split, no rebalance: NAV_merged(seed)=0.5*NAV62(seed)+0.5*NAVW4(seed), same seed pairing.
Panel incl delisted, PIT isST, window 2021-01-04..2026-11-30."""
import datetime, hashlib, warnings, sys, os, math
sys.path.insert(0,os.path.expanduser('~/.local/lib/python3.12/site-packages'))
warnings.filterwarnings("ignore")
import numpy as np
W=os.path.expanduser('~/workspace/18w-work'); CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache',sha(f'{W}/data/cache_full5_v2.npz'),'bs',sha(f'{W}/bs_aligned_v2.npz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms and (T,N)==(1500,3446)
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']; s,e=idx[0],idx[-1]
print(f'PANEL T={T} N={N} main={int(main.sum())} window={days[s]}..{days[e]} trial_count=1(merged50/50)')
# ---- 62 candidates (4406 verbatim logic; fin/meta unused by elig) ----
ISST=isST.astype(float); bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full((T,N),np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full((T,N),np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig62=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P_=np.full_like(x,np.nan)
 for t in range(T):
  ii=np.where(elig62[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
 return P_
mask62=elig62&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
cands62={}
for t in range(s,e):
 if int(mask62[t-1].sum())>20: continue
 ii=np.where(mask62[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): cands62[t]=ii
print(f'62 entry_days={len(cands62)} entry_cand={sum(len(v) for v in cands62.values())}')
# ---- W4 signals (4410 verbatim) ----
LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
 H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
sigW4={}; n_cand=0
for t in range(s+1,e):
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~isST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 if len(cand)==0: continue
 n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sigW4[t]=[int(i) for i in keep]
print(f'W4 cand={n_cand} band_signals={sum(len(v) for v in sigW4.values())} signal_days={len(sigW4)}')
# ---- overlap ----
set62={(t,int(i)) for t,v in cands62.items() for i in v}
setW4={(t,int(i)) for t,v in sigW4.items() for i in v}
inter=set62&setW4
both_days=set(cands62)&set(sigW4)
ov_days=sorted({t for t,_ in inter})
# expected under random draw from traded main universe that day
exp_ov=sum(len(cands62.get(t,[]))*len(sigW4.get(t,[]))/max(int((main&traded[t]).sum()),1) for t in both_days)
# raw-mask sensitivities
raw_prev=sum(1 for t,v in sigW4.items() for i in v if mask62[t-1,i])   # 62 signal day t-1 (=entry t pre-filter)
raw_same=sum(1 for t,v in sigW4.items() for i in v if mask62[t,i])     # 62 mask same calendar day as W4 entry
print(f'OVERLAP entry_day_stock inter={len(inter)} pct_of_W4={len(inter)/len(setW4)*100:.2f}% pct_of_62={len(inter)/len(set62)*100:.4f}% jaccard={len(inter)/len(set62|setW4)*100:.4f}%')
print(f'OVERLAP days both_signal_days={len(both_days)} overlap_days={len(ov_days)} pct_W4days_with_overlap={len(ov_days)/len(sigW4)*100:.2f}% expected_random_inter={exp_ov:.2f}')
print(f'OVERLAP raw62mask_prevday_in_W4={raw_prev} ({raw_prev/len(setW4)*100:.2f}% of W4) raw62mask_sameday_in_W4={raw_same} ({raw_same/len(setW4)*100:.2f}% of W4)')
for t,i in sorted(inter): print(f'OVERLAP_PAIR {days[t]} {syms[i]}')
for lo,hi,lab in [(2021,2023,'2021-2023'),(2024,2026,'2024-2026')]:
 w=[(t,i) for t,i in setW4 if lo<=int(days[t][:4])<=hi]; a=[(t,i) for t,i in set62 if lo<=int(days[t][:4])<=hi]
 iv=[x for x in inter if lo<=int(days[x[0]][:4])<=hi]
 print(f'OVERLAP_SEG {lab} W4={len(w)} 62={len(a)} inter={len(iv)} pct_of_W4={len(iv)/max(len(w),1)*100:.2f}%')
# ---- engines: per-seed daily NAV ----
def nav62(cost=0.005,Hd=10,seeds=30):
 eqs=[];ntrs=[]
 for seed in range(seeds):
  rng=np.random.default_rng(seed); K=8
  cap=np.full(K,1.0/K); holdv=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
  eq=np.zeros(e-s+1); ntr=0
  for t in range(s,e+1):
   for j in range(K):
    i=holdv[j]
    if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
     cap[j]*=(P[t,i]/P[ent[j],i]-cost); holdv[j]=-1; ntr+=1
   if t<e and t in cands62:
    free=[j for j in range(K) if holdv[j]<0]
    if free:
     held={h for h in holdv if h>=0}; cl=[i for i in cands62[t] if i not in held]
     if cl:
      pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
      for j,i in zip(free,pick): holdv[j]=int(i); ent[j]=t; exd[j]=t+Hd
   v=cap.copy()
   for j in range(K):
    if holdv[j]>=0: v[j]=cap[j]*P[t,holdv[j]]/P[ent[j],holdv[j]]
   eq[t-s]=v.sum()
  eqs.append(eq); ntrs.append(ntr)
 return np.array(eqs),ntrs
def lot_frac(p):
 if not np.isfinite(p) or p<=0: return 0.0
 sh=int(CAP//(p*100))*100; return sh*p/CAP if sh>0 else 0.0
def navW4(cost=0.005,seeds=30):
 eqs=[];ntrs=[];alltr=[]
 for sd in range(seeds):
  rng=np.random.default_rng(sd); tl=[]; free=s
  for en in sorted(sigW4):
   if en<free or en>=e: continue
   ii=[i for i in sigW4[en] if np.isfinite(O[en,i])]
   if not ii: continue
   i=int(rng.choice(ii)); x=exit_defer(en,i,en+1)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=s
  for en,x,i in tl:
   if en<free2: continue
   f=lot_frac(O[en,i])
   if f<=0: continue
   taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f))); free2=x+1
  # daily NAV: flat between trades; entry day mark to close (no cost yet); exit day apply 1+f*(r-cost); defer days mark to close
  nav=np.ones(e-s+1); eq=1.0; ti=0
  for t in range(s,e+1):
   while ti<len(taken) and taken[ti]['ex']<t: ti+=1
   cur=taken[ti] if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex'] else None
   if cur is None:
    nav[t-s]=eq
   elif t<cur['ex']:
    nav[t-s]=eq*(1+cur['f']*(Cf[t,cur['i']]/O[cur['en'],cur['i']]-1))
   else:
    eq*=1+cur['f']*(cur['r']-cost); nav[t-s]=eq
  eqs.append(nav); ntrs.append(len(taken)); alltr.append(taken)
 return np.array(eqs),ntrs,alltr
E62,n62=nav62(); EW4,nW4,trW4=navW4()
EM=0.5*E62+0.5*EW4
# W4 picked-trade overlap with 62 entry candidates same day (seed runs)
pick_tot=sum(len(x) for x in trW4); pick_ov=sum(1 for x in trW4 for tr in x if (tr['en'],tr['i']) in set62)
print(f'OVERLAP_PICKED W4_picked_trades_allseeds={pick_tot} in_62_entry_cand_sameday={pick_ov} pct={pick_ov/pick_tot*100:.2f}%')
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(days[t]) for t in idx]
def weekly(nav):
 r=np.empty(len(nav)); r[0]=nav[0]-1; r[1:]=nav[1:]/nav[:-1]-1
 wk={}
 for k,x in zip(week_key,r): wk.setdefault(k,[]).append(x)
 keys=sorted(wk); wr=np.array([np.prod(1+np.array(wk[k]))-1 for k in keys])
 def tt(a): return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else float('nan')
 seg1=np.array([k<='2023-12-25' for k in keys])
 return wr,tt(wr),tt(wr[seg1]),tt(wr[~seg1]),len(keys),int(seg1.sum()),int((~seg1).sum())
seg_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
def show(label,E,ntr):
 nav=np.median(E,axis=0); wr,wt,wt1,wt2,nw,nw1,nw2=weekly(nav)
 dd=float(np.min(nav/np.maximum.accumulate(nav)-1))
 print(f"RESULT {label} terminal_median={np.median(E[:,-1]):.4f} p10={np.percentile(E[:,-1],10):.4f} p90={np.percentile(E[:,-1],90):.4f} trades_median={np.median(ntr):.0f} seg2021_2023_medNAV={nav[seg_end]:.4f} seg2024_2026_medNAV={nav[-1]/nav[seg_end]:.4f} weekly_t={wt:+.3f} weekly_t_seg1={wt1:+.3f} weekly_t_seg2={wt2:+.3f} n_weeks={nw}({nw1}/{nw2}) maxdd_medNAV={dd*100:.2f}%")
 return nav,wr
nav62m,wr62=show('62_ALONE',E62,n62)
navW4m,wrW4=show('W4_ALONE',EW4,nW4)
navMm,wrM=show('MERGED_50_50_NOREBAL',EM,[a+b for a,b in zip(n62,nW4)])
assert abs(np.median(E62[:,-1])-2.7307)<0.0001,'62 anchor'
assert abs(np.median(EW4[:,-1])-3.7996)<0.002,'W4 anchor'
print('ANCHORS 62=2.7307 W4=3.7996 passed')
# control: EW PIT gross (4235)
ew_r=np.array([float(np.mean(Rc[t,valid[t]&np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)])) for t in idx])
print(f'CONTROL EW_PIT_gross terminal={np.prod(1+ew_r):.4f} (4235 target 1.3400, gross no cost)')
# correlations of median-NAV returns
def dret(nav):
 r=np.empty(len(nav)); r[0]=nav[0]-1; r[1:]=nav[1:]/nav[:-1]-1; return r
print(f'CORR medianNAV daily={np.corrcoef(dret(nav62m),dret(navW4m))[0,1]:+.4f} weekly={np.corrcoef(wr62,wrW4)[0,1]:+.4f}')
print(f'MERGED_CHECK 0.5*med62+0.5*medW4={0.5*np.median(E62[:,-1])+0.5*np.median(EW4[:,-1]):.4f} vs median_of_seed_merged={np.median(EM[:,-1]):.4f} (differ: median of sums)')
print('NOTE merged initial 50/50 no rebalance, same-seed pairing, both legs 0.5% cost in own engine; overlap descriptive in-sample; formal_pass=0 no pass claim')
