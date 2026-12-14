#!/usr/bin/env python3
"""2740 cold-pool v2 (item 62) x R1 cross (paper only, no orders).

Cold definition FROZEN from item 62 existing implementation
(62_cold_final/run.py, identical mask to 10_cold_v2/run.py), evaluated on the
R1 Friday t (pool-formation day, point-in-time, before t+1 signal):
  elig = main-board & traded(C finite,V>0) & nhist>=120 & Cf>=3 & ~isST(PIT)
         & bad60==0 (|R|>25% count over 61d incl t, rsum(bad,61) as coded)
         & finite r20/off60 & amt20>0
  r20=Cf[t]/Cf[t-20]-1; amt20=mean20(Cf*V) incl t; off60=Cf/max60(Hf)-1 incl t
  cross-sectional pct=(rank+0.5)/n within elig (day skipped if elig<300)
  cold = elig & r20p>0.6 & amtp<=0.2 & offp<=0.2   (0.4/0.2/0.2)
NOT part of pool membership in that implementation: market gate (timing) and
epsTTM execution filter (not in backtest mask; fin data not in 2721 data set,
labelled 未核实/未纳入 in report). No parameter change, no scan.
R1 FROZEN from helper2721 (2649/2654/2663 lineage): Friday S9 pool lu40>=6 &
ret20>=0, base C>=3 non-ST Friday not limit-up; t+1 limit-up signal; buy t+2
open (skip sealed/missing, 100-share<=10000); exit en+5 close defer
missing/limit-down; weekly cohort equal-weight compounded, overlap 1d as 2721.
Groups: R1 trades split cold(Friday) vs non-cold; all-group reconciles to 2721.
Costs 0.25/0.5/1%. Bench: main-board BASE-eligible equal weight same weeks/
window gross (2721 five-line bench). Five lines (2649 mapping): L1 term>bench;
L2 both segments>1; L3 weekly net t>=2; L4 term-bench>0.2; L5 bootstrap
weekly resample 4000x p10>1. Formal pass ONLY if cold full 5/5 AND code-last-
digit odd/even halves each 5/5; else observation, no re-split, no threshold scan.
Trials: 1 frozen cross (2 groups) + 3 costs + bootstrap4000 + odd/even split.
Data same as 2721: cache_full5_v2 + bs_aligned_v2, SHA asserted.
"""
import hashlib, json, os
import numpy as np
from datetime import datetime
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,V=d['O'].astype(float),d['C'].astype(float),d['H'].astype(float),d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
# ---- item62 cold features (verbatim formulas) ----
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~isST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def cold_on(t):
 idx=np.where(elig[t])[0]; cold=np.zeros(N,bool)
 legs={k:np.zeros(N,bool) for k in ('r20','amt','off')}
 if len(idx)<300: return cold,int(len(idx)),legs
 def pct(x):
  o=np.argsort(np.argsort(x[t,idx])); return (o+0.5)/len(idx)
 pr,pa,po=pct(r20),pct(amt20),pct(off60)
 legs['r20'][idx[pr>0.6]]=True; legs['amt'][idx[pa<=0.2]]=True; legs['off'][idx[po<=0.2]]=True
 m=(pr>0.6)&(pa<=0.2)&(po<=0.2)
 cold[idx[m]]=True; return cold,int(len(idx)),legs
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),cold_pool_fridays=0,elig_fridays=0,pool=0,pool_cold=0,sig=0,sig_cold=0,trades=0,trades_cold=0,trades_noncold=0,pool_elig=0,pool_leg_r20=0,pool_leg_amt=0,pool_leg_off=0,pool_leg_amt_off=0)
for t in fridays:
 en=t+2; ex0=en+5
 cold,nelig,legs=cold_on(t)
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  badx=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badx.any(): break
  ex=np.where(badx,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 m=s9&t1lu&ok; bm=base&ok
 funnel['cold_pool_fridays']+=int(cold.sum()); funnel['elig_fridays']+=nelig
 funnel['pool']+=int(s9.sum()); funnel['pool_cold']+=int((s9&cold).sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['sig_cold']+=int((s9&t1lu&cold).sum())
 funnel['pool_elig']+=int((s9&elig[t]).sum()); funnel['pool_leg_r20']+=int((s9&legs['r20']).sum()); funnel['pool_leg_amt']+=int((s9&legs['amt']).sum()); funnel['pool_leg_off']+=int((s9&legs['off']).sum()); funnel['pool_leg_amt_off']+=int((s9&legs['amt']&legs['off']).sum())
 funnel['trades']+=int(m.sum()); funnel['trades_cold']+=int((m&cold).sum()); funnel['trades_noncold']+=int((m&~cold).sum())
 if m.sum():
  ii=np.where(m)[0]
  weeks.append(dict(friday=days[t],bench=float(np.mean(ret[bm])),
   trades=[(float(ret[i]),syms[i][-6:],bool(cold[i])) for i in ii]))
def term(cohorts): return float(np.prod([1+c for c in cohorts])) if len(cohorts) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r6(x): return round(float(x),6) if x is not None and np.isfinite(x) else None
def stats(sel,cost=0.005,seed=2740):
 if not sel:
  return dict(weeks=0,trades=0,terminal=None,lines_pass=0,lines={k:False for k in ('L1','L2','L3','L4','L5')})
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr=term(wk); bt=term(bn); seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=r6(term(v)) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=r6(term(v)))
 rng=np.random.default_rng(seed)
 idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
 boot=dict(p10=r6(np.percentile(bts,10)),median=r6(np.percentile(bts,50)),p90=r6(np.percentile(bts,90)))
 eq=np.cumprod(1+wk); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 exc=wk-bn
 lines=dict(L1=bool(tr>bt),L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),L4=bool(tr-bt>0.2),L5=bool(boot['p10']>1))
 roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
 fwd=[(f,g,bn_,n) for f,g,bn_,n in sel if f>='2025-07-01']
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_net_mean=r6(np.mean(wk)),weekly_t=r6(tstat(wk)) if tstat(wk) is not None else None,
  excess_mean=r6(np.mean(exc)),excess_t=r6(tstat(exc)) if tstat(exc) is not None else None,
  terminal=r6(tr),bench_terminal=r6(bt),term_minus_bench=r6(tr-bt),max_dd=r6(dd),
  segments=seg,yearly=yearly,boot=boot,lines=lines,lines_pass=int(sum(lines.values())),
  rolling52=(dict(n_windows=int(len(roll)),term_min=r6(roll.min()),term_p10=r6(np.percentile(roll,10)),
   term_median=r6(np.percentile(roll,50)),term_p90=r6(np.percentile(roll,90)),term_max=r6(roll.max()),
   share_gt1=r6(np.mean(roll>1)),last52_term=r6(roll[-1])) if len(roll) else None),
  forward_2025_07=dict(weeks=len(fwd),terminal=r6(term([g-cost for _,g,_,_ in fwd])) if fwd else None,
   bench_terminal=r6(term([bn_ for _,_,bn_,_ in fwd])) if fwd else None))
def sel_group(which,parity=None):
 sel=[]
 for w in weeks:
  rs=[r for r,c,cl in w['trades'] if (which=='all' or cl==(which=='cold'))
      and (parity is None or int(c[-1])%2==parity)]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return sel
def trade_stats(which,cost=0.005):
 rs=np.array([r-cost for w in weeks for r,c,cl in w['trades'] if which=='all' or cl==(which=='cold')])
 if not len(rs): return dict(n=0)
 return dict(n=int(len(rs)),mean_net=r6(rs.mean()),median_net=r6(np.median(rs)),
  win_rate=r6(np.mean(rs>0)),p10=r6(np.percentile(rs,10)),p90=r6(np.percentile(rs,90)),
  min=r6(rs.min()),max=r6(rs.max()))
groups={}
for gi,which in enumerate(('cold','noncold','all')):
 sel=sel_group(which)
 groups[which]=dict(costs={str(c):stats(sel,c,seed=2740+gi*10+i) for i,c in enumerate((0.0025,0.005,0.01))},
  trades_net_0p5=trade_stats(which),
  split=dict(odd=stats(sel_group(which,1),0.005,seed=2750+gi*2),even=stats(sel_group(which,0),0.005,seed=2751+gi*2)))
# paired cold vs noncold weeks (both present), 0.5%
paired=[]
for w in weeks:
 cr=[r for r,c,cl in w['trades'] if cl]; nr=[r for r,c,cl in w['trades'] if not cl]
 if cr and nr: paired.append((w['friday'],float(np.mean(cr))-0.005,float(np.mean(nr))-0.005,len(cr),len(nr)))
diff=np.array([a-b for _,a,b,_,_ in paired]) if paired else np.array([])
paired_stats=dict(weeks=len(paired),
 cold_trades=int(sum(x[3] for x in paired)),noncold_trades=int(sum(x[4] for x in paired)),
 weekly_diff_mean=r6(diff.mean()) if len(diff) else None,
 weekly_diff_t=r6(tstat(diff)) if len(diff)>1 and tstat(diff) is not None else None,
 cold_weekly_mean=r6(np.mean([a for _,a,_,_,_ in paired])) if paired else None,
 noncold_weekly_mean=r6(np.mean([b for _,_,b,_,_ in paired])) if paired else None,
 cold_term_paired=r6(term([a for _,a,_,_,_ in paired])) if paired else None,
 noncold_term_paired=r6(term([b for _,_,b,_,_ in paired])) if paired else None)
cold=groups['cold']['costs']['0.005']; co=groups['cold']['split']['odd']; ce=groups['cold']['split']['even']
formal=1 if (cold['lines_pass']==5 and co['lines_pass']==5 and ce['lines_pass']==5) else 0
res=dict(meta=dict(task='2740 cold-pool v2 (item62) x R1 cross',formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 funnel=funnel,signal_weeks=len(weeks),first=weeks[0]['friday'],last=weeks[-1]['friday'],
 cold_def='item62 mask on R1 Friday: elig(main,traded,nhist>=120,Cf>=3,~isST,bad60==0,finite r20/off60,amt20>0) & r20p>0.6 & amtp<=0.2 & offp<=0.2; gate/eps not in mask (eps 未核实/未纳入)',
 trials='1 frozen cross (cold vs noncold) + 3 costs + bootstrap4000 + odd/even split; no threshold scan, no re-split'),
 groups=groups,paired_cold_vs_noncold=paired_stats,formal_pass=formal)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2740 cold62xR1 fridays={funnel['fridays']} elig_fridays={funnel['elig_fridays']} cold_pool_fridays={funnel['cold_pool_fridays']} S9pool={funnel['pool']} pool_cold={funnel['pool_cold']} sig={funnel['sig']} sig_cold={funnel['sig_cold']} trades={funnel['trades']} trades_cold={funnel['trades_cold']} trades_noncold={funnel['trades_noncold']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} data_end={days[-1]}")
for which in ('cold','noncold','all'):
 g=groups[which]
 for c,st in g['costs'].items():
  emit(f"{which} cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st.get('weekly_net_mean')} wk_t={st.get('weekly_t')} exc_mean={st.get('excess_mean')} exc_t={st.get('excess_t')} term={st['terminal']} bench={st.get('bench_terminal')} diff={st.get('term_minus_bench')} maxDD={st.get('max_dd')} seg={st.get('segments')} boot={st.get('boot')} lines={st['lines_pass']}/5 {st['lines']}")
 emit(f"{which} yearly@0.5% {json.dumps(g['costs']['0.005'].get('yearly'))} trades_net@0.5% {json.dumps(g['trades_net_0p5'])} rolling52@0.5% {json.dumps(g['costs']['0.005'].get('rolling52'))} forward {json.dumps(g['costs']['0.005'].get('forward_2025_07'))}")
 for nm in ('odd','even'):
  st=g['split'][nm]
  emit(f"{which} split {nm} weeks={st['weeks']} trades={st['trades']} wk_mean={st.get('weekly_net_mean')} wk_t={st.get('weekly_t')} exc_t={st.get('excess_t')} term={st['terminal']} bench={st.get('bench_terminal')} seg={st.get('segments')} boot={st.get('boot')} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"diag_S9_legs pool_elig={funnel['pool_elig']} leg_r20={funnel['pool_leg_r20']} leg_amt={funnel['pool_leg_amt']} leg_off={funnel['pool_leg_off']} leg_amt_off={funnel['pool_leg_amt_off']} pool_cold={funnel['pool_cold']}")
emit(f"paired_cold_vs_noncold@0.5% {json.dumps(paired_stats)}")
emit(f"formal_pass={formal} (cold full+odd+even all 5/5 required)")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
