#!/usr/bin/env python3
"""2733 行业集中度: R1/R3(W4)持仓行业分布与行业中性化后终值 (paper only).
冻结定义: R1同2721 (S9池 t+1涨停 t+2开盘买 en+5收盘卖 周队列等权);
W4同2722基格 (前日首板涨停>=9.5% 前2日未涨停 rp60<=0.5 价>=3 次日开盘[0.96,0.97]买
单槽1万整手 次下一日收盘卖跌停顺延, 种子0-29). 数据同2721 (SHA断言).
申万映射 canonical (2698冻结: 已映射2951/3446 未映射495): 2672配方14源+done600
=2760, 再并2681/2686/2692三批sw_rows =2951; 逐源断言零重叠, 未映射名单sha对2698冻结哈希.
行业赋值: 信号日(R1周五/W4入场前日)前最近VARYDATE行F004V; 无此行=UNMAPPED单列.
VARYDATE语义(公告/生效)未核实, 不称严格PIT.
中性化方法(事前选定, 三选一中选行业等权): 不选剔最大行业(2660已做同类且丢信息),
不选行业权重对齐基准(基准行业权重需全板PIT构成, 未映射495使权重本身报界不可点估);
选行业等权: R1周队列=各行业(含UNMAPPED桶)内等权收益再跨行业等权;
W4单槽=两阶段抽样(先行业等概率, 再行业内等概率抽1只, 种子0-29同原版).
另报剔UNMAPPED敏感性(R1周内剔未映射再等权; W4候选剔未映射再抽)仅作报界对照, 非主判.
五线: R1同2721五线; W4同2722五线(1637口径). 中性化版各跑五线+代码末位奇偶分半每半五线;
全样本与两半都5/5才报过线候选, 否则正式过线0. 不扫阈值不换分半. 试验数见output.
"""
import csv, hashlib, json, os
from collections import Counter, defaultdict
import numpy as np, pandas as pd
from datetime import datetime
WS='/home/hatch/workspace'; W=WS+'/18w-work'; DATA=W+'/data'
OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
lines=[]
def emit(s=''): lines.append(s); print(s)

# ---- canonical申万映射 (2672配方 + 2681/2686/2692) ----
def load_csv(path,f004='F004V'):
 return [{'code':r['code'],'VARYDATE':r['VARYDATE'],'F004V':r[f004]}
         for r in csv.DictReader(open(path,encoding='utf-8'))]
sources=[]
cache=json.load(open(f'{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json'))
sources.append(('pilot2565',[{'code':c,'VARYDATE':r['VARYDATE'],'F004V':r['F004V']}
  for c,v in sorted(cache.items()) for r in v.get('sw_rows') or []]))
sources.append(('batch2_2582',load_csv(f'{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv')))
for n in (2590,2595,2599,2604,2609,2614,2619,2624,2629,2634,2639,2644):
 p=f'{WS}/helper{n}/sw_rows_{n}.csv'
 if not os.path.exists(p): p=f'{WS}/helper{n}/out/sw_rows_{n}.csv'
 sources.append((f'local{n}',load_csv(p)))
for n,rel in [(1560,'goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv'),
              (1565,'goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv')]:
 sources.append((f'done{n}',load_csv(f'{WS}/{rel}','F004V_menlei')))
for n in (2681,2686,2692):
 sources.append((f'rescue{n}',load_csv(f'{WS}/helper{n}/sw_rows_{n}.csv')))
seen=set(); allrows=[]
for label,rows in sources:
 codes=set(r['code'] for r in rows)
 assert not (codes & seen), f'overlap {label}'
 seen|=codes; allrows+=rows
 emit(f'MAP source={label} rows={len(rows)} codes={len(codes)} cum_codes={len(seen)}')
assert len(seen)==2951, len(seen)

d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
codes=[s[-6:] for s in syms]
unmapped=sorted(set(codes)-seen); assert len(unmapped)==495
uh=hashlib.sha256(','.join(unmapped).encode()).hexdigest()
emit(f'MAP canonical mapped={len(seen)}/3446 unmapped={len(unmapped)} unmapped_sha256={uh} '
     f'match2698={uh=="47b327a37969c8c7c5688a4d647db8a9e211cf464605cc3a3d08b37f75949c76"} rows={len(allrows)}')
assert uh=='47b327a37969c8c7c5688a4d647db8a9e211cf464605cc3a3d08b37f75949c76'
by_code=defaultdict(list)
for r in allrows: by_code[r['code']].append((r['VARYDATE'],r['F004V']))
for c in by_code: by_code[c].sort()
def industry(code,day):
 ind='UNMAPPED'
 for vd,f in by_code.get(code,[]):
  if vd<=day: ind=f
  else: break
 return ind

Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
def term(a): return float(np.prod([1+x for x in a])) if len(a) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def conc(counter):
 n=sum(counter.values()); sh={k:v/n for k,v in counter.most_common()}
 mapped={k:v for k,v in sh.items() if k!='UNMAPPED'}
 hhi=sum(v*v for v in sh.values())
 mx=max(mapped.items(),key=lambda x:x[1]) if mapped else (None,0)
 return dict(n=n,industries=len(counter),unmapped_n=counter.get('UNMAPPED',0),
  unmapped_share=round(sh.get('UNMAPPED',0),4),hhi_incl_unmapped=round(hhi,4),
  top5={k:round(v,4) for k,v in list(sh.items())[:5]},
  max_mapped_industry=mx[0],max_mapped_share=round(mx[1],4),
  max_share_bound=[round(mx[1],4),round(mx[1]+sh.get('UNMAPPED',0),4)])

# ================= R1 (2721冻结) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),pool=0,sig=0,trades=0)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 m=s9&t1lu&ok; bm=base&ok
 funnel['pool']+=int(s9.sum()); funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(m.sum())
 if m.sum():
  idx=np.where(m)[0]
  weeks.append(dict(friday=days[t],ret=[float(ret[i]) for i in idx],
   codes=[codes[i] for i in idx],ind=[industry(codes[i],days[t]) for i in idx],
   bench=float(np.mean(ret[bm]))))
emit(f'R1 funnel={funnel} signal_weeks={len(weeks)} {weeks[0]["friday"]}..{weeks[-1]["friday"]}')
r1_counter=Counter(i for w in weeks for i in w['ind'])
r1_conc=conc(r1_counter)
emit(f'R1_CONC {json.dumps(r1_conc,ensure_ascii=False)}')
emit(f'R1_IND_ALL {json.dumps({k:round(v/r1_conc["n"],4) for k,v in r1_counter.most_common()},ensure_ascii=False)}')
# 每周最大行业占比分布
wk_max=[]; wk_unm=[]; wk_nind=[]
for w in weeks:
 c=Counter(w['ind']); n=len(w['ind'])
 wk_max.append(max(c.values())/n); wk_unm.append(c.get('UNMAPPED',0)/n); wk_nind.append(len(c))
emit(f'R1_WEEKLY max_ind_share med={np.median(wk_max):.4f} p90={np.percentile(wk_max,90):.4f} '
     f'unmapped_share med={np.median(wk_unm):.4f} n_industries med={np.median(wk_nind):.1f} trades_per_week med={np.median([len(w["ret"]) for w in weeks]):.1f}')

def r1_cohort(w,mode,parity=None):
 items=[(r,i,c) for r,i,c in zip(w['ret'],w['ind'],w['codes'])
        if parity is None or int(c[-1])%2==parity]
 if mode=='excl_unmapped': items=[x for x in items if x[1]!='UNMAPPED']
 if not items: return None
 if mode=='neutral':
  g=defaultdict(list)
  for r,i,c in items: g[i].append(r)
  return float(np.mean([np.mean(v) for v in g.values()]))
 return float(np.mean([r for r,_,_ in items]))
def r1_stats(mode,cost=0.005,parity=None,seed=2733):
 sel=[]
 for w in weeks:
  g=r1_cohort(w,mode,parity)
  if g is not None: sel.append((w['friday'],g,w['bench']))
 wk=np.array([g-cost for _,g,_ in sel]); bn=np.array([x[2] for x in sel])
 tr,bt=term(wk),term(bn)
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[x for (f,_,_),x in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(term(v),4) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_ in sel)):
  v=[x for (f,_,_),x in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(term(v),4))
 rng=np.random.default_rng(seed)
 idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
 boot=dict(p10=round(float(np.percentile(bts,10)),4),median=round(float(np.percentile(bts,50)),4),
           p90=round(float(np.percentile(bts,90)),4))
 eq=np.cumprod(1+wk); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 # 滚动52信号周
 roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
 L=dict(L1=bool(tr>bt),L2=bool(all(s['terminal']>1 for s in seg.values())),
        L3=bool(tstat(wk)>=2),L4=bool(tr-bt>0.2),L5=bool(boot['p10']>1))
 return dict(mode=mode,cost=cost,weeks=len(sel),weekly_mean=round(float(wk.mean()),4),
  weekly_t=round(tstat(wk),4),excess_t=round(tstat(wk-bn),4),terminal=round(tr,4),
  bench=round(bt,4),max_dd=round(dd,4),segments=seg,yearly=yearly,boot=boot,
  roll52=dict(median=round(float(np.median(roll)),4),share_gt1=round(float(np.mean(roll>1)),4),
              last52=round(float(roll[-1]),4)) if len(roll) else None,
  lines=L,lines_pass=int(sum(L.values())))
r1={}
for mode in ('orig','neutral','excl_unmapped'):
 for cost in (0.0025,0.005,0.01):
  st=r1_stats(mode,cost,seed=2733+int(cost*10000)); r1[f'{mode}@{cost}']=st
  emit(f'R1 {mode} cost={cost} weeks={st["weeks"]} term={st["terminal"]} bench={st["bench"]} '
       f'wk_mean={st["weekly_mean"]} wk_t={st["weekly_t"]} exc_t={st["excess_t"]} maxDD={st["max_dd"]} '
       f'seg={st["segments"]["2021-23"]["terminal"]}/{st["segments"]["2024-26"]["terminal"]} '
       f'boot={st["boot"]} lines={st["lines_pass"]}/5')
 emit(f'R1 {mode} yearly@0.5% {json.dumps(r1[f"{mode}@0.005"]["yearly"])} roll52={json.dumps(r1[f"{mode}@0.005"]["roll52"])}')
r1_split={}
for parity,label in ((1,'odd'),(0,'even')):
 st=r1_stats('neutral',0.005,parity=parity,seed=2740+parity); r1_split[label]=st
 emit(f'R1 neutral split {label} weeks={st["weeks"]} term={st["terminal"]} wk_t={st["weekly_t"]} '
      f'seg={st["segments"]["2021-23"]["terminal"]}/{st["segments"]["2024-26"]["terminal"]} '
      f'boot_p10={st["boot"]["p10"]} lines={st["lines_pass"]}/5 {st["lines"]}')
r1_formal=1 if (r1['neutral@0.005']['lines_pass']==5 and r1_split['odd']['lines_pass']==5
                and r1_split['even']['lines_pass']==5) else 0

# ================= W4 (2722基格冻结) =================
MAIN3=('600','601','603','605','000','001','002','003')
main=np.array([c[:3] in MAIN3 for c in codes])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
di={x:i for i,x in enumerate(days)}; a,bnd=di['2021-01-04'],di['2026-11-30']
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); ew_term=float(ew_eq[-1])
LU=valid&(R>=0.095)
def w4_events(half=None):
 by={}
 hm=np.ones(N,bool) if half is None else np.array([int(c[-1])%2==half for c in codes])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5)
  ok&=~LU[en-2]
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (0.96<=op<=0.97): continue
   x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   lst.append((int(i),x,industry(codes[i],days[en-1])))
  if lst: by[en]=lst
 return by
def w4_run(by,cost,seed,mode='orig',aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1
 facs=[]; picks=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f,ind=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]
   if mode=='excl_unmapped':
    lst2=[z for z in lst if z[2]!='UNMAPPED']
    if lst2: lst=lst2
    else: lst=None
   if lst:
    if mode=='neutral':
     inds=sorted(set(z[2] for z in lst)); pick_ind=inds[int(rng.choice(len(inds)))]
     pool=[z for z in lst if z[2]==pick_ind]; i,x,ind=pool[int(rng.choice(len(pool)))]
    else:
     i,x,ind=lst[int(rng.choice(len(lst)))]
    px=O[t,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
    cur=(i,t,min(x,bb),px,f,ind); picks.append((t,i,ind))
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f,ind=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,picks
def w4_stats(by,mode,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[];allpicks=[]
 for s in seeds:
  eq,facs,picks=w4_run(by,cost,s,mode); terms.append(eq[-1]);eqs.append(eq)
  ntr.append(len(facs));allfac.append(facs);allpicks+=picks
 terms=np.array(terms)
 return dict(mode=mode,cost=cost,med=round(float(np.median(terms)),4),
  p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
  dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
  ntr_med=float(np.median(ntr)),_eqs=eqs,_facs=allfac,_picks=allpicks,_terms=terms)
def w4_slices(by,mode):
 out={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]
  out[name]=round(float(np.median([w4_run(by,0.005,sd,mode,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([w4_run(by,0.005,sd,mode,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 return out,yrs
def w4_weekly_t(eqs):
 wk={}
 for i in range(a,bnd+1):
  dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
 idx=np.array([v[-1] for v in wk.values()])
 ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[idx-a]])))
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def w4_random(entries,half=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if half is None else np.array([int(c[-1])%2==half for c in codes])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return round(float(np.median(terms)),4)
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out)
 return round(float(np.percentile(allv,10)),4),round(float(np.median(allv)),4)

by=w4_events(); cand=sum(len(v) for v in by.values())
cand_counter=Counter(z[2] for v in by.values() for z in v)
emit(f'W4 candidates={cand} entry_days={len(by)} EW={ew_term:.4f} window={days[a]}..{days[bnd]}')
w4_cand_conc=conc(cand_counter)
emit(f'W4_CAND_CONC {json.dumps(w4_cand_conc,ensure_ascii=False)}')
emit(f'W4_CAND_IND_ALL {json.dumps({k:round(v/cand,4) for k,v in cand_counter.most_common()},ensure_ascii=False)}')
w4={}; w4_detail={}
for mode in ('orig','neutral','excl_unmapped'):
 for cost in (0.0025,0.005,0.01):
  st=w4_stats(by,mode,cost); w4[f'{mode}@{cost}']=st
  emit(f'W4 {mode} cost={cost} med={st["med"]} p10={st["p10"]} p90={st["p90"]} dd={st["dd"]} ntr_med={st["ntr_med"]:.0f}')
 st=w4[f'{mode}@0.005']
 pick_counter=Counter(p[2] for p in st['_picks'])
 pc=conc(pick_counter)
 seg,yrs=w4_slices(by,mode); nw,tv,t0=w4_weekly_t(st['_eqs'])
 entries=[p[0] for p in w4_run(by,0.005,0,mode)[2]]
 rc=w4_random(entries); bp,bm=w4_boot(st['_facs'])
 L=dict(L1=bool(st['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
        L3=bool(st['p10']>1),L4=bool(st['med']-rc>0.2),L5=bool(bp>1))
 w4_detail[mode]=dict(pick_conc_pooled30seeds=pc,segments=seg,yearly=yrs,weeks=nw,
  weekly_t_vsEW=tv,weekly_t_vs0=t0,rand_ctrl=rc,rand_incr=round(st['med']-rc,4),
  boot_p10=bp,boot_med=bm,lines=L,lines_pass=int(sum(L.values())))
 emit(f'W4 {mode} pick_conc_pooled={json.dumps(pc,ensure_ascii=False)}')
 emit(f'W4 {mode} seg={seg} yearly={json.dumps(yrs)} weeks={nw} wk_t_vsEW={tv} wk_t_vs0={t0} '
      f'rand={rc} incr={round(st["med"]-rc,4)} boot_p10={bp} lines={sum(L.values())}/5 {L}')
w4_split={}
for half,label in ((1,'odd'),(0,'even')):
 byh=w4_events(half=half); st=w4_stats(byh,'neutral',0.005)
 st25=w4_stats(byh,'neutral',0.0025); st10=w4_stats(byh,'neutral',0.01)
 seg,yrs=w4_slices(byh,'neutral')
 entries=[p[0] for p in w4_run(byh,0.005,0,'neutral')[2]]
 rc=w4_random(entries,half=half); bp,bm=w4_boot(st['_facs'])
 L=dict(L1=bool(st['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
        L3=bool(st['p10']>1),L4=bool(st['med']-rc>0.2),L5=bool(bp>1))
 w4_split[label]=dict(cand=sum(len(v) for v in byh.values()),med025=st25['med'],med05=st['med'],
  med10=st10['med'],p10=st['p10'],p90=st['p90'],dd=st['dd'],ntr_med=st['ntr_med'],
  segments=seg,rand_ctrl=rc,rand_incr=round(st['med']-rc,4),boot_p10=bp,
  lines=L,lines_pass=int(sum(L.values())))
 emit(f'W4 neutral split {label} cand={w4_split[label]["cand"]} med025={st25["med"]} med05={st["med"]} '
      f'med10={st10["med"]} p10={st["p10"]} dd={st["dd"]} seg={seg} rand={rc} '
      f'incr={round(st["med"]-rc,4)} boot_p10={bp} lines={sum(L.values())}/5 {L}')
w4_formal=1 if (w4_detail['neutral']['lines_pass']==5 and w4_split['odd']['lines_pass']==5
                and w4_split['even']['lines_pass']==5) else 0
formal=1 if (r1_formal or w4_formal) else 0
emit(f'TRIALS configs=2策略x(原版+行业等权中性+剔UNMAPPED敏感性)x3成本; R1 bootstrap4000/格; '
     f'W4种子0-29/格+随机对照30+重抽500x30; 奇偶分半各1; 不扫阈值不换分半; 累计试验精确数未核实')
emit(f'formal_pass={formal} r1_neutral_formal={r1_formal} w4_neutral_formal={w4_formal}')
def clean(o):
 if isinstance(o,dict): return {k:clean(v) for k,v in o.items() if not k.startswith('_')}
 if isinstance(o,(np.floating,)): return float(o)
 if isinstance(o,(np.integer,)): return int(o)
 return o
res=dict(meta=dict(task='2733 industry concentration R1/W4 neutral',formal_pass=formal,
  r1_formal=r1_formal,w4_formal=w4_formal,
  map='canonical 2951/3446 unmapped495 sha match2698',method='industry-equal-weight (UNMAPPED own bucket)'),
 r1_funnel=funnel,r1_conc=r1_conc,r1={k:clean(v) for k,v in r1.items()},r1_split=r1_split,
 w4_candidates=cand,w4_cand_conc=w4_cand_conc,ew_term=round(ew_term,4),
 w4={k:clean(v) for k,v in w4.items()},w4_detail=w4_detail,w4_split=w4_split)
json.dump(res,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
open(f'{OUT}/output.txt','w').write('\n'.join(lines)+'\n')
