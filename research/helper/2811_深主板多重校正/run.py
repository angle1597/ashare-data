"""2789 W4中盘83沪深主板拆分: frozen W4/2742 mid83, replication assert 2.5830 first, SH(600/601/603/605) vs SZ(000/001/002/003) layers event+single-slot+five-lines+odd/even split. Diagnostic only, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2811 W4中盘深主板事后层多重校正'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} close_bs_finite={np.isfinite(close_bs).mean():.4f}")
# ---- PIT liqaShare + CAP两口径 (同2742) ----
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP_OLD=np.full((T,N),np.nan); CAP_OLD[1:]=C[:-1]*liqa[1:]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:]
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
LU=valid&(R>=0.095)
# ---- 冻结W4候选(同2742) + 中盘分档 ----(同2742) + 精确标记 + 两口径分档 ----
TERT={}
for tag,CAP in [('old',CAP_OLD),('new',CAP_NEW)]:
 TT=np.full((T,N),-1,dtype=np.int8)
 for s in range(a-1,bnd):
  TT[s]=tertile(main&valid[s]&~isST[s]&(Cf[s]>=3),CAP[s])
 TERT[tag]=TT
cand=[]  # dict per candidate
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  i=int(i)
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TERT['new'][s,i]),vol_ratio=float(V[s,i]/np.nanmean(V[s-20:s,i])) if np.isfinite(V[s,i]) and np.isfinite(np.nanmean(V[s-20:s,i])) and np.nanmean(V[s-20:s,i])>0 else float('nan'),
   amt_s=float(amt[s,i]),cap_new=float(CAP_NEW[s,i]),entry_px=float(O[en,i]),vol_s=float(V[s,i]),close_s=float(C[s,i]),high_s=float(H[s,i]),
   low_s=float(L[s,i]),prev_close=float(Cf[s-1,i])))

print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2742应为247/186)")
assert len(cand)==247
mid=[c for c in cand if c['tert_new']==1]
print(f"MID n={len(mid)} entrydays={len(set(c['en'] for c in mid))} (2742应为83/70)")
assert len(mid)==83
def ev_ret(c,cost=0.005):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(c['x'],bnd),c['i']]/px-1-cost)
# ---- 单槽模拟/五线 (同2742/2750) ---- (同2742, 候选子集参数化) ----
# ---- 2811 深主板事后层多重校正 (2741思路: 标签置换max + Bonferroni窄族) ----
# 零假设: 中盘83内沪/深标签与候选收益无关; 保持深42/沪41笔数置换标签。
# 统计量(主): max(伪深层单槽终值中位, 伪沪层单槽终值中位), 单槽口径同2789
#   (1万整手, 0.5%成本, 种子0-29同日多信号均匀抽1, 入场须>上一笔离场日, T+1可执行)。
# 观测层先用与2789模板逐字相同的rng.choice顺序复现中位并assert, 再做置换;
# 置换用向量化等价模拟(同日多信号以随机优先序均匀抽1, 与rng.choice同分布), 10000次>=2000。
from scipy import stats as _st
SH_PRE=('600','601','603','605'); SZ_PRE=('000','001','002','003')
def prefix(c): return syms[c['i']][-6:][:3]
mid_sorted=sorted(mid,key=lambda c:(c['en'],syms[c['i']]))
is_sz=np.array([prefix(c) in SZ_PRE for c in mid_sorted])
assert is_sz.sum()==42 and (~is_sz).sum()==41 and all(prefix(c) in SH_PRE+SZ_PRE for c in mid_sorted)
print(f"PREFIX_COUNTS {dict(sorted(Counter(prefix(c) for c in mid_sorted).items()))} sz=42 sh=41")
EN=np.array([c['en'] for c in mid_sorted]); XC=np.array([min(c['x'],bnd) for c in mid_sorted])
EV=np.array([ev_ret(c) for c in mid_sorted]); FAC=1.0+EV  # 单笔净因子=1+事件净收益(整手权重已含)
def exact_median(mask):
 # 与2789 group().run逐笔等价: 按入场日序, en>free才入场, rng.choice(len(lst))抽1
 by={}
 for j in np.where(mask)[0]: by.setdefault(int(EN[j]),[]).append(int(j))
 terms=[]; ntrs=[]
 for seed in range(30):
  rng=np.random.default_rng(seed); cap=1.0; free=-1; ntr=0
  for en in sorted(by):
   if en<=free: continue
   j=by[en][int(rng.choice(len(by[en])))]; cap*=FAC[j]; free=int(XC[j]); ntr+=1
  terms.append(cap); ntrs.append(ntr)
 return float(np.median(terms)),float(np.percentile(terms,10)),float(np.percentile(terms,90)),float(np.median(ntrs))
obs={}
for name,mask,exp in [('mid_all',np.ones(83,bool),2.5830),('sh_main',~is_sz,0.9908),('sz_main',is_sz,3.2279)]:
 med,p10,p90,ntr=exact_median(mask); obs[name]=dict(med=round(med,4),p10=round(p10,4),p90=round(p90,4),ntr_med=ntr)
 print(f"OBS {name} n={int(mask.sum())} med05={med:.4f} p10={p10:.4f} p90={p90:.4f} ntr_med={ntr:.0f} ev_mean={EV[mask].mean():+.4f} ev_med={np.median(EV[mask]):+.4f} win={np.mean(EV[mask]>0):.4f}")
 assert round(med,4)==exp, f"REPLICATION FAIL {name} {med} != {exp}"
print("REPLICATION OK mid=2.5830 sh=0.9908 sz=3.2279")
OBS_MAX=obs['sz_main']['med']; OBS_DIFF=round(obs['sz_main']['med']-obs['sh_main']['med'],4)
# ---- 事件层t + Bonferroni窄族(m=2: 沪/深两层)及扩大家族敏感 ----
ev_stats={}
for name,mask in [('sh_main',~is_sz),('sz_main',is_sz),('mid_all',np.ones(83,bool))]:
 v=EV[mask]; t=float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v)))); p=float(_st.t.sf(t,len(v)-1))
 ev_stats[name]=dict(n=int(len(v)),mean=round(float(v.mean()),4),med=round(float(np.median(v)),4),
  win=round(float(np.mean(v>0)),4),sd=round(float(v.std(ddof=1)),4),t=round(t,4),p_one_sided=p)
 print(f"EV {name} n={len(v)} mean={v.mean():+.4f} sd={v.std(ddof=1):.4f} t={t:.4f} p1={p:.6g}")
welch=_st.ttest_ind(EV[is_sz],EV[~is_sz],equal_var=False,alternative='greater')
print(f"WELCH sz-sh diff={EV[is_sz].mean()-EV[~is_sz].mean():+.4f} t={float(welch.statistic):.4f} p1={float(welch.pvalue):.6g}")
bonf={}
for m in (2,11,30,50):
 bonf[str(m)]=dict(sz=min(1.0,m*ev_stats['sz_main']['p_one_sided']),
  sh=min(1.0,m*ev_stats['sh_main']['p_one_sided']),welch=min(1.0,m*float(welch.pvalue)))
 print(f"BONF m={m} sz_p={bonf[str(m)]['sz']:.6g} sh_p={bonf[str(m)]['sh']:.6g} welch_p={bonf[str(m)]['welch']:.6g}")
print("BONF_NOTE m=2窄族(沪/深两层); m=11为2786-2789四项分层层数3+3+3+2; m=30/50沿2741扩大家族量级示意; 累计已试精确数未核实")
# ---- 标签置换: 保持42/41, P=10000, 种子2811 ----
P=10000; rng=np.random.default_rng(2811)
assign_sz=np.argsort(rng.random((P,83)),axis=1)<42  # 每行恰42个True=伪深层
assert (assign_sz.sum(axis=1)==42).all()
day_groups=[]
for en in sorted(set(EN.tolist())): day_groups.append((en,np.where(EN==en)[0]))
def simulate(assign):
 cap=np.ones((P,30)); free=np.full((P,30),-1,dtype=int)
 for en,idx in day_groups:
  sub=assign[:,idx]  # P x k
  if len(idx)==1:
   j=int(idx[0]); elig=sub[:,[0]]&(en>free)
   cap=np.where(elig,cap*FAC[j],cap); free=np.where(elig,int(XC[j]),free)
  else:
   pri=np.where(sub[:,None,:],rng.random((P,30,len(idx))),np.inf)
   ch=np.argmin(pri,axis=2); elig=sub.any(axis=1)[:,None]&(en>free)
   cap=np.where(elig,cap*FAC[idx][ch],cap); free=np.where(elig,XC[idx][ch],free)
 return np.median(cap,axis=1)
perm_sz=simulate(assign_sz); perm_sh=simulate(~assign_sz)
perm_max=np.maximum(perm_sz,perm_sh); perm_diff=perm_sz-perm_sh
def summ(v,obs_v):
 return dict(mean=round(float(v.mean()),4),q50=round(float(np.quantile(v,.5)),4),
  q90=round(float(np.quantile(v,.9)),4),q95=round(float(np.quantile(v,.95)),4),
  q99=round(float(np.quantile(v,.99)),4),max=round(float(v.max()),4),
  share_ge_obs=float(np.mean(v>=obs_v)),count_ge_obs=int(np.sum(v>=obs_v)),
  p_plus1=float((1+np.sum(v>=obs_v))/(len(v)+1)))
perm=dict(P=P,seed=2811,obs_max=OBS_MAX,obs_diff=OBS_DIFF,
 max_stat=summ(perm_max,OBS_MAX),sz_stat=summ(perm_sz,OBS_MAX),
 sh_stat=summ(perm_sh,obs['sh_main']['med']),diff_stat=summ(perm_diff,OBS_DIFF))
for k in ('max_stat','sz_stat','sh_stat','diff_stat'):
 s=perm[k]; print(f"PERM {k} mean={s['mean']} q50={s['q50']} q90={s['q90']} q95={s['q95']} q99={s['q99']} max={s['max']} count_ge_obs={s['count_ge_obs']}/{P} share={s['share_ge_obs']:.6g} p_plus1={s['p_plus1']:.6g}")
# 事件均值max置换(2741同口径对照, 次要)
perm_ev_sz=assign_sz@EV/42; perm_ev_sh=(~assign_sz)@EV/41; perm_ev_max=np.maximum(perm_ev_sz,perm_ev_sh)
perm['ev_max_stat']=summ(perm_ev_max,float(EV[is_sz].mean()))
s=perm['ev_max_stat']; print(f"PERM ev_max_stat mean={s['mean']} q50={s['q50']} q95={s['q95']} q99={s['q99']} count_ge_obs={s['count_ge_obs']}/{P} share={s['share_ge_obs']:.6g} p_plus1={s['p_plus1']:.6g} obs_sz_ev_mean={EV[is_sz].mean():+.4f}")
print("formal_pass=0 (中盘本身事后选层2741置换p=0.0751未过 + 本层事后拆分; 窄族校正不恢复过线, 降级观察, 纸面only, 不报过线)")
print("DONE")
res=dict(meta=dict(task='2811 W4中盘深主板事后层多重校正',formal_pass=0,
 method='permute SH/SZ labels within mid83 keeping 42/41, P=10000 seed2811, stat=max(two layers single-slot terminal median over seeds0-29, 0.5% cost); Bonferroni narrow family m=2 plus m=11/30/50 sensitivity',
 trials='1 frozen W4 x mid83 x 2 layers; permutation 10000; no threshold scan, no split change, no layer picking; cumulative trials 未核实'),
 obs=obs,ev_stats=ev_stats,welch=dict(diff=round(float(EV[is_sz].mean()-EV[~is_sz].mean()),4),
  t=round(float(welch.statistic),4),p_one_sided=float(welch.pvalue)),bonferroni=bonf,perm=perm)
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
