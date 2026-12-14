#!/usr/bin/env python3
"""2795 W4中盘行业分层/集中度复核(2752复核+增量HHI变体与事件收益贡献集中): 2742修正口径中盘83候选按申万一级
(F004V)行业分布/最大行业占比, 剔除最大行业候选后复跑单槽终值中位+
五线+代码末位奇偶分半(0.5%主判, 三档成本报中位). 申万canonical映射
按2698冻结口径本地配方重建: 2672配方(pilot2565 cache+2582 csv+12批
sw_rows csv+done600的1560/1565)=2760只, +2681/2686/2692增量
sw_rows=2951/3446, 未映射495; 重建只数断言核对, 不联网不补拉.
行业归属主口径PIT: 信号日s取VARYDATE<=s的最新行F004V; 无行(未映射
或首行晚于s)单列UNMAPPED_PIT; 另报静态最新行口径分布对照.
冻结W4/入场带/离场/单槽种子0-29/五线/分半/随机对照(同入场日中盘档
同奇偶)全部沿2742/2750不变. 诊断不改规则、不剔行业救活、不扫阈值;
中盘事后选层(2736/2741/2750降级观察), formal_pass恒0, 纸面only.
试验数: 1冻结规则x中盘83x(全集复现+剔最大行业)x3成本+奇偶分半+
bootstrap; 累计已试精确数未核实.
"""
import csv, hashlib, json, os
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
  cand.append(dict(en=en,i=i,x=x,s=s,tert_new=int(TERT['new'][s,i]),tert_old=int(TERT['old'][s,i]),
   code=syms[i][-6:],qfq_ret_s=float(R[s,i])))
print(f"W4 funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} (2742应为247/186)")
assert len(cand)==247
def ev_ret(c,cost=0.005):
 px=O[c['en'],c['i']]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(c['x'],bnd),c['i']]/px-1-cost)
mid_new=[c for c in cand if c['tert_new']==1]; mid_old=[c for c in cand if c['tert_old']==1]
print(f"TERT new small={sum(c['tert_new']==0 for c in cand)} mid={len(mid_new)} large={sum(c['tert_new']==2 for c in cand)} "
 f"uncl={sum(c['tert_new']==-1 for c in cand)} | old mid={len(mid_old)}")
assert len(mid_new)==83
# ---- 申万canonical映射重建(2698冻结: 2951/3446, 未映射495) ----
WS='/home/hatch/workspace'
def load_sw(path,f004='F004V'):
 return [{'code':r['code'],'VARYDATE':r['VARYDATE'],'F004V':r[f004]}
         for r in csv.DictReader(open(path,encoding='utf-8'))]
sw_sources=[]
cache=json.load(open(f'{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json'))
sw_sources.append(('pilot2565',[{'code':c,'VARYDATE':r.get('VARYDATE',''),'F004V':r.get('F004V','')}
 for c,v in sorted(cache.items()) for r in v.get('sw_rows') or []]))
sw_sources.append(('2582',load_sw(f'{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv')))
for n in (2590,2595,2599,2604,2609,2619,2624,2629,2634,2639,2644):
 sw_sources.append((str(n),load_sw(f'{WS}/helper{n}/sw_rows_{n}.csv')))
sw_sources.append(('2614',load_sw(f'{WS}/helper2614/out/sw_rows_2614.csv')))
for n,rel in [(1560,'goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv'),
              (1565,'goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv')]:
 sw_sources.append((str(n),load_sw(f'{WS}/{rel}','F004V_menlei')))
for n in (2681,2686,2692):
 sw_sources.append((str(n),load_sw(f'{WS}/helper{n}/sw_rows_{n}.csv')))
sw_by_code={}; sw_seen=set()
for label,rows in sw_sources:
 codes=set(r['code'] for r in rows)
 print(f"SW_SOURCE {label} rows={len(rows)} uniq={len(codes)} overlap_prev={len(codes&sw_seen)} cum_codes={len(sw_seen|codes)}")
 sw_seen|=codes
 for r in rows: sw_by_code.setdefault(r['code'],[]).append(r)
for v in sw_by_code.values(): v.sort(key=lambda r:r['VARYDATE'])
print(f"SW_CANONICAL mapped_codes={len(sw_by_code)} panel={N} unmapped={N-len(sw_by_code)} "
 f"rate={len(sw_by_code)/N:.4f} distinct_F004V={len(set(r['F004V'] for v in sw_by_code.values() for r in v))} "
 f"empty_F004V_rows={sum(1 for v in sw_by_code.values() for r in v if not r['F004V'])}")
assert len(sw_by_code)==2951 and N-len(sw_by_code)==495
def industry_pit(code,sday):
 rows=sw_by_code.get(code)
 if not rows: return None,'unmapped'
 elig=[r for r in rows if r['VARYDATE']<=sday]
 if not elig: return None,'no_pit_row'
 return (elig[-1]['F004V'] or None),('ok' if elig[-1]['F004V'] else 'empty_f004v')
def industry_static(code):
 rows=sw_by_code.get(code)
 return (rows[-1]['F004V'] or None) if rows else None
for c in mid_new:
 c['ind'],c['ind_status']=industry_pit(c['code'],days[c['s']])
 c['ind_static']=industry_static(c['code'])
def evstats(lst):
 if not lst: return dict(n=0)
 ev=np.array([ev_ret(c) for c in lst])
 return dict(n=len(lst),ev_mean=round(float(ev.mean()),4),ev_med=round(float(np.median(ev)),4),
  ev_win=round(float(np.mean(ev>0)),4),codes=len(set(c['code'] for c in lst)))
def dist(key):
 cnt=Counter(c[key] for c in mid_new)
 rows=[]
 for ind,n in sorted(cnt.items(),key=lambda kv:(-kv[1],str(kv[0]))):
  lst=[c for c in mid_new if c[key]==ind]
  e=evstats(lst); e.pop('n'); rows.append(dict(industry=ind,n=n,share83=round(n/83,4),**e))
 return rows
dist_pit=dist('ind'); dist_static=dist('ind_static')
mapped=[c for c in mid_new if c['ind']]; unmapped=[c for c in mid_new if not c['ind']]
status_cnt=Counter(c['ind_status'] for c in mid_new)
max_row=max((r for r in dist_pit if r['industry']),key=lambda r:r['n'])
max_ind=max_row['industry']
shares=np.array([r['n']/83 for r in dist_pit if r['industry']])
conc=dict(mapped_n=len(mapped),unmapped_n=len(unmapped),status=dict(status_cnt),
 distinct_industries=len([r for r in dist_pit if r['industry']]),
 max_industry=max_ind,max_n=max_row['n'],max_share83=max_row['share83'],
 max_share_mapped=round(max_row['n']/max(len(mapped),1),4),
 top3_share83=round(float(np.sort(shares)[-3:].sum()),4) if len(shares)>=3 else None,
 hhi_mapped=round(float(sum((r['n']/max(len(mapped),1))**2 for r in dist_pit if r['industry'])),4),
 max_industry_static=max((r for r in dist_static if r['industry']),key=lambda r:r['n'])['industry'],
 max_n_static=max(r['n'] for r in dist_static if r['industry']))
# ---- 2795增量: HHI变体/有效行业数/事件收益贡献集中(诊断, 不加过滤) ----
_ev={r['industry']: float(np.sum([ev_ret(c) for c in mid_new if c['ind']==r['industry']])) for r in dist_pit}
_tot_ev=float(np.sum([ev_ret(c) for c in mid_new])); _pos_ev=float(sum(v for v in _ev.values() if v>0))
conc.update(
 hhi_83_incl_unmapped=round(float(sum((r['n']/83)**2 for r in dist_pit)),4),
 hhi_83_mapped_denom83=round(float(sum((r['n']/83)**2 for r in dist_pit if r['industry'])),4),
 eff_industries_mapped=round(1.0/conc['hhi_mapped'],4) if conc['hhi_mapped'] else None,
 ev_sum_total=round(_tot_ev,4), ev_sum_max_industry=round(_ev.get(max_ind,0.0),4),
 ev_sum_max_share_total=round(_ev.get(max_ind,0.0)/_tot_ev,4) if _tot_ev else None,
 ev_sum_top2_mapped=round(float(sum(sorted([v for k,v in _ev.items() if k],reverse=True)[:2])),4),
 ev_sum_top2_share_total=round(float(sum(sorted([v for k,v in _ev.items() if k],reverse=True)[:2]))/_tot_ev,4) if _tot_ev else None,
 ev_sum_positive_industries=round(_pos_ev,4),
 n_industries_ev_mean_pos=int(sum(1 for r in dist_pit if r['industry'] and r['ev_mean']>0)),
 n_industries_ev_mean_neg=int(sum(1 for r in dist_pit if r['industry'] and r['ev_mean']<=0)))
print(f"CONC {json.dumps(conc,ensure_ascii=False)}")
for k,v in sorted(_ev.items(),key=lambda kv:-kv[1]): print(f"EV_CONTRIB industry={k} ev_sum={v:.4f} share_total={v/_tot_ev:.4f}")
for r in dist_pit: print(f"DIST_PIT {json.dumps(r,ensure_ascii=False)}")
for r in dist_static: print(f"DIST_STATIC {json.dumps(r,ensure_ascii=False)}")
for c in sorted(mid_new,key=lambda c:(str(c['ind']),days[c['s']])):
 print(f"CAND code={c['code']} signal={days[c['s']]} entry={days[c['en']]} ind={c['ind']} status={c['ind_status']} ind_static={c['ind_static']} ev05={ev_ret(c):.4f}")
ex_max=[c for c in mid_new if c['ind']!=max_ind]
print(f"EXMAX max_industry={max_ind} removed={len(mid_new)-len(ex_max)} remain={len(ex_max)} "
 f"remain_entrydays={len(set(c['en'] for c in ex_max))} ev_removed={evstats([c for c in mid_new if c['ind']==max_ind])} ev_remain={evstats(ex_max)}")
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
res=dict(meta=dict(task='2795 中盘行业分层集中度复核',formal_pass=0,
 sw_def='canonical重建2672配方+2681/2686/2692增量=2951/3446未映射495(2698冻结); 一级F004V; PIT VARYDATE<=s最新行, 无行单列UNMAPPED_PIT; 静态最新行对照',
 mid_def='2742 CAP_new tertile mid (83); 剔除=PIT最大行业候选全剔, 未映射保留',
 trials='1 frozen W4 x mid83 x (full replication + ex-max-industry) x 3 costs + odd/even split + bootstrap; no scan, no re-split; cumulative trials 未核实'),
 concentration=conc,dist_pit=dist_pit,dist_static=dist_static,
 candidates=[dict(code=c['code'],signal_day=days[c['s']],entry_day=days[c['en']],
   industry_pit=c['ind'],ind_status=c['ind_status'],industry_static=c['ind_static'],
   ev05=round(float(ev_ret(c)),4)) for c in mid_new])
for tag,cs in [('mid_all',mid_new),('mid_exmax',ex_max)]:
 g=group(cs,(1,)); show(tag,g); res[tag]=g
 if tag=='mid_all':
  assert g['costs']['0.005']['med']==2.5830, f"REPLICATION FAIL {g['costs']['0.005']['med']}"
  print("REPLICATION OK mid med05=2.5830")
 for pn,pv in [('odd',1),('even',0)]:
  h=group(cs,(1,),pv); show(f"{tag} {pn}",h); g[pn]=h
print("formal_pass=0 (诊断项; 剔行业不救活, 中盘降级观察纸面only, 不报过线)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
