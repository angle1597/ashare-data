#!/usr/bin/env python3
"""2763 W4中盘信号前涨幅分层诊断: 纸面only不下单, formal_pass=0.
基座2742修正口径中盘83笔冻结不变(SHA断言/冻结候选/make_funcs/group),
先复现83笔、0.5%单槽终值中位2.5830, 复现不了停.
分层变量: 信号前20日累计涨幅 pre=Cf[s-1]/Cf[s-21]-1, s=en-1
(不含信号日涨停本身); 三分位切点由中盘83样本事后诊断取1/3,2/3分位,
低 pre<=q1 / 中 q1<pre<=q2 / 高 pre>q2. 前20日数据不足(s-21<0或Cf非有限/<=0)
计数明示并剔出分层(预期0, 面板始2020-09).
每层: 事件层(n/净均/中位/胜率, 扣0.5%, 整手f加权)+单槽终值(种子0-29,
1万整手, 三档成本, 中位/p10/p90/回撤/两段/逐年/周t/同档随机对照/bootstrap p10)
+五线+代码末位奇偶分半每半五线. 随机对照池仍中盘档(不按层收窄).
诊断不改冻结规则, 不扫阈值不换分半; 事后分层不报候选, formal_pass=0.
试验数: 1冻结规则x(中盘全+3层)x(全+奇+偶)x3成本+bootstrap; 累计已试精确数未核实.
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
# ---- 不复权价源核实 ----
both=np.isfinite(C)&np.isfinite(close_bs)&(close_bs>0)
ratio=np.where(both,C/np.where(close_bs>0,close_bs,np.nan),np.nan)
src=dict(close_bs_finite_share=round(float(np.isfinite(close_bs).mean()),4),
 C_finite_share=round(float(np.isfinite(C).mean()),4),
 ratio_gt_1p01_share=round(float(np.nanmean(ratio[both]>1.01)),4),
 ratio_lt_0p99_share=round(float(np.nanmean(ratio[both]<0.99)),4),
 ratio_last_day_median=round(float(np.nanmedian(ratio[-1])),4),
 ratio_by_year={})
for y in range(2020,2027):
 m=np.array([x.startswith(str(y)) for x in days])
 r=ratio[m][both[m]]
 if len(r): src['ratio_by_year'][str(y)]=dict(n=int(len(r)),lt099=round(float((r<0.99).mean()),4),
  p5=round(float(np.percentile(r,5)),4),median=round(float(np.median(r)),4))
print(f"SRC close_bs(baostock unadjusted per 03_align_bs.py) {json.dumps(src)}")
# ---- PIT liqaShare (同2734) ----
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
CAP_OLD=np.full((T,N),np.nan); CAP_OLD[1:]=C[:-1]*liqa[1:]        # 2734: 前复权价x原始股本
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:] # 2742: 不复权价x原始股本
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} "
 f"cap_old_valid={np.isfinite(CAP_OLD).mean():.4f} cap_new_valid={np.isfinite(CAP_NEW).mean():.4f}")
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
# ---- 冻结W4候选(与口径无关, 同2734) ----
cand_base=[]  # (en,i,x)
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
print(f"W4 funnel cand={len(cand_base)} entrydays={len(set(c[0] for c in cand_base))} (2734应为247/186)")
# ---- 两口径分档 ----
def build_tert(CAP):
 TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]; elig_n=0; changed_ref=None
 for s in range(a-1,bnd):
  elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
  tert,cuts,ncap=tertile(elig,CAP[s]); TERT[s]=tert; elig_n+=ncap
  if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
 return TERT,round(float(np.median(cs)),2),round(float(np.median(cl)),2),elig_n
TERT_NEW,nc_s,nc_l,_=build_tert(CAP_NEW)
print(f"CUT median yi new small_max={nc_s} large_min={nc_l}")
def cand_with(TERT,CAP):
 out=[]
 for en,i,x in cand_base:
  s=en-1
  age=int(day_ord[s]-pub_ord[s,i]) if np.isfinite(pub_ord[s,i]) else None
  if s-21>=0 and np.isfinite(Cf[s-1,i]) and np.isfinite(Cf[s-21,i]) and Cf[s-21,i]>0:
   pre=float(Cf[s-1,i]/Cf[s-21,i]-1)
  else:
   pre=float('nan')
  out.append((en,i,x,int(TERT[s,i]),float(CAP[s,i]/1e8) if np.isfinite(CAP[s,i]) else None,age,pre))
 return out
cand_raw=cand_with(TERT_NEW,CAP_NEW)
mid_raw=[c for c in cand_raw if c[3]==1]
mid_pre=np.array([c[6] for c in mid_raw if np.isfinite(c[6])])
insuff_mid=int(sum(1 for c in mid_raw if not np.isfinite(c[6])))
q1,q2=[float(v) for v in np.quantile(mid_pre,[1/3,2/3])]
def layer_of(pre):
 if not np.isfinite(pre): return -1
 return 0 if pre<=q1 else (1 if pre<=q2 else 2)
cand_new=[c+(layer_of(c[6]) if c[3]==1 else -1,) for c in cand_raw]
layer_counts={k:int(sum(1 for c in cand_new if c[3]==1 and c[7]==k)) for k in (-1,0,1,2)}
print(f"PRE mid_n={len(mid_raw)} insuff={insuff_mid} q1={q1:.6f} q2={q2:.6f} "
 f"layer_counts low={layer_counts[0]} mid={layer_counts[1]} high={layer_counts[2]} unassigned={layer_counts[-1]}")
for k,name in [(0,'low'),(1,'mid'),(2,'high')]:
 v=np.array([c[6] for c in cand_new if c[3]==1 and c[7]==k])
 if len(v): print(f"PRE layer {name} n={len(v)} min={v.min():.6f} med={np.median(v):.6f} max={v.max():.6f}")
# ---- 单槽模拟/五线 (同2734 W4段, 参数化口径) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def make_funcs(cand_all,TERT):
 def by_(terts=None,parity=None,layer=None):
  by={}
  for en,i,x,tert,cap,age,pre,lay in cand_all:
   if terts is not None and tert not in terts: continue
   if parity is not None and int(syms[i][-1])%2!=parity: continue
   if layer is not None and lay!=layer: continue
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
   ntr_med=float(np.median(ntr)),ge2=int((terms>=2).sum()),_eqs=eqs,_facs=allfac)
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
 def random_ctrl(entries,terts=None,parity=None):
  pools={}
  for en in set(entries):
   s=en-1
   pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if terts is not None: pool=np.array([i for i in pool if TERT[s,i] in terts])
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
  if not out: return None,None
  allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4),round(float(np.percentile(allv,50)),4)
 def group(terts=None,parity=None,layer=None):
  by=by_(terts,parity,layer); cand=sum(len(v) for v in by.values())
  costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
  base=costs['0.005']; seg,yrs=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
  _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,terts,parity); bp,bm=boot(base['_facs'])
  lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
   L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
  ev=[]
  for en,i,x,tert,cap,age,pre,lay in cand_all:
   if terts is not None and tert not in terts: continue
   if parity is not None and int(syms[i][-1])%2!=parity: continue
   if layer is not None and lay!=layer: continue
   px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   ev.append(f*(Cf[min(x,bnd),i]/px-1-0.005))
  ev=np.array(ev)
  return dict(cand=cand,entrydays=len(by),
   costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
   seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
   rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
   ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
   ev_med=round(float(np.median(ev)),4) if len(ev) else None,
   ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
   lines=lines,lines_pass=int(sum(lines.values())))
 return group
res=dict(meta=dict(task='2763 W4中盘信号前涨幅分层诊断',formal_pass=0,
 pre='Cf[s-1]/Cf[s-21]-1, s=en-1, excl signal-day limit-up; tercile cuts from mid-83 sample (post-hoc diagnostic)',
 pre_q1=round(q1,6),pre_q2=round(q2,6),insuff_mid=insuff_mid,layer_counts={str(k):v for k,v in layer_counts.items()},
 cap_new='close_bs[s-1]*liqaShare[s], close_bs=baostock unadjusted, liqaShare pubDate<s PIT',
 trials='1 frozen W4 x (mid_all+3 pre layers) x (full+odd+even) x 3 costs + bootstrap; no scan, no re-split; cumulative trials 未核实'),
 source_check=src)
cnt=Counter(c[3] for c in cand_new)
print(f"new_2742 funnel cand={len(cand_new)} tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} "
 f"cut_median_yi={nc_s}/{nc_l}")
group=make_funcs(cand_new,TERT_NEW)
block=dict(cand=len(cand_new),tert_counts=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
 cut_median_yi=dict(small_max=nc_s,large_min=nc_l),EW=round(float(ew_eq[-1]),4),
 pre_q1=round(q1,6),pre_q2=round(q2,6),insuff_mid=insuff_mid)
for g,layer in [('mid_all',None),('layer_low',0),('layer_mid',1),('layer_high',2)]:
 grp=group((1,),None,layer); grp['odd']=group((1,),1,layer); grp['even']=group((1,),0,layer)
 v=np.array([c[6] for c in cand_new if c[3]==1 and (layer is None or c[7]==layer) and np.isfinite(c[6])])
 grp['pre']=dict(n=int(len(v)),min=round(float(v.min()),6),med=round(float(np.median(v)),6),max=round(float(v.max()),6)) if len(v) else None
 block[g]=grp; b=grp['costs']['0.005']
 print(f"new_2742 {g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} "
  f"med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} ge2={b['ge2']} "
  f"seg={grp['seg']} yearly={grp['yearly']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} "
  f"EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} boot_p10={grp['boot_p10']} boot_med={grp['boot_med']} "
  f"ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} win={grp['ev_win']} pre={grp['pre']} lines={grp['lines_pass']}/5 {grp['lines']}")
 for pn in ('odd','even'):
  h=grp[pn]; hb=h['costs']['0.005']
  print(f"new_2742 {g} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} "
   f"med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} seg={h['seg']} yearly={h['yearly']} rand={h['rand_ctrl']} "
   f"incr={h['rand_incr']} boot_p10={h['boot_p10']} ev_n={h['ev_n']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} lines={h['lines_pass']}/5 {h['lines']}")
 if g=='mid_all':
  assert grp['cand']==83 and b['med']==2.5830, f"REPRO FAIL cand={grp['cand']} med05={b['med']} (expect 83/2.5830)"
  print("REPRO OK mid 83 med05=2.5830")
res['new_2742']=block
res['meta']['formal_pass']=0
print("formal_pass=0 (post-hoc layering diagnostic, no candidate reported)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
