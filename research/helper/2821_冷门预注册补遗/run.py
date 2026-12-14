#!/usr/bin/env python3
"""2821 62冷门纸面预注册补遗 (2026-12-14冻结, 只写本地, 纸面0笔)
2817示: 冷门自身早退役/维持阈值本地未找到, 借2743 W4数值线历史强度下30笔内
误触发0.5248不可移植. 本项在纸面0笔前事前写死冷门自身判据: 结构借2743
(里程碑查/维持-中间-退役/中间延长), 数值全部由62自身历史单槽成交净收益
分布(扣0.5%, 引擎复用2817/1641冻结口径, 锚2.3442)分位数推导, 不抄W4数值,
不看新收益. 校准种子与评估种子分离. formal_pass=0, 维持!=过线.
推导规则(事前写死, 非扫参挑结果):
 早退役线@k(k=10,20,40里程碑): NAV_k在历史强度(mu=历史净均)下5%分位数,
   向下取整到0.05网格 -> 历史强度下单点误触发约<=5%.
 退役线@30: NAV_30历史强度10%分位数向下取整0.05.
 维持线@30/@50: NAV在mu=0下80%分位数向上取整0.05 -> 零强度误维持约<=20%
   (单线口径; 序贯含早退役/延长另报).
 检查口径: 只在满10/20/30/(40)/50笔里程碑查, 禁止逐笔连续偷看改判
   (脚本量化连续查的触发膨胀作依据).
"""
import hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK (照抄2817)")
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True)
ISST=bs['isST'].astype(bool); RAW=bs['close_bs'].astype(float); AMTBS=bs['amt'].astype(float)
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
a,bnd=di["2021-01-04"],di["2026-11-30"]; nd=bnd-a+1
print(f"PANEL {days[0]}..{days[-1]} window {days[a]}..{days[bnd]} ndays={nd}")

# ================= 62冷门轨 (1641/2768引擎逐字, 另记录单槽成交因子) =================
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
base_elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)
elig=base_elig&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0)
def pct_within(x,el):
 Pp=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(el[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
 return Pp
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
cands62=[None]*T
for t in range(a,bnd):
 if not above[t-1]: continue
 idx=np.where(mask[t-1]&traded[t]&elig[t])[0]
 if len(idx): cands62[t]=idx
cand62_days=sum(c is not None for c in cands62)
cand62_stock=sum(len(c) for c in cands62 if c is not None)
print(f"FUNNEL62 gate_days={int(above[a:bnd].sum())}/{bnd-a} cand_entry_days={cand62_days} cand_stockdays={cand62_stock}")
def cold_run1(cands_):
 terms=[]; ntrs=[]; facs_all=[]
 for k in range(30):
  cap=1.0; hold=-1; ent=0; exd=0; pend=-1; ntr=0; facs=[]
  for t in range(a,bnd+1):
   if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==bnd):
    r=P[t,hold]/P[ent,hold]-1; cap*=(1+r-0.005); facs.append(r-0.005); hold=-1; ntr+=1
   if t<bnd and pend>=0 and traded[t,pend] and not luS[t,pend]:
    hold=pend; ent=t; exd=t+10; pend=-1
   if t<bnd and cands_[t] is not None and hold<0 and pend<0:
    cl=[int(i) for i in cands_[t]]
    rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
    rest=[j for j in cl[1:] if not luS[t,j]]
    if luS[t,i]:
     if rest: pend=rest[0]
    else: hold=i; ent=t; exd=t+10
  terms.append(cap); ntrs.append(ntr); facs_all.append(np.array(facs))
 return np.array(terms),ntrs,facs_all
term62,ntr62,facs62=cold_run1(cands62)
print(f"TRACK62 med05={np.median(term62):.4f} entries_med={np.median(ntr62):.0f} ntr_min={min(ntr62)} ntr_max={max(ntr62)}")
assert abs(np.median(term62)-2.3442)<0.00005
pool62=np.concatenate(facs62)
print(f"EMP62 pooled_single_slot n={len(pool62)} mean={pool62.mean():.4f} med={np.median(pool62):.4f} "
 f"sd={pool62.std(ddof=1):.4f} win={np.mean(pool62>0):.4f} min={pool62.min():.4f} max={pool62.max():.4f} "
 f"(30seed路径重叠池化, 近似分布)")


# ================= 62自身分布统计 =================
x=pool62; mu=float(x.mean()); sd=float(x.std(ddof=1)); win=float(np.mean(x>0))
print(f"DIST62 n_pool={len(x)} net_mean={mu:.4f} med={np.median(x):.4f} sd={sd:.4f} win={win:.4f} "
 f"q05={np.quantile(x,0.05):.4f} q95={np.quantile(x,0.95):.4f} min={x.min():.4f} max={x.max():.4f} cost=0.5% (30seed重叠池化近似)")
print(f"FREQ62 settled_med={np.median(ntr62):.0f} window_years={(bnd-a+1)/242.4:.4f} settled_per_yr={np.median(ntr62)/((bnd-a+1)/242.4):.2f} (2817时钟: 30笔中位1.83年/50笔3.03年)")
for n in (10,20,30,50):
 se=sd/np.sqrt(n); lcb=mu-1.644854*se
 print(f"SE n={n} se_mean={se:.4f} hist_mean_one_sided95_LCB={lcb:.4f} z_hist_vs0={mu/se:.3f} "
       f"P(sample_mean>0|mu=hist,normal)={0.5*(1+np.math.erf(mu/se/np.sqrt(2))) if hasattr(np,'math') else float('nan'):.4f}")
import math
for n in (10,20,30,50):
 se=sd/np.sqrt(n)
 print(f"POW1 n={n} P(mean>0|hist)={0.5*(1+math.erf(mu/se/math.sqrt(2))):.4f} P(mean>0|half)={0.5*(1+math.erf((mu/2)/se/math.sqrt(2))):.4f}")
n_req=((1.644854+0.841621)*sd/mu)**2
print(f"NREQ detect hist_mean vs0 one-sided5% power80%: n={n_req:.1f}笔; half_mean n={4*n_req:.1f}笔 (正态近似) -> 30/50笔只能作退役闸门, 不能证明强度")

# ================= 分位数校准 (种子A) =================
rng=np.random.default_rng(20261214); M=200000
idx=rng.integers(0,len(x),size=(M,50)); base=x[idx]  # 历史强度路径
def navs(mat): return np.cumprod(1+mat,axis=1)
NAVh=navs(base); NAV0=navs(base-mu); NAVhalf=navs(base-mu/2)
def floor05(v): return math.floor(v/0.05)*0.05
def ceil05(v): return math.ceil(v/0.05)*0.05
early={}
for k in (10,20,40):
 q=float(np.quantile(NAVh[:,k-1],0.05)); early[k]=round(floor05(q),2)
 print(f"CAL early@{k} NAV_hist_q05={q:.4f} -> line=floor05={early[k]:.2f}")
q=float(np.quantile(NAVh[:,29],0.10)); retire30=round(floor05(q),2)
print(f"CAL retire@30 NAV_hist_q10={q:.4f} -> line=floor05={retire30:.2f}")
maint={}
for k in (30,50):
 q=float(np.quantile(NAV0[:,k-1],0.80)); maint[k]=round(ceil05(q),2)
 print(f"CAL maintain@{k} NAV_mu0_q80={q:.4f} -> line=ceil05={maint[k]:.2f}")
# win/回撤为何不设门(只记录): 历史强度下通过率
winc=(base[:,:30]>0).sum(1)
peak=np.maximum.accumulate(np.column_stack([np.ones(M),NAVh[:,:30]]),axis=1)
dd=(np.column_stack([np.ones(M),NAVh[:,:30]])/peak-1).min(1)
print(f"NOGATE hist@30 P(win>=15/30)={np.mean(winc>=15):.4f} win_count_q10={np.quantile(winc,0.10):.1f} "
      f"P(maxDD>-0.35)={np.mean(dd>-0.35):.4f} dd_med={np.median(dd):.4f} -> 胜率/回撤只记录不设门(历史胜率{win:.4f}贴线, 设门=抛硬币误杀)")

# ================= 判据评估 (种子B, 独立) =================
rng2=np.random.default_rng(20261215)
idx2=rng2.integers(0,len(x),size=(M,50)); base2=x[idx2]
def judge(mat,label,mu_true):
 NAV=navs(mat)
 e10=NAV[:,9]<=early[10]; e20=(~e10)&(NAV[:,19]<=early[20]); early_trig=e10|e20
 alive=~early_trig
 m30=alive&(NAV[:,29]>=maint[30]); r30=alive&(NAV[:,29]<=retire30); mid=alive&~m30&~r30
 e40=mid&(NAV[:,39]<=early[40]); m50=(mid&~e40)&(NAV[:,49]>=maint[50])
 seq_m=m30|m50
 print(f"OC {label} mu={mu_true:.4f} P_early_by20={early_trig.mean():.4f} (e10={e10.mean():.4f} e20={e20.mean():.4f}) "
       f"maintain30={m30.mean():.4f} middle30={mid.mean():.4f} retire30={r30.mean():.4f} "
       f"early40_in_mid={e40.mean():.4f} seq_maintain_by50={seq_m.mean():.4f} seq_retire={1-seq_m.mean():.4f} "
       f"NAV30_med={np.median(NAV[:,29]):.4f} NAV50_med={np.median(NAV[:,49]):.4f}")
 return NAV
judge(base2-mu,"mu0",0.0); judge(base2-mu/2,"mu_half",mu/2); judge(base2,"mu_hist",mu)
# 连续偷看膨胀: 同一早退役线逐笔查(k>=10用early10线, k>=20用early20线) vs 里程碑
for mat,label in [(base2-mu,"mu0"),(base2,"mu_hist")]:
 NAV=navs(mat)
 cont=np.zeros(M,bool)
 cont|=(NAV[:,9:20]<=early[10]).any(1); cont|=(NAV[:,19:30]<=early[20]).any(1)
 mile=(NAV[:,9]<=early[10])|(NAV[:,19]<=early[20])
 print(f"PEEK {label} milestone_early_by20={mile.mean():.4f} continuous_early_by30={cont.mean():.4f} inflation={cont.mean()-mile.mean():+.4f}")
print(f"FREEZE 2821-v1 自2026-12-14冻结 纸面0笔: 里程碑查10/20/30/40/50, 禁逐笔偷看; "
 f"early10 NAV<={early[10]:.2f}, early20 NAV<={early[20]:.2f}, early40(延长段) NAV<={early[40]:.2f}; "
 f"@30 maintain NAV>={maint[30]:.2f} / retire NAV<={retire30:.2f} / 中间延长至50; @50 maintain NAV>={maint[50]:.2f} 否则退役; "
 f"NAV=累计净值@0.5%成本, 胜率/回撤/净均只记录不设门; 维持!=过线 formal_pass=0 纸面only不动真钱")
