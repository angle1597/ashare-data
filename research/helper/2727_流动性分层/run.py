#!/usr/bin/env python3
"""2727 R1 liquidity quintiles (paper only, no orders).
R1 frozen verbatim from 2721 (S9 pool Fri, t+1 limit-up, t+2 open buy, en+5 close sell,
T+1 executable, weekly cohort equal-weight compounding, costs 0.25/0.5/1%).
Liquidity field check: cache_full5_v2 has O/C/H/L/V only (no amount/turnover);
bs_aligned_v2 has amt (yuan) + isST + close_bs, NO turnover/float-share field, so
turnover rate cannot be computed -> marked unverified/missing, NOT proxied by volume.
Primary liquidity = 20d mean amt over t-19..t (Friday t, all <= signal determination;
t+1/t+2 data never used) requiring >=10 finite positive days. Quintile breakpoints are
point-in-time: that Friday's BASE-eligible universe liq20 quintiles (no full-sample
thresholds, no lookahead); R1 trades assigned Q1(low)..Q5(high).
Per quintile: trades/weeks/terminal(3 costs)/weekly mean+t/excess-vs-bench t/maxDD/
segments/yearly/bootstrap/five-lines; Q5-Q1 paired-week diff t + trade-level Welch t.
Five lines as 2721; a quintile is a passing candidate only if full 5/5 AND code-last-
digit odd/even halves each 5/5, else downgrade observation, formal_pass=0. No scan.
Trials: 1 frozen rule x 5 liquidity bins x 3 costs + bootstrap4000 + split-half.
Data cache_full5_v2+bs_aligned_v2 SHA asserted as 2721; main-board 3446 incl delisted,
PIT isST. Panel ends 2026-12-08.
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
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,V=d['O'].astype(float),d['C'].astype(float),d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
assert set(d.files)=={'O','C','H','L','V','days','syms'} and set(b.files)=={'isST','amt','close_bs','days','syms'}
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
# field verification: V in lots(100sh) if V*C/amt~0.01
m=np.isfinite(V)&np.isfinite(C)&np.isfinite(amt)&(amt>0)&(V>0)
ratio=float(np.median((V*C)[m]/amt[m]))
Cf=C.copy()
for t in range(1,T):
 mm=~np.isfinite(Cf[t]); Cf[t,mm]=Cf[t-1,mm]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),pool=0,sig=0,trades=0,trades_liq_ok=0,trades_liq_missing=0)
liq_all=[]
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
 # liquidity: 20d mean amt ending Friday t inclusive, >=10 finite positive days
 aw=amt[t-19:t+1]; valid=np.isfinite(aw)&(aw>0); cnt=valid.sum(0)
 liq=np.where(cnt>=10,np.where(valid,aw,0).sum(0)/np.maximum(cnt,1),np.nan)
 base_liq=liq[base&np.isfinite(liq)]
 cuts=np.percentile(base_liq,[20,40,60,80]) if len(base_liq)>=50 else np.full(4,np.nan)
 q=np.full(N,-1,dtype=int)
 fin=np.isfinite(liq)&np.isfinite(cuts).all()
 q[fin]=np.searchsorted(cuts,liq[fin],side='right')  # 0..4
 msk=s9&t1lu&ok
 funnel['pool']+=int(s9.sum()); funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(msk.sum())
 funnel['trades_liq_ok']+=int((msk&(q>=0)).sum()); funnel['trades_liq_missing']+=int((msk&(q<0)).sum())
 if msk.sum():
  idx=np.where(msk)[0]
  weeks.append(dict(friday=days[t],bench=float(np.mean(ret[base&ok])),
   trades=[dict(ret=float(ret[i]),code=syms[i][-6:],q=int(q[i]),liq=float(liq[i]) if np.isfinite(liq[i]) else None) for i in idx]))
  liq_all += [float(liq[i]) for i in idx if np.isfinite(liq[i])]
def term(cohorts): return float(np.prod([1+c for c in cohorts])) if len(cohorts) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(sel,cost=0.005,seed=2727):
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
  weekly_net_mean=round(float(np.mean(wk)),4) if len(wk) else None,
  weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  excess_mean=round(float(np.mean(exc)),4) if len(wk) else None,
  excess_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  terminal=round(tr,4) if tr is not None else None,bench_terminal=round(bt,4) if bt is not None else None,
  term_minus_bench=round(tr-bt,4) if tr is not None and bt is not None else None,
  max_dd=round(dd,4) if dd is not None else None,segments=seg,yearly=yearly,boot=boot,lines=lines,
  lines_pass=int(sum(lines.values())))
def sel_for(q=None,parity=None):
 sel=[]
 for w in weeks:
  rs=[x['ret'] for x in w['trades'] if (q is None or x['q']==q) and (parity is None or int(x['code'][-1])%2==parity)]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return sel
full=sel_for()
overall={str(c):stats(full,c,seed=2727+i) for i,c in enumerate((0.0025,0.005,0.01))}
quintiles={}
for q in range(5):
 sel=sel_for(q=q)
 quintiles[f'Q{q+1}']=dict(
  costs={str(c):stats(sel,c,seed=2730+q*10+i) for i,c in enumerate((0.0025,0.005,0.01))},
  split=dict(odd=stats(sel_for(q=q,parity=1),0.005,seed=2800+q),
             even=stats(sel_for(q=q,parity=0),0.005,seed=2900+q)),
  liq_median_yuan=(round(float(np.median([x['liq'] for w in weeks for x in w['trades'] if x['q']==q])),0) if any(x['q']==q for w in weeks for x in w['trades']) else None))
# Q5-Q1 paired weeks (gross diff; equal cost cancels) + trade-level Welch
paired=[]
for w in weeks:
 a=[x['ret'] for x in w['trades'] if x['q']==0]; bb=[x['ret'] for x in w['trades'] if x['q']==4]
 if a and bb: paired.append((w['friday'],float(np.mean(bb)-np.mean(a))))
pdiff=np.array([x[1] for x in paired])
r1=np.array([x['ret'] for w in weeks for x in w['trades'] if x['q']==0])
r5=np.array([x['ret'] for w in weeks for x in w['trades'] if x['q']==4])
welch=float((r5.mean()-r1.mean())/np.sqrt(r5.var(ddof=1)/len(r5)+r1.var(ddof=1)/len(r1))) if len(r1)>1 and len(r5)>1 else None
# monotonicity: Spearman-ish rank corr of quintile weekly mean vs q (descriptive)
qmeans=[quintiles[f'Q{i+1}']['costs']['0.005']['weekly_net_mean'] for i in range(5)]
def rnd(x): return round(float(x),4) if x is not None and np.isfinite(x) else None
hi_lo=dict(paired_weeks=len(paired),paired_mean_diff=rnd(pdiff.mean()) if len(pdiff) else None,
 paired_t=rnd(tstat(pdiff)),trade_Q1_n=len(r1),trade_Q5_n=len(r5),
 trade_Q1_mean=rnd(r1.mean()) if len(r1) else None,trade_Q5_mean=rnd(r5.mean()) if len(r5) else None,
 trade_mean_diff=rnd(r5.mean()-r1.mean()) if len(r1) and len(r5) else None,trade_welch_t=rnd(welch),
 term_Q5_minus_Q1_0p5=(round(quintiles['Q5']['costs']['0.005']['terminal']-quintiles['Q1']['costs']['0.005']['terminal'],4) if quintiles['Q1']['costs']['0.005']['terminal'] is not None else None),
 quintile_weekly_means_0p5=qmeans)
formal=1 if any(quintiles[f'Q{i+1}']['costs']['0.005']['lines_pass']==5
 and quintiles[f'Q{i+1}']['split']['odd']['lines_pass']==5
 and quintiles[f'Q{i+1}']['split']['even']['lines_pass']==5 for i in range(5)) else 0

# Secondary DESCRIPTIVE only: pooled quintiles among the 783 R1 trades themselves.
# Cuts use full-sample liq distribution => lookahead in thresholds, NOT a tradable rule;
# included because universe-Q1 is empty so universe Q5-Q1 diff is undefined.
all_liq=np.array([x['liq'] for w in weeks for x in w['trades']])
pcuts=np.percentile(all_liq,[20,40,60,80])
for w in weeks:
 for x in w['trades']: x['pq']=int(np.searchsorted(pcuts,x['liq'],side='right'))
def sel_pq(q):
 sel=[]
 for w in weeks:
  rs=[x['ret'] for x in w['trades'] if x['pq']==q]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return sel
pooled={f'P{i+1}':stats(sel_pq(i),0.005,seed=2950+i) for i in range(5)}
ppaired=[]
for w in weeks:
 a=[x['ret'] for x in w['trades'] if x['pq']==0]; bb=[x['ret'] for x in w['trades'] if x['pq']==4]
 if a and bb: ppaired.append(float(np.mean(bb)-np.mean(a)))
pr1=np.array([x['ret'] for w in weeks for x in w['trades'] if x['pq']==0])
pr5=np.array([x['ret'] for w in weeks for x in w['trades'] if x['pq']==4])
pooled_hilo=dict(cuts_yuan=[round(float(x),0) for x in pcuts],paired_weeks=len(ppaired),
 paired_mean_diff=round(float(np.mean(ppaired)),4),paired_t=round(tstat(ppaired),4),
 trade_P1_mean=round(float(pr1.mean()),4),trade_P5_mean=round(float(pr5.mean()),4),
 trade_mean_diff=round(float(pr5.mean()-pr1.mean()),4),
 trade_welch_t=round(float((pr5.mean()-pr1.mean())/np.sqrt(pr5.var(ddof=1)/len(pr5)+pr1.var(ddof=1)/len(pr1))),4),
 note='descriptive only, full-sample cuts=lookahead thresholds, not tradable')

wk=np.array([g-0.005 for _,g,_,_ in full])
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
fwd=[(f,g,bn,n) for f,g,bn,n in full if f>='2025-07-01']
rolling=dict(window_signal_weeks=52,n_windows=int(len(roll)),
 term_min=round(float(roll.min()),4),term_p10=round(float(np.percentile(roll,10)),4),
 term_median=round(float(np.percentile(roll,50)),4),term_p90=round(float(np.percentile(roll,90)),4),
 term_max=round(float(roll.max()),4),share_gt1=round(float(np.mean(roll>1)),4),last52_term=round(float(roll[-1]),4),
 forward_2025_07=dict(weeks=len(fwd),terminal=round(term([g-0.005 for _,g,_,_ in fwd]),4),
  bench_terminal=round(term([bn for _,_,bn,_ in fwd]),4)),
 note='overall R1 rolling, in-sample origin, not true OOS; per-quintile weeks too sparse for 52w rolling in some bins')
res=dict(meta=dict(task='2727 R1 liquidity quintiles',formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fields='cache: O/C/H/L/V only; bs: isST/amt/close_bs; turnover/float-share MISSING (unverified, not proxied)',
 vc_over_amt_median=round(ratio,6),funnel=funnel,signal_weeks=len(weeks),
 first=weeks[0]['friday'],last=weeks[-1]['friday'],
 liq_def='20d mean amt t-19..t (>=10 valid days), quintile cuts from same-Friday BASE universe (point-in-time)',
 trials='1 frozen rule x 5 universe bins x 3 costs + 5 pooled descriptive bins (0.5% only) + bootstrap4000 + odd/even split per universe bin; no threshold scan, no re-split'),
 overall_costs=overall,quintiles=quintiles,hi_lo=hi_lo,pooled_descriptive=pooled,pooled_hilo=pooled_hilo,rolling=rolling,formal_pass=formal)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2727 R1 liquidity quintiles fridays={funnel['fridays']} pool={funnel['pool']} sig={funnel['sig']} trades={funnel['trades']} liq_ok={funnel['trades_liq_ok']} liq_missing={funnel['trades_liq_missing']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} data_end={days[-1]}")
emit(f"fields cache=O/C/H/L/V bs=isST/amt/close_bs turnover=MISSING-unverified V*C/amt_median={ratio:.6f}")
for c,st in overall.items():
 emit(f"overall cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5")
emit(f"overall yearly@0.5% {json.dumps(overall['0.005']['yearly'])}")
for qn,qd in quintiles.items():
 for c,st in qd['costs'].items():
  emit(f"{qn} liq_med={qd['liq_median_yuan']} cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
 emit(f"{qn} yearly@0.5% {json.dumps(qd['costs']['0.005']['yearly'])}")
 for nm,st in qd['split'].items():
  emit(f"{qn} split {nm} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} term={st['terminal']} lines={st['lines_pass']}/5")
emit(f"hi_lo Q5-Q1 {json.dumps(hi_lo)}")
for pn,st in pooled.items():
 emit(f"pooled {pn} cost=0.005 weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} seg={st['segments']} lines={st['lines_pass']}/5")
emit(f"pooled_hilo P5-P1 {json.dumps(pooled_hilo)}")
emit(f"rolling_overall {json.dumps(rolling)}")
emit(f"formal_pass={formal}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
