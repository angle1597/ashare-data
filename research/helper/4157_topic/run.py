#!/usr/bin/env python3
"""4157 主板等权基准重算复核(K2口径1.41-1.44)对比各策略超额。独立复跑,不执行旧脚本。
口径: v2面板1500x3446,窗口2021-01-04..2026-11-30,Cf前向填充,R=Cf[t]/Cf[t-1]-1,|R|>0.25坏值剔除当日;
FILT=主板&valid&真实非ST&Cf>=3; ALL=主板&valid(1.44出处口径); 每日等权再平衡,月度换手成本0.25/0.5/1%(单向费率)。
策略终值为已报告常数(注明来源/口径差异),只算比值,不冒充同口径。formal_pass=0"""
import hashlib, numpy as np
from datetime import date, datetime
W="/home/hatch/workspace/18w-work"
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
print("sha cache",sha(f"{W}/data/cache_full5_v2.npz")[:8],"bs",sha(f"{W}/bs_aligned_v2.npz")[:8])
d=np.load(f"{W}/data/cache_full5_v2.npz"); b=np.load(f"{W}/bs_aligned_v2.npz")
C=d['C'].astype(float); days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
ISST=b['isST'].astype(bool); assert b['days'].tolist()==days and b['syms'].tolist()==syms
T,N=C.shape; di={x:i for i,x in enumerate(days)}; s,e=di['2021-01-04'],di['2026-11-30']
yrs=np.array([int(x[:4]) for x in days]); years=(date(2026,11,30)-date(2021,1,4)).days/365.25
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
print(f"window {days[s]}..{days[e]} days={e-s+1} years={years:.4f} T={T} N={N}")
def variant(name,sel_full):
 sel=sel_full[s:e+1]; cnt=sel.sum(1); daily=(Rc[s:e+1]*sel).sum(1)/np.maximum(cnt,1)
 eq=np.cumprod(1+daily); term=float(eq[-1]); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 seg={k:float(np.prod(1+daily[m])) for k,m in [('2021-23',yrs[s:e+1]<=2023),('2024-26',yrs[s:e+1]>=2024)]}
 by={y:float(np.prod(1+daily[yrs[s:e+1]==y])) for y in range(2021,2027)}
 fri=[i for i in range(len(daily)) if datetime.strptime(days[s+i],'%Y-%m-%d').weekday()==4]
 wk=eq[fri][1:]/eq[fri][:-1]-1; wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
 # monthly one-way turnover
 turn=np.zeros(len(daily))
 for i in range(len(daily)-1):
  w=np.where(sel[i],(1/cnt[i])*(1+Rc[s+i])/(1+daily[i]),0.); tgt=np.where(sel[i+1],1/cnt[i+1],0.)
  turn[i]=0.5*np.abs(w-tgt).sum()
 months={}
 for i in range(len(daily)-1): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+turn[i]
 costs={}
 last_month=days[e][:7]
 for rate in (0.0025,0.005,0.01):
  cur=1.
  for k,v in months.items():
   if k!=last_month: cur*=(1-rate*v)  # K2口径:末月换手不计(窗后无再平衡)
  costs[rate]=float(eq[-1]*cur)
 print(f"{name}: stock_days={int(sel.sum())} n_elig mean={cnt.mean():.0f} min={cnt.min()} max={cnt.max()}")
 print(f"  gross={term:.4f} ann={term**(1/years)-1:+.4%} maxDD={dd:.4f} seg {seg['2021-23']:.4f}/{seg['2024-26']:.4f}")
 print("  by_year "+" ".join(f"{y}:{v:.4f}" for y,v in by.items()))
 print(f"  weekly mean={wk.mean()*100:.3f}% std={wk.std(ddof=1)*100:.3f}% t={wt:.2f} n_weeks={len(wk)}")
 print(f"  turnover total={turn[:-1].sum():.4f} months={len(months)} mean_monthly={np.mean(list(months.values())):.4f}")
 print("  cost_terminal "+" ".join(f"{r*100:g}%:{v:.4f}" for r,v in costs.items()))
 return dict(term=term,dd=dd,seg=seg,by=by,wk_t=wt,costs=costs,daily=daily,stock_days=int(sel.sum()),cnt_mean=float(cnt.mean()))
base=main[None,:]&valid
F=variant("FILT nonST&Cf>=3",base&~ISST&(Cf>=3))
A=variant("ALL valid-only(1.44source)",base)
variant("NOST diag",base&~ISST); variant("PRICE diag",base&(Cf>=3))
diff=F['daily']-A['daily']; t=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
print(f"PAIRED FILT-ALL mean={diff.mean()*100:+.4f}%/day t={t:.2f} n={len(diff)} ratio={F['term']/A['term']:.4f}")
print(f"REF3038/K2: FILT_gross 1.5202 diff={F['term']-1.5202:+.4f}; FILT_cost0.5% 1.4140 diff={F['costs'][0.005]-1.4140:+.4f}; ALL_gross 1.3631 diff={A['term']-1.3631:+.4f}; old_universe_ALL 1.4387(~1.44)")
print("STRATEGY_EXCESS (reported constants, NOT same caliber: basket/slot median vs EW terminal; ratio only)")
strats=[("62_burst_day_variant_median_in_sample",2.7307),("548_qturn_lowcold_basket_median",1.9259),("score>=65_hold5_median",0.25)]
for nm,v in strats:
 print(f"  {nm}={v:.4f} vs_FILT_gross_ratio={v/F['term']:.4f} vs_FILT_cost0.5_ratio={v/F['costs'][0.005]:.4f} vs_ALL_gross_ratio={v/A['term']:.4f} excess_pp_vs_FILTcost={(v/F['costs'][0.005]-1)*100:+.1f}%")
print("formal_pass=0")
