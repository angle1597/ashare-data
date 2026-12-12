#!/usr/bin/env python3
"""769 冷门池v2纸面跟踪周报(回放式预演,纸面正式期12-14起未开始).
冻结规则 P1_frozen_rules/frozen_rules.json cold_A + 62定稿D+门lag1:
 elig=主板&traded&nhist>=120&Cf>=3&~isST(PIT)&bad60==0; mask=pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2
 gate=P1:信号日主板等权>MA20; 62执行版:入场日>MA20 (两口径并列,不混)
 entry=信号次日收盘(lag1),跳过封涨停/停牌; hold=10交易日,离场跌停封死/停牌顺延; 成本往返0.5%(敏感0.25/1%)
面板 cache_full5_v2+bs_aligned_v2 止2026-12-08; 12-10/11未落地=未核实.
可买入率: 冻结收盘口径=入场日traded&非封涨停(luS)&elig; 开盘代理=traded&O有限&非一字涨停(O=H=L且O/前收-1>=9.5%)
命中率: 次日=P[入场+1]/P[入场]-1>0(毛); 持有期=P[离场]/P[入场]-1-0.005>0(净0.5%); 未到期不进分母.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]; days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
assert list(bs["days"])==days and list(bs["syms"])==syms
T,N=C.shape; print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}  12-10/12-11=未核实(面板止12-08)")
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
print(f"FUNNEL elig_last={int(elig[-1].sum())} cand_total_days={int((mask.sum(1)>0).sum())} cand_stockdays={int(mask.sum())}")

def day_row(s):
 e=s+1; idx=np.where(mask[s])[0]; n=len(idx)
 r=dict(sig=days[s],entry=days[e] if e<T else "未核实",n=n,gate_sig=bool(above[s]),
        gate_entry=bool(above[e]) if e<T else None)
 if e>=T or n==0:
  r.update(buy=np.nan,buy_n=0,open_buy=np.nan,halt=0,sealed=0,inelig=0,hit1=np.nan,hit1_n=0,hit10=np.nan,hit10_n=0,ret10=np.nan); return r
 halt=int((~traded[e,idx]).sum()); sealed=int((traded[e,idx]&luS[e,idx]).sum())
 buyable=traded[e,idx]&~luS[e,idx]&elig[e,idx]; inelig=int((traded[e,idx]&~luS[e,idx]&~elig[e,idx]).sum())
 oneword=traded[e,idx]&np.isfinite(O[e,idx])&(np.abs(O[e,idx]-H[e,idx])<1e-9)&(np.abs(O[e,idx]-L[e,idx])<1e-9)&(O[e,idx]/Cf[e-1,idx]-1>=0.095)
 openbuy=traded[e,idx]&np.isfinite(O[e,idx])&~oneword
 r.update(buy=float(buyable.mean()),buy_n=int(buyable.sum()),open_buy=float(openbuy.mean()),halt=halt,sealed=sealed,inelig=inelig)
 bidx=idx[buyable]
 if e+1<T and len(bidx):
  rr=P[e+1,bidx]/P[e,bidx]-1; r.update(hit1=float((rr>0).mean()),hit1_n=len(bidx),ret1=float(np.mean(rr)))
 else: r.update(hit1=np.nan,hit1_n=0,ret1=np.nan)
 rets=[]
 for i in bidx:
  x=e+10
  while x<T and not (traded[x,i] and not dnS[x,i]): x+=1
  if x<T: rets.append(P[x,i]/P[e,i]-1-0.005)
 r.update(hit10=float((np.array(rets)>0).mean()) if rets else np.nan,hit10_n=len(rets),
          ret10=float(np.mean(rets)) if rets else np.nan)
 return r

def agg(rows,label):
 n=sum(r['n'] for r in rows); bn=sum(r['buy_n'] for r in rows)
 # buyable denominator: candidates with entry in panel
 den=sum(r['n'] for r in rows if r['entry']!="未核实")
 h1n=sum(r['hit1_n'] for r in rows); h10n=sum(r['hit10_n'] for r in rows)
 h1=sum(r['hit1']*r['hit1_n'] for r in rows if r['hit1_n'])/h1n if h1n else np.nan
 h10=sum(r['hit10']*r['hit10_n'] for r in rows if r['hit10_n'])/h10n if h10n else np.nan
 ret10=sum(r['ret10']*r['hit10_n'] for r in rows if r['hit10_n'])/h10n if h10n else np.nan
 print(f"AGG {label}: sigdays={len(rows)} cand={n} gate_sig_open={sum(r['gate_sig'] for r in rows)}/{len(rows)} "
       f"gate_entry_open={sum(1 for r in rows if r['gate_entry'])}/{sum(1 for r in rows if r['gate_entry'] is not None)} "
       f"buyable_close={bn}/{den}={bn/den if den else float('nan'):.4f} halt={sum(r['halt'] for r in rows)} sealed={sum(r['sealed'] for r in rows)} inelig={sum(r['inelig'] for r in rows)} "
       f"hit_nextday={h1:.4f}(n={h1n}) hit_hold10_net={h10:.4f}(n={h10n}) mean_ret10_net={ret10:.4f}")
 return dict(n=n,buy=bn/den if den else np.nan,h1=h1,h1n=h1n,h10=h10,h10n=h10n)

for label,k in [("LAST5",5),("LAST20_4W",20)]:
 rows=[day_row(s) for s in range(T-k,T)]
 print(f"\n== {label} signal {rows[0]['sig']}..{rows[-1]['sig']} ==")
 print("sig entry n gate_sig(P1) gate_entry(62) buyable_close open_proxy halt sealed inelig hit_next(n) hit10net(n) mean10net")
 for r in rows:
  f=lambda x: "未核实" if x is None or (isinstance(x,float) and np.isnan(x)) else f"{x:.4f}"
  print(f"{r['sig']} {r['entry']} {r['n']} {r['gate_sig']} {r['gate_entry']} {f(r['buy'])}({r['buy_n']}) {f(r['open_buy'])} {r['halt']} {r['sealed']} {r['inelig']} {f(r['hit1'])}({r['hit1_n']}) {f(r['hit10'])}({r['hit10_n']}) {f(r.get('ret10',np.nan))}")
 agg(rows,label)
 if k==20:
  for w in range(4): agg(rows[w*5:(w+1)*5],f"W{w+1}_{rows[w*5]['sig']}..{rows[w*5+4]['sig']}")
  # gate-open subset (P1 signal gate)
  agg([r for r in rows if r['gate_sig']],"LAST20_gate_sig_open_only")
  agg([r for r in rows if not r['gate_sig']],"LAST20_gate_sig_closed_only")
print("\nLAST5 candidate syms:")
for s in range(T-5,T): print(days[s], [syms[i] for i in np.where(mask[s])[0]])
print("NOTE paper formal start 2026-12-14 not begun; above is replay rehearsal only. 12-09 entry for 12-08 signal & 12-10/11 = 未核实 in this panel.")

# ---- P2 anchor: full 62 engine (entry gate, 8 slots, 30 seeds) + random control ----
def run(mask_=None,gate_on='entry',start="2021-01-04",end="2026-11-30",nsim=30):
 mask_=mask if mask_ is None else mask_
 s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
 cands=[None]*T
 for t in range(s,e):
  if gate_on=='entry' and not above[t]: continue
  if gate_on=='signal' and not above[t-1]: continue
  idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
  if len(idx): cands[t]=idx
 costs=(0.0025,0.005,0.01); fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); curves=[]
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
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
   v=cap.copy()
   for j in range(8):
    if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
   eq[t-s]=v.sum(0)
  fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq)
 return fin,mdd,np.array(curves),s,e
def summ(fin,mdd,ci=1): return f"med={np.median(fin[:,ci]):.4f} p10={np.percentile(fin[:,ci],10):.4f} p90={np.percentile(fin[:,ci],90):.4f} mdd_med={np.median(mdd[:,ci]):.4f}"
fin,mdd,cur,s,e=run(); print(f"\nANCHOR62 entry-gate costs med: 0.25%={np.median(fin[:,0]):.4f} 0.5%={np.median(fin[:,1]):.4f} 1%={np.median(fin[:,2]):.4f} | {summ(fin,mdd)}")
fin2,mdd2,_,_,_=run(gate_on='signal'); print(f"ANCHOR_P1 signal-gate 0.5%: {summ(fin2,mdd2)} (frozen_rules.json cold_A terminal claim 1.9264,口径差未核实)")
for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
 f_,m_,_,_,_=run(**kw); print(f"SEG {seg} 0.5%: {summ(f_,m_)}")
dts=np.array(days[s:e+1]); med=np.median(cur[:,:,1],axis=0)
for y in range(2021,2027):
 idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0)
 print(f"YEAR {y} medcurve_ret={med[idx[-1]]/(med[i0] if y>2021 else 1.0)-1:.4f}")
lr=np.diff(np.log(med)); br=mret[s+1:e+1]; wk={}
for i,dd in enumerate(dts[1:]):
 k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
tt,pp=stats.ttest_rel(a,b); print(f"WEEKLY t vs EW: n={len(a)} mean_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f} EW_terminal={np.exp(b.sum()):.4f}")
fr,mr,_,_,_=run(mask_=elig); print(f"RANDOM_CONTROL gated elig 0.5%: {summ(fr,mr)} diff_med={np.median(fin[:,1])-np.median(fr[:,1]):.4f}")
# rolling yearly fixed-param (pseudo-OOS, params selected full-sample)
roll=[]
for y in range(2022,2027):
 f_,m_,_,_,_=run(start=f"{y}-01-01",end=f"{y}-12-31"); roll.append(np.median(f_[:,1])); print(f"ROLL_YEAR {y} med={roll[-1]:.4f}")
print(f"ROLL product2022-26={np.prod(roll):.4f} (pseudo-OOS only)")
