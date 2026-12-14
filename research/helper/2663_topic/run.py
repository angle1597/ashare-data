#!/usr/bin/env python3
"""2663 permutation control: R1 S9 vs random picks, same count/holding per week.
Manifest frozen: cache_full5_v2+bs_aligned_v2 SHA asserted (as 2649); universe main-board
3446 incl delisted PIT isST; S9 pool lu40>=6 & ret20>=0 Friday, base C>=3 non-ST not LU;
t+1 limit-up; buy t+2 open skip sealed/missing/100sh>10000; exit en+5 close defer
missing/limit-down; cost 0.5% round-trip per cohort. Weekly cohort = mean trade r - cost,
compounded over signal weeks (same convention as 2649/2654 base).
Random: each signal Friday draw n_t (actual trade count) without replacement from that
Friday's BASE-eligible tradable returns (same entry/exit), 1000 reps, seed 2663.
Also odd/even split of rule terminal for reference. Diagnostic, formal_pass=0.
Trials: 1 rule + 1000 random reps, no threshold scan.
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
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N); COST=0.005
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
  weeks.append(dict(friday=days[t],rule=[float(x) for x in ret[m]],
   codes=[syms[i][-6:] for i in np.where(m)[0]],
   elig=ret[bm].astype(float),bench=float(np.mean(ret[bm]))))
def term(cohorts): return float(np.prod([1+c for c in cohorts]))
rule_wk=[float(np.mean(w['rule']))-COST for w in weeks]
rule_term=term(rule_wk)
bench_term=term([w['bench'] for w in weeks])  # gross, all signal weeks
rng=np.random.default_rng(2663); REPS=1000; rand_terms=np.empty(REPS)
for r in range(REPS):
 cohorts=[float(np.mean(rng.choice(w['elig'],size=len(w['rule']),replace=False)))-COST for w in weeks]
 rand_terms[r]=term(cohorts)
pct=float(np.mean(rand_terms<rule_term)*100)
p_ge=float((np.sum(rand_terms>=rule_term)+1)/(REPS+1))  # one-sided: random >= rule
def split(parity):
 wk=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: wk.append(float(np.mean(rs))-COST)
 return dict(weeks=len(wk),terminal=round(term(wk),4))
res=dict(meta=dict(task='2663 permutation random-pick control R1 S9',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2 PIT isST',
 funnel=funnel,signal_weeks=len(weeks),first=weeks[0]['friday'],last=weeks[-1]['friday'],
 trials='1 frozen rule + 1000 random reps seed2663, no scan'),
 rule_terminal=round(rule_term,4),bench_terminal_gross=round(bench_term,4),
 rule_weekly_mean=round(float(np.mean(rule_wk)),4),
 random=dict(reps=REPS,term_p5=round(float(np.percentile(rand_terms,5)),4),
  term_p50=round(float(np.percentile(rand_terms,50)),4),
  term_p95=round(float(np.percentile(rand_terms,95)),4),
  term_min=round(float(rand_terms.min()),4),term_max=round(float(rand_terms.max()),4),
  rule_percentile=round(pct,2),p_random_ge_rule=round(p_ge,4)),
 odd=split(1),even=split(0))
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2663 permutation fridays={funnel['fridays']} pool={funnel['pool']} sig={funnel['sig']} trades={funnel['trades']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']}")
emit(f"rule_terminal@0.5%={res['rule_terminal']} weekly_mean={res['rule_weekly_mean']} bench_gross={res['bench_terminal_gross']}")
emit(f"random1000 term p5={res['random']['term_p5']} p50={res['random']['term_p50']} p95={res['random']['term_p95']} min={res['random']['term_min']} max={res['random']['term_max']}")
emit(f"rule_percentile={res['random']['rule_percentile']} p_random_ge_rule={res['random']['p_random_ge_rule']}")
emit(f"odd={res['odd']} even={res['even']} formal_pass=0")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
