#!/usr/bin/env python3
"""2761 W4中盘rp60位置分层: 2742修正口径中盘83按信号日s=en-1 rp60三分位事后诊断.
冻结: 带[0.96,0.97], rp60<=0.5, h=1(en+1收盘卖顺延), 单槽1万整手种子0-29.
切点由83样本三分位事后诊断(明示), 不扫阈值不换分半, formal_pass=0恒定.
随机对照池仍中盘档 TERT_NEW==1. 纸面only."""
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
print("SHA ok 3 files")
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
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days]); n_fin=0
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq; n_fin+=1
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} cap_new_valid={np.isfinite(CAP_NEW).mean():.4f}")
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
TERT_NEW=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts,ncap=tertile(elig,CAP_NEW[s]); TERT_NEW[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median yi new small_max={np.median(cs):.2f} large_min={np.median(cl):.2f}")
# cand with tert + rp60[s,i]
cand_new=[]
for en,i,x in cand_base:
 s=en-1
 cand_new.append((en,i,x,int(TERT_NEW[s,i]),float(RP60[s,i])))
cnt=Counter(c[3] for c in cand_new)
print(f"new_2742 funnel cand={len(cand_new)} tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]}")
cand_mid=[c for c in cand_new if c[3]==1]
rps=np.array([c[4] for c in cand_mid])
q1,q2=np.quantile(rps,[1/3,2/3])
print(f"RP60 mid83 n={len(cand_mid)} min={rps.min():.4f} q1={q1:.4f} median={np.median(rps):.4f} q2={q2:.4f} max={rps.max():.4f} mean={rps.mean():.4f}")
def layer(c):
 return 0 if c[4]<=q1 else (1 if c[4]<=q2 else 2)
layers={0:[c for c in cand_mid if layer(c)==0],1:[c for c in cand_mid if layer(c)==1],2:[c for c in cand_mid if layer(c)==2]}
for k in range(3):
 rr=np.array([c[4] for c in layers[k]])
 print(f"LAYER {k} n={len(layers[k])} rp_range=[{rr.min():.4f},{rr.max():.4f}] rp_med={np.median(rr):.4f} entrydays={len(set(c[0] for c in layers[k]))}")
# ---- single-slot / five lines, custom subset, random pool TERT_NEW==1 ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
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
def random_ctrl(entries,parity=None):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  pool=np.array([i for i in pool if TERT_NEW[s,i]==1])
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
def group(subset,parity=None):
 sel=[c for c in subset if parity is None or int(syms[c[1]][-1])%2==parity]
 by={}
 for en,i,x,tert,rp in sel: by.setdefault(en,[]).append((i,x))
 costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
 _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,parity); bp,bm=boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 ev=[]
 for en,i,x,tert,rp in sel:
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  ev.append(f*(Cf[min(x,bnd),i]/px-1-0.005))
 ev=np.array(ev)
 return dict(cand=len(sel),entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
  ev_med=round(float(np.median(ev)),4) if len(ev) else None,
  ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
  ev_sum=round(float(ev.sum()),4) if len(ev) else None,
  lines=lines,lines_pass=int(sum(lines.values())))
res=dict(meta=dict(task='2761 W4中盘rp60位置分层',formal_pass=0,
 note='切点由中盘83样本rp60三分位事后诊断; 事后分层不报过线候选哪怕某层全5/5; 不扫阈值不换分半',
 rp60_cuts=dict(q1=round(float(q1),4),q2=round(float(q2),4),min=round(float(rps.min()),4),
  median=round(float(np.median(rps)),4),max=round(float(rps.max()),4),mean=round(float(rps.mean()),4)),
 layer_ranges={str(k):dict(n=len(layers[k]),rp_min=round(float(min(c[4] for c in layers[k])),4),
  rp_max=round(float(max(c[4] for c in layers[k])),4),
  rp_med=round(float(np.median([c[4] for c in layers[k]])),4)) for k in range(3)},
 trials='1 frozen W4 mid83 x rp60 tertile post-hoc 3 layers x (full+odd+even) x 3 costs + bootstrap; cumulative 未核实'),
 funnel=dict(cand=len(cand_base),tert_counts=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
  cut_median_yi=dict(small_max=round(float(np.median(cs)),2),large_min=round(float(np.median(cl)),2)),
  EW=round(float(ew_eq[-1]),4)))
groups=dict(mid_all=cand_mid,rp_low=layers[0],rp_mid=layers[1],rp_high=layers[2])
for g,subset in groups.items():
 grp=group(subset); grp['odd']=group(subset,1); grp['even']=group(subset,0)
 res[g]=grp; b=grp['costs']['0.005']
 print(f"{g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} ge2={b['ge2']}/30 "
  f"med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} "
  f"seg={grp['seg']} yearly={grp['yearly']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} "
  f"EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} boot_p10={grp['boot_p10']} boot_med={grp['boot_med']} "
  f"ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} ev_sum={grp['ev_sum']} win={grp['ev_win']} lines={grp['lines_pass']}/5 {grp['lines']}",flush=True)
 for pn in ('odd','even'):
  h=grp[pn]; hb=h['costs']['0.005']
  print(f"{g} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} "
   f"med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} seg={h['seg']} yearly={h['yearly']} "
   f"wk_t_vsEW={h['weekly_t_vsEW']} wk_t_vs0={h['weekly_t_vs0']} rand={h['rand_ctrl']} incr={h['rand_incr']} boot_p10={h['boot_p10']} "
   f"ev_n={h['ev_n']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} lines={h['lines_pass']}/5 {h['lines']}",flush=True)
 # reproduction gate after mid_all
 if g=='mid_all':
  ok=(grp['cand']==83 and abs(b['med']-2.5830)<1e-9)
  print(f"REPRO mid83 cand={grp['cand']} med05={b['med']} target=83/2.5830 ok={ok}",flush=True)
  res['meta']['repro_ok']=bool(ok)
  if not ok:
   print("REPRO FAIL STOP"); raise SystemExit(1)
print("formal_pass=0 (post-hoc rp60 tertile diagnostic)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
