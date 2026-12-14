#!/usr/bin/env python3
"""2748 W4中盘(2742修正CAP口径)市场状态分层诊断, 纸面only不下单.
冻结: W4信号/入场带[0.96,0.97]/单槽1万整手种子0-29/再下一日收盘卖顺延,
分档CAP_new=close_bs[s-1]*liqaShare(pubDate<s PIT)当日合格宇宙三分位(2742),
中盘83候选. 本项只加一个状态变量, 不改规则、不扫窗口/切点:
 状态值 = 主板等权日收益mret(同2742: main&finite C&V>0&~bad的Rc均值)
          在信号日s之前20个交易日[s-20, s-1]的累计 prod(1+mret)-1 (PIT, 不含s).
 切点 = 83候选状态值的全样本1/3,2/3分位(事后诊断, 非可交易阈值, 明示):
          下跌<=q1 < 震荡<=q2 < 上涨.
每态报事件层净均/中位/胜率与单槽终值中位/p10/p90(0.5%成本, 候选限制该态内再单槽).
中盘全样本另报0.25/0.5/1%三档; 五线+代码末位奇偶分半只对中盘全样本复述2742基底值
(断言逐值一致), 不对三态判五线. formal_pass=0降级观察(2736/2741事后选层),
三态结果不据以改规则/加状态过滤.
试验数: 1冻结中盘规则 x 1状态定义(20日累计+候选全样本三分位) x 3态
 x (事件+单槽@0.5%) + 全样本3成本/五线/奇偶复述; 累计已试精确数未核实.
"""
import hashlib, json, os
from collections import Counter
from datetime import datetime
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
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
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
# ---- PIT liqaShare + 修正CAP (同2742) ----
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); pub_ord=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days]); n_fin=0
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq; pub_ord[t,i]=po; n_fin+=1
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]; pub_ord[t,m]=pub_ord[t-1,m]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin}")
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
LU=valid&(R>=0.095)
cand_base=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand_base.append((en,int(i),x))
print(f"W4 funnel cand={len(cand_base)} entrydays={len(set(c[0] for c in cand_base))} (2742应为247/186)")
assert len(cand_base)==247
# ---- 修正口径分档 (同2742) ----
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts,int(ok.sum())
TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts,ncap=tertile(elig,CAP_NEW[s]); TERT[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median yi new small_max={np.median(cs):.2f} large_min={np.median(cl):.2f} (2742应为36.46/99.15)")
cand=[]  # 中盘: (en,i,x,state_val)
for en,i,x in cand_base:
 s=en-1
 if int(TERT[s,i])!=1: continue
 assert s>=20
 sval=float(np.prod(1+mret[s-20:s])-1)  # [s-20, s-1] 共20日, PIT不含信号日s
 cand.append((en,i,x,sval))
cnt=Counter(int(TERT[en-1,i]) for en,i,x in cand_base)
print(f"funnel cand=247 tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} (2742应为111/83/47/6)")
assert (cnt[0],cnt[1],cnt[2],cnt[-1])==(111,83,47,6) and len(cand)==83
svals=np.array([c[3] for c in cand])
q1,q2=np.quantile(svals,[1/3,2/3])
def state_of(v): return 0 if v<=q1 else (1 if v<=q2 else 2)
NAMES=['down','flat','up']; CN={'down':'下跌','flat':'震荡','up':'上涨'}
cand=[(en,i,x,v,state_of(v)) for en,i,x,v in cand]
sc=Counter(c[4] for c in cand)
print(f"STATE def=EW20d_cum_[s-20,s-1] cuts_fullsample83 q1={q1:.4f} q2={q2:.4f} "
 f"val min={svals.min():.4f} med={np.median(svals):.4f} max={svals.max():.4f} "
 f"counts down={sc[0]} flat={sc[1]} up={sc[2]} (切点事后诊断,非可交易阈值)")
# ---- 单槽模拟 (同2742) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def by_of(sel):
 by={}
 for en,i,x,v,st in cand:
  if sel is not None and not sel(en,i,x,v,st): continue
  by.setdefault(en,[]).append((i,x))
 return by
def run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries
def stats(by,cost=0.005):
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in range(30):
  eq,facs,_=run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
  p90=round(float(np.percentile(terms,90)),4),
  dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
  ntr_med=float(np.median(ntr)),_eqs=eqs,_facs=allfac)
def ev_stats(sel,cost=0.005):
 ev=[]
 for en,i,x,v,st in cand:
  if sel is not None and not sel(en,i,x,v,st): continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  ev.append(f*(Cf[min(x,bnd),i]/px-1-cost))
 ev=np.array(ev)
 return dict(ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4),ev_med=round(float(np.median(ev)),4),
  ev_win=round(float(np.mean(ev>0)),4))
# ---- 三态 (0.5%) ----
res=dict(meta=dict(task='2748 W4中盘状态分层',formal_pass=0,
 state_def='EW20d cum prod(1+mret[s-20:s])-1, mret=mainboard EW daily ret (2742 def), PIT excl signal day s',
 cuts='full-sample(83 cand) tertiles, ex-post diagnostic only, not tradable thresholds, no scan',
 trials='1 frozen mid rule x 1 state def x 3 states x (event+single-slot@0.5%) + full 3 costs/lines/split restated; cumulative 未核实'),
 state_cuts=dict(q1=round(float(q1),4),q2=round(float(q2),4),
  val_min=round(float(svals.min()),4),val_med=round(float(np.median(svals)),4),val_max=round(float(svals.max()),4)),
 states={})
for st in range(3):
 sel=lambda en,i,x,v,s_,st=st: s_==st
 by=by_of(sel); stt=stats(by,0.005); ev=ev_stats(sel)
 sub=[c for c in cand if c[4]==st]; sv=np.array([c[3] for c in sub])
 rec=dict(cand=len(sub),entrydays=len(by),state_val_min=round(float(sv.min()),4),
  state_val_med=round(float(np.median(sv)),4),state_val_max=round(float(sv.max()),4),
  **ev,ntr_med=stt['ntr_med'],med05=stt['med'],p10=stt['p10'],p90=stt['p90'],dd=stt['dd'])
 res['states'][NAMES[st]]=rec
 print(f"STATE {NAMES[st]} cand={rec['cand']} entrydays={rec['entrydays']} "
  f"sval[{rec['state_val_min']},{rec['state_val_med']},{rec['state_val_max']}] "
  f"ev_n={ev['ev_n']} ev_mean={ev['ev_mean']} ev_med={ev['ev_med']} win={ev['ev_win']} "
  f"ntr_med={stt['ntr_med']:.0f} med05={stt['med']} p10={stt['p10']} p90={stt['p90']} dd={stt['dd']}")
# ---- 中盘全样本: 三成本 + 五线/奇偶复述2742 ----
def slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 return seg,yrs
def weekly_t(eqs):
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(wk_idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def random_ctrl(entries,parity=None):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  pool=np.array([i for i in pool if int(TERT[s,i])==1])
  if parity is not None: pool=np.array([i for i in pool if int(syms[i][-1])%2==parity])
  pools[en]=pool
 rng=np.random.default_rng(1000); terms=[]
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=pools[en]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return round(float(np.median(terms)),4)
def boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4)
def group(parity=None):
 sel=None if parity is None else (lambda en,i,x,v,st: int(syms[i][-1])%2==parity)
 by=by_of(sel); candn=sum(len(v) for v in by.values())
 costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
 _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,parity); bp=boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp>1))
 return dict(cand=candn,entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,**ev_stats(sel),
  lines=lines,lines_pass=int(sum(lines.values())))
full=group(); full['odd']=group(1); full['even']=group(0); res['mid_full']=full
for tag,g in [('mid_full',full),('mid_odd',full['odd']),('mid_even',full['even'])]:
 bb=g['costs']['0.005']
 print(f"{tag} cand={g['cand']} entrydays={g['entrydays']} ntr_med={bb['ntr_med']:.0f} "
  f"med025={g['costs']['0.0025']['med']} med05={bb['med']} med10={g['costs']['0.01']['med']} "
  f"p10={bb['p10']} p90={bb['p90']} dd={bb['dd']} seg={g['seg']} yearly={g['yearly']} "
  f"weeks={g['weeks']} wk_t_vsEW={g['weekly_t_vsEW']} wk_t_vs0={g['weekly_t_vs0']} EW={g['EW']} "
  f"rand={g['rand_ctrl']} incr={g['rand_incr']} boot_p10={g['boot_p10']} "
  f"ev_n={g['ev_n']} ev_mean={g['ev_mean']} ev_med={g['ev_med']} win={g['ev_win']} lines={g['lines_pass']}/5 {g['lines']}")
# 断言与2742基底逐值一致
assert full['cand']==83 and full['costs']['0.005']['med']==2.583 and full['lines_pass']==5
assert full['odd']['cand']==35 and full['odd']['costs']['0.005']['med']==1.6708 and full['odd']['lines_pass']==5
assert full['even']['cand']==48 and full['even']['costs']['0.005']['med']==1.8675 and full['even']['lines_pass']==5
print("ASSERT mid_full/odd/even match 2742 base values OK; formal_pass=0 (downgraded observation, paper only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
