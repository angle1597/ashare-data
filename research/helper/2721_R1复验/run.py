#!/usr/bin/env python3
"""2721 R1 pool-split full-sample re-verification (paper only, no orders).
Frozen definition reused verbatim from 2649/2654/2663 (43_pool_split_tradable_prereg
2026-12-11): Friday S9 pool = main-board 3446 incl delisted, PIT non-ST (bs_aligned_v2),
C>=3, Friday not limit-up (R<9.5%), lu40>=6 (limit-ups prior 40d, ST 4.8%/non-ST 9.5%),
ret20>=0; signal t+1 limit-up; buy t+2 open (skip sealed/missing, 100-share lot<=10000);
exit en+5 close, defer missing/limit-down (<= -9.5%); T+1 executable. No parameter change.
Weekly cohort = mean trade gross return - cost, compounded over signal weeks
(adjacent cohorts overlap 1 day at en+5, same convention as 2649/2654/2663, t unadjusted).
Costs 0.25/0.5/1%. Control 1 (task): same-pool random - each signal Friday draw n_t
(actual trade count) without replacement from that Friday's S9-pool tradable returns
(same t+2 open -> en+5 close executable window), 1000 reps seed 2721, cost 0.5%.
Control 2 (five-line bench, as 2649/2654): main-board BASE-eligible equal weight,
same weeks/window, gross (stricter for strategy).
Five lines (2649 mapping): L1 term>bench; L2 both segments 2021-23/2024-26 >1;
L3 weekly net t>=2; L4 term-bench>0.2; L5 bootstrap weekly resample 4000x p10 term>1.
Split-half gate: code-last-digit odd/even, each half five lines; formal pass only if
full 5/5 AND both halves 5/5, else downgrade to observation. No re-split, no scan.
Rolling: 52-signal-week rolling terminals (step 1) + 2025-07+ forward segment;
full sample is in-sample for the frozen rule's origin, rolling windows are NOT true OOS
(labelled as such). Trials: 1 frozen rule + 3 costs + 1000 random + bootstrap + split.
Data: cache_full5_v2 + bs_aligned_v2, SHA asserted as in 2649/2654/2663.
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
jdx=np.arange(N)
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0)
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
 m=s9&t1lu&ok; bm=base&ok; pm=s9&ok
 funnel['pool']+=int(s9.sum()); funnel['pool_tradable']+=int(pm.sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(m.sum())
 if m.sum():
  weeks.append(dict(friday=days[t],rule=[float(x) for x in ret[m]],
   codes=[syms[i][-6:] for i in np.where(m)[0]],
   pool=ret[pm].astype(float),bench=float(np.mean(ret[bm]))))
def term(cohorts): return float(np.prod([1+c for c in cohorts])) if len(cohorts) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(sel,cost=0.005,seed=2721):
 """sel: list of (friday, gross_cohort_mean, bench_gross, ntrades)"""
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr=term(wk); bt=term(bn)
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(term(v),4) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(term(v),4))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=round(float(np.percentile(bts,10)),4),median=round(float(np.percentile(bts,50)),4),
            p90=round(float(np.percentile(bts,90)),4))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 lines=dict(L1=bool(tr and bt and tr>bt),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(tr and bt and tr-bt>0.2),L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_net_mean=round(float(np.mean(wk)),4),weekly_t=round(tstat(wk),4),
  excess_mean=round(float(np.mean(exc)),4),excess_t=round(tstat(exc),4),
  terminal=round(tr,4),bench_terminal=round(bt,4),term_minus_bench=round(tr-bt,4),
  max_dd=round(dd,4),segments=seg,yearly=yearly,boot=boot,lines=lines,
  lines_pass=int(sum(lines.values())))
full=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
costs={str(c):stats(full,c,seed=2721+i) for i,c in enumerate((0.0025,0.005,0.01))}
base=costs['0.005']
# same-pool random control, 0.5%
rng=np.random.default_rng(2721); REPS=1000; rand_terms=np.empty(REPS); rand_wk_mean=np.empty(REPS)
for r in range(REPS):
 cohorts=[float(np.mean(rng.choice(w['pool'],size=len(w['rule']),replace=False)))-0.005 for w in weeks]
 rand_terms[r]=term(cohorts); rand_wk_mean[r]=float(np.mean(cohorts))
pct=float(np.mean(rand_terms<base['terminal'])*100)
p_ge=float((np.sum(rand_terms>=base['terminal'])+1)/(REPS+1))
random_ctrl=dict(reps=REPS,seed=2721,term_p5=round(float(np.percentile(rand_terms,5)),4),
 term_p10=round(float(np.percentile(rand_terms,10)),4),
 term_p50=round(float(np.percentile(rand_terms,50)),4),
 term_p90=round(float(np.percentile(rand_terms,90)),4),
 term_p95=round(float(np.percentile(rand_terms,95)),4),
 term_min=round(float(rand_terms.min()),4),term_max=round(float(rand_terms.max()),4),
 weekly_mean_p50=round(float(np.percentile(rand_wk_mean,50)),4),
 rule_percentile=round(pct,2),p_random_ge_rule=round(p_ge,4))
# split-half odd/even, each five lines
def split(parity,seed):
 sel=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return stats(sel,0.005,seed=seed)
odd=split(1,2722); even=split(0,2723)
formal=1 if (base['lines_pass']==5 and odd['lines_pass']==5 and even['lines_pass']==5) else 0
# rolling 52-signal-week terminals + forward segment
wk=np.array([g-0.005 for _,g,_,_ in full])
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
fwd=[(f,g,bn,n) for f,g,bn,n in full if f>='2025-07-01']
rolling=dict(window_signal_weeks=52,n_windows=int(len(roll)),
 term_min=round(float(roll.min()),4),term_p10=round(float(np.percentile(roll,10)),4),
 term_median=round(float(np.percentile(roll,50)),4),term_p90=round(float(np.percentile(roll,90)),4),
 term_max=round(float(roll.max()),4),share_gt1=round(float(np.mean(roll>1)),4),
 last52_term=round(float(roll[-1]),4),
 forward_2025_07=dict(weeks=len(fwd),terminal=round(term([g-0.005 for _,g,_,_ in fwd]),4),
  bench_terminal=round(term([bn for _,_,bn,_ in fwd]),4)))
res=dict(meta=dict(task='2721 R1 pool-split full-sample re-verification',formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 funnel=funnel,signal_weeks=len(weeks),first=weeks[0]['friday'],last=weeks[-1]['friday'],
 trials='1 frozen rule + 3 costs + 1000 same-pool random (seed2721) + bootstrap4000 + odd/even split; no threshold scan, no re-split'),
 costs=costs,random_same_pool=random_ctrl,split=dict(odd=odd,even=even),
 rolling=rolling,formal_pass=formal)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2721 R1 full-sample fridays={funnel['fridays']} pool={funnel['pool']} pool_tradable={funnel['pool_tradable']} sig={funnel['sig']} trades={funnel['trades']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} data_end={days[-1]}")
for c,st in costs.items():
 emit(f"cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} diff={st['term_minus_bench']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"yearly@0.5% {json.dumps(base['yearly'])}")
emit(f"random_same_pool1000 {json.dumps(random_ctrl)}")
for nm,st in (('odd',odd),('even',even)):
 emit(f"split {nm} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"rolling {json.dumps(rolling)}")
emit(f"formal_pass={formal}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
