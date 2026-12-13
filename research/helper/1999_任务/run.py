#!/usr/bin/env python3
"""1999 K2 主板等权基准重算: 全期 2021-01-04~2026-11-30 (v2面板) + 差异来源分解.
口径: 每日等权再平衡, 日收益=当日合格股 Rc 算术平均, Rc=Cf/Cf.shift-1, Cf前向填充,
|R|>0.25 坏值当日不纳入. FILT=真实非ST(point-in-time isST)且Cf>=3; ALL=不过滤.
含退市(退市后无价自然退出). 另算: 只剔ST/只限价/剔退市幸存者/周月再平衡/
2023-12-12起子区间/data-3y不复权csv重叠段对照. 无种子无优化, 纸面计算."""
import hashlib, numpy as np, pandas as pd
from datetime import date
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
checks=[]
def ck(name,ok):
 checks.append((name,bool(ok))); print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache',sha(f'{W}/data/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs',sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d=np.load(f'{W}/data/cache_full5_v2.npz'); C=d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
b=np.load(f'{W}/bs_aligned_v2.npz'); ISST=b['isST'].astype(bool)
ck('align',b['days'].tolist()==days and b['syms'].tolist()==syms)
T,N=C.shape; di={x:i for i,x in enumerate(days)}
s,e=di['2021-01-04'],di['2026-11-30']
print(f"FUNNEL panel {T}x{N} days {days[0]}..{days[-1]} window {days[s]}..{days[e]} trading_days={e-s+1}")
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f"FUNNEL mainboard_prefix {main.sum()}/{N}")
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
print(f"FUNNEL window stock_days valid={valid[s:e+1].sum()} bad_|R|>0.25={bad[s:e+1].sum()} nonfiniteC={(~np.isfinite(C[s:e+1])).sum()}")
last_fin=np.array([np.max(np.where(np.isfinite(C[:,j]))[0]) if np.isfinite(C[:,j]).any() else -1 for j in range(N)])
delisted=last_fin<e  # 窗口末日前已无价(退市/长期停牌代理)
print(f"FUNNEL delisted_proxy(last_fin<2026-11-30)={delisted.sum()} survivors={(~delisted).sum()}")
yrs=np.array([int(x[:4]) for x in days])
def daily_eq(sel,a=s,bb=e):
 sl=sel[a:bb+1]
 return np.array([Rc[a+i,sl[i]].mean() if sl[i].any() else 0. for i in range(bb-a+1)]),sl
def stats(name,sel,a=s,bb=e):
 dy,sl=daily_eq(sel,a,bb); eq=np.cumprod(1+dy); term=float(eq[-1])
 dd=float((eq/np.maximum.accumulate(eq)-1).min())
 seg={lab:float(np.prod(1+dy[yrs[a:bb+1]==y])) for lab,y in
      [('2021-23',None),('2024-26',None)]} if False else None
 seg1=float(np.prod(1+dy[yrs[a:bb+1]<=2023])); seg2=float(np.prod(1+dy[yrs[a:bb+1]>=2024]))
 by={y:float(np.prod(1+dy[yrs[a:bb+1]==y])) for y in sorted(set(yrs[a:bb+1]))}
 fri=[i for i in range(len(dy)) if date.fromisoformat(days[a+i]).weekday()==4]
 wk=eq[fri[1:]]/eq[fri[:-1]]-1
 wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
 print(f"{name}: stock_days={int(sl.sum())} n_mean={sl.sum(1).mean():.0f} n_min={sl.sum(1).min()} n_max={sl.sum(1).max()} "
       f"terminal={term:.4f} maxDD={dd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} "
       f"by_year="+" ".join(f"{y}:{v:.4f}" for y,v in by.items())+f" weekly_t={wt:.2f} n_weeks={len(wk)}")
 return dict(term=term,dd=dd,seg1=seg1,seg2=seg2,by=by,dy=dy,sl=sl,wt=wt,nwk=len(wk))
base=main[None,:]&valid
FILT=base&~ISST&(Cf>=3); ALL=base
rF=stats('FILT_nonST_price>=3',FILT); rA=stats('ALL_valid_only',ALL)
rN=stats('NOST_only',base&~ISST); rP=stats('PRICE_only',base&(Cf>=3))
rS=stats('FILT_survivors_only_excl_delisted',FILT&~delisted[None,:])
rAS=stats('ALL_survivors_only_excl_delisted',ALL&~delisted[None,:])
# 成本: 月度换手(单向)三档, FILT
def cost(sel,r):
 sl=r['sl']; dy=r['dy']; nd=len(dy); turn=np.zeros(nd)
 for i in range(nd-1):
  nt=sl[i].sum(); w=np.zeros(N); w[sl[i]]=(1/nt)*(1+Rc[s+i,sl[i]])/(1+dy[i])
  tg=np.zeros(N); tg[sl[i+1]]=1/max(sl[i+1].sum(),1); turn[i]=.5*np.abs(w-tg).sum()
 months={}
 for i in range(nd-1): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+turn[i]
 out={}
 for rate in(.0025,.005,.01):
  eq=np.cumprod(1+dy).copy()
  for i in range(nd-1):
   if days[s+i][:7]!=days[s+i+1][:7]: eq[i:]*=(1-rate*months[days[s+i][:7]])
  out[rate]=float(eq[-1]); print(f"COST FILT rate={rate:.2%} terminal={out[rate]:.4f}")
 print(f"TURNOVER FILT total={turn.sum():.4f} months={len(months)} mean_monthly={np.mean(list(months.values())):.4f}")
 return out
cF=cost(FILT,rF)
# 再平衡频率: 周/月/全期买入持有(FILT, 期初合格等权, 期内持有, Rc连乘, 退市后收益0)
def period_rebal(keyfn,label):
 bounds=[s]+[t for t in range(s+1,e+1) if keyfn(days[t])!=keyfn(days[t-1])]+[e+1]
 term=1.
 for a,bb in zip(bounds[:-1],bounds[1:]):
  sel=FILT[a]  # 期初日合格; 收益从 a 日起(含a日)至 bb-1
  cum=np.prod(1+Rc[a:bb][:,sel],axis=0)
  term*=float(cum.mean())
 print(f"REBAL {label}: periods={len(bounds)-1} terminal={term:.4f}")
 return term
tW=period_rebal(lambda x:date.fromisoformat(x).isocalendar()[:2],'weekly')
tM=period_rebal(lambda x:x[:7],'monthly')
tBH=period_rebal(lambda x:'all','buyhold_whole_window')
# 子区间 2023-12-12 起 (data-3y覆盖段) npz口径
s3=di['2023-12-12']
rF3=stats('FILT_from_2023-12-12',FILT,s3,e); rA3=stats('ALL_from_2023-12-12',ALL,s3,e)
# data-3y csv 不复权对照同区间: close/prev_close-1, isST空缺段(2026-12-09后不在窗口内)
df=pd.read_csv('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz',
 usecols=['date','code','close','prev_close','isST'],dtype={'code':str})
df=df[(df.date>='2023-12-12')&(df.date<='2026-11-30')]
df['r']=df.close/df.prev_close-1
print(f"FUNNEL csv rows={len(df)} days={df.date.nunique()} stocks={df.code.nunique()} isST_nan={df.isST.isna().sum()}")
for lab,sub in [('CSV_ALL',df),('CSV_FILT',df[(df.isST==0)&(df.close>=3)])]:
 sub=sub[np.isfinite(sub.r)&(sub.r.abs()<=0.25)]
 dy=sub.groupby('date').r.mean().sort_index(); term=float(np.prod(1+dy.values))
 print(f"{lab}: stock_days={len(sub)} days={len(dy)} n_mean={sub.groupby('date').size().mean():.0f} terminal={term:.4f}")
 globals()[lab]=term
# 配对差
diff=rF['dy']-rA['dy']; tp=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
print(f"PAIRED FILT-ALL mean={diff.mean()*100:+.4f}%/day t={tp:.2f} ratio={rF['term']/rA['term']:.4f}")
ck('replicate_priorK2_FILT_1.5202',abs(rF['term']-1.5202)<0.001)
ck('replicate_priorK2_ALL_1.3631',abs(rA['term']-1.3631)<0.001)
ck('seg_product_FILT',abs(rF['seg1']*rF['seg2']-rF['term'])<1e-9)
ck('year_product_FILT',abs(np.prod(list(rF['by'].values()))-rF['term'])<1e-9)
ck('funnel_FILT_lt_ALL',rF['sl'].sum()<rA['sl'].sum())
ck('cost_monotone',cF[.0025]>cF[.005]>cF[.01])
ck('csv_overlap_computed',CSV_ALL>0 and CSV_FILT>0)
print(f"CHECKS {sum(v for _,v in checks)}/{len(checks)}")
assert all(v for _,v in checks)
print('1999 DONE')
