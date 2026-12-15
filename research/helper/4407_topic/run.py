"""4407 62 ex-top1/5/10 winners audit, frozen base (4405), trial_count=1, formal_pass=0.
Per-seed closed trades ranked by gross return r=P_exit/P_entry-1 (net=r-0.005, same order);
path replay zeroes top-K gross (slot occupied to same exit, cost still deducted, no replacement pick),
1271 convention. Ex-post luck-dependence measure, not an executable rule."""

import datetime, hashlib, warnings, sys, os
sys.path.insert(0,os.path.expanduser('~/.local/lib/python3.12/site-packages'))
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W=os.path.expanduser('~/workspace/18w-work')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'),'meta',sha(f'{W}/data/meta.csv'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
sidx={s:i for i,s in enumerate(syms)}
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]
mcap=close_bs*share
meta=pd.read_csv(f'{W}/data/meta.csv',dtype=str)
meta['sym']=meta['code'].str.replace('.','',regex=False)
ipo=np.full(N,np.nan)
for _,r in meta.iterrows():
 j=sidx.get(r['sym'])
 if j is not None and isinstance(r['ipoDate'],str) and len(r['ipoDate'])>=10:
  ipo[j]=pd.Timestamp(r['ipoDate'][:10]).toordinal()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']; s,e=idx[0],idx[-1]
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window={days[s]}..{days[e]} trial_count=1 meta_rows={len(meta)} ipo_known={int(np.isfinite(ipo).sum())}/{N} fin_codes={fin.code.nunique()}')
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
cn=np.array([int(mask62[t].sum()) for t in range(s,e)])
print(f'FUNNEL_62 sig_days={len(cn)} cand_total={int(cn.sum())} cand_per_day_median={np.median(cn):.1f} zero_days={int((cn==0).sum())} burst_days_gt20={int((cn>20).sum())}')
strat_cands={}
for t in range(s,e):
 if int(mask62[t-1].sum())>20: continue
 ii=np.where(mask62[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat_cands[t]=ii
print(f'ENTRY_62 entry_days={len(strat_cands)} cand_total={int(sum(len(v) for v in strat_cands.values()))}')
# EW PIT gross control (4235口径)
ew_r=np.array([float(np.mean(Rc[t,valid[t]&np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)])) for t in idx])
print(f'CONTROL EW_PIT_gross terminal={np.prod(1+ew_r):.4f} target4235=1.3400')
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(days[t]) for t in idx]
def weekly_stats(nav):
 r=np.empty(len(nav)); r[0]=nav[0]-1; r[1:]=nav[1:]/nav[:-1]-1
 wk={}
 for k,x in zip(week_key,r): wk.setdefault(k,[]).append(x)
 wr=np.array([np.prod(1+np.array(v))-1 for k,v in sorted(wk.items())])
 keys=sorted(wk.keys())
 def tt(a): return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else float('nan')
 seg1=np.array([k<='2023-12-25' for k in keys])
 return wr,tt(wr),tt(wr[seg1]),tt(wr[~seg1]),int(seg1.sum()),int((~seg1).sum())

def run_engine(cands,cost=0.005,Hd=10,seeds=30,zero_sets=None):
 eqs=[];ntrs=[];all_trades=[]
 for seed in range(seeds):
  rng=np.random.default_rng(seed); K=8
  cap=np.full(K,1.0/K); holdv=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
  eq=np.zeros(e-s+1); ntr=0; trades=[]
  zset=zero_sets[seed] if zero_sets is not None else set()
  for t in range(s,e+1):
   for j in range(K):
    i=holdv[j]
    if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
     r=float(P[t,i]/P[ent[j],i]-1)
     trades.append((ent[j],t,int(i),r))
     cap[j]*=((1.0-cost) if (ent[j],int(i)) in zset else (P[t,i]/P[ent[j],i]-cost))
     holdv[j]=-1; ntr+=1
   if t<e and t in cands:
    free=[j for j in range(K) if holdv[j]<0]
    if free:
     held={h for h in holdv if h>=0}; cl=[i for i in cands[t] if i not in held]
     if cl:
      pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
      for j,i in zip(free,pick): holdv[j]=int(i); ent[j]=t; exd[j]=t+Hd
   v=cap.copy()
   for j in range(K):
    if holdv[j]>=0 and (ent[j],int(holdv[j])) not in zset:
     v[j]=cap[j]*P[t,holdv[j]]/P[ent[j],holdv[j]]
   eq[t-s]=v.sum()
  eqs.append(eq); ntrs.append(ntr); all_trades.append(trades)
 eqs=np.array(eqs); nav=np.median(eqs,axis=0)
 seg_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
 wr,wt,wt1,wt2,nw1,nw2=weekly_stats(nav)
 dd=float(np.min(nav/np.maximum.accumulate(nav)-1))
 return dict(nav=nav,eqs=eqs,trades=all_trades,term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),p90=float(np.percentile(eqs[:,-1],90)),trades_n=float(np.median(ntrs)),seg1=float(nav[seg_end]),seg2=float(nav[-1]/nav[seg_end]),wt=wt,wt1=wt1,wt2=wt2,nw=len(wr),nw1=nw1,nw2=nw2,dd=dd)
def show(label,r):
 print(f"RESULT {label} terminal_median={r['term']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} trades_median={r['trades_n']:.0f} seg2021_2023={r['seg1']:.4f} seg2024_2026={r['seg2']:.4f} weekly_t={r['wt']:+.3f} weekly_t_seg1={r['wt1']:+.3f} weekly_t_seg2={r['wt2']:+.3f} n_weeks={r['nw']}({r['nw1']}/{r['nw2']}) maxdd_medianNAV={r['dd']*100:.2f}%")
 return r
base=show('BASE62_ALL',run_engine(strat_cands))
assert abs(base['term']-2.7307)<0.0001, '62 anchor failed'
print('ANCHOR62 terminal_median=2.7307 diff=%+.4f'%(base['term']-2.7307))
# per-seed ranking by gross return, descending
ranked=[sorted(tr,key=lambda x:-x[3]) for tr in base['trades']]
for K in (1,5,10):
 zsets=[{(x[0],x[2]) for x in rk[:K]} for rk in ranked]
 r=run_engine(strat_cands,zero_sets=zsets)
 # replay must keep identical trade sequence (entry/exit/sym)
 assert all([(a[0],a[1],a[2]) for a in r['trades'][sd]]==[(a[0],a[1],a[2]) for a in base['trades'][sd]] for sd in range(30)), 'replay sequence drift'
 show(f'EX_TOP{K}_ZERO',r)
 thr=np.median([rk[K-1][3] for rk in ranked]); topmean=np.median([np.mean([x[3] for x in rk[:K]]) for rk in ranked])
 topmax=np.median([rk[0][3] for rk in ranked])
 net_all=np.median([np.mean([x[3]-0.005 for x in rk]) for rk in ranked])
 net_ex=np.median([np.mean([x[3]-0.005 for x in rk[K:]]) for rk in ranked])
 win_all=np.median([np.mean([x[3]-0.005>0 for x in rk]) for rk in ranked])
 win_ex=np.median([np.mean([x[3]-0.005>0 for x in rk[K:]]) for rk in ranked])
 share_gross=np.median([sum(x[3] for x in rk[:K])/sum(x[3] for x in rk) for rk in ranked])
 share_pos=np.median([sum(x[3] for x in rk[:K])/sum(x[3] for x in rk if x[3]>0) for rk in ranked])
 ratio=np.median(r['eqs'][:,-1]/base['eqs'][:,-1])
 print(f"TOP{K} k={K} gross_threshold_median={thr:.4f} top_gross_mean_median={topmean:.4f} top1_gross_median={topmax:.4f} net_mean_all={net_all:+.4f} net_mean_ex={net_ex:+.4f} winrate_all={win_all:.4f} winrate_ex={win_ex:.4f} top_gross_share_of_all_gross={share_gross:.4f} top_gross_share_of_pos_gross={share_pos:.4f} terminal_ratio_median_perseed={ratio:.4f}")
# seed0 top10 audit list
print('SEED0_TOP10 (entry,exit,sym,gross_r):')
for x in ranked[0][:10]:
 print(f"  {days[x[0]]} {days[x[1]]} {syms[x[2]]} {x[3]:+.4f}")
print(f"SEED0 n_closed={len(ranked[0])} terminal={base['eqs'][0,-1]:.4f}")
print('NOTE ex-post per-seed ranking, zeroed path keeps slot/cost/no replacement; luck-dependence only, formal_pass=0')
