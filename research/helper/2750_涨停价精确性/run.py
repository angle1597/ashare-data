#!/usr/bin/env python3
"""2750 涨停价精确性诊断: 冻结W4用前日涨幅>=9.5%(前复权R)近似首板;
本项用不复权close_bs(bs_aligned_v2)算精确涨停价=round_half_up(close_bs[s-1]*1.10,2),
判信号日s收盘封板(close_bs[s]==涨停价, 分位), 与9.5%近似在全247候选及
2742修正口径中盘83候选上比对差异笔数; 只对精确封板子集(全247精确/中盘精确)
复跑单槽终值中位+五线+奇偶分半(0.5%主判, 三档成本报中位).
不改冻结规则/入场带/离场/单槽种子0-29/五线/分半方式, 仅诊断口径敏感.
中盘分档=2742修正口径 CAP_new=close_bs[s-1]*liqaShare(pubDate<s PIT)三分位;
另报2734旧口径中盘83的精确封板计数作对照(不复跑).
局限明示: 除权除息日涨停价以除权参考价为基, close_bs[s-1]*1.10非交易所口径,
此类日精确判定可能误判(无参考价字段, 未核实); ST股5%涨停未单独处理
(候选s日非ST, s-1 ST状态未查); 新股上市初期无涨跌幅限制未单独处理.
试验数: 1冻结规则x(全247+中盘83)x(近似全集复现+精确子集)x3成本
+精确子集奇偶分半+bootstrap; 不扫阈值不换分半. 累计已试精确数未核实.
formal_pass恒0: 本项为口径诊断, 中盘事后选层(2736/2741)未解, 降级观察纸面only.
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
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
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
# ---- 精确涨停判定 ----
def limit_price(prev):
 return float((Decimal(str(round(float(prev),2)))*Decimal('1.10')).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
def exact_sealed(s,i):
 """s日收盘是否精确封板; 返回 (sealed/None缺失, gap_cents, lim, prev, cur)"""
 if s<1: return None,None,None,None,None
 prev,cur=close_bs[s-1,i],close_bs[s,i]
 if not (np.isfinite(prev) and np.isfinite(cur) and prev>0 and cur>0):
  return None,None,None,(float(prev) if np.isfinite(prev) else None),(float(cur) if np.isfinite(cur) else None)
 lim=limit_price(prev); gap=int(round((cur-lim)*100))
 return bool(gap==0),gap,lim,float(prev),float(cur)
# ---- 冻结W4候选(同2742) + 精确标记 + 两口径分档 ----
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
  sealed,gap,lim,prev,cur=exact_sealed(s,i)
  sealed_prev,gap_prev,_,_,_=exact_sealed(s-1,i)
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TERT['new'][s,i]),tert_old=int(TERT['old'][s,i]),
   exact=sealed,gap_cents=gap,lim=lim,prev_bs=prev,cur_bs=cur,
   exact_prev=sealed_prev,gap_prev_cents=gap_prev,
   qfq_ret_s=float(R[s,i]),qfq_ret_prev=float(R[s-1,i]),
   raw_ret_s=(cur/prev-1 if prev and cur else None)))
print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2742应为247/186)")
assert len(cand)==247
def ev_ret(c,cost=0.005):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(c['x'],bnd),c['i']]/px-1-cost)
def summ(label,cs):
 ex=[c for c in cs if c['exact'] is True]; ne=[c for c in cs if c['exact'] is False]
 miss=[c for c in cs if c['exact'] is None]
 gaps=Counter(c['gap_cents'] for c in ne)
 def evstats(lst):
  if not lst: return dict(n=0)
  ev=np.array([ev_ret(c) for c in lst])
  return dict(n=len(lst),ev_mean=round(float(ev.mean()),4),ev_med=round(float(np.median(ev)),4),
   ev_win=round(float(np.mean(ev>0)),4))
 out=dict(label=label,n=len(cs),exact=len(ex),nonexact=len(ne),missing=len(miss),
  exact_share=round(len(ex)/max(len(cs),1),4),
  nonexact_gap_cents=dict(sorted(((str(k),v) for k,v in gaps.items()),key=lambda kv:int(kv[0]))),
  nonexact_qfq_ret=dict(min=round(min(c['qfq_ret_s'] for c in ne),4),max=round(max(c['qfq_ret_s'] for c in ne),4)) if ne else None,
  exact_qfq_ret=dict(min=round(min(c['qfq_ret_s'] for c in ex),4),max=round(max(c['qfq_ret_s'] for c in ex),4)) if ex else None,
  exact_prev_day=sum(1 for c in cs if c['exact_prev'] is True),
  exact_and_prev_not_exact=sum(1 for c in cs if c['exact'] is True and c['exact_prev'] is not True),
  ev_exact=evstats(ex),ev_nonexact=evstats(ne),ev_all=evstats(cs))
 print(f"COMPARE {label} n={out['n']} exact={out['exact']} nonexact={out['nonexact']} missing={out['missing']} "
  f"exact_share={out['exact_share']} gap_cents={out['nonexact_gap_cents']} "
  f"nonexact_qfq_ret={out['nonexact_qfq_ret']} exact_qfq_ret={out['exact_qfq_ret']} "
  f"exact_prev_day={out['exact_prev_day']} exact&prev_not_exact={out['exact_and_prev_not_exact']}")
 print(f"COMPARE {label} ev(0.5%) exact={out['ev_exact']} nonexact={out['ev_nonexact']} all={out['ev_all']}")
 return out
mid_new=[c for c in cand if c['tert_new']==1]; mid_old=[c for c in cand if c['tert_old']==1]
print(f"TERT new small={sum(c['tert_new']==0 for c in cand)} mid={len(mid_new)} large={sum(c['tert_new']==2 for c in cand)} "
 f"uncl={sum(c['tert_new']==-1 for c in cand)} | old mid={len(mid_old)}")
compare=dict(pooled247=summ('pooled247',cand),mid_new83=summ('mid_new83',mid_new),mid_old83=summ('mid_old83',mid_old))
# 非精确明细(全247): 代码/信号日/gap/涨幅
detail=[dict(code=syms[c['i']],signal_day=days[c['s']],entry_day=days[c['en']],tert_new=c['tert_new'],
 gap_cents=c['gap_cents'],prev_bs=c['prev_bs'],lim=c['lim'],cur_bs=c['cur_bs'],
 qfq_ret_s=round(c['qfq_ret_s'],4),raw_ret_s=(round(c['raw_ret_s'],4) if c['raw_ret_s'] is not None else None),
 exact_prev=c['exact_prev']) for c in cand if c['exact'] is not True]
for dd in detail: print(f"NONEXACT {json.dumps(dd,ensure_ascii=False)}")
prev_exact_detail=[dict(code=syms[c['i']],signal_day=days[c['s']],tert_new=c['tert_new'],exact=c['exact'])
 for c in cand if c['exact_prev'] is True]
for dd in prev_exact_detail: print(f"EXACT_PREV_DAY {json.dumps(dd,ensure_ascii=False)}")
# ---- 单槽模拟/五线 (同2742, 候选子集参数化) ----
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
res=dict(meta=dict(task='2750 涨停价精确性诊断',formal_pass=0,
 exact_def='lim=round_half_up(close_bs[s-1]*1.10,2); sealed iff close_bs[s]==lim (cent)',
 approx_def='frozen LU: valid & qfq R[s]>=0.095, ~LU[s-1]',
 mid_def='2742 CAP_new tertile mid (83); old-mid count only',
 trials='1 frozen W4 x (pooled247+mid83) x (approx full replication + exact subset) x 3 costs + exact odd/even split + bootstrap; no scan, no re-split; cumulative trials 未核实'),
 compare=compare,nonexact_detail=detail,exact_prev_day_detail=prev_exact_detail)
for tag,cs,terts in [('pooled_all',cand,None),('pooled_exact',[c for c in cand if c['exact'] is True],None),
                     ('mid_all',mid_new,(1,)),('mid_exact',[c for c in mid_new if c['exact'] is True],(1,))]:
 g=group(cs,terts); show(tag,g); res[tag]=g
 if tag.endswith('_exact'):
  for pn,pv in [('odd',1),('even',0)]:
   h=group(cs,terts,pv); show(f"{tag} {pn}",h); g[pn]=h
print("formal_pass=0 (诊断项; 中盘事后选层未解, 降级观察纸面only, 不报过线)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
