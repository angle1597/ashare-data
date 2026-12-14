#!/usr/bin/env python3
"""2657 market-timing filter real gain on R1 (S9 main A, frozen def as 2649).
No reliable local index series -> PROXY: main-board equal-weight NAV (daily mean
return of all 3446 main-board names with finite C[t],C[t-1]); index itself UNVERIFIED.
Switches (predefined, 2 trials + baseline, no scan), decided at signal Friday close t
(NAV/MA use data <=t only), entry t+2 open (T+1 executable):
 A: NAV[t] > MA20[t]   B: MA20[t] > MA60[t]   OFF week = cash 0, no cost.
Effective iff switch version: both segments (2021-23/2024-26) terminal>1 AND beats
no-switch terminal in BOTH segments (0.5% cost).
Five lines: L1 term>bench gross; L2 both seg>1; L3 weekly t>=2 (cash weeks=0 incl);
L4 term-bench>0.2; L5 bootstrap weekly p10>1. Odd/even split-half each five lines.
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
# proxy equal-weight NAV: only names actually trading both days (finite raw closes)
valid=np.isfinite(C[1:])&np.isfinite(C[:-1])&(C[:-1]>0)
ret=np.where(valid, C[1:]/np.where(valid,C[:-1],1)-1, np.nan)
with np.errstate(all='ignore'): ew=np.nanmean(ret,axis=1)
nav=np.ones(T); nav[1:]=np.cumprod(1+ew)
def ma(x,n):
 cs=np.concatenate([[0],np.cumsum(x)]); out=np.full(len(x),np.nan)
 out[n-1:]=(cs[n:]-cs[:-n])/n; return out
ma20,ma60=ma(nav,20),ma(nav,60)
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=60 and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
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
 trades=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  trades.append(dict(code=syms[i][-6:],r=float(C[ex[i],i]/ep-1)))
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1)) if bench_mask.sum() else None
 weeks.append(dict(friday=days[t],bench=bench,pool=int(s9.sum()),sig=int((s9&t1lu).sum()),
   trades=trades,swA=bool(nav[t]>ma20[t]),swB=bool(ma20[t]>ma60[t]),
   nav=float(nav[t]),ma20=float(ma20[t]),ma60=float(ma60[t])))
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(mode,cost=0.005,parity=None,seed=2657):
 # mode: none/A/B ; signal weeks only (weeks with >=1 trade in parity subset)
 rows=[]
 for w in weeks:
  rs=[tr['r'] for tr in w['trades'] if parity is None or int(tr['code'][-1])%2==parity]
  if not rs: continue
  on=True if mode=='none' else w['sw'+mode]
  rows.append((w['friday'], float(np.mean(rs))-cost if on else 0.0, w['bench'], on, len(rs) if on else 0))
 wk=[r[1] for r in rows]; bn=[r[2] for r in rows]; exc=[a-b for a,b in zip(wk,bn)]
 term=float(np.prod([1+w for w in wk])) if wk else None
 bterm=float(np.prod([1+b for b in bn])) if bn else None
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[r[1] for r in rows if cond(r[0])]; onv=[r for r in rows if cond(r[0]) and r[3]]
  seg[nm]=dict(weeks=len(v),on_weeks=len(onv),terminal=round(float(np.prod([1+x for x in v])),4) if v else None)
 yr={}
 for y in sorted({r[0][:4] for r in rows}):
  v=[r[1] for r in rows if r[0][:4]==y]
  yr[y]=round(float(np.prod([1+x for x in v])),4)
 rng=np.random.default_rng(seed); boot=None
 if wk:
  idx=rng.integers(0,len(wk),size=(10000,len(wk)))
  boot=round(float(np.percentile(np.prod(1+np.asarray(wk)[idx],axis=1),10)),4)
 eq=np.cumprod([1+w for w in wk]) if wk else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 switches=sum(1 for i in range(1,len(rows)) if rows[i][3]!=rows[i-1][3])
 lines=dict(L1_term_gt_bench=bool(term and bterm and term>bterm),
  L2_both_seg_gt1=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3_weekly_t_ge2=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4_term_minus_bench_gt02=bool(term and bterm and term-bterm>0.2),
  L5_boot_p10_gt1=bool(boot and boot>1))
 return dict(signal_weeks=len(rows),on_weeks=int(sum(r[3] for r in rows)),
  on_ratio=round(float(np.mean([r[3] for r in rows])),4) if rows else None,
  switches=switches,trades_executed=int(sum(r[4] for r in rows)),
  weekly_net_mean=round(float(np.mean(wk)),4) if wk else None,
  weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  excess_mean=round(float(np.mean(exc)),4) if exc else None,
  excess_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  terminal=round(term,4) if term else None,bench_terminal_gross=round(bterm,4) if bterm else None,
  term_minus_bench=round(term-bterm,4) if term and bterm else None,
  max_dd_weekly=round(dd,4) if dd is not None else None,segments=seg,yearly=yr,boot_p10=boot,
  lines=lines,lines_pass=int(sum(lines.values())))
res=dict(meta=dict(task='2657 timing switch on R1 S9',formal_pass=0,
 proxy='main-board equal-weight NAV (no reliable local index series; index UNVERIFIED)',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fridays_total=len(fridays),friday_first=days[fridays[0]],friday_last=days[fridays[-1]],
 funnel=dict(pool=sum(w['pool'] for w in weeks),sig=sum(w['sig'] for w in weeks),
             trades=sum(len(w['trades']) for w in weeks)),
 trials='baseline + 2 predefined switches (A NAV>MA20, B MA20>MA60) + 3 costs + odd/even split; no scan'))
for mode in ('none','A','B'):
 res[mode]=dict(costs={str(c):stats(mode,c) for c in (0.0025,0.005,0.01)},
                odd=stats(mode,0.005,1),even=stats(mode,0.005,0))
base=res['none']['costs']['0.005']
for mode in ('A','B'):
 s=res[mode]['costs']['0.005']
 res[mode]['effective']=bool(all(s['segments'][k]['terminal']>1 and
   s['segments'][k]['terminal']>base['segments'][k]['terminal'] for k in s['segments']))
res['formal_pass']=int(any(res[m]['costs']['0.005']['lines_pass']==5 and
  res[m]['odd']['lines_pass']==5 and res[m]['even']['lines_pass']==5 for m in ('A','B')))
res['meta']['formal_pass']=res['formal_pass']
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2657 R1 timing proxy=EW-NAV fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} data_end={days[-1]}")
emit(f"funnel {json.dumps(res['meta']['funnel'])}")
for mode in ('none','A','B'):
 for c,st in res[mode]['costs'].items():
  emit(f"{mode} cost={c} weeks={st['signal_weeks']} on={st['on_weeks']}({st['on_ratio']}) switches={st['switches']} trades={st['trades_executed']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal_gross']} diff={st['term_minus_bench']} maxDD={st['max_dd_weekly']} seg={st['segments']} yearly={st['yearly']} boot_p10={st['boot_p10']} lines={st['lines_pass']}/5 {st['lines']}")
 for nm in ('odd','even'):
  st=res[mode][nm]
  emit(f"{mode} {nm} cost=0.005 weeks={st['signal_weeks']} on={st['on_weeks']} trades={st['trades_executed']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal_gross']} seg={st['segments']} boot_p10={st['boot_p10']} lines={st['lines_pass']}/5 {st['lines']}")
 if mode!='none': emit(f"{mode} effective(both seg>1 and beat baseline both seg)={res[mode]['effective']}")
emit(f"formal_pass={res['formal_pass']}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
