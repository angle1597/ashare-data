"""2812 W4中盘h15持有跳升伪影审计: 2792模板冻结入场中盘83, h1复现2.5830/h15复现5.9759后做逐笔贡献Top/剔Top1/3(回填+fac不回填)/截断5笔/同笔h10-h20对照, 判跳升集中度. 不选最优, 冻结h=1不变, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2812 W4中盘h15持有跳升伪影审计'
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
def exit_day(en,i,h):
 x=en+h
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x
def ev_ret(c,h,cost=0.005):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(exit_day(c['en'],c['i'],h),bnd),c['i']]/px-1-cost)
# ---- 单槽模拟/五线 (同2742/2750) ---- (同2742, 候选子集参数化) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
TERT_NEW=TERT['new']
def group(cs,h,terts=None,parity=None):
 by={}
 for c in cs:
  if parity is not None and int(syms[c['i']][-1])%2!=parity: continue
  by.setdefault(c['en'],[]).append((c['i'],exit_day(c['en'],c['i'],h)))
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
   i=int(rng.choice(pool)); px=O[en,i]; x=exit_day(en,i,h)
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
 ev=np.array([ev_ret(c,h) for c in cs if parity is None or int(syms[c['i']][-1])%2==parity])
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




# ---- 2812 h15跳升伪影审计: 逐笔贡献/剔Top/截断/同笔h10-h20 (不选最优, formal_pass=0) ----
TASK='2812 W4中盘h15持有跳升伪影审计'
def hold_meta(cs,h):
 xs=[exit_day(c['en'],c['i'],h) for c in cs]; holds=[x-c['en'] for x,c in zip(xs,cs)]
 print(f"HOLD h={h} cand={len(cs)} postponed={sum(1 for v in holds if v>h)} max_hold={max(holds)} "
  f"exit_beyond_bnd={sum(1 for x in xs if x>bnd)} exit_beyond_panel={sum(1 for x in xs if x>=T)} "
  f"hold_dist={dict(sorted(Counter(holds).items()))}")
 return dict(hold=h,postponed=int(sum(1 for v in holds if v>h)),max_hold=int(max(holds)),
  exit_beyond_bnd=int(sum(1 for x in xs if x>bnd)),exit_beyond_panel=int(sum(1 for x in xs if x>=T)),
  hold_dist={str(k):int(v) for k,v in sorted(Counter(holds).items())})

def slot_trades(cs,h,cost=0.005,seed=0):
 by={}
 for c in cs: by.setdefault(c['en'],[]).append(c)
 rng=np.random.default_rng(seed); cur=None; free=-1; trades=[]
 for t in range(a,bnd+1):
  if cur and t>=cur[1]:
   c,x,px,f=cur; r=Cf[x,c['i']]/px-1; fac=1+f*(r-cost)
   trades.append(dict(code=syms[c['i']],en=days[c['en']],en_idx=int(c['en']),i=int(c['i']),
    exit_capped=days[x],exit_raw_idx=int(exit_day(c['en'],c['i'],h)),trunc=bool(exit_day(c['en'],c['i'],h)>bnd),
    fac=float(fac),ret_net=float(f*(r-cost)),f=float(f)))
   free=x; cur=None
  if cur is None and t>free and t in by and t<bnd:
   lst=by[t]; c=lst[int(rng.choice(len(lst)))]; px=O[t,c['i']]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(c,min(exit_day(t,c['i'],h),bnd),px,f)
 if cur:
  c,x,px,f=cur; r=Cf[bnd,c['i']]/px-1; fac=1+f*(r-cost)
  trades.append(dict(code=syms[c['i']],en=days[c['en']],en_idx=int(c['en']),i=int(c['i']),
   exit_capped=days[bnd],exit_raw_idx=int(exit_day(c['en'],c['i'],h)),trunc=bool(exit_day(c['en'],c['i'],h)>bnd),
   fac=float(fac),ret_net=float(f*(r-cost)),f=float(f)))
 return trades

def r4(x): return round(float(x),4)

# 锚点复现: h1冻结 + h15基线(含奇偶分半)
res=dict(meta=dict(task=TASK,formal_pass=0,
 note='2792 h15 med5.9759 full5/5 odd4/5 even4/5 trunc5; audit concentration only, no optimal-h picking, frozen h=1 unchanged',
 trials='1 frozen W4 x mid83 x audit variants (baseline/top1/top3/trunc excl, h10/h20 same-pool) x (full+odd+even for h15 variants) x 3 costs + bootstrap; no threshold scan, no split change; cumulative trials 未核实'),
 variants={},audit={})
g1=group(mid,1,(1,)); show('mid_h1_replication',g1)
assert g1['costs']['0.005']['med']==2.5830, g1['costs']['0.005']['med']
print("REPLICATION OK h1=2.5830")
res['variants']['h1_replication']=g1

# 事件层逐笔表 (83候选, 同笔h10/15/20)
rows=[]
for c in mid:
 x15=exit_day(c['en'],c['i'],15)
 rows.append(dict(code=syms[c['i']],en=days[c['en']],en_idx=int(c['en']),i=int(c['i']),
  parity=int(syms[c['i']][-1])%2,exit15_raw_idx=int(x15),
  exit15_capped=days[min(x15,bnd)],trunc15=bool(x15>bnd),beyond_panel=bool(x15>=T),
  capped_hold=int(min(x15,bnd)-c['en']),
  ev10=r4(ev_ret(c,10)),ev15=r4(ev_ret(c,15)),ev20=r4(ev_ret(c,20)),
  incr_15_10=r4(ev_ret(c,15)-ev_ret(c,10)),incr_20_15=r4(ev_ret(c,20)-ev_ret(c,15))))
rows_sorted=sorted(rows,key=lambda z:-z['ev15'])
print("EVENT_TOP10 h15:")
for z in rows_sorted[:10]: print(f" TOP {z['code']} en={z['en']} exit={z['exit15_capped']} trunc={z['trunc15']} ev10={z['ev10']} ev15={z['ev15']} ev20={z['ev20']} incr15_10={z['incr_15_10']} incr20_15={z['incr_20_15']}")
print("EVENT_BOTTOM5 h15:")
for z in rows_sorted[-5:]: print(f" BOT {z['code']} en={z['en']} ev10={z['ev10']} ev15={z['ev15']} ev20={z['ev20']}")
ev15=np.array([z['ev15'] for z in rows]); pos=ev15[ev15>0]
conc={}
for k in (1,3,5,10):
 conc[f'top{k}_share_pos_sum']=r4(np.sort(pos)[::-1][:k].sum()/pos.sum())
 conc[f'top{k}_share_net_sum']=r4(np.sort(ev15)[::-1][:k].sum()/ev15.sum())
conc.update(ev15_sum=r4(ev15.sum()),ev15_pos_sum=r4(pos.sum()),ev15_neg_sum=r4(ev15[ev15<0].sum()),
 n_pos=int((ev15>0).sum()),n_neg=int((ev15<0).sum()),
 hhi_pos=r4(((pos/pos.sum())**2).sum()),eff_n_pos=r4(1/((pos/pos.sum())**2).sum()))
print(f"CONC_EVENT {conc}")
res['audit']['event_top15']=rows_sorted[:15]
res['audit']['event_concentration']=conc

trunc_rows=[z for z in rows if z['trunc15']]
print(f"TRUNC n={len(trunc_rows)}")
for z in trunc_rows: print(f" TRUNC {z['code']} en={z['en']} exit_capped={z['exit15_capped']} capped_hold={z['capped_hold']} beyond_panel={z['beyond_panel']} ev10={z['ev10']} ev15={z['ev15']} ev20={z['ev20']}")
res['audit']['trunc_rows']=trunc_rows
res['audit']['trunc_ev15_sum_share_net']=r4(sum(z['ev15'] for z in trunc_rows)/ev15.sum()) if trunc_rows else None
print(f"TRUNC ev15 sum={r4(sum(z['ev15'] for z in trunc_rows))} share_net={res['audit']['trunc_ev15_sum_share_net']}")

# 同笔 h10/15/20 对照
same={}
for h in (10,15,20):
 v=np.array([z[f'ev{h}'] for z in rows])
 same[f'h{h}']=dict(mean=r4(v.mean()),med=r4(np.median(v)),win=r4((v>0).mean()),sum=r4(v.sum()))
for nm,key in [('incr_15_10','incr_15_10'),('incr_20_15','incr_20_15')]:
 v=np.array([z[key] for z in rows]); pv=v[v>0]
 top=sorted(rows,key=lambda z:-z[key])[:5]
 same[nm]=dict(mean=r4(v.mean()),med=r4(np.median(v)),n_pos=int((v>0).sum()),n_neg=int((v<0).sum()),
  sum=r4(v.sum()),pos_sum=r4(pv.sum()),
  top1_share_pos=r4(np.sort(pv)[::-1][:1].sum()/pv.sum()),top3_share_pos=r4(np.sort(pv)[::-1][:3].sum()/pv.sum()),
  top5=[dict(code=z['code'],en=z['en'],incr=z[key],ev15=z['ev15']) for z in top])
def spearman(x,y):
 rx=pd.Series(x).rank().values; ry=pd.Series(y).rank().values
 return r4(np.corrcoef(rx,ry)[0,1])
same['spearman_ev10_ev15']=spearman([z['ev10'] for z in rows],[z['ev15'] for z in rows])
same['spearman_ev15_ev20']=spearman([z['ev15'] for z in rows],[z['ev20'] for z in rows])
same['both_incr_pos']=int(sum(1 for z in rows if z['incr_15_10']>0 and z['incr_20_15']>0))
print(f"SAME_TRADE {json.dumps(same,ensure_ascii=False)}")
res['audit']['same_trade']=same

# 单槽逐笔 (30种子): 终值复现校验 + fac集中度 + 不回填剔除
seed_trades=[slot_trades(mid,15,seed=s) for s in range(30)]
terms=np.array([np.prod([t['fac'] for t in tr]) for tr in seed_trades])
print(f"SLOT h15 terms med={r4(np.median(terms))} p10={r4(np.percentile(terms,10))} p90={r4(np.percentile(terms,90))} ntr_med={float(np.median([len(tr) for tr in seed_trades]))}")
assert r4(np.median(terms))==5.9759, r4(np.median(terms))
slot={}
for k in (1,3,5):
 excl=[]; share=[]
 for tr,term in zip(seed_trades,terms):
  facs=np.sort([t['fac'] for t in tr])[::-1]
  excl.append(term/np.prod(facs[:k]))
  share.append(np.log(facs[:k]).sum()/np.log(term) if term>1 else np.nan)
 slot[f'fac_excl_top{k}_med']=r4(np.median(excl))
 slot[f'top{k}_log_share_med']=r4(np.nanmedian(share))
# 截断笔在单槽中的出现与贡献(不回填剔除)
trunc_codes=set(z['code']+z['en'] for z in trunc_rows)
n_trunc_trades=sum(1 for tr in seed_trades for t in tr if t['trunc'])
n_all_trades=sum(len(tr) for tr in seed_trades)
excl_trunc=[]
for tr,term in zip(seed_trades,terms):
 tf=[t['fac'] for t in tr if t['trunc']]
 excl_trunc.append(term/np.prod(tf) if tf else term)
slot.update(trunc_trade_share=r4(n_trunc_trades/n_all_trades),trunc_trades_total=int(n_trunc_trades),
 all_trades_total=int(n_all_trades),fac_excl_trunc_med=r4(np.median(excl_trunc)),
 seeds_taking_trunc=int(sum(1 for tr in seed_trades if any(t['trunc'] for t in tr))))
# Top候选被单槽选中频率
for z in rows_sorted[:5]:
 cnt=sum(1 for tr in seed_trades for t in tr if t['code']==z['code'] and t['en']==z['en'])
 slot[f"take_freq_{z['code']}_{z['en']}"]=f"{cnt}/30"
# 中位种子逐笔明细
med_seed=int(np.argsort(terms)[15])
slot['median_seed']=med_seed; slot['median_seed_term']=r4(terms[med_seed])
slot['median_seed_trades']=sorted([{k:t[k] for k in ('code','en','exit_capped','trunc','fac','ret_net')} for t in seed_trades[med_seed]],key=lambda z:-z['fac'])
print(f"SLOT_CONC {json.dumps(slot,ensure_ascii=False)}")
res['audit']['slot_concentration']=slot

# 变体回填重跑 (group五线): 基线h15/剔Top1/剔Top3/剔截断5 (全+奇+偶), h10/h20同池(全)
top1_keys=set((z['code'],z['en']) for z in rows_sorted[:1])
top3_keys=set((z['code'],z['en']) for z in rows_sorted[:3])
def excl_pool(keys):
 return [c for c in mid if (syms[c['i']],days[c['en']]) not in keys]
variants=[('h15_baseline',mid,15,True),('h15_excl_top1',excl_pool(top1_keys),15,True),
 ('h15_excl_top3',excl_pool(top3_keys),15,True),
 ('h15_excl_trunc5',[c for c in mid if exit_day(c['en'],c['i'],15)<=bnd],15,True),
 ('h10_samepool',mid,10,False),('h20_samepool',mid,20,False)]
for name,cs,h,halves in variants:
 hm=hold_meta(cs,h); g=group(cs,h,(1,)); show(name,g); g.update(hm)
 if halves:
  for pn,pv in [('odd',1),('even',0)]:
   hh=group(cs,h,(1,),pv); show(f"{name} {pn}",hh); g[pn]=hh
 res['variants'][name]=g
assert res['variants']['h15_baseline']['costs']['0.005']['med']==5.9759
print("REPLICATION OK h15=5.9759 odd_lines=%s even_lines=%s"%(res['variants']['h15_baseline']['odd']['lines_pass'],res['variants']['h15_baseline']['even']['lines_pass']))
print("formal_pass=0 (audit only; no optimal-h picking, frozen h=1 unchanged, downgrade observation, paper only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
