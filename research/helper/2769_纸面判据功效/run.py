#!/usr/bin/env python3
"""2769 W4中盘纸面判据功效分析: 只判2743预注册判据的分辨力, 不改阈值、不看新收益.

经验分布: 2742修正口径中盘83事件净收益(0.5%成本, 引擎复用2751, 先复现
单槽中位2.5830). 2743阈值取自本地 helper2746_2750/base/2743_中盘预注册__report.md
(维持@30/退役@30/中间区延长@50/维持@50/早退役, 逐字照抄, 见judge()).
口径错位明示: 2743纸面队列冻结的是2734旧CAP口径, 本项经验分布是2742修正
CAP口径83笔; 分布可迁移性未核实, 功效数字只对"该经验分布形状"成立.
模拟: 有放回重抽(x=净收益@0.5%, f=整手仓位比例)配对, 位置平移使真实净均
mu in {0, 历史净均/2, 历史净均}, 形状/sd/偏度保持经验值; NAV@1%净=x-f*0.005,
NAV@0.25%净=x+f*0.0025. 每情景20000条100笔路径(三情景共用同一组重抽下标,
共同随机数), 种子20261214固定. 判读点30(预注册主判)/50(延长终判)/
100(非预注册, 沿用@50线作通用对照, 不构成新判据); 另给30->50序贯全程
(维持@30即维持, 退役@30/早退役即退役, 中间区延至50终判)概率.
误维持率=P(维持|mu=0), 功效=P(维持|mu=历史净均)(及一半情景). 早退役检查时点
2743原文有歧义(阈值表'>=10/>=15' vs 防偷看'10/20笔只查'), 主口径=里程碑
k=10,20查, 敏感性=每笔连续查, 两口径并列输出, 不替预注册方裁定.
试验数: 1套冻结判据 x 3情景 x 3判读点(同路径嵌套) x 20000条; 不扫阈值、
不换分半、不挑情景; 累计已试精确数未核实. formal_pass恒0, 纸面only.
"""
import hashlib, os
from datetime import datetime
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK (照抄2751)")
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N}")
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
LU=valid&(R>=0.095)
TT=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd):
 TT[s]=tertile(main&valid[s]&~isST[s]&(Cf[s]>=3),CAP_NEW[s])
cand=[]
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
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TT[s,i])))
print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2742应为247/186)")
assert len(cand)==247
mid=[c for c in cand if c['tert_new']==1]
print(f"MID n={len(mid)} entrydays={len(set(c['en'] for c in mid))} (2742应为83/70)")
assert len(mid)==83
# ---- 单槽中位复现(同2751 group.run, 种子0-29, 0.5%成本) ----
by={}
for c in mid: by.setdefault(c['en'],[]).append((c['i'],c['x']))
def slot_term(seed,cost=0.005):
 rng=np.random.default_rng(seed); cap=1.0; cur=None; free=-1; ntr=0
 for t in range(a,bnd+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; cap*=(1+f*(Cf[x,i]/px-1-cost)); ntr+=1; free=x; cur=None
  if cur is None and t>free and t in by and t<bnd:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bnd),px,f)
 if cur:
  i,en,x,px,f=cur; cap*=(1+f*(Cf[bnd,i]/px-1-cost)); ntr+=1
 return cap,ntr
terms=np.array([slot_term(s)[0] for s in range(30)])
ntr=np.array([slot_term(s)[1] for s in range(30)])
med=float(np.median(terms))
print(f"REPL mid_all single-slot med05={med:.4f} p10={np.percentile(terms,10):.4f} "
      f"p90={np.percentile(terms,90):.4f} ntr_med={np.median(ntr):.0f} (2751应为2.5830/2.2528/2.9436/61)")
assert round(med,4)==2.5830
# ---- 经验分布: 83事件净收益@0.5% 与整手比例 f 配对 ----
xs=[]; fs=[]
for c in mid:
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 xs.append(f*(Cf[min(c['x'],bnd),c['i']]/px-1-0.005)); fs.append(f)
x=np.array(xs); f=np.array(fs); m=float(x.mean())
print(f"EMP n=83 ev_mean={m:.4f} ev_med={np.median(x):.4f} sd={x.std(ddof=1):.4f} "
      f"win={np.mean(x>0):.4f} min={x.min():.4f} max={x.max():.4f} "
      f"q10={np.quantile(x,.1):.4f} q90={np.quantile(x,.9):.4f} f_med={np.median(f):.4f} f_min={f.min():.4f}")
assert round(m,4)==0.0191 and round(float(np.mean(x>0)),4)==0.5783
# ---- 模拟: 20000条x100笔, 三情景共用重抽下标, 位置平移 ----
NSIM=20000; SEED=20261214
rng=np.random.default_rng(SEED)
idx=rng.integers(0,83,size=(NSIM,100))
xb=x[idx]; fb=f[idx]
def judge(net,fb,n,nav_line,nav1_line,early_mode='milestone'):
 """2743判据照抄. net:(NSIM,>=n)净收益@0.5%; 返回各区布尔与分量."""
 z=net[:,:n]; nav_path=np.cumprod(1+z,axis=1); nav=nav_path[:,-1]
 nav1=np.prod(1+z-fb[:,:n]*0.005,axis=1)
 nav025=np.prod(1+z+fb[:,:n]*0.0025,axis=1)
 mean=z.mean(axis=1); win=np.mean(z>0,axis=1)
 peak=np.maximum.accumulate(np.concatenate([np.ones((len(z),1)),nav_path],axis=1),axis=1)[:,1:]
 dd=np.min(nav_path/peak-1,axis=1)
 # 早退役检查时点2743原文有歧义: 阈值表写">=10/>=15", 防偷看写"10/20笔只查
 # 早退役安全线, 里程碑(10/20/30/50)外不看累计收益". 主口径=milestone
 # (仅k=10,20查; 延长段31-50无新检查点), 敏感性=continuous(每笔都查).
 early=np.zeros(len(z),bool)
 if early_mode=='milestone':
  for k in (10,20):
   if k<=n: early|=nav_path[:,k-1]<=0.80
   if 15<=k<=n: early|=nav_path[:,k-1]/(nav_path[:,k-16] if k>15 else 1.0)<=0.85
 else:
  if n>=10: early|=np.any(nav_path[:,9:]<=0.80,axis=1)
  if n>=15:
   rec=nav_path[:,14:]/np.concatenate([np.ones((len(z),1)),nav_path[:,:-15]],axis=1)[:, :n-14]
   early|=np.any(rec<=0.85,axis=1)
 comp=dict(nav=nav>=nav_line,mean=mean>0.003,win=win>=0.50,dd=dd>-0.35,nav1=nav1>nav1_line)
 maint=np.logical_and.reduce(list(comp.values()))&~early
 if n==30:
  retire=((nav<=0.90)|(mean<=-0.005)|((nav<=1.00)&(win<0.45)))|early
  middle=~maint&~retire
 else:  # 50终判未达维持即退役; 100沿用@50线通用对照
  retire=~maint; middle=np.zeros(len(z),bool)
 return dict(maint=maint,retire=retire,middle=middle,early=early,comp=comp,
             nav=nav,nav1=nav1,nav025=nav025,mean=mean,win=win,dd=dd)
print(f"SIM nsim={NSIM} seed={SEED} scenarios mu=0/{m/2:.4f}(半)/{m:.4f}(历史净均) "
      f"mc_se_max={np.sqrt(.25/NSIM):.4f}")
res={}
for tag,mu in [('mu0',0.0),('mu_half',m/2),('mu_hist',m)]:
 net=xb-(m-mu)
 res[tag]={}
 for n,nav_line,nav1_line in [(30,1.10,1.00),(50,1.20,1.05),(100,1.20,1.05)]:
  r=judge(net,fb,n,nav_line,nav1_line); res[tag][n]=r
  print(f"{tag} mu={mu:.4f} n={n} maint={r['maint'].mean():.4f} middle={r['middle'].mean():.4f} "
        f"retire={r['retire'].mean():.4f} early_incl={r['early'].mean():.4f} "
        f"netmean q10={np.quantile(r['mean'],.1):.4f} med={np.median(r['mean']):.4f} q90={np.quantile(r['mean'],.9):.4f} "
        f"P(mean>0.003)={np.mean(r['mean']>0.003):.4f} P(mean<=-0.005)={np.mean(r['mean']<=-0.005):.4f} "
        f"NAV med={np.median(r['nav']):.4f} p10={np.quantile(r['nav'],.1):.4f} p90={np.quantile(r['nav'],.9):.4f} "
        f"NAV025med={np.median(r['nav025']):.4f} NAV1med={np.median(r['nav1']):.4f} "
        f"win_med={np.median(r['win']):.4f} dd_med={np.median(r['dd']):.4f}")
 # 30->50序贯全程(预注册真实流程)
 r30,r50=res[tag][30],res[tag][50]
 seq_maint=r30['maint']|(r30['middle']&r50['maint'])
 seq_retire=~seq_maint
 print(f"{tag} SEQ30to50 maint={seq_maint.mean():.4f} retire={seq_retire.mean():.4f} "
       f"(maint@30={r30['maint'].mean():.4f} + middle@30&maint@50={np.mean(r30['middle']&r50['maint']):.4f}; "
       f"middle@30中@50维持率={np.mean(r50['maint'][r30['middle']]) if r30['middle'].any() else float('nan'):.4f})")
 res[tag]['seq_maint']=float(seq_maint.mean())
 # 敏感性: 早退役连续检查(每笔查)下同判据三区/序贯
 rc={n:judge(net,fb,n,1.10 if n==30 else 1.20,1.00 if n==30 else 1.05,'continuous')
     for n in (30,50,100)}
 seq_c=rc[30]['maint']|(rc[30]['middle']&rc[50]['maint'])
 for n in (30,50,100):
  print(f"{tag} CONT n={n} maint={rc[n]['maint'].mean():.4f} middle={rc[n]['middle'].mean():.4f} "
        f"retire={rc[n]['retire'].mean():.4f} early_incl={rc[n]['early'].mean():.4f}")
 print(f"{tag} CONT SEQ30to50 maint={seq_c.mean():.4f} retire={1-seq_c.mean():.4f}")
 # @30维持五分量各自通过率(哪条线在绑)
 c=res[tag][30]['comp']
 print(f"{tag} COMP30 pass nav>={1.10}:{c['nav'].mean():.4f} mean>0.003:{c['mean'].mean():.4f} "
       f"win>=0.50:{c['win'].mean():.4f} dd>-0.35:{c['dd'].mean():.4f} nav1>1.00:{c['nav1'].mean():.4f} "
       f"all5={np.logical_and.reduce(list(c.values())).mean():.4f}")
print(f"SUMMARY false_maint@30={res['mu0'][30]['maint'].mean():.4f} seq={res['mu0']['seq_maint']:.4f} "
      f"power_hist@30={res['mu_hist'][30]['maint'].mean():.4f} seq={res['mu_hist']['seq_maint']:.4f} "
      f"power_half@30={res['mu_half'][30]['maint'].mean():.4f} seq={res['mu_half']['seq_maint']:.4f} "
      f"false_retire_hist@30={res['mu_hist'][30]['retire'].mean():.4f}")
print("formal_pass=0 (只判判据分辨力; 不改阈值不看新收益, 维持!=过线, 纸面only)")
print("DONE")
