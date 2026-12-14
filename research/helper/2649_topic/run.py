#!/usr/bin/env python3
"""2649 R1 pool-split frozen forward test, 2025-07+ only.
Frozen R1 definition source: helper-dynamic-adjust-20261211/report.md R1 row +
43_pool_split_tradable_prereg.md (2026-12-11) + 18w-work/43_pool_split_tradable.py.
S9 main A: Friday pool lu40>=6 & ret20>=0 (BASE: main-board, C[t]>=3, non-ST[t] PIT,
R[t]<0.095); t+1 limit-up R>=0.095 (ST 0.048); buy t+2 open (skip sealed/missing open,
100-share lot vs 10000); exit en+5 close, defer on missing/limit-down close.
S2 (lu40>=11) diagnostic only. Forward: Friday t>=2025-07-01, exit<=data end.
Weekly equal-weight = mean trade net return per signal Friday, compounded.
Benchmark: same Fridays, main-board BASE-eligible equal weight, same t+2 open->en+5 close.
Forward five lines (mapped from prereg five, stated before results in report):
 L1 terminal(0.5%)>benchmark gross terminal; L2 2025H2 & 2026 terminals>1;
 L3 weekly net t>=2; L4 terminal-benchmark>0.2; L5 bootstrap weekly p10 terminal>1.
Split-half: code last digit odd/even, each half same five lines. No threshold scan.
"""
import hashlib, json, os
import numpy as np
from datetime import datetime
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
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2025-07-01' and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
weeks=[]  # per friday dict
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0); s2=base&(lu40>=11)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32))
 ok=entry_ok&okc&(ex>en)
 def trades(pool):
  out=[]
  for i in np.where(pool&t1lu&ok)[0]:
   ep=O[en,i]; sh=int(10000//(ep*100))*100
   if sh<=0: continue
   out.append(dict(sym=syms[i],code=syms[i][-6:],r=float(C[ex[i],i]/ep-1),
                   r_anchor=float(C[ex[i],i]/C[t+1,i]-1),en=days[en],ex=days[ex[i]],hold=int(ex[i]-en)))
  return out
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1)) if bench_mask.sum() else None
 weeks.append(dict(friday=days[t],bench=bench,bench_n=int(bench_mask.sum()),
                   s9_pool=int(s9.sum()),s2_pool=int(s2.sum()),
                   s9_sig=int((s9&t1lu).sum()),s2_sig=int((s2&t1lu).sum()),
                   S9=trades(s9),S2=trades(s2)))
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(sel_weeks,cost=0.005,seed=2649):
 """sel_weeks: list of (friday, [trade r...], bench) signal weeks only"""
 wk=[float(np.mean(rs))-cost for _,rs,_ in sel_weeks]
 bn=[b for _,_,b in sel_weeks]; exc=[w-b for w,b in zip(wk,bn)]
 term=float(np.prod([1+w for w in wk])) if wk else None
 bterm=float(np.prod([1+b for b in bn])) if bn else None
 seg={}
 for nm,cond in [('2025H2',lambda x:x<'2026-01-01'),('2026',lambda x:x>='2026-01-01')]:
  v=[w for (f,_,_),w in zip(sel_weeks,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4) if v else None)
 rng=np.random.default_rng(seed); boot=None
 if wk:
  idx=rng.integers(0,len(wk),size=(10000,len(wk)))
  bt=np.prod(1+np.asarray(wk)[idx],axis=1); boot=round(float(np.percentile(bt,10)),4)
 eq=np.cumprod([1+w for w in wk]) if wk else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 allr=[r-cost for _,rs,_ in sel_weeks for r in rs]
 lines=dict(L1_term_gt_bench=bool(term and bterm and term>bterm),
  L2_both_seg_gt1=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3_weekly_t_ge2=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4_term_minus_bench_gt02=bool(term and bterm and term-bterm>0.2),
  L5_boot_p10_gt1=bool(boot and boot>1))
 return dict(signal_weeks=len(sel_weeks),trades=len(allr),
  weekly_net_mean=round(float(np.mean(wk)),4) if wk else None,
  weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  excess_mean=round(float(np.mean(exc)),4) if exc else None,
  excess_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  terminal=round(term,4) if term else None,bench_terminal_gross=round(bterm,4) if bterm else None,
  term_minus_bench=round(term-bterm,4) if term and bterm else None,
  max_dd_weekly=round(dd,4) if dd is not None else None,segments=seg,boot_p10=boot,
  event_net_mean=round(float(np.mean(allr)),4) if allr else None,
  event_net_median=round(float(np.median(allr)),4) if allr else None,
  event_win=round(float(np.mean(np.asarray(allr)>0)),4) if allr else None,
  lines=lines,lines_pass=int(sum(lines.values())))
def sel(pool,parity=None):
 out=[]
 for w in weeks:
  rs=[tr['r'] for tr in w[pool] if parity is None or int(tr['code'][-1])%2==parity]
  if rs: out.append((w['friday'],rs,w['bench']))
 return out
res=dict(meta=dict(task='2649 R1 frozen forward 2025-07+',formal_pass=0,
 source='helper-dynamic-adjust-20261211/report.md R1; 43_pool_split_tradable_prereg.md; 18w-work/43_pool_split_tradable.py',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fridays_total=len(fridays),friday_first=days[fridays[0]],friday_last=days[fridays[-1]],
 funnel=dict(s9_pool=sum(w['s9_pool'] for w in weeks),s9_sig=sum(w['s9_sig'] for w in weeks),
             s9_trades=sum(len(w['S9']) for w in weeks),s2_pool=sum(w['s2_pool'] for w in weeks),
             s2_sig=sum(w['s2_sig'] for w in weeks),s2_trades=sum(len(w['S2']) for w in weeks)),
 trials='1 frozen rule (S9-A) + S2 diagnostic + 3 costs + odd/even split; no scan'))
for pool in ('S9','S2'):
 res[pool]=dict(costs={str(c):stats(sel(pool),c) for c in (0.0025,0.005,0.01)},
                odd=stats(sel(pool,1)),even=stats(sel(pool,0)))
res['formal_pass']=int(res['S9']['costs']['0.005']['lines_pass']==5
                       and res['S9']['odd']['lines_pass']==5 and res['S9']['even']['lines_pass']==5)
res['meta']['formal_pass']=res['formal_pass']
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2649 R1 frozen forward fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} data_end={days[-1]}")
emit(f"funnel {json.dumps(res['meta']['funnel'])}")
for pool in ('S9','S2'):
 for c,st in res[pool]['costs'].items():
  emit(f"{pool} cost={c} weeks={st['signal_weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal_gross']} diff={st['term_minus_bench']} maxDD={st['max_dd_weekly']} seg={st['segments']} boot_p10={st['boot_p10']} ev_mean={st['event_net_mean']} ev_med={st['event_net_median']} win={st['event_win']} lines={st['lines_pass']}/5 {st['lines']}")
 for nm in ('odd','even'):
  st=res[pool][nm]
  emit(f"{pool} {nm} cost=0.005 weeks={st['signal_weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal_gross']} diff={st['term_minus_bench']} seg={st['segments']} boot_p10={st['boot_p10']} ev_mean={st['event_net_mean']} ev_med={st['event_net_median']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"formal_pass={res['formal_pass']}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
