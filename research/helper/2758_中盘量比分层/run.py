#!/usr/bin/env python3
"""2758 W4中盘信号日量比分层诊断 (EC节自续写), 纸面only不下单.
基座: base_2742_run.py (2742修正口径). 冻结W4不改: h=1(信号s=en-1涨停>=9.5%、
s-1未涨停、rp60<=0.5、主板&valid&~isST&Cf>=3, 入场en开盘/ Cf[s] in [0.96,0.97],
卖en+1收盘, 跌停/缺失顺延), 中盘=2742口径 CAP_new=close_bs[s-1]*liqaShare[s]
(liqaShare pubDate<s PIT) 在合格宇宙三分位中档; 单槽1万整手种子0-29;
五线 L1中位>1.44,L2两段>1,L3 p10>1,L4同档随机增量>0.2,L5重抽p10>1;
奇偶=代码末位; 成本0.25/0.5/1%, 0.5%主判.
本项新增诊断(事后分层, 不改冻结规则): 中盘候选按量比 VR=V[s]/mean(V[s-20:s])
(信号日量/前20日均量, 只用信号日及以前数据) 在中盘候选内取1/3,2/3分位切三档
(切点为全样本候选分位, 事后诊断性质, 非可交易规则). 每档: 事件层净收益(0.5%)+
单槽终值+五线+奇偶分半; 随机对照池=同信号日中盘合格宇宙且VR落同档(奇偶分半时再加奇偶过滤).
试验数: 1冻结规则 x (中盘合并+量比3档) x 3成本 + 每组奇偶分半 + bootstrap + 滚动窗口描述;
不扫阈值、不换分半、不调参数. 累计已试精确数未核实.
门槛: 五线全过也须奇偶两半各5/5才可称过线候选; 本项事后诊断默认 formal_pass=0 降级观察只写文件.
数据只读 ~/workspace/18w-work/ 三文件, SHA断言同2742.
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
# ---- 量比 VR[s]=V[s]/mean(V[s-20:s]) 只用信号日及以前 ----
Vc=np.where(np.isfinite(V)&(V>0),V,np.nan)
prior20=pd.DataFrame(Vc).rolling(20,min_periods=20).mean().shift(1).values
with np.errstate(invalid='ignore',divide='ignore'):
 VR=np.where(np.isfinite(Vc)&np.isfinite(prior20)&(prior20>0),Vc/prior20,np.nan)
# ---- PIT liqaShare / CAP_NEW (同2742) ----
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
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} "
 f"cap_new_valid={np.isfinite(CAP_NEW).mean():.4f} VR_valid={np.isfinite(VR).mean():.4f}")
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts,int(ok.sum())
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
LU=valid&(R>=0.095)
# ---- 冻结W4候选 (同2742) ----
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
# ---- 2742中盘分档 ----
TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts,ncap=tertile(elig,CAP_NEW[s]); TERT[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median yi new small_max={np.median(cs):.2f} large_min={np.median(cl):.2f}")
mid=[]
for en,i,x in cand_base:
 s=en-1
 if int(TERT[s,i])!=1: continue
 mid.append(dict(en=en,i=i,x=x,vr=float(VR[s,i]) if np.isfinite(VR[s,i]) else None,
  cap_yi=float(CAP_NEW[s,i]/1e8) if np.isfinite(CAP_NEW[s,i]) else None))
cnt_all=Counter(int(TERT[en-1,i]) for en,i,x in cand_base)
print(f"TERT funnel small={cnt_all[0]} mid={cnt_all[1]} large={cnt_all[2]} unclassified={cnt_all[-1]}")
assert len(mid)==83, f"mid={len(mid)} != 83 (2742修正口径)"
vrs=np.array([c['vr'] for c in mid if c['vr'] is not None])
print(f"MID cand={len(mid)} vr_valid={len(vrs)} vr_missing={len(mid)-len(vrs)} "
 f"vr_p10={np.percentile(vrs,10):.4f} vr_med={np.median(vrs):.4f} vr_p90={np.percentile(vrs,90):.4f} "
 f"vr_min={vrs.min():.4f} vr_max={vrs.max():.4f}")
q1,q2=np.quantile(vrs,[1/3,2/3])
for c in mid:
 c['vtert']=(-1 if c['vr'] is None else 0 if c['vr']<=q1 else 1 if c['vr']<=q2 else 2)
vcnt=Counter(c['vtert'] for c in mid)
print(f"VR cuts q1={q1:.4f} q2={q2:.4f} counts low={vcnt[0]} mid={vcnt[1]} high={vcnt[2]} unclassified={vcnt[-1]}")
for vt,name in [(0,'low'),(1,'mid'),(2,'high')]:
 sub=[c for c in mid if c['vtert']==vt]; vv=np.array([c['vr'] for c in sub])
 print(f"VR {name} n={len(sub)} entrydays={len(set(c['en'] for c in sub))} vr_range=[{vv.min():.4f},{vv.max():.4f}] "
  f"vr_med={np.median(vv):.4f} cap_med_yi={np.median([c['cap_yi'] for c in sub]):.2f} "
  f"years={dict(sorted(Counter(days[c['en']][:4] for c in sub).items()))}")
# ---- 单槽/五线 (同2742, 分组=量比档) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def vr_tert_of(s,i):
 v=VR[s,i]
 if not np.isfinite(v): return -1
 return 0 if v<=q1 else 1 if v<=q2 else 2
def by_(vtert=None,parity=None):
 by={}
 for c in mid:
  if vtert is not None and c['vtert']!=vtert: continue
  if parity is not None and int(syms[c['i']][-1])%2!=parity: continue
  by.setdefault(c['en'],[]).append((c['i'],c['x']))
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
  ntr_med=float(np.median(ntr)),ge2=int((terms>=2).sum()),_eqs=eqs,_facs=allfac)
def slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 roll={}
 for name,(s,e) in dict(r21_22=("2021-01-04","2022-12-30"),r22_23=("2022-01-04","2023-12-29"),
   r23_24=("2023-01-03","2024-12-31"),r24_25=("2024-01-02","2025-12-31"),
   r25_26=("2025-01-02","2026-11-30")).items():
  if s not in di or e not in di: roll[name]=None; continue
  aa,bb=di[s],di[e]; roll[name]=round(float(np.median([run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 return seg,yrs,roll
def weekly_t(eqs):
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(wk_idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def random_ctrl(entries,vtert=None,parity=None):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0)&(TERT[s]==1))[0]
  if vtert is not None: pool=np.array([i for i in pool if vr_tert_of(s,i)==vtert])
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
 return round(float(np.median(terms)),4), {int(k):int(len(v)) for k,v in pools.items()}
def boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 if not out: return None,None
 allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4),round(float(np.percentile(allv,50)),4)
def group(vtert=None,parity=None):
 by=by_(vtert,parity); cand=sum(len(v) for v in by.values())
 costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs,roll=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
 _,_,entries=run(by,0.005,0); rc,pools=random_ctrl(entries,vtert,parity); bp,bm=boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 ev_by_cost={}
 for cst in (0.0025,0.005,0.01):
  ev=[]
  for c in mid:
   if vtert is not None and c['vtert']!=vtert: continue
   if parity is not None and int(syms[c['i']][-1])%2!=parity: continue
   px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   ev.append(f*(Cf[min(c['x'],bnd),c['i']]/px-1-cst))
  ev=np.array(ev)
  ev_by_cost[str(cst)]=dict(n=int(len(ev)),
   mean=round(float(ev.mean()),4) if len(ev) else None,
   med=round(float(np.median(ev)),4) if len(ev) else None,
   win=round(float(np.mean(ev>0)),4) if len(ev) else None)
 ev=ev_by_cost['0.005']
 return dict(cand=cand,entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,rolling2y=roll,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),rand_pool_med=float(np.median(list(pools.values()))) if pools else None,
  boot_p10=bp,boot_med=bm,ev_by_cost=ev_by_cost,
  ev_n=ev['n'],ev_mean=ev['mean'],ev_med=ev['med'],ev_win=ev['win'],
  lines=lines,lines_pass=int(sum(lines.values())))
res=dict(meta=dict(task='2758 W4中盘信号日量比分层诊断',formal_pass=0,
 note='事后诊断分层, 默认formal_pass=0降级观察只写文件; 五线全过也须奇偶两半各5/5才可称过线候选',
 vr='VR=V[s]/mean(V[s-20:s]), s=en-1信号日, 只用信号日及以前; 三分位切点为中盘83笔候选内1/3,2/3分位(全样本事后切点)',
 mid_cap='2742修正口径 CAP_new=close_bs[s-1]*liqaShare[s] PIT, 合格宇宙三分位中档',
 trials='1 frozen W4 x (mid pooled + 3 VR tertiles) x 3 costs + odd/even split per group + bootstrap + rolling2y descriptive; no threshold scan, no re-split; cumulative trials 未核实'),
 funnel=dict(w4_cand=len(cand_base),tert_counts=dict(small=int(cnt_all[0]),mid=int(cnt_all[1]),
  large=int(cnt_all[2]),unclassified=int(cnt_all[-1])),
  mid_cand=len(mid),vr_valid=int(len(vrs)),vr_missing=int(len(mid)-len(vrs)),
  vr_cuts=dict(q1=round(float(q1),4),q2=round(float(q2),4)),
  vr_counts=dict(low=int(vcnt[0]),mid=int(vcnt[1]),high=int(vcnt[2]),unclassified=int(vcnt[-1])),
  vr_dist=dict(p10=round(float(np.percentile(vrs,10)),4),med=round(float(np.median(vrs)),4),
   p90=round(float(np.percentile(vrs,90)),4),min=round(float(vrs.min()),4),max=round(float(vrs.max()),4))),
 groups={})
for g,vt in dict(pooled_mid=None,vr_low=0,vr_mid=1,vr_high=2).items():
 grp=group(vt); grp['odd']=group(vt,1); grp['even']=group(vt,0)
 if vt is not None:
  sub=[c for c in mid if c['vtert']==vt]; vv=np.array([c['vr'] for c in sub])
  grp['vr_range']=[round(float(vv.min()),4),round(float(vv.max()),4)]
  grp['vr_med']=round(float(np.median(vv)),4)
  grp['cap_med_yi']=round(float(np.median([c['cap_yi'] for c in sub])),2)
  grp['years']=dict(sorted(Counter(days[c['en']][:4] for c in sub).items()))
 res['groups'][g]=grp; b=grp['costs']['0.005']
 print(f"{g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} "
  f"med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} ge2={b['ge2']}/30 "
  f"seg={grp['seg']} yearly={grp['yearly']} rolling2y={grp['rolling2y']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} "
  f"EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} rand_pool_med={grp['rand_pool_med']} boot_p10={grp['boot_p10']} boot_med={grp['boot_med']} "
  f"ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} win={grp['ev_win']} ev_by_cost={grp['ev_by_cost']} lines={grp['lines_pass']}/5 {grp['lines']}")
 for pn in ('odd','even'):
  h=grp[pn]; hb=h['costs']['0.005']
  print(f"{g} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} "
   f"med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} seg={h['seg']} yearly={h['yearly']} rolling2y={h['rolling2y']} "
   f"rand={h['rand_ctrl']} incr={h['rand_incr']} boot_p10={h['boot_p10']} ev_n={h['ev_n']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} "
   f"lines={h['lines_pass']}/5 {h['lines']}")
print("formal_pass=0 (事后诊断分层默认降级观察; 即使某档5/5且奇偶各5/5也不报过线候选)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
