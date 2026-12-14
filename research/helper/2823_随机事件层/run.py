"""2823 随机同档事件层净均补算: reuse 2796 same seed/pool/entries, extend random 1000 paths to per-path per-trade net mean (cost 0.5%); terminal consistency vs 2796; post-hoc layer uncorrected, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2823 随机同档事件层净均补算'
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



# ---- 2796 随机对照1000: 口径写死=模板group()随机增量逻辑原样扩30->1000条路径 ----
# entries=mid83单槽种子0的入场日序列(与group内run(0.005,0)一致); 每入场日en从同日中盘档合格池均匀随机选1只:
#   池(s=en-1): main & valid[s] & ~isST[s] & Cf[s]>=3 & O[en]有限>0 & TERT_NEW[s]==1
#   注意: 不加开盘带宽[0.96,0.97]、不加涨停/RP60/前日非涨停过滤(与模板group()一致; 加带宽是另一检验,本项不做)
# 买O[en]、卖Cf[min(x,bnd)] (x=en+1, 停牌/跌停顺延同模板)、1万整手比例、成本0.5%、按入场日序连乘终值
# rng=default_rng(1000)单一顺序流: 前30条即模板30种子随机对照路径(须复现rand_ctrl), 共1000条路径
res=dict(meta=dict(task=TASK,formal_pass=0,
 definition='template group() random-control expanded 30->1000 paths: entries=seed0 single-slot entry days of mid83; per entry en uniform 1 pick from pool(s=en-1: main&valid[s]&~isST[s]&Cf[s]>=3&finite O[en]>0&TERT_NEW[s]==1); NO open band [0.96,0.97], NO LU/RP60 filters; buy O[en], sell Cf[min(x,bnd)] x=en+1 extended on suspension/limit-down, 10k lot fraction, cost 0.005, multiplicative; rng=default_rng(1000) sequential stream, first 30 paths = template rand_ctrl',
 trials='1 frozen W4 x mid83 x (full replication + odd/even split) x 3 costs + 1000 random-control paths (first 30 = template); no threshold scan, no split change, no pool redefinition; cumulative trials 未核实'))
g=group(mid,(1,)); show('mid_all',g); res['mid_all']=g
assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL {g['costs']['0.005']['med']}"
print("REPLICATION OK mid med05=2.5830")
for pn,pv in [('odd',1),('even',0)]:
 h=group(mid,(1,),pv); show(f"mid {pn}",h); res[pn]=h
print(f"BOTH_HALVES_5OF5={res['odd']['lines_pass']==5 and res['even']['lines_pass']==5} odd={res['odd']['lines_pass']}/5 even={res['even']['lines_pass']}/5")
# 重构seed0单槽entries(与group.run逐行一致)
by={}
for c in mid: by.setdefault(c['en'],[]).append((c['i'],c['x']))
rng0=np.random.default_rng(0); cur=None; free=-1; entries=[]; seed0_picks=[]
for t in range(a,bnd+1):
 if cur and t>=cur[2]: free=cur[2]; cur=None
 if cur is None and t>free and t in by and t<bnd:
  lst=by[t]; i,x=lst[int(rng0.choice(len(lst)))]; px=O[t,i]
  sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  cur=(i,t,min(x,bnd),px,f); entries.append(t); seed0_picks.append((t,i,min(x,bnd),px,f))
pools={}
for en in entries:
 s=en-1
 pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
 pools[en]=np.array([i for i in pool if TERT_NEW[s,i]==1])
ps=np.array([len(pools[en]) for en in entries])
print(f"RAND_ENTRIES n={len(entries)} {days[entries[0]]}..{days[entries[-1]]} pool_n min={ps.min()} med={np.median(ps):.0f} max={ps.max()}")
assert (ps>0).all()
rng=np.random.default_rng(1000); rterms=[]; rnetmeans=[]; rnetmeds=[]; rwin=[]; rcounts=[]
for _ in range(1000):
 cap=1.0; nets=[]
 for en in entries:
  pool=pools[en]; i=int(rng.choice(pool)); px=O[en,i]; x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  net=f*(Cf[min(x,bnd),i]/px-1-0.005)  # per-trade net, same ev_ret口径: lot fraction f, cost 0.5%
  nets.append(net); cap*=(1+net)
 rterms.append(cap); nets=np.array(nets); rcounts.append(len(nets))
 rnetmeans.append(float(nets.mean())); rnetmeds.append(float(np.median(nets))); rwin.append(float(np.mean(nets>0)))
rt=np.array(rterms); true=g['costs']['0.005']['med']
r30=round(float(np.median(rt[:30])),4)
print(f"RAND30_CHECK first30_med={r30} template_rand_ctrl={g['rand_ctrl']} match={r30==g['rand_ctrl']}")
assert r30==g['rand_ctrl'], "RAND30 REPLICATION FAIL"
qs=[0,0.01,0.05,0.10,0.25,0.50,0.75,0.90,0.95,0.99,1]
qv={f"q{int(q*100)}":round(float(np.quantile(rt,q)),4) for q in qs}
ge=int((rt>=true).sum()); gt=int((rt>true).sum()); lt=int((rt<true).sum())
pct_lt=round(100*lt/len(rt),2); pval=(ge+1)/1001
print(f"RAND1000 n=1000 mean={rt.mean():.4f} sd={rt.std(ddof=1):.4f} med={np.median(rt):.4f} frac_gt1={np.mean(rt>1):.4f} frac_gt144={np.mean(rt>1.44):.4f}")
print(f"RAND1000_QUANTILES {qv}")
print(f"TRUE med05={true} lt={lt} ge={ge} gt={gt} percentile_lt={pct_lt} p_ge_plus1_over_1001={pval:.6f} incr_vs_rand1000med={true-np.median(rt):.4f} incr_vs_rand30med={g['rand_incr']}")
res['rand1000']=dict(n_paths=1000,entries_n=len(entries),entries_dates=[days[e] for e in entries],
 pool_n=dict(min=int(ps.min()),med=float(np.median(ps)),max=int(ps.max())),
 pool_sizes=[int(x) for x in ps],first30_med=r30,template_rand_ctrl=g['rand_ctrl'],
 mean=round(float(rt.mean()),4),sd=round(float(rt.std(ddof=1)),4),quantiles=qv,
 frac_gt1=round(float(np.mean(rt>1)),4),frac_gt144=round(float(np.mean(rt>1.44)),4),
 true_med05=true,lt=lt,ge=ge,gt=gt,percentile_lt=pct_lt,p_value=round(pval,6),
 incr_vs_rand1000med=round(float(true-np.median(rt)),4),incr_vs_rand30med=g['rand_incr'])
# ---- 2823 事件层净均: 随机1000条各自逐笔净均 vs 真实中盘83事件净均 ----
nm=np.array(rnetmeans); nmed=np.array(rnetmeds); nwin=np.array(rwin)
ev83=np.array([ev_ret(c) for c in mid]); real_nm=float(ev83.mean())
seed0_nets=np.array([f*(Cf[x,i]/px-1-0.005) for (t,i,x,px,f) in seed0_picks]); seed0_nm=float(seed0_nets.mean())
def qdict(arr):
 return {f"q{int(q*100)}":round(float(np.quantile(arr,q)),6) for q in [0,0.01,0.05,0.10,0.25,0.50,0.75,0.90,0.95,0.99,1]}
def cmp_real(arr,val):
 lt=int((arr<val).sum()); ge=int((arr>=val).sum()); gt=int((arr>val).sum())
 return dict(lt=lt,ge=ge,gt=gt,percentile_lt=round(100*lt/len(arr),2),p_value=round((ge+1)/1001,6),
  diff_vs_rand_med=round(float(val-np.median(arr)),6),diff_vs_rand_mean=round(float(val-arr.mean()),6))
print(f"NETMEAN_COUNTS per_path_trades min={min(rcounts)} max={max(rcounts)} unique={sorted(set(rcounts))}")
print(f"RAND1000_NETMEAN mean={nm.mean():.6f} sd={nm.std(ddof=1):.6f} med={np.median(nm):.6f} p10={np.quantile(nm,0.10):.6f} p90={np.quantile(nm,0.90):.6f} max={nm.max():.6f} min={nm.min():.6f} frac_gt0={np.mean(nm>0):.4f}")
print(f"RAND1000_NETMEAN_QUANTILES {qdict(nm)}")
print(f"RAND1000_NETMED_OF_PATHS med={np.median(nmed):.6f} p10={np.quantile(nmed,0.10):.6f} p90={np.quantile(nmed,0.90):.6f} WINRATE_OF_PATHS med={np.median(nwin):.4f} p10={np.quantile(nwin,0.10):.4f} p90={np.quantile(nwin,0.90):.4f}")
c83=cmp_real(nm,real_nm)
print(f"REAL_MID83 ev_n={len(ev83)} ev_mean={real_nm:.6f} ev_mean_r4={round(real_nm,4)} ev_med={np.median(ev83):.6f} win={np.mean(ev83>0):.4f} vs_rand1000_netmean lt={c83['lt']} ge={c83['ge']} gt={c83['gt']} percentile_lt={c83['percentile_lt']} p_ge_plus1_over_1001={c83['p_value']:.6f} diff_vs_rand_med={c83['diff_vs_rand_med']:.6f} diff_vs_rand_mean={c83['diff_vs_rand_mean']:.6f}")
c61=cmp_real(nm,seed0_nm)
print(f"REAL_SEED0_61(symmetric secondary) n={len(seed0_nets)} net_mean={seed0_nm:.6f} net_med={np.median(seed0_nets):.6f} win={np.mean(seed0_nets>0):.4f} vs_rand1000_netmean lt={c61['lt']} ge={c61['ge']} percentile_lt={c61['percentile_lt']} p_ge_plus1_over_1001={c61['p_value']:.6f} diff_vs_rand_med={c61['diff_vs_rand_med']:.6f} diff_vs_rand_mean={c61['diff_vs_rand_mean']:.6f}")
# 2796终值口径一致性断言
assert round(float(np.median(rt)),4)==0.9791 and round(float(rt.max()),4)==2.3587 and true==2.5830 and round(pval,6)==0.000999
print(f"CONSISTENCY_2796 rand_med={np.median(rt):.4f}(0.9791) rand_max={rt.max():.4f}(2.3587) true={true:.4f}(2.5830) p={pval:.6f}(0.000999) OK")
res['netmean2823']=dict(definition='per random path: mean over its 61 entry-day trades of f*(Cf[min(x,bnd)]/O[en]-1-0.005), f=10k lot fraction, same pool/seed/entries as 2796 (rng default_rng(1000) sequential, recording nets consumes no rng); real=mid83 ev_ret mean (83 candidates, asymmetry vs 61-day paths noted); seed0_61 secondary symmetric',
 per_path_trades=dict(min=int(min(rcounts)),max=int(max(rcounts))),
 rand1000_netmean=dict(mean=round(float(nm.mean()),6),sd=round(float(nm.std(ddof=1)),6),quantiles=qdict(nm),frac_gt0=round(float(np.mean(nm>0)),4)),
 rand1000_path_netmed=dict(med=round(float(np.median(nmed)),6),p10=round(float(np.quantile(nmed,0.10)),6),p90=round(float(np.quantile(nmed,0.90)),6)),
 rand1000_path_winrate=dict(med=round(float(np.median(nwin)),4),p10=round(float(np.quantile(nwin,0.10)),4),p90=round(float(np.quantile(nwin,0.90)),4)),
 real_mid83=dict(ev_n=int(len(ev83)),ev_mean=round(real_nm,6),ev_med=round(float(np.median(ev83)),6),win=round(float(np.mean(ev83>0)),4),**c83),
 real_seed0_61=dict(n=int(len(seed0_nets)),net_mean=round(seed0_nm,6),net_med=round(float(np.median(seed0_nets)),6),win=round(float(np.mean(seed0_nets>0)),4),**c61),
 consistency_2796=dict(rand_med=round(float(np.median(rt)),4),rand_max=round(float(rt.max()),4),true=true,p_value=round(pval,6)))
res['meta']['task']=TASK
print("formal_pass=0 (diagnostic; mid post-hoc layer uncorrected, downgrade observation, paper only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
