#!/usr/bin/env python3
"""2023 等权基准退市归零版: 与1.4140(K2 FILT扣0.5%月换手成本)口径差.
原口径逐字沿1999: v2面板1500x3446, 2021-01-04~2026-11-30, 每日等权再平衡,
日收益=当日合格股Rc均值, Rc=Cf/Cf.shift-1(Cf前向填充), |R|>0.25当日不纳入;
FILT=点时真实非ST且Cf>=3, ALL=不过滤; 成本=月度单向换手累加,月末乘(1-费率*月换手).
归零版: 退市候选=窗内最后有价日last满足 e-last>60交易日(沿2005尾段>60识别);
若候选在last日仍在组合sel内(权重1/|sel[last]|), 次一交易日该权重全额归零:
(1+dy_zero[last+1])=(1+dy_orig[last+1])*(1-k/|sel[last]|), k=当日此类事件数;
其余权重收益与原口径相同, 权重次日再分配回剩余合格股(日再平衡).
这是全额归零上界(吸收合并/转三板回收未核实,回收>0时真实损失更小);
下界对照=仅末价<3元候选归零(末价>=3者按合并/重组可回收处理,身份未核实).
敏感性: tail>0(窗末前消失全计,含近期停牌可能). 归零为减记非交易,不另扣成本,
换手序列与原口径相同,故三档成本乘子与原口径一致. 无参数搜索,纸面计算."""
import hashlib, numpy as np
from datetime import date
from collections import Counter
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
checks=[]
def ck(n,ok): checks.append((n,bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache',sha(f'{W}/data/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs',sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d=np.load(f'{W}/data/cache_full5_v2.npz'); C=d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{W}/bs_aligned_v2.npz'); ISST=b['isST'].astype(bool)
ck('align',b['days'].tolist()==days and b['syms'].tolist()==syms)
T,N=C.shape; di={x:i for i,x in enumerate(days)}; s,e=di['2021-01-04'],di['2026-11-30']
yrs=np.array([int(x[:4]) for x in days])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
FILT=valid&~ISST&(Cf>=3); ALL=valid
last=np.array([np.max(np.where(np.isfinite(C[:,j]))[0]) if np.isfinite(C[:,j]).any() else -1 for j in range(N)])
print(f"FUNNEL panel {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} td={e-s+1} never_priced={(last==-1).sum()}")
for tail in (0,60):
 cand=np.where((last>=s)&(e-last>tail))[0]
 print(f"FUNNEL tail>{tail} candidates={len(cand)} by_year={dict(sorted(Counter(days[last[j]][:4] for j in cand).items()))} "
       f"lastprice_med={np.median(C[last[cand],cand]):.4f} lastprice>=3={(C[last[cand],cand]>=3).sum()} "
       f"inFILT_lastday={sum(bool(FILT[last[j],j]) for j in cand)} inALL_lastday={sum(bool(ALL[last[j],j]) for j in cand)}")
cand60=np.where((last>=s)&(e-last>60))[0]
hitsF=[j for j in cand60 if FILT[last[j],j]]
print("FILT_HITS tail>60 (code last_day last_price sel_n): "+" ".join(f"{syms[j]}:{days[last[j]]}:{C[last[j],j]:.2f}:{FILT[last[j]].sum()}" for j in hitsF))
def turnover(sel):
 sl=sel[s:e+1]; dy=np.array([Rc[s+i,sl[i]].mean() for i in range(e-s+1)]); turn=np.zeros(e-s+1)
 for i in range(e-s):
  w=np.zeros(N); w[sl[i]]=(1/sl[i].sum())*(1+Rc[s+i,sl[i]])/(1+dy[i])
  tg=np.zeros(N); tg[sl[i+1]]=1/max(sl[i+1].sum(),1); turn[i]=.5*np.abs(w-tg).sum()
 months={}
 for i in range(e-s): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+turn[i]
 return dy,sl,turn,months
def apply_cost(dy,months,rate):
 eq=np.cumprod(1+dy).copy()
 for i in range(len(dy)-1):
  if days[s+i][:7]!=days[s+i+1][:7]: eq[i:]*=(1-rate*months[days[s+i][:7]])
 return float(eq[-1])
def zero_dy(sel,dy,tail,price_cap=None):
 k=np.zeros(e-s+1); nev=0
 for j in np.where((last>=s)&(e-last>tail))[0]:
  if sel[last[j],j] and (price_cap is None or C[last[j],j]<price_cap):
   k[last[j]-s]+=1; nev+=1
 dz=dy.copy(); n=sel[s:e+1].sum(1)
 for i in range(len(dy)-1):
  if k[i]: dz[i+1]=(1+dy[i+1])*(1-k[i]/n[i])-1
 return dz,nev,float(np.prod(1-k[:-1]/n[:-1]))
def stats(name,dy,months):
 eq=np.cumprod(1+dy); term=float(eq[-1]); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 seg1=float(np.prod(1+dy[yrs[s:e+1]<=2023])); seg2=float(np.prod(1+dy[yrs[s:e+1]>=2024]))
 by={y:float(np.prod(1+dy[yrs[s:e+1]==y])) for y in range(2021,2027)}
 fri=[i for i in range(len(dy)) if date.fromisoformat(days[s+i]).weekday()==4]
 wk=eq[fri[1:]]/eq[fri[:-1]]-1; wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
 costs=[apply_cost(dy,months,r) for r in(.0025,.005,.01)]
 print(f"{name}: terminal_gross={term:.4f} cost025={costs[0]:.4f} cost05={costs[1]:.4f} cost1={costs[2]:.4f} "
       f"maxDD={dd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} by_year="+" ".join(f"{y}:{v:.4f}" for y,v in by.items())+
       f" weekly_t={wt:.2f} n_weeks={len(wk)}")
 return dict(term=term,dd=dd,seg1=seg1,seg2=seg2,by=by,wt=wt,costs=costs,dy=dy)
res={}
for lab,sel in [('FILT',FILT),('ALL',ALL)]:
 dy,sl,turn,months=turnover(sel)
 print(f"FUNNEL {lab} stock_days={int(sl.sum())} n_mean={sl.sum(1).mean():.1f} turnover_total={turn.sum():.4f} months={len(months)}")
 res[lab+'_orig']=stats(lab+'_orig',dy,months)
 for tag,tail,cap in [('zero60',60,None),('zero60_lt3',60,3.0),('zero0',0,None)]:
  dz,nev,fac=zero_dy(sel,dy,tail,cap)
  print(f"EVENTS {lab}_{tag}: n_events={nev} zero_factor={fac:.6f}")
  res[lab+'_'+tag]=stats(lab+'_'+tag,dz,months)
  diff=dz-dy; nz=diff[diff!=0]
  print(f"DIFF {lab}_{tag}_vs_orig: gross_diff={res[lab+'_'+tag]['term']-res[lab+'_orig']['term']:+.4f} "
        f"ratio={res[lab+'_'+tag]['term']/res[lab+'_orig']['term']:.6f} cost05_diff={res[lab+'_'+tag]['costs'][1]-res[lab+'_orig']['costs'][1]:+.4f} "
        f"paired_daily_t={(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if diff.std(ddof=1)>0 else float('nan'):.2f} nonzero_diff_days={len(nz)}")
ck('replicate_FILT_gross_1.5202',abs(res['FILT_orig']['term']-1.5202)<0.0005)
ck('replicate_FILT_cost05_1.4140',abs(res['FILT_orig']['costs'][1]-1.4140)<0.0005)
ck('replicate_ALL_gross_1.3631',abs(res['ALL_orig']['term']-1.3631)<0.0005)
ck('zero_le_orig',all(res[k]['term']<=res[k.split('_')[0]+'_orig']['term']+1e-12 for k in res if 'zero' in k))
ck('seg_product_FILT_zero60',abs(res['FILT_zero60']['seg1']*res['FILT_zero60']['seg2']-res['FILT_zero60']['term'])<1e-9)
ck('year_product_ALL_zero60',abs(np.prod(list(res['ALL_zero60']['by'].values()))-res['ALL_zero60']['term'])<1e-9)
ck('cost_monotone_FILT_zero60',res['FILT_zero60']['costs'][0]>res['FILT_zero60']['costs'][1]>res['FILT_zero60']['costs'][2])
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('2023 DONE')
