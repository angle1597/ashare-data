#!/usr/bin/env python3
"""4993 calendar effect. Frozen definition (written before run):
Universe main-board panel cache_full5_v2 (incl delisted), point isST bs_aligned_v2.
Entry t: buy at close t-1 equal-weight eligible (non-ST at t-1, prev close>=3, t-1 not sealed limit-up R<9.5%,
finite closes), hold1 exit close t, hold5 exit close t+4. T+1 ok (sell>=t). Exit limit-down deferral NOT modelled at EW level (未核实近似).
Cells: weekday Mon-Fri x hold1/5 (10) + month-position first3/last3/mid trading days x hold1/5 (6) = 16 cells = trial count.
Each cell: n entry days, mean gross, mean net@0.5% (mean-0.005), t (daily series; hold5 overlap noted),
segments 21-23/24-26 mean, control=all entry days same hold, diff vs complement + Welch t approx.
Bonferroni alpha 0.05/16. No basket, no buy signal claim; formal_pass=0 unless five-line+split-half (not applicable to EW calendar cell)."""
import hashlib, json, datetime as dt
import numpy as np
DATA='/home/hatch/workspace/18w-work/data'; WORK='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache',sha(f'{DATA}/cache_full5_v2.npz')); print('SHA bs',sha(f'{WORK}/bs_aligned_v2.npz'))
d=np.load(f'{DATA}/cache_full5_v2.npz'); C=d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print('PANEL',T,N,days[0],days[-1])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.full((T,N),np.nan); R[1:]=Cf[1:]/Cf[:-1]-1
dates=[dt.date.fromisoformat(x) for x in days]
# month position: rank within month / from end
pos=np.zeros(T,int); fromend=np.zeros(T,int)
i=0
while i<T:
 j=i
 while j<T and (dates[j].year,dates[j].month)==(dates[i].year,dates[i].month): j+=1
 for k in range(i,j): pos[k]=k-i+1; fromend[k]=j-k
 i=j
s=days.index('2021-01-04'); e=days.index('2026-11-30')
def ew_series(hold):
 # entry t in [s,e], exit t+hold-1 < T ; return dict t->ew gross return, count
 out={}
 for t in range(s,e+1):
  ex=t+hold-1
  if ex>=T: continue
  elig=np.isfinite(C[t-1])&(C[t-1]>=3)&~isST[t-1]&(R[t-1]<0.095)&np.isfinite(C[ex])
  if elig.sum()<100: continue
  out[t]=float(np.mean(C[ex,elig]/C[t-1,elig]-1))
 return out
def stats(vals):
 v=np.array(vals); n=len(v)
 if n<3: return dict(n=n,mean=None,t=None)
 sd=v.std(ddof=1)
 return dict(n=n,mean=round(float(v.mean()),5),sd=round(float(sd),5),
  t=round(float(v.mean()/(sd/np.sqrt(n))),3) if sd>0 else None)
def welch(a,bv):
 a=np.array(a); bv=np.array(bv)
 va,vb=a.var(ddof=1)/len(a),bv.var(ddof=1)/len(bv)
 return round(float((a.mean()-bv.mean())/np.sqrt(va+vb)),3)
cells=[]
for hold in (1,5):
 ser=ew_series(hold); ts=sorted(ser); allv=[ser[t] for t in ts]
 print(f'HOLD{hold} entry_days={len(ts)} all_mean={np.mean(allv):.5f} all_t={stats(allv)["t"]} range={days[ts[0]]}..{days[ts[-1]]}')
 def add(name,pred):
  sel=[t for t in ts if pred(t)]; v=[ser[t] for t in sel]; comp=[ser[t] for t in ts if not pred(t)]
  st=stats(v); seg1=[ser[t] for t in sel if dates[t].year<=2023]; seg2=[ser[t] for t in sel if dates[t].year>=2024]
  row=dict(cell=name,hold=hold,**st,mean_net_05=round(st['mean']-0.005,5) if st['mean'] is not None else None,
   mean_net_025=round(st['mean']-0.0025,5) if st['mean'] is not None else None,
   mean_net_1=round(st['mean']-0.01,5) if st['mean'] is not None else None,
   seg21_23=stats(seg1),seg24_26=stats(seg2),ctrl_all_mean=round(float(np.mean(allv)),5),
   diff_vs_complement=round(float(np.mean(v)-np.mean(comp)),5),diff_t_welch=welch(v,comp))
  cells.append(row); print(json.dumps(row,ensure_ascii=False))
 for wd,name in enumerate(['Mon','Tue','Wed','Thu','Fri']):
  add(name,lambda t,wd=wd: dates[t].weekday()==wd)
 add('month_first3',lambda t: pos[t]<=3)
 add('month_last3',lambda t: fromend[t]<=3)
 add('month_mid',lambda t: pos[t]>3 and fromend[t]>3)
print('CELLS',len(cells),'Bonferroni alpha',round(0.05/len(cells),5),'approx |t| crit ~2.95 (normal approx, 未核实精确临界)')
best=max(cells,key=lambda r:abs(r['t']) if r['t'] is not None else 0)
print('MAX_ABS_T_CELL',json.dumps(best,ensure_ascii=False))
print('NOTE hold5 cells overlap (entry spacing <5d for month cells; weekday spacing 5 trading days approx non-overlap); naive t overstated for overlapping cells')
print('FORMAL_PASS 0 (EW calendar diagnostic, no single-stock basket five-line/split-half; not a buy signal)')
print('DONE 4993')
