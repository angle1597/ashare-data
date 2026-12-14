"""2800 W4中盘2026单年深拆: frozen W4/2742 mid83, replication assert 2.5830 first, 2026 monthly/per-trade + ex-worst-month/ex-JunJul diagnostics + five-lines/odd-even. Diagnostic only, formal_pass=0."""
#!/usr/bin/env python3

import hashlib, json, os
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__)); TASK='2800 W4中盘2026单年深拆'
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



# ---- 2800 深拆: 2026入场中盘候选逐月/逐笔 + 剔最差月/剔2026-06~07对照 (诊断, 不改冻结规则) ----
# 月份按入场日 days[en][:7] 归属; 事件净收益 ev_ret 成本0.5% (整手仓位分数 f 已含, 同2786)
def evstats(cs):
 ev=np.array([ev_ret(c) for c in cs],dtype=float)
 if len(ev)==0: return dict(n=0,entrydays=0,ev_sum=None,ev_mean=None,ev_med=None,win=None,pos=0,neg=0)
 return dict(n=int(len(ev)),entrydays=int(len(set(c['en'] for c in cs))),
  ev_sum=round(float(ev.sum()),4),ev_mean=round(float(ev.mean()),4),
  ev_med=round(float(np.median(ev)),4),win=round(float(np.mean(ev>0)),4),
  pos=int((ev>0).sum()),neg=int((ev<=0).sum()))
mid2026=sorted([c for c in mid if days[c['en']].startswith('2026-')],key=lambda c:(c['en'],syms[c['i']]))
print(f"MID2026 n={len(mid2026)} entrydays={len(set(c['en'] for c in mid2026))} entry_range={days[mid2026[0]['en']] if mid2026 else None}..{days[mid2026[-1]['en']] if mid2026 else None} odd={sum(int(syms[c['i']][-1])%2 for c in mid2026)} even={sum(1-int(syms[c['i']][-1])%2 for c in mid2026)}")
monthly=[]
for mm in range(1,12):  # 入场窗止于2026-11-30, 12月无入场 by construction
 m=f"2026-{mm:02d}"; cs=[c for c in mid2026 if days[c['en']][:7]==m]; st=evstats(cs)
 monthly.append(dict(month=m,**st))
 print(f"MONTH {m} n={st['n']} entrydays={st['entrydays']} ev_sum={st['ev_sum']} ev_mean={st['ev_mean']} ev_med={st['ev_med']} win={st['win']} pos={st['pos']} neg={st['neg']}")
st26=evstats(mid2026)
print(f"MID2026_EVENT n={st26['n']} entrydays={st26['entrydays']} ev_sum={st26['ev_sum']} ev_mean={st26['ev_mean']} ev_med={st26['ev_med']} win={st26['win']} pos={st26['pos']} neg={st26['neg']}")
# 最差月: 有候选月份中事件净均最低 (并列取最早月); 另报净和最低月作对照, 两者可能不同
active=[r for r in monthly if r['n']>0]
worst=min(active,key=lambda r:(r['ev_mean'],r['month']))
worst_sum=min(active,key=lambda r:(r['ev_sum'],r['month']))
neg_months=[r for r in active if r['ev_mean']<0]
neg_sum_total=sum(r['ev_sum'] for r in neg_months)
junjul=[c for c in mid2026 if days[c['en']][:7] in ('2026-06','2026-07')]; stjj=evstats(junjul)
conc=dict(worst_month_by_mean=worst,worst_month_by_sum=worst_sum,
 active_months=len(active),neg_mean_months=len(neg_months),
 neg_months_list=[r['month'] for r in neg_months],neg_months_ev_sum=round(float(neg_sum_total),4),
 worst_share_of_neg_sum=round(float(worst['ev_sum']/neg_sum_total),4) if neg_sum_total else None,
 junjul_2026=stjj,junjul_share_of_2026_n=round(len(junjul)/len(mid2026),4) if mid2026 else None)
print(f"CONCENTRATION active_months={len(active)} neg_mean_months={len(neg_months)} {conc['neg_months_list']} neg_months_ev_sum={conc['neg_months_ev_sum']}")
print(f"WORST_MONTH by_mean={worst['month']} n={worst['n']} ev_mean={worst['ev_mean']} ev_sum={worst['ev_sum']} win={worst['win']} share_of_neg_sum={conc['worst_share_of_neg_sum']}")
print(f"WORST_MONTH by_sum={worst_sum['month']} n={worst_sum['n']} ev_mean={worst_sum['ev_mean']} ev_sum={worst_sum['ev_sum']} win={worst_sum['win']}")
print(f"JUNJUL2026 n={stjj['n']} entrydays={stjj['entrydays']} ev_sum={stjj['ev_sum']} ev_mean={stjj['ev_mean']} ev_med={stjj['ev_med']} win={stjj['win']} share_of_2026_n={conc['junjul_share_of_2026_n']}")
trades=[]
for c in mid2026:
 tr=dict(code=syms[c['i']],signal=days[c['s']],entry=days[c['en']],exit=days[min(c['x'],bnd)],
  month=days[c['en']][:7],parity=int(syms[c['i']][-1])%2,net=round(float(ev_ret(c)),4))
 trades.append(tr)
 print(f"TRADE {tr['code']} signal={tr['signal']} entry={tr['entry']} exit={tr['exit']} net={tr['net']:+.4f}")
# 剔除对照: 全样本剔该月/剔6-7月 (group 给全程中位+2026段终值 yearly['2026']); 另报2026内剔后事件层
ex_worst=[c for c in mid if days[c['en']][:7]!=worst['month']]
ex_67=[c for c in mid if days[c['en']][:7] not in ('2026-06','2026-07')]
for tag,cs in [('2026_ex_worst',[c for c in mid2026 if days[c['en']][:7]!=worst['month']]),
               ('2026_ex_junjul',[c for c in mid2026 if days[c['en']][:7] not in ('2026-06','2026-07')])]:
 st=evstats(cs); conc[tag]=st
 print(f"EV_{tag} n={st['n']} entrydays={st['entrydays']} ev_sum={st['ev_sum']} ev_mean={st['ev_mean']} ev_med={st['ev_med']} win={st['win']}")
res=dict(meta=dict(task=TASK,formal_pass=0,
 definition='2026 subset = mid83 candidates with entry day in 2026 (window ends 2026-11-30); month by entry day; worst month = lowest event net mean (0.5% cost) among months with n>0, tie earliest; ex_worst/ex_junjul remove those entry months from full mid83 (diagnostic only, frozen rule unchanged); 2026 single-slot segment terminal = group yearly[2026] median over 30 seeds',
 worst_month=worst['month'],
 trials='1 frozen W4 x mid83 replication + 2026 subset (+odd/even) + 2 ex-month diagnostics x 3 costs; no threshold scan, no split change, no rule change; cumulative trials 未核实'),
 monthly2026=monthly,event2026=st26,concentration=conc,trades2026=trades)
g=group(mid,(1,)); show('mid_all',g); res['mid_all']=g
assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL {g['costs']['0.005']['med']}"
print("REPLICATION OK mid med05=2.5830")
for name,cs in [('mid_2026',mid2026),('ex_worst_month',ex_worst),('ex_junjul2026',ex_67)]:
 g=group(cs,(1,)); show(name,g); res[name]=g
 print(f"SEG2026 {name} yearly2026={g['yearly']['2026']} cand={g['cand']} entrydays={g['entrydays']}")
 if name=='mid_2026':
  for pn,pv in [('odd',1),('even',0)]:
   h=group(cs,(1,),pv); show(f"{name} {pn}",h); g[pn]=h
   print(f"SEG2026 {name}_{pn} yearly2026={h['yearly']['2026']} cand={h['cand']}")
print(f"SEG2026 mid_all yearly2026={res['mid_all']['yearly']['2026']}")
both=res['mid_2026']['odd']['lines_pass']==5 and res['mid_2026']['even']['lines_pass']==5
print(f"MID2026_BOTH_HALVES_5OF5={both}")
print("formal_pass=0 (diagnostic; mid post-hoc layer + 2026 single-year slice, downgrade observation, paper only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
