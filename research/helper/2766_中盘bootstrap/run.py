#!/usr/bin/env python3
"""2766 W4中盘候选级bootstrap置信区间: 2742修正口径中盘83候选(70入场日)
按入场日聚类bootstrap(同日多信号整日重抽)给事件净均(0.5%成本)与单槽终值
中位的95% percentile CI, 并报朴素逐笔bootstrap对照看聚类影响.
冻结W4/2742中盘83/五线/奇偶分半/单槽种子0-29口径不变, 先复现中盘中位
2.5830再做本项, 复现不上assert停下. 诊断不改冻结规则, formal_pass=0降级
观察(中盘事后选层, 2736/2741纪律), 不扫阈值不换分半不挑层救活, 纸面only.
Bootstrap设计(写死): B=10000, 种子20261214.
- 事件净均聚类版: 每复本有放回重抽70个入场日, 取所抽日全部候选信号,
  净均=所抽信号ev_ret(0.5%)均值(复本样本量可变); 朴素版: 有放回重抽83笔.
- 单槽终值聚类版: 每复本有放回重抽K个入场日(K=单槽实际笔数中位, 种子0-29),
  每所抽日按单槽规则在当日候选中等概率抽1笔, 终值=prod(1+ev_ret);
  朴素版: 有放回重抽K笔候选连乘. 此为近似: 忽略重抽后日历重叠/占用
  跳过与终值中位本身的种子随机性, CI覆盖率未核实, 只作诊断.
- CI=复本分布2.5/97.5百分位; 同时报复本中位/SE/宽度/<=0或<=1占比.
试验数: 1冻结规则x中盘83x(全集复现+奇偶分半)x3成本 + 2 estimand x
(聚类+朴素)bootstrap B=10000; 不扫阈值; 累计已试精确数未核实.
"""

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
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
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TERT['new'][s,i]),
   amt_s=float(amt[s,i]),vol_s=float(V[s,i])))

print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2742应为247/186)")
assert len(cand)==247
mid=[c for c in cand if c['tert_new']==1]
print(f"MID n={len(mid)} entrydays={len(set(c['en'] for c in mid))} (2742应为83/70)")
assert len(mid)==83
def ev_ret(c,cost=0.005):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(c['x'],bnd),c['i']]/px-1-cost)
# ---- 单槽模拟/五线 (同2742/2750) ---- (同2742, 候选子集参数化) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
TERT_NEW=TERT['new']
def group(cs,terts=None,parity=None):
 by={}
 for c in cs:
  if parity is not None and int(syms[c['i']][-1])%2!=parity: continue
  by.setdefault(c['en'],[]).append((c['i'],c['x']))
 def run(cost,seed,aa=None,bb=None):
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
 def stats(cost):
  terms=[];eqs=[];ntr=[];allfac=[]
  for s in range(30):
   eq,facs,_=run(cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
  terms=np.array(terms)
  return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
   p90=round(float(np.percentile(terms,90)),4),
   dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
   ntr_med=float(np.median(ntr)),_eqs=eqs,_facs=allfac)
 costs={str(c):stats(c) for c in (0.0025,0.005,0.01)}; base=costs['0.005']
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([run(0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([run(0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 ts=[];ts0=[]
 for eq in base['_eqs']:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 _,_,entries=run(0.005,0)
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  if terts is not None: pool=np.array([i for i in pool if TERT_NEW[s,i] in terts])
  if parity is not None: pool=np.array([i for i in pool if int(syms[i][-1])%2==parity])
  pools[en]=pool
 rng=np.random.default_rng(1000); rterms=[]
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
  rterms.append(cap)
 rc=round(float(np.median(rterms)),4)
 rng=np.random.default_rng(20261211); bout=[]
 for facs in base['_facs']:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); bout.append(np.prod(f[idx],axis=1))
 bp=round(float(np.percentile(np.concatenate(bout),10)),4) if bout else None
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 ev=np.array([ev_ret(c) for c in cs if parity is None or int(syms[c['i']][-1])%2==parity])
 return dict(cand=int(sum(len(v) for v in by.values())),entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,weeks=len(wk_idx),weekly_t_vsEW=round(float(np.median(ts)),3),
  weekly_t_vs0=round(float(np.median(ts0)),3),EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
  ev_med=round(float(np.median(ev)),4) if len(ev) else None,
  ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
  lines=lines,lines_pass=int(sum(lines.values())))
def show(tag,g):
 bb=g['costs']['0.005']
 print(f"{tag} cand={g['cand']} entrydays={g['entrydays']} ntr_med={bb['ntr_med']:.0f} "
  f"med025={g['costs']['0.0025']['med']} med05={bb['med']} med10={g['costs']['0.01']['med']} p10={bb['p10']} p90={bb['p90']} dd={bb['dd']} "
  f"seg={g['seg']} yearly={g['yearly']} weeks={g['weeks']} wk_t_vsEW={g['weekly_t_vsEW']} wk_t_vs0={g['weekly_t_vs0']} "
  f"EW={g['EW']} rand={g['rand_ctrl']} incr={g['rand_incr']} boot_p10={g['boot_p10']} "
  f"ev_n={g['ev_n']} ev_mean={g['ev_mean']} ev_med={g['ev_med']} win={g['ev_win']} lines={g['lines_pass']}/5 {g['lines']}")


res=dict(meta=dict(task='2766 W4中盘候选级bootstrap置信区间',formal_pass=0,
 boot_design='B=10000 seed=20261214; event cluster=resample 70 entry days take all signals; event naive=resample 83 trades; terminal cluster=resample K entry days (K=median single-slot trades) pick 1 candidate/day product; terminal naive=resample K candidates product; CI=percentile 2.5/97.5; approx ignoring calendar overlap/occupancy and seed-median randomness, coverage 未核实',
 trials='1 frozen W4 x mid83 x (full replication + odd/even split) x 3 costs + 2 estimands x (cluster+naive) bootstrap B=10000; no scan; cumulative trials 未核实'))
g=group(mid,(1,)); show('mid_all',g); res['mid_all']=g
# ---- 复现门: 中盘中位必须=2.5830, 否则停下 ----
assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL mid med={g['costs']['0.005']['med']} != 2.5830"
print("REPLICATION OK mid med05=2.5830")
for pn,pv in [('odd',1),('even',0)]:
 h=group(mid,(1,),pv); show(f"mid {pn}",h); g[pn]=h
# ---- Bootstrap ----
from collections import defaultdict
by_day=defaultdict(list)
for c in mid: by_day[c['en']].append(ev_ret(c))
day_keys=sorted(by_day); day_evs=[np.array(by_day[k]) for k in day_keys]
sizes=np.array([len(v) for v in day_evs]); ev_all=np.array([ev_ret(c) for c in mid])
K=int(g['costs']['0.005']['ntr_med'])
print(f"BOOT funnel cand=83 entrydays={len(day_keys)} day_size_dist={dict(Counter(sizes.tolist()))} "
 f"multi_signal_days={int((sizes>1).sum())} signals_on_multi={int(sizes[sizes>1].sum())} K_single_slot_trades_med={K}")
print(f"BOOT point ev_mean={ev_all.mean():.6f} ev_med={np.median(ev_all):.6f} ev_sd={ev_all.std(ddof=1):.6f} "
 f"terminal_med_seeds={g['costs']['0.005']['med']}")
_single=np.concatenate([v for v in day_evs if len(v)==1]); _multi=np.concatenate([v for v in day_evs if len(v)>1])
_daymean=np.array([v.mean() for v in day_evs])
print(f"BOOT daytype single_days=58 signals={len(_single)} ev_mean={_single.mean():.6f} "
 f"multi_days=12 signals={len(_multi)} ev_mean={_multi.mean():.6f} day_equal_weight_ev_mean={_daymean.mean():.6f}")
B=10000; rng=np.random.default_rng(20261214)
# event cluster
ev_cl=np.empty(B); n_cl=np.empty(B)
for b in range(B):
 idx=rng.integers(0,len(day_keys),size=len(day_keys))
 vals=np.concatenate([day_evs[j] for j in idx]); ev_cl[b]=vals.mean(); n_cl[b]=len(vals)
# event naive
idx=rng.integers(0,len(ev_all),size=(B,len(ev_all))); ev_nv=ev_all[idx].mean(axis=1)
# terminal cluster: K days, pick 1 candidate per drawn day
term_cl=np.empty(B)
for b in range(B):
 idx=rng.integers(0,len(day_keys),size=K)
 fac=np.array([1.0+day_evs[j][rng.integers(0,len(day_evs[j]))] for j in idx])
 term_cl[b]=np.prod(fac)
# terminal naive: K candidates
idx=rng.integers(0,len(ev_all),size=(B,K)); term_nv=np.prod(1.0+ev_all[idx],axis=1)
def summ(name,arr,point,null):
 lo,hi=np.percentile(arr,[2.5,97.5])
 out=dict(point=round(float(point),6),boot_med=round(float(np.median(arr)),6),
  boot_mean=round(float(arr.mean()),6),se=round(float(arr.std(ddof=1)),6),
  ci95=[round(float(lo),6),round(float(hi),6)],width=round(float(hi-lo),6),
  p_le_null=round(float(np.mean(arr<=null)),6),null=null,
  ci_lo_gt_null=bool(lo>null))
 print(f"BOOT {name} point={out['point']} boot_med={out['boot_med']} boot_mean={out['boot_mean']} "
  f"se={out['se']} CI95=[{out['ci95'][0]},{out['ci95'][1]}] width={out['width']} "
  f"P(<={null})={out['p_le_null']} CI_lo>{null}={out['ci_lo_gt_null']}")
 return out
boot=dict(B=B,seed=20261214,K=K,entrydays=len(day_keys),
 day_size_dist={str(k):int(v) for k,v in Counter(sizes.tolist()).items()},
 multi_signal_days=int((sizes>1).sum()),signals_on_multi=int(sizes[sizes>1].sum()),
 ev_mean_single_day_signals=round(float(_single.mean()),6),ev_mean_multi_day_signals=round(float(_multi.mean()),6),ev_mean_day_equal_weight=round(float(_daymean.mean()),6),
 ev_cluster_n_mean=round(float(n_cl.mean()),2),ev_cluster_n_sd=round(float(n_cl.std(ddof=1)),2))
boot['ev_cluster']=summ('ev_mean_cluster',ev_cl,ev_all.mean(),0.0)
boot['ev_naive']=summ('ev_mean_naive',ev_nv,ev_all.mean(),0.0)
boot['term_cluster']=summ('terminal_cluster',term_cl,g['costs']['0.005']['med'],1.0)
boot['term_naive']=summ('terminal_naive',term_nv,g['costs']['0.005']['med'],1.0)
for nm in ('ev','term'):
 cl,nv=boot[nm+'_cluster'],boot[nm+'_naive']
 ratio=round(cl['width']/nv['width'],4) if nv['width'] else None
 se_ratio=round(cl['se']/nv['se'],4) if nv['se'] else None
 boot[nm+'_width_ratio_cluster_over_naive']=ratio; boot[nm+'_se_ratio']=se_ratio
 print(f"BOOT {nm} width_ratio_cluster/naive={ratio} se_ratio={se_ratio}")
res['bootstrap']=boot
print("formal_pass=0 (诊断项; 中盘事后选层未解, 降级观察纸面only, 不报过线不挑层; CI下限过零/过一也不改判定)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
