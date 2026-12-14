#!/usr/bin/env python3
"""2656 Monthly seasonality / year-end effect diagnostic.
Manifest (frozen before run): data cache_full5_v2.npz + bs_aligned_v2.npz (SHA asserted);
universe main-board 3446 incl delisted, PIT isST, Friday C>=3, non-ST, Friday R<0.095;
R1 = frozen S9 from 2649 (lu40>=6 & ret20>=0, t+1 limit-up, buy t+2 open skip sealed/
missing/100-share-lot-vs-10000, exit en+5 close defer missing/limit-down); benchmark =
same Fridays, BASE-eligible equal weight, same t+2 open -> en+5 close, gross.
Fridays 2021-01-01.. last with exit in data. Month = Friday signal month.
CNY window: derived from trading calendar only - per year 2021-2026 the Jan/Feb gap
>=8 calendar days (assert exactly 1/yr); pre = Friday t with 0<=last_pre_idx-t<10,
post = Friday t with 0<=t-first_post_idx<10 (trading days). One window, no scan.
Tests counted: 2 series x 12 months vs 0 (24) + 2 series x 5 targeted contrasts
(Dec vs rest, Jan vs rest, preCNY vs rest, postCNY vs rest, pre vs post; Welch) (10)
+ 2 one-way ANOVA across months = 36. Bonferroni alpha=0.05/36. No threshold scan,
no picking the best month into a rule. Diagnostic only, formal_pass=0.
Weekly windows Tue(t+2)->Tue(t+7) abut, do not overlap. t = naive iid t.
"""
import hashlib, json, os
import numpy as np
from datetime import datetime, date
from scipy import stats as st
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
# CNY gaps from calendar
ds=[date.fromisoformat(x) for x in days]; cny=[]
for y in range(2021,2027):
 cand=[((ds[i]-ds[i-1]).days,i-1,i) for i in range(1,T)
       if ds[i-1].year==y and ds[i-1].month in (1,2) and (ds[i]-ds[i-1]).days>=8]
 assert len(cand)==1,(y,cand)
 g,pre,post=cand[0]; cny.append(dict(year=y,gap_days=g,last_pre=days[pre],first_post=days[post],pre_idx=pre,post_idx=post))
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32))
 ok=entry_ok&okc&(ex>en)
 tr=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  tr.append(float(C[ex[i],i]/ep-1))
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1))
 tag='other'
 for c in cny:
  if 0<=c['pre_idx']-t<10: tag='preCNY'
  if 0<=t-c['post_idx']<10: tag='postCNY'
 weeks.append(dict(friday=days[t],month=int(days[t][5:7]),year=int(days[t][:4]),tag=tag,
   bench=bench,bench_n=int(bench_mask.sum()),s9_pool=int(s9.sum()),s9_sig=int((s9&t1lu).sum()),
   trades=len(tr),r1_gross=float(np.mean(tr)) if tr else None))
def summ(a):
 a=np.asarray([x for x in a if x is not None],float)
 if len(a)<2: return dict(n=int(len(a)),mean=round(float(a.mean()),4) if len(a) else None,sd=None,t=None,p=None)
 t=float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a))))
 return dict(n=int(len(a)),mean=round(float(a.mean()),4),sd=round(float(a.std(ddof=1)),4),
             t=round(t,4),p=round(float(2*st.t.sf(abs(t),len(a)-1)),6))
def welch(a,b):
 a=np.asarray(a,float); b=np.asarray(b,float)
 r=st.ttest_ind(a,b,equal_var=False)
 return dict(n1=int(len(a)),mean1=round(float(a.mean()),4),n2=int(len(b)),mean2=round(float(b.mean()),4),
             diff=round(float(a.mean()-b.mean()),4),t=round(float(r.statistic),4),p=round(float(r.pvalue),6))
COST=0.005
for w in weeks: w['r1']=None if w['r1_gross'] is None else w['r1_gross']-COST
sig=[w for w in weeks if w['r1'] is not None]
res=dict(meta=dict(task='2656 monthly seasonality bench vs R1(S9)',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2 PIT isST',
 fridays=len(weeks),friday_first=weeks[0]['friday'],friday_last=weeks[-1]['friday'],
 funnel=dict(s9_pool=sum(w['s9_pool'] for w in weeks),s9_sig=sum(w['s9_sig'] for w in weeks),
             trades=sum(w['trades'] for w in weeks),signal_weeks=len(sig)),
 trials='24 month-vs-0 + 10 targeted Welch + 2 ANOVA = 36; Bonferroni alpha=0.001389; no scan',
 cny=[{k:v for k,v in c.items() if not k.endswith('_idx')} for c in cny]))
res['overall']=dict(bench=summ([w['bench'] for w in weeks]),r1_net05=summ([w['r1'] for w in sig]),
 bench_terminal_gross=round(float(np.prod([1+w['bench'] for w in weeks])),4),
 r1_terminal_by_cost={str(c):round(float(np.prod([1+w['r1_gross']-c for w in sig])),4) for c in (0.0025,0.005,0.01)},
 r1_mean_by_cost={str(c):round(float(np.mean([w['r1_gross']-c for w in sig])),4) for c in (0.0025,0.005,0.01)},
 bench_maxdd=round(float((lambda eq:(eq/np.maximum.accumulate(eq)-1).min())(np.cumprod([1+w['bench'] for w in weeks]))),4),
 r1_maxdd05=round(float((lambda eq:(eq/np.maximum.accumulate(eq)-1).min())(np.cumprod([1+w['r1'] for w in sig]))),4))
res['by_month']={}
for m in range(1,13):
 bw=[w for w in weeks if w['month']==m]; sw=[w for w in sig if w['month']==m]
 res['by_month'][str(m)]=dict(bench=summ([w['bench'] for w in bw]),r1=summ([w['r1'] for w in sw]),
   r1_trades=sum(w['trades'] for w in sw),
   excess_mean_sameweeks=round(float(np.mean([w['r1']-w['bench'] for w in sw])),4) if sw else None)
for name,key in [('bench','bench'),('r1','r1')]:
 groups=[[w[key] for w in (weeks if key=='bench' else sig) if w['month']==m] for m in range(1,13)]
 f=st.f_oneway(*groups); res.setdefault('anova',{})[name]=dict(F=round(float(f.statistic),4),p=round(float(f.pvalue),6))
def contrast(name,sel):
 out={}
 for sname,pool,key in [('bench',weeks,'bench'),('r1',sig,'r1')]:
  a=[w[key] for w in pool if sel(w)]; bb=[w[key] for w in pool if not sel(w)]
  out[sname]=welch(a,bb)
 res.setdefault('contrasts',{})[name]=out
contrast('dec_vs_rest',lambda w:w['month']==12)
contrast('jan_vs_rest',lambda w:w['month']==1)
contrast('preCNY_vs_rest',lambda w:w['tag']=='preCNY')
contrast('postCNY_vs_rest',lambda w:w['tag']=='postCNY')
# pre vs post direct
res['contrasts']['pre_vs_post']=dict(
 bench=welch([w['bench'] for w in weeks if w['tag']=='preCNY'],[w['bench'] for w in weeks if w['tag']=='postCNY']),
 r1=welch([w['r1'] for w in sig if w['tag']=='preCNY'],[w['r1'] for w in sig if w['tag']=='postCNY']))
res['cny_groups']={tag:dict(bench=summ([w['bench'] for w in weeks if w['tag']==tag]),
 r1=summ([w['r1'] for w in sig if w['tag']==tag]),
 r1_trades=sum(w['trades'] for w in sig if w['tag']==tag)) for tag in ('preCNY','postCNY','other')}
# stability segments for targeted groups (descriptive, no new tests)
res['segments']={}
for seg,cond in [('2021-23',lambda w:w['year']<=2023),('2024-26',lambda w:w['year']>=2024)]:
 res['segments'][seg]=dict(
  bench=summ([w['bench'] for w in weeks if cond(w)]),r1=summ([w['r1'] for w in sig if cond(w)]),
  dec_bench_mean=round(float(np.mean([w['bench'] for w in weeks if cond(w) and w['month']==12])),4),
  jan_bench_mean=round(float(np.mean([w['bench'] for w in weeks if cond(w) and w['month']==1])),4),
  dec_r1_mean=(round(float(np.mean([w['r1'] for w in sig if cond(w) and w['month']==12])),4)
               if any(cond(w) and w['month']==12 for w in sig) else None),
  jan_r1_mean=(round(float(np.mean([w['r1'] for w in sig if cond(w) and w['month']==1])),4)
               if any(cond(w) and w['month']==1 for w in sig) else None))
res['yearly']={str(y):dict(bench=summ([w['bench'] for w in weeks if w['year']==y]),
 r1=summ([w['r1'] for w in sig if w['year']==y])) for y in range(2021,2027)}
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2656 monthly seasonality fridays={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} signal_weeks={len(sig)} funnel={res['meta']['funnel']}")
emit(f"cny_gaps={res['meta']['cny']}")
emit(f"overall {json.dumps(res['overall'])}")
emit("month bench_n bench_mean bench_t bench_p | r1_weeks r1_trades r1_mean_net05 r1_t r1_p | excess_mean_sameweeks")
for m in range(1,13):
 x=res['by_month'][str(m)]; bb,rr=x['bench'],x['r1']
 emit(f"{m:02d} {bb['n']} {bb['mean']} {bb['t']} {bb['p']} | {rr['n']} {x['r1_trades']} {rr['mean']} {rr['t']} {rr['p']} | {x['excess_mean_sameweeks']}")
emit(f"anova {json.dumps(res['anova'])} bonferroni_alpha=0.001389 tests=36")
for k,v in res['contrasts'].items(): emit(f"contrast {k} {json.dumps(v)}")
for k,v in res['cny_groups'].items(): emit(f"cny_group {k} {json.dumps(v)}")
for k,v in res['segments'].items(): emit(f"segment {k} {json.dumps(v)}")
for k,v in res['yearly'].items(): emit(f"year {k} {json.dumps(v)}")
emit("formal_pass=0 diagnostic only")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
