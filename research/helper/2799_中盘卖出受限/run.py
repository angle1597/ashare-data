"""2799 W4中盘83 T+1卖出受限顺延处理: frozen W4/2742 mid83, replication assert 2.5830 first; 3 calibers (frozen deferral / hypothetical forced next-day close sell non-executable / deferral+extra sell slippage 0.3%/0.6% on deferred legs only, plus all-sell slippage sensitivity) event+single-slot+five-lines+odd/even split. Diagnostic only, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2799 W4中盘83卖出受限顺延处理'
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
def sell_x(c,mode): return c['en']+1 if mode=='forced' else c['x']
def sell_slip(c,mode,slip,slip_all=False):
 if slip_all: return slip
 return slip if (mode!='forced' and c['x']>c['en']+1) else 0.0
def ev_ret(c,cost=0.005,mode='frozen',slip=0.0,slip_all=False):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(sell_x(c,mode),bnd),c['i']]/px*(1-sell_slip(c,mode,slip,slip_all))-1-cost)
# ---- 单槽模拟/五线 (同2742/2750) ---- (同2742, 候选子集参数化) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
TERT_NEW=TERT['new']
def group(cs,terts=None,parity=None,mode='frozen',slip=0.0,slip_all=False):
 by={}
 for c in cs:
  if parity is not None and int(syms[c['i']][-1])%2!=parity: continue
  by.setdefault(c['en'],[]).append((c['i'],sell_x(c,mode),sell_slip(c,mode,slip,slip_all)))
 def run(cost,seed,aa=None,bb=None):
  aa=a if aa is None else aa; bb=bnd if bb is None else bb
  rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
  for t in range(aa,bb+1):
   if cur and t>=cur[2]:
    i,en,x,px,f,sl=cur; r=Cf[x,i]/px*(1-sl)-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
   if cur is None and t>free and t in by and t<bb:
    lst=by[t]; i,x,sl=lst[int(rng.choice(len(lst)))]; px=O[t,i]
    sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
    cur=(i,t,min(x,bb),px,f,sl); entries.append(t)
   eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
  if cur:
   i,en,x,px,f,sl=cur; r=Cf[bb,i]/px*(1-sl)-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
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
   sl=slip if (slip_all or (mode!='forced' and x>en+1)) else 0.0
   if mode=='forced': x=en+1; sl=slip if slip_all else 0.0
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px*(1-sl)-1-0.005))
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
 ev=np.array([ev_ret(c,0.005,mode,slip,slip_all) for c in cs if parity is None or int(syms[c['i']][-1])%2==parity])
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



# ---- 2799 卖出受限: 顺延明细 + 三口径 ----
def reason(t,i):
 if not np.isfinite(C[t,i]): return 'suspension_no_bar'
 if valid[t,i] and R[t,i]<=-0.095: return 'limit_down'
 return 'other'
for tag,cs in [('cand247',cand),('mid83',mid)]:
 dfr=[c for c in cs if c['x']>c['en']+1]
 print(f"DEFER {tag} n={len(dfr)}/{len(cs)} delay_dist={dict(Counter(c['x']-c['en']-1 for c in dfr))} reasons={dict(Counter(reason(t,c['i']) for c in dfr for t in range(c['en']+1,c['x'])))}")
 for c in dfr:
  i,en,x=c['i'],c['en'],c['x']
  print(f"DEFER_TRADE {tag} sym={syms[i]} signal={days[c['s']]} entry={days[en]} sched_sell={days[en+1]} actual_sell={days[x]} delay={x-en-1} "
   f"reasons={[reason(t,i) for t in range(en+1,x)]} entry_px={O[en,i]:.4f} sched_Cf={Cf[en+1,i]:.4f} sched_C={C[en+1,i]} sched_R={R[en+1,i]:.4f} sched_V={V[en+1,i]} "
   f"actual_Cf={Cf[x,i]:.4f} ev_frozen={ev_ret(c):.4f} ev_forced={ev_ret(c,mode='forced'):.4f} ev_slip03={ev_ret(c,slip=0.003):.4f} ev_slip06={ev_ret(c,slip=0.006):.4f} parity={'odd' if int(syms[i][-1])%2 else 'even'}")
print("2756_CLAIM defer=1/83 delay1 net=-0.0501 excl_med=2.5915 (to verify below)")
res=dict(meta=dict(task=TASK,formal_pass=0,
 definition='frozen: sell en+1 close, defer while suspension(no finite C) or limit-down(R<=-0.095); forced: hypothetical sell en+1 Cf close regardless (Cf=ffill if suspended), NON-EXECUTABLE contrast only; slip03/06: frozen deferral + extra 0.3%/0.6% deducted from sell price on DEFERRED legs only; slip_all03/06 supplementary: extra slippage on ALL sell legs. Random control uses same sell rule per caliber.',
 trials='1 frozen W4 x mid83 x (frozen+forced+slip03+slip06+excl_deferred+2 slip_all sensitivity) x 3 costs + odd/even split per main caliber; no threshold scan, no split change; cumulative trials 未核实'))
CAL=[('frozen',dict(mode='frozen')),('forced',dict(mode='forced')),
 ('slip03',dict(mode='frozen',slip=0.003)),('slip06',dict(mode='frozen',slip=0.006))]
for name,kw in CAL:
 g=group(mid,(1,),**kw); show(name,g); res[name]=g
 if name=='frozen':
  assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL {g['costs']['0.005']['med']}"
  print("REPLICATION OK mid frozen med05=2.5830")
 for pn,pv in [('odd',1),('even',0)]:
  h=group(mid,(1,),pv,**kw); show(f"{name} {pn}",h); g[pn]=h
 print(f"CALIBER {name} both_halves_5of5={g['odd']['lines_pass']==5 and g['even']['lines_pass']==5} med_delta_vs_frozen={round(g['costs']['0.005']['med']-res['frozen']['costs']['0.005']['med'],4)}")
excl=[c for c in mid if c['x']==c['en']+1]
g=group(excl,(1,)); show('excl_deferred',g); res['excl_deferred']=g
print(f"EXCL_CHECK n={len(excl)} med05={g['costs']['0.005']['med']} vs 2756 claim 2.5915 match={g['costs']['0.005']['med']==2.5915}")
for name,kw in [('slip_all03',dict(mode='frozen',slip=0.003,slip_all=True)),('slip_all06',dict(mode='frozen',slip=0.006,slip_all=True))]:
 g=group(mid,(1,),**kw); show(name,g); res[name]=g
print("formal_pass=0 (diagnostic; mid post-hoc layer, downgrade observation, paper only; forced caliber non-executable)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
