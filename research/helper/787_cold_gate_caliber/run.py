#!/usr/bin/env python3
"""787 冷门门口径裁决: 769信号门1.9272 vs入场门2.5349 逐日差异+收益贡献分解.
冻结规则同769 (零新参,试次=0): elig/mask/gate=主板等权>MA20, lag1收盘买,持10日,8槽.
四变体对照: entry(62)/signal(P1)/both(AND)/either(OR)/none; 事件层:全部候选入场日按2x2门状态分10日净收益.
面板 cache_full5_v2+bs_aligned_v2 止2026-12-08; 锚点区间2021-01-04..2026-11-30."""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]; days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
T,N=C.shape; print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(elig[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
 return P
mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
print(f"FUNNEL cand_days={int((mask.sum(1)>0).sum())} cand_stockdays={int(mask.sum())} elig_last={int(elig[-1].sum())}")

S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
# ---- 逐日门状态 2x2 (入场日t, 信号日t-1) ----
cats={}
for t in range(S,E):
 gs,ge=bool(above[t-1]),bool(above[t]); k=(gs,ge)
 idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
 c=cats.setdefault(k,dict(days=0,cand_days=0,cands=0,rets=[]))
 c['days']+=1; c['cand_days']+=int(len(idx)>0); c['cands']+=len(idx)
 for i in idx:
  x=t+10
  while x<T and not (traded[x,i] and not dnS[x,i]): x+=1
  if x<T: c['rets'].append(P[x,i]/P[t,i]-1-0.005)
print("\n== GATE 2x2 (sig,entry) entry-days in anchor ==")
for k in [(True,True),(True,False),(False,True),(False,False)]:
 c=cats[k]; r=np.array(c['rets'])
 tt=r.mean()/(r.std(ddof=1)/np.sqrt(len(r))) if len(r)>1 else np.nan
 print(f"sig={k[0]} entry={k[1]}: days={c['days']} cand_days={c['cand_days']} cands={c['cands']} "
       f"event10d_net mean={r.mean():.4f} med={np.median(r):.4f} win={(r>0).mean():.4f} t={tt:.2f} n={len(r)} sum={r.sum():.4f}")
diff=cats[(True,False)]['days']+cats[(False,True)]['days']
print(f"DIFF days={diff}/{E-S}={diff/(E-S):.4f} sig_only={cats[(True,False)]['days']} entry_only={cats[(False,True)]['days']}")
# 逐年差异日
for y in range(2021,2027):
 ts=[t for t in range(S,E) if days[t][:4]==str(y)]
 if ts:
  dd=sum(above[t-1]!=above[t] for t in ts)
  print(f"YEAR {y}: entry_days={len(ts)} diff_days={dd} sig_open={sum(above[t-1] for t in ts)} entry_open={sum(above[t] for t in ts)}")

def run(gate='entry',start="2021-01-04",end="2026-11-30",nsim=30,mask_=None):
 mask_=mask if mask_ is None else mask_
 s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
 def gateok(t):
  return {'entry':above[t],'signal':above[t-1],'both':above[t] and above[t-1],
          'either':above[t] or above[t-1],'none':True}[gate]
 cands=[None]*T
 for t in range(s,e):
  if not gateok(t): continue
  idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
  if len(idx): cands[t]=idx
 costs=(0.0025,0.005,0.01); fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); curves=[]; ntr=np.zeros(nsim)
 for k in range(nsim):
  rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; eq=np.zeros((e-s+1,3))
  for t in range(s,e+1):
   for j in range(8):
    i=hold[j]
    if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
     cap[j]*=(P[t,i]/P[ent[j],i]-np.array(costs)); hold[j]=-1
   if t<e and cands[t] is not None:
    free=[j for j in range(8) if hold[j]<0]
    if free:
     cl=[i for i in cands[t] if i not in set(h for h in hold if h>=0)]
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; ntr[k]+=1
   v=cap.copy()
   for j in range(8):
    if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
   eq[t-s]=v.sum(0)
  fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq)
 return fin,mdd,np.array(curves),s,e,ntr
def summ(fin,mdd,ci=1): return f"med={np.median(fin[:,ci]):.4f} p10={np.percentile(fin[:,ci],10):.4f} p90={np.percentile(fin[:,ci],90):.4f} mdd_med={np.median(mdd[:,ci]):.4f}"
res={}
for g in ['entry','signal','both','either','none']:
 fin,mdd,cur,s,e,ntr=run(g); res[g]=(fin,mdd,cur)
 print(f"VARIANT {g}: costs med 0.25%={np.median(fin[:,0]):.4f} 0.5%={np.median(fin[:,1]):.4f} 1%={np.median(fin[:,2]):.4f} | {summ(fin,mdd)} trades_med={np.median(ntr):.0f}")
fin,mdd,cur=res['entry']
for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
 for g in ['entry','signal']:
  f_,m_,_,_,_,_=run(g,**kw); print(f"SEG {seg} {g} 0.5%: {summ(f_,m_)}")
dts=np.array(days[S:E+1])
for g in ['entry','signal']:
 med=np.median(res[g][2][:,:,1],axis=0)
 print(f"YEARLY {g}: "+" ".join(f"{y}:{med[np.where([x[:4]==str(y) for x in dts])[0][-1]]/(med[max(np.where([x[:4]==str(y) for x in dts])[0][0]-1,0)] if y>2021 else 1.0)-1:.4f}" for y in range(2021,2027)))
 lr=np.diff(np.log(med)); br=mret[S+1:E+1]; wk={}
 for i,dd in enumerate(dts[1:]):
  k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
 a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
 tt,pp=stats.ttest_rel(a,b); print(f"WEEKLY {g} vs EW: n={len(a)} mean_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f} EW_term={np.exp(b.sum()):.4f}")
# 配对 seed 差 (同seed两门终值比)
ratio=res['entry'][0][:,1]/res['signal'][0][:,1]
print(f"PAIRED entry/signal 0.5%: med_ratio={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} frac_entry_better={(ratio>1).mean():.4f} log_diff_med={np.median(np.log(ratio)):.4f}")
fr,mr,_,_,_,_=run('entry',mask_=elig); print(f"RANDOM_CONTROL entry-gate elig 0.5%: {summ(fr,mr)} diff_med={np.median(fin[:,1])-np.median(fr[:,1]):.4f}")
roll={g:[] for g in ['entry','signal']}
for y in range(2022,2027):
 for g in roll:
  f_,m_,_,_,_,_=run(g,start=f"{y}-01-01",end=f"{y}-12-31"); roll[g].append(np.median(f_[:,1]))
 print(f"ROLL_YEAR {y} entry={roll['entry'][-1]:.4f} signal={roll['signal'][-1]:.4f}")
print(f"ROLL product2022-26 entry={np.prod(roll['entry']):.4f} signal={np.prod(roll['signal']):.4f} (pseudo-OOS)")
print("NOTE zero new params; gate choice itself is selection-layer (2 variants compared ex post). Entry gate uses entry-day close vs MA20: known only at close, same moment as frozen close-buy -> execution ambiguity; signal gate known prior close, cleanly executable.")
