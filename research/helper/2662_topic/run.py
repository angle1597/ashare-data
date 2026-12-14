#!/usr/bin/env python3
"""2662 Circular block bootstrap CI for R1 S9 weekly net returns.
Manifest (frozen before run): data cache_full5_v2.npz + bs_aligned_v2.npz (SHA asserted);
universe main-board 3446 incl delisted, PIT isST, Friday C>=3, non-ST, Friday R<0.095;
R1 = frozen S9 from 2649 (lu40>=6 & ret20>=0; t+1 limit-up; buy t+2 open, skip sealed/
missing/100-share-lot-vs-10000; exit en+5 close, defer missing/limit-down; T+1 executable).
Fridays >=2021-01-01, t>=40, exit in data. Weekly series = signal weeks only
(weekly equal-weight trade mean minus cost; no-signal weeks excluded, same as 2656/2657).
Benchmark = same signal Fridays, BASE-eligible equal weight, same t+2 open->en+5 close, gross.
Bootstrap (task-fixed, no scan): circular block bootstrap, block length L=4 weeks,
B=1000 replicates, seed=2662; each replicate draws ceil(n/4) block starts uniform on
0..n-1, concatenates wrapped blocks (indices mod n), truncates to n weeks.
Paired: R1 net (0.5% cost) and benchmark gross share the same block indices.
Terminal = prod(1+r*); annualized = terminal^(52/n)-1 (n signal weeks).
Report 5/50/95 percentiles; judge lower bound p5 terminal > 1 or not.
Trials=1 bootstrap config (L,B,seed task-fixed) + 3 costs + odd/even split terminals.
Diagnostic only; formal_pass=0 regardless (no five-line pass claim from a CI).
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
  tr.append((syms[i][-6:],float(C[ex[i],i]/ep-1)))
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1))
 weeks.append(dict(friday=days[t],bench=bench,s9_pool=int(s9.sum()),
                   s9_sig=int((s9&t1lu).sum()),trades=tr))
sig=[w for w in weeks if w['trades']]
n=len(sig)
gross=np.array([np.mean([r for _,r in w['trades']]) for w in sig])
bench=np.array([w['bench'] for w in sig])
def term(a): return float(np.prod(1+np.asarray(a,float)))
def ann(tv,nn): return float(tv**(52.0/nn)-1) if tv>0 else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a))))
def maxdd(a):
 eq=np.cumprod(1+np.asarray(a,float)); return float((eq/np.maximum.accumulate(eq)-1).min())
def r6(x): return round(float(x),6) if x is not None else None
def r4(x): return round(float(x),4) if x is not None else None
costs={}
for c in (0.0025,0.005,0.01):
 wk=gross-c
 costs[str(c)]=dict(terminal=r6(term(wk)),annualized=r4(ann(term(wk),n)),
                    weekly_mean=r4(wk.mean()),weekly_t=r4(tstat(wk)),max_dd=r4(maxdd(wk)))
net=gross-0.005
exc=net-bench
seg={}
for nm,cond in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]:
 v=[net[i] for i,w in enumerate(sig) if cond(int(w['friday'][:4]))]
 seg[nm]=dict(weeks=len(v),terminal=r4(term(v)))
yearly={}
for y in range(2021,2027):
 v=[net[i] for i,w in enumerate(sig) if int(w['friday'][:4])==y]
 if v: yearly[str(y)]=dict(weeks=len(v),terminal=r4(term(v)))
def acf(a,lag):
 a=np.asarray(a,float); x=a-a.mean()
 return float((x[:-lag]*x[lag:]).sum()/(x*x).sum())
autocorr={f'lag{k}':r4(acf(net,k)) for k in (1,2,3,4)}
autocorr_bench={f'lag{k}':r4(acf(bench,k)) for k in (1,2,3,4)}
# odd/even split-half terminals (gate context only, no pass claim)
split={}
for nm,par in [('odd',1),('even',0)]:
 wk=[]
 for w in sig:
  rs=[r for code,r in w['trades'] if int(code[-1])%2==par]
  if rs: wk.append(np.mean(rs)-0.005)
 split[nm]=dict(weeks=len(wk),trades=int(sum(1 for w in sig for code,_ in w['trades'] if int(code[-1])%2==par)),
                terminal=r6(term(wk)),weekly_t=r4(tstat(wk)))
# circular block bootstrap, paired
L,B,seed=4,1000,2662
rng=np.random.default_rng(seed)
nblocks=int(np.ceil(n/L))
starts=rng.integers(0,n,size=(B,nblocks))
idx=(starts[:,:,None]+np.arange(L)[None,None,:]).reshape(B,nblocks*L)[:,:n]%n
assert idx.shape==(B,n)
bt_r1=np.prod(1+net[idx],axis=1)
bt_bm=np.prod(1+bench[idx],axis=1)
def quant(bt):
 return dict(p5=r6(np.percentile(bt,5)),p50=r6(np.percentile(bt,50)),p95=r6(np.percentile(bt,95)),
             ann_p5=r4(ann(float(np.percentile(bt,5)),n)),ann_p50=r4(ann(float(np.percentile(bt,50)),n)),
             ann_p95=r4(ann(float(np.percentile(bt,95)),n)),
             prob_term_gt1=r4(float(np.mean(bt>1))))
boot=dict(L=L,B=B,seed=seed,method='circular block, starts uniform 0..n-1, wrap mod n, truncate to n, paired indices',
          n_weeks=n,n_blocks_per_rep=nblocks,
          r1_net05=quant(bt_r1),bench_gross=quant(bt_bm),
          prob_r1_term_gt_bench=r4(float(np.mean(bt_r1>bt_bm))),
          ratio_p5=r6(np.percentile(bt_r1/bt_bm,5)),ratio_p50=r6(np.percentile(bt_r1/bt_bm,50)),
          ratio_p95=r6(np.percentile(bt_r1/bt_bm,95)),
          lower_bound_p5_gt1=bool(np.percentile(bt_r1,5)>1))
res=dict(meta=dict(task='2662 circular block bootstrap R1 S9 weekly net',formal_pass=0,
 source='2649 frozen S9 (helper-dynamic-adjust-20261211 prereg); full-sample series as 2656/2657',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fridays=len(fridays),friday_first=days[fridays[0]],friday_last=days[fridays[-1]],
 funnel=dict(s9_pool=sum(w['s9_pool'] for w in weeks),s9_sig=sum(w['s9_sig'] for w in weeks),
             trades=sum(len(w['trades']) for w in weeks),signal_weeks=n),
 trials='1 bootstrap config (L=4,B=1000,seed=2662 task-fixed) + 3 costs + odd/even terminals; no block-length scan'),
 costs=costs,bench=dict(terminal_same_weeks=r4(term(bench)),annualized=r4(ann(term(bench),n)),
   weekly_mean=r4(bench.mean()),weekly_t=r4(tstat(bench)),max_dd=r4(maxdd(bench)),
   excess_mean=r4(exc.mean()),excess_t=r4(tstat(exc)),term_minus_bench=r4(term(net)-term(bench))),
 segments=seg,yearly=yearly,autocorr_r1=autocorr,autocorr_bench=autocorr_bench,
 split_half=split,bootstrap=boot,formal_pass=0)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2662 circular block bootstrap fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} data_end={days[-1]} funnel={json.dumps(res['meta']['funnel'])}")
for c,st in costs.items():
 emit(f"R1 cost={c} weeks={n} wk_mean={st['weekly_mean']} wk_t={st['weekly_t']} term={st['terminal']} ann={st['annualized']} maxDD={st['max_dd']}")
emit(f"bench_gross same_weeks term={res['bench']['terminal_same_weeks']} ann={res['bench']['annualized']} wk_mean={res['bench']['weekly_mean']} wk_t={res['bench']['weekly_t']} maxDD={res['bench']['max_dd']} exc_mean={res['bench']['excess_mean']} exc_t={res['bench']['excess_t']} term_minus_bench={res['bench']['term_minus_bench']}")
emit(f"segments={json.dumps(seg)} yearly={json.dumps(yearly)}")
emit(f"autocorr_r1={json.dumps(autocorr)} autocorr_bench={json.dumps(autocorr_bench)}")
emit(f"split_half={json.dumps(split)}")
emit(f"bootstrap L={L} B={B} seed={seed} n={n} blocks_per_rep={nblocks} method=circular_wrap_truncate_paired")
emit(f"boot_R1_net05 term_p5={boot['r1_net05']['p5']} p50={boot['r1_net05']['p50']} p95={boot['r1_net05']['p95']} ann_p5={boot['r1_net05']['ann_p5']} ann_p50={boot['r1_net05']['ann_p50']} ann_p95={boot['r1_net05']['ann_p95']} prob_term_gt1={boot['r1_net05']['prob_term_gt1']}")
emit(f"boot_bench_gross term_p5={boot['bench_gross']['p5']} p50={boot['bench_gross']['p50']} p95={boot['bench_gross']['p95']} ann_p5={boot['bench_gross']['ann_p5']} ann_p50={boot['bench_gross']['ann_p50']} ann_p95={boot['bench_gross']['ann_p95']} prob_term_gt1={boot['bench_gross']['prob_term_gt1']}")
emit(f"boot_paired prob_r1_gt_bench={boot['prob_r1_term_gt_bench']} ratio_p5={boot['ratio_p5']} ratio_p50={boot['ratio_p50']} ratio_p95={boot['ratio_p95']} lower_bound_p5_gt1={boot['lower_bound_p5_gt1']}")
emit("formal_pass=0")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
