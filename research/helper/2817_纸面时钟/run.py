#!/usr/bin/env python3
"""2817 W4中盘与62冷门纸面判据合并时钟 (2026-12-14, 只写本地)
任务: 两轨30笔主判预计日历时长(历史信号频率) + 早退役触发概率复核, 诊断不改阈值.
频率/分布引擎逐字复用2768 (62轨1641冻结单槽 + W4中盘2751/2742修正CAP口径),
锚: 62单槽中位2.3442 / W4中盘2.5830. 早退役阈值照抄2743, 检查时点沿2773
更严口径(每笔结算后连续查, 含31-50延长段): k>=10累计NAV@0.5%<=0.80,
k>=15最近15笔NAV@0.5%<=0.85. 冷门轨自身预注册早退役阈值本地未找到(未核实),
冷门一列为借用2743数值线的诊断, 不是冷门判据. 时钟: 泊松过程 plug-in
Gamma(30,rate) + 频率不确定性预测版(rate~Gamma(n+0.5,T) Jeffreys后验混合),
200000次模拟, 种子20261214. 不扫参/不改阈值/formal_pass=0/纸面0/30.
"""
import hashlib, os, re, warnings
warnings.filterwarnings("ignore")
from datetime import datetime, date, timedelta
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
print("SHA 3 files OK (照抄2768)")

# ---- 阈值原文核对 (2743/2773) ----
t2743=open('/home/hatch/workspace/helper2746_2750/base/2743_中盘预注册__report.md').read()
t2773=open('/home/hatch/workspace/helper2771_2775/2773_预注册补遗/report.md').read()
assert '已结算 ≥10 且累计 NAV@0.5% ≤ 0.80' in t2743 and '≥15 且最近 15 笔 NAV@0.5% ≤ 0.85' in t2743
assert '每笔结算后连续查' in t2773 and '2743-v1.1' in t2773
print("THRESH 2743早退役原文(>=10累计<=0.80 / >=15近15笔<=0.85) OK; 2773连续查v1.1 OK; 冷门自身阈值=未核实(借线诊断)")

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

# ================= W4中盘轨 (2751/2768引擎逐字, 仅CAP_NEW) =================
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t<T: liqa[t,i]=liq
for t in range(1,T):
 mm=~np.isfinite(liqa[t]); liqa[t,mm]=liqa[t-1,mm]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=RAW[:-1]*liqa[1:]
def tertile(el,cap):
 tert=np.full(N,-1,dtype=int); ok=el&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
LU=valid&(R>=0.095)
TT=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd): TT[s]=tertile(main&valid[s]&~ISST[s]&(Cf[s]>=3),CAP_NEW[s])
cand=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  i=int(i)
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand.append(dict(en=en,i=i,x=x,s=s,tert=int(TT[s,i])))
mid=[c for c in cand if c['tert']==1]
assert len(cand)==247 and len(mid)==83
print(f"FUNNELW4 cand_all={len(cand)} entrydays_all={len(set(c['en'] for c in cand))} "
 f"mid={len(mid)} mid_entrydays={len(set(c['en'] for c in mid))}")
# W4中盘单槽笔数(30seed, 同2768 w4_run计数) + 事件层净收益(同2769)
by={}
for c in mid: by.setdefault(c['en'],[]).append((c['i'],c['x']))
def w4_ntr(seed):
 rng=np.random.default_rng(seed); cur=None; free=-1; ntr=0; cap=1.0
 for t in range(a,bnd+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; cap*=(1+f*(Cf[x,i]/px-1-0.005)); free=x; cur=None; ntr+=1
  if cur is None and t>free and t in by and t<bnd:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bnd),px,f)
 if cur:
  i,en,x,px,f=cur; cap*=(1+f*(Cf[bnd,i]/px-1-0.005)); ntr+=1
 return ntr,cap
resW=[w4_ntr(k) for k in range(30)]
ntrW=[r[0] for r in resW]; termW=np.array([r[1] for r in resW])
print(f"TRACKW4 med05={np.median(termW):.4f} ntr_med={np.median(ntrW):.0f} ntr_min={min(ntrW)} ntr_max={max(ntrW)}")
assert abs(np.median(termW)-2.5830)<0.00005
evW=[]
for c in mid:
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 evW.append(f*(Cf[c['x'],c['i']]/px-1-0.005))
evW=np.array(evW)
print(f"EMPW4 event n={len(evW)} mean={evW.mean():.4f} med={np.median(evW):.4f} sd={evW.std(ddof=1):.4f} "
 f"win={np.mean(evW>0):.4f} min={evW.min():.4f} max={evW.max():.4f} (2769应为0.0191/0.0104/0.0585/0.5783)")

# ================= 合并时钟: 泊松/Gamma =================
yrs_hist=(date(2026,11,30)-date(2021,1,4)).days/365.25
td_per_yr=nd/yrs_hist
print(f"CLOCK window_years={yrs_hist:.4f} ndays={nd} td_per_year={td_per_yr:.1f} start=2026-12-15(2743入场起点, 数据挡板未计)")
rng=np.random.default_rng(20261214); NS=200000
tracks={'W4_MID':dict(cand=len(mid),cand_days=len(set(c['en'] for c in mid)),
                      settled=int(np.median(ntrW)),lag_td=1,note='2742修正CAP单槽中位61; 2743旧CAP基线62'),
        'COLD62':dict(cand=cand62_stock,cand_days=cand62_days,
                      settled=int(np.median(ntr62)),lag_td=10,note='候选股日5766/候选入场日736; 单槽中位98持10日')}
clock={}
for name,tr in tracks.items():
 rate=tr['settled']/nd  # 笔/交易日
 print(f"FREQ {name} cand={tr['cand']} cand_days={tr['cand_days']} settled_med={tr['settled']} "
  f"cand_per_yr={tr['cand']/yrs_hist:.2f} canddays_per_yr={tr['cand_days']/yrs_hist:.2f} "
  f"settled_per_yr={tr['settled']/yrs_hist:.2f} rate_per_td={rate:.5f} ({tr['note']})")
 for K in (30,50):
  t_plugin=rng.gamma(K,1.0/rate,NS)+tr['lag_td']
  lam=rng.gamma(tr['settled']+0.5,1.0/nd,NS)  # Jeffreys后验频率
  t_pred=rng.gamma(K,1.0/lam)+tr['lag_td']
  q=lambda v: np.percentile(v,[10,50,90])
  qp,qr=q(t_plugin),q(t_pred)
  med_date=date(2026,12,15)+timedelta(days=float(qp[1]/td_per_yr*365.25))
  print(f"CLOCK {name} K={K} plugin_td p10={qp[0]:.0f} med={qp[1]:.0f} p90={qp[2]:.0f} "
   f"med_years={qp[1]/td_per_yr:.2f} p10_years={qp[0]/td_per_yr:.2f} p90_years={qp[2]/td_per_yr:.2f} med_date~{med_date} "
   f"| predictive_td p10={qr[0]:.0f} med={qr[1]:.0f} p90={qr[2]:.0f} med_years={qr[1]/td_per_yr:.2f} "
   f"p10_years={qr[0]/td_per_yr:.2f} p90_years={qr[2]/td_per_yr:.2f}")
  if K==30: clock[name]=t_plugin
both=np.maximum(clock['W4_MID'],clock['COLD62'])
qb=np.percentile(both,[10,50,90])
print(f"CLOCK BOTH30 max_td p10={qb[0]:.0f} med={qb[1]:.0f} p90={qb[2]:.0f} med_years={qb[1]/td_per_yr:.2f} "
 f"p10_years={qb[0]/td_per_yr:.2f} p90_years={qb[2]/td_per_yr:.2f} "
 f"P(cold_first)={np.mean(clock['COLD62']<clock['W4_MID']):.4f} "
 f"gap_med_years={np.median(clock['W4_MID']-clock['COLD62'])/td_per_yr:.2f}")
for Y in (2,3,4):
 print(f"CLOCK P(done_by_{Y}y) W4={np.mean(clock['W4_MID']<=Y*td_per_yr):.4f} "
  f"COLD={np.mean(clock['COLD62']<=Y*td_per_yr):.4f} BOTH={np.mean(both<=Y*td_per_yr):.4f}")
# 2743旧CAP 62笔敏感性(只报中位年数)
print(f"CLOCK W4_MID K=30 settled62_sens med_years={(30/(62/nd)+1)/td_per_yr:.2f} (2743规划约2.9年)")

# ================= 早退役触发概率复核 (连续查, 2773更严口径) =================
# 解析2769 CONT early_incl作对照
o2769=open('/home/hatch/workspace/helper2766_2770/2769_纸面判据功效/output.txt').read()
ref={}
for m in re.finditer(r'(mu0|mu_half|mu_hist) CONT n=(30|50) .*?early_incl=([0-9.]+)',o2769):
 ref[(m.group(1),int(m.group(2)))]=float(m.group(3))
print(f"REF2769 CONT early_incl={ref}")
def early_sim(x,label):
 mu_hist=x.mean(); NSIM=20000
 rng2=np.random.default_rng(20261214)
 idx=rng2.integers(0,len(x),(NSIM,50))
 base=x[idx]
 for scen,mu in [('mu0',0.0),('mu_half',mu_hist/2),('mu_hist',mu_hist)]:
  path=base+(mu-mu_hist)
  fac=1+path
  cum=np.cumprod(fac,axis=1)
  last15=np.full_like(cum,np.nan)
  cs=np.cumsum(np.log(np.maximum(fac,1e-9)),axis=1)
  last15[:,14:]=np.exp(cs[:,14:]-np.hstack([np.zeros((NSIM,1)),cs[:,:-15]]))
  trig=np.zeros((NSIM,50),bool)
  trig[:,9:]|=cum[:,9:]<=0.80
  trig[:,14:]|=last15[:,14:]<=0.85
  first=np.where(trig.any(1),trig.argmax(1)+1,999)
  p30=np.mean(first<=30); p50=np.mean(first<=50); p20=np.mean(first<=20)
  medk=np.median(first[first<=50]) if (first<=50).any() else float('nan')
  extra=''
  if label=='W4_MID' and (scen,30) in ref:
   extra=f" ref2769_30={ref[(scen,30)]:.4f} ref2769_50={ref[(scen,50)]:.4f} diff30={p30-ref[(scen,30)]:+.4f}"
  print(f"EARLY {label} {scen} mu={mu:.4f} P_trig_by20={p20:.4f} P_trig_by30={p30:.4f} "
   f"P_trig_by50={p50:.4f} med_trig_k_cond50={medk:.0f}{extra}")
early_sim(evW,'W4_MID')
early_sim(pool62,'COLD62_borrowed_line')
print("NOTE 冷门借线: 2743数值线非冷门预注册判据(自身阈值未核实); iid重抽忽略聚集/占用时序; 分布可迁移性未核实")
print("formal_pass=0 paper=0/30 (诊断不改阈值; 维持!=过线; 纸面only不动真钱)")
print("DONE")
