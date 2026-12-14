"""2798 W4中盘83退市与停牌: frozen W4/2742 mid83, replication assert 2.5830 first, delisted share + suspension deferral/jump impact + worst10. Diagnostic only, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2798 W4中盘83退市与停牌'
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



# ---- 2798 退市与停牌标注 (事前写死口径, 不改冻结规则) ----
# 退市: (a)本地名单 18w-work/delisted.json (203只, 来源/戳义未核实) 命中; (b)代理: 面板内最后有限收盘日距面板末日2026-12-08 >=20个交易日. 任一命中=退市股.
# 停牌/顺延: 预定卖出en+1, 实际x为首个有限收盘且非跌停日(冻结规则); defer=x-(en+1); defer_susp=顺延期无有限收盘天数(停牌/缺失代理), 其余为跌停顺延.
delisted=json.load(open(f'{W}/delisted.json'))
print(f"DELIST_LIST n={len(delisted)} date_range={min(delisted.values())}..{max(delisted.values())} sha={sha(f'{W}/delisted.json')[:16]} provenance=未核实")
last_idx={}
for c in mid:
 i=c['i']
 if i not in last_idx:
  fin=np.where(np.isfinite(C[:,i]))[0]; last_idx[i]=int(fin[-1]) if len(fin) else -1
rows=[]
for c in mid:
 i=c['i']; sym=syms[i]; li=last_idx[i]; gap=(T-1)-li
 in_list=sym in delisted; proxy=bool(gap>=20)
 defer=c['x']-(c['en']+1)
 defer_susp=int(sum(0 if np.isfinite(C[t,i]) else 1 for t in range(c['en']+1,c['x'])))
 rows.append(dict(sym=sym,entry=days[c['en']],signal=days[c['s']],exit=days[c['x']],
  net=round(float(ev_ret(c)),4),raw=round(float(Cf[min(c['x'],bnd),i]/O[c['en'],i]-1),4),
  defer=int(defer),defer_susp=defer_susp,defer_limitdown=int(defer-defer_susp),
  entry_close_nan=bool(not np.isfinite(C[c['en'],i])),entry_vol0=bool(not (np.isfinite(V[c['en'],i]) and V[c['en'],i]>0)),
  resume_jump=round(float(Cf[c['x'],i]/Cf[c['x']-1,i]-1),4) if defer>0 else None,
  exit_vs_sched_ffill=round(float(Cf[min(c['x'],bnd),i]/Cf[c['en']+1,i]-1),4) if defer>0 else None,
  last_valid=days[li] if li>=0 else None,last_gap_td=int(gap),
  in_delist_list=bool(in_list),delist_date=delisted.get(sym),proxy_delisted=proxy,
  delisted=bool(in_list or proxy),parity=int(sym[-1])%2,_c=c))
n_del=sum(r['delisted'] for r in rows); n_list=sum(r['in_delist_list'] for r in rows); n_proxy=sum(r['proxy_delisted'] for r in rows)
uniq=set(r['sym'] for r in rows); uniq_del=set(r['sym'] for r in rows if r['delisted'])
print(f"DELIST trades={n_del}/83 share={n_del/83:.4f} in_list={n_list} proxy_gap>=20td={n_proxy} both={sum(r['in_delist_list'] and r['proxy_delisted'] for r in rows)} uniq_syms={len(uniq)} uniq_delisted={len(uniq_del)} uniq_share={len(uniq_del)/max(len(uniq),1):.4f}")
for r in rows:
 if r['delisted']: print(f"DELIST_TRADE {r['sym']} entry={r['entry']} exit={r['exit']} net={r['net']} last_valid={r['last_valid']} gap_td={r['last_gap_td']} in_list={r['in_delist_list']} delist_date={r['delist_date']}")
print(f"LAST_VALID gap_td dist: max={max(r['last_gap_td'] for r in rows)} >0:{sum(r['last_gap_td']>0 for r in rows)} >=5:{sum(r['last_gap_td']>=5 for r in rows)} >=20:{n_proxy}")
dfr=[r for r in rows if r['defer']>0]; dsp=[r for r in rows if r['defer_susp']>0]
print(f"SUSP entry_close_nan={sum(r['entry_close_nan'] for r in rows)} entry_vol0={sum(r['entry_vol0'] for r in rows)} defer>0:{len(dfr)}/83 defer_susp>0:{len(dsp)} defer_limitdown_only={sum(r['defer']>0 and r['defer_susp']==0 for r in rows)} total_defer_days={sum(r['defer'] for r in rows)} total_susp_days={sum(r['defer_susp'] for r in rows)} total_limitdown_days={sum(r['defer_limitdown'] for r in rows)} max_defer={max(r['defer'] for r in rows)}")
for r in sorted(dfr,key=lambda r:-r['defer']):
 print(f"DEFER {r['sym']} entry={r['entry']} sched_exit={days[r['_c']['en']+1]} exit={r['exit']} defer={r['defer']} susp={r['defer_susp']} limitdown={r['defer_limitdown']} net={r['net']} resume_jump={r['resume_jump']} exit_vs_sched_ffill={r['exit_vs_sched_ffill']}")
ev_all=np.array([r['net'] for r in rows])
print(f"EV deferred n={len(dfr)} net_mean={np.mean([r['net'] for r in dfr]) if dfr else None} nondeferred n={83-len(dfr)} net_mean={np.mean([r['net'] for r in rows if r['defer']==0]):.4f}")
worst=sorted(rows,key=lambda r:r['net'])[:10]
for k,r in enumerate(worst,1):
 print(f"WORST{k} {r['sym']} entry={r['entry']} exit={r['exit']} net={r['net']} raw={r['raw']} defer={r['defer']} susp={r['defer_susp']} limitdown={r['defer_limitdown']} delisted={r['delisted']} last_valid={r['last_valid']}")
meta_extra=dict(definition='delisted=in local delisted.json (provenance 未核实) OR last finite close >=20 trading days before panel end 2026-12-08 (proxy, declared); defer=exit-(entry+1), defer_susp=nan-close days in deferral window; no_jump_diag=sell deferred trades at forward-filled Cf[entry+1] (non-executable diagnostic)',
 delist_list_n=len(delisted),delist_trades=int(n_del),delist_share=round(n_del/83,4),in_list=int(n_list),proxy=int(n_proxy),
 uniq_syms=len(uniq),uniq_delisted=len(uniq_del),defer_trades=len(dfr),defer_susp_trades=len(dsp),
 total_defer_days=int(sum(r['defer'] for r in rows)),total_susp_days=int(sum(r['defer_susp'] for r in rows)),
 worst10=[{k:v for k,v in r.items() if k!='_c'} for r in worst],
 delisted_rows=[{k:v for k,v in r.items() if k!='_c'} for r in rows if r['delisted']],
 deferred_rows=[{k:v for k,v in r.items() if k!='_c'} for r in dfr])
res=dict(meta=dict(task=TASK,formal_pass=0,**meta_extra,
 trials='1 frozen W4 x mid83 x (full replication + excl-delisted + excl-deferred + no-jump diagnostic) x 3 costs + excl-delisted odd/even split; no threshold scan, no split change; cumulative trials 未核实'))
g=group(mid,(1,)); show('mid_all',g); res['mid_all']=g
assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL {g['costs']['0.005']['med']}"
print("REPLICATION OK mid med05=2.5830")
excl_del=[r['_c'] for r in rows if not r['delisted']]
print(f"EXCL_DELIST n={len(excl_del)} entrydays={len(set(c['en'] for c in excl_del))}")
g=group(excl_del,(1,)); show('excl_delisted',g); res['excl_delisted']=g
for pn,pv in [('odd',1),('even',0)]:
 h=group(excl_del,(1,),pv); show(f"excl_delisted {pn}",h); g[pn]=h
print(f"EXCL_DELIST_BOTH_HALVES_5OF5={bool(res['excl_delisted']['odd']['lines_pass']==5 and res['excl_delisted']['even']['lines_pass']==5)}")
excl_dfr=[r['_c'] for r in rows if r['defer']==0]
print(f"EXCL_DEFERRED n={len(excl_dfr)} entrydays={len(set(c['en'] for c in excl_dfr))}")
g=group(excl_dfr,(1,)); show('excl_deferred',g); res['excl_deferred']=g
nojump=[]
for r in rows:
 c=dict(r['_c'])
 if r['defer']>0: c['x']=c['en']+1
 nojump.append(c)
print(f"NO_JUMP_DIAG n={len(nojump)} modified={len(dfr)} (non-executable: forward-filled/limitdown close at sched exit)")
g=group(nojump,(1,)); show('no_jump_diag',g); res['no_jump_diag']=g
print(f"IMPACT med05 mid_all={res['mid_all']['costs']['0.005']['med']} excl_delisted={res['excl_delisted']['costs']['0.005']['med']} excl_deferred={res['excl_deferred']['costs']['0.005']['med']} no_jump_diag={res['no_jump_diag']['costs']['0.005']['med']}")
print("formal_pass=0 (diagnostic; mid post-hoc layer, downgrade observation, paper only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
