#!/usr/bin/env python3
"""2666 R2 announcement-narrow recent-half-year forward recheck, 2026-01+ only.
Frozen definition (not new): 18w-work/46_ann_narrow_prereg.md + 46_ann_narrow.py
(2026-12-11). Two grids only: ctrl_change (control change), earn_up (earnings up).
PIT signal_date from classify.py (pre-open<09:15 same day, else next trading day);
dedup code+category+signal_date; buy signal_date open; sell en+5 close, defer on
missing/limit-down close (<=60d); eligible: prev close>=3, non-ST PIT on entry day,
open vs prev close in (-9.5%,+9.5%), 100-share lot vs 10000; net=f*(r-cost).
Basket: chronological, when flat pick 1 random candidate that day, seeds 0-29,
next entry > prev exit. Control: same signal calendar, random eligible main-board
stock, same entry/exit/cost, seeds 0-29. THIS RUN ONLY FILTERS signal_date>=2026-01-01
(announcements classified through 2026-11; panel through 2026-12-08).
Deviation: reads ann_classified_2026.csv (same classified dir) because this python
has no parquet engine; fields used identical (code/signal_date/category/stage).
Five lines (original 46): terminal median>1.44; both segments>1 (mapped here to
2026H1/H2 entry halves); p10>1; increment vs control median>0.2; bootstrap p10>1.
Split-half: code last digit odd/even, each half same five lines vs its own control.
Sample rule stated before results: buyable<30 or signal weeks<10 => no conclusion.
Trial count: 1 frozen rule (2 grids) + 3 cost columns + odd/even split; no scan.
"""
import hashlib, json, os, math
import numpy as np, pandas as pd
from datetime import datetime
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
OUT=os.path.dirname(os.path.abspath(__file__)); CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605','cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf','bs SHA STOP'
print('SHA GATE PASSED panel+bs')
ann_csv=f'{ANN}/classified/ann_classified_2026.csv'
print('ann_csv_sha256',sha(ann_csv))
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446), (T,N)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'panel {days[0]}..{days[-1]} T={T} N={N}')
day_idx={x:i for i,x in enumerate(days)}
code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0

cls=pd.read_csv(ann_csv,dtype=str)
print('classified2026 rows',len(cls),cls.category.value_counts().to_dict())
print('signal_date range',cls.signal_date.min(),cls.signal_date.max())

def exit_day(en,i):
 ex=en+5
 for _ in range(60):
  if ex>=T: return None
  if np.isfinite(C[ex,i]) and R[ex,i]>-0.095: return ex
  ex+=1
 return None
def make_trade(en,i):
 if en<1 or en+5>=T: return None,'window'
 prev=C[en-1,i]; o=O[en,i]
 if not np.isfinite(prev) or prev<3: return None,'price_lt3_or_missing'
 if isST[en,i]: return None,'st'
 if not np.isfinite(o) or o<=0: return None,'no_open'
 rel=o/prev-1
 if rel>=0.095: return None,'limup_open'
 if rel<=-0.095: return None,'limdown_open'
 sh=int(CAP//(o*100))*100
 if sh<=0: return None,'lot0'
 ex=exit_day(en,i)
 if ex is None: return None,'exit_void'
 return dict(en=int(en),ex=int(ex),i=int(i),sym=syms[i],code=syms[i][-6:],
  f=float(sh*o/CAP),r=float(C[ex,i]/o-1),date=days[en]),None

def build(cat):
 sub=cls[(cls.category==cat)&(cls.signal_date>='2026-01-01')].copy()
 raw=len(sub); sub=sub.dropna(subset=['signal_date'])
 sub['code6']=sub.code.astype(str).str.zfill(6)
 sub=sub.drop_duplicates(['code6','signal_date'],keep='first')
 funnel=dict(raw=raw,dedup=len(sub),stage=sub.stage.value_counts().to_dict())
 by_day={}; skips={}
 for _,row in sub.iterrows():
  sd=str(row.signal_date)[:10]
  if sd not in day_idx: skips['signal_not_in_calendar']=skips.get('signal_not_in_calendar',0)+1; continue
  if row.code6 not in code_idx: skips['code_not_in_universe']=skips.get('code_not_in_universe',0)+1; continue
  tr,why=make_trade(day_idx[sd],code_idx[row.code6])
  if tr is None: skips[why]=skips.get(why,0)+1; continue
  by_day.setdefault(tr['en'],[]).append(tr)
 funnel['skips']=skips; funnel['buyable']=sum(len(v) for v in by_day.values())
 funnel['signal_days']=len(by_day)
 funnel['signal_range']=[days[min(by_day)],days[max(by_day)]] if by_day else None
 print(cat,'funnel',json.dumps(funnel,ensure_ascii=False))
 return by_day,funnel

def control_candidates(signal_days):
 by_day={}
 for en in signal_days:
  if en<1 or en+5>=T: continue
  prev=C[en-1]; o=O[en]; rel=o/prev-1
  ok=np.isfinite(prev)&(prev>=3)&(~isST[en])&np.isfinite(o)&(o>0)&(rel>-0.095)&(rel<0.095)
  lst=[]
  for i in np.where(ok)[0]:
   tr,why=make_trade(en,int(i))
   if tr: lst.append(tr)
  if lst: by_day[en]=lst
 return by_day

def run_basket(by_day,seed,cost=0.005):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0; eq=[1.0]
 for en in sorted(by_day):
  if en<=free: continue
  lst=by_day[en]; tr=lst[int(rng.integers(0,len(lst)))]
  taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost); eq.append(cap)
 return dict(seed=seed,terminal=cap,trades=taken,eq=np.array(eq))

def seg_med(runs,cost=0.005):
 out={}
 for name,m in (('2026H1',lambda dt:dt<'2026-07-01'),('2026H2',lambda dt:dt>='2026-07-01')):
  vals=[]; ns=[]
  for r in runs:
   ts=[t for t in r['trades'] if m(t['date'])]; ns.append(len(ts))
   vals.append(float(np.prod([1+t['f']*(t['r']-cost) for t in ts])) if ts else np.nan)
  out[name]=dict(median=round(float(np.nanmedian(vals)),4) if np.isfinite(np.nanmedian(vals)) else None,
                 n_median=int(np.median(ns)))
 return out
def summarize(runs,cost=0.005):
 terms=np.array([r['terminal'] for r in runs])
 def dd(eq):
  peak=np.maximum.accumulate(eq); return float((eq/np.maximum(peak,1e-12)-1).min())
 return dict(terminal_median=round(float(np.median(terms)),4),
  terminal_p10=round(float(np.percentile(terms,10)),4),
  terminal_p90=round(float(np.percentile(terms,90)),4),
  n_trades_median=int(np.median([len(r['trades']) for r in runs])),
  hold0_total=int(sum(1 for r in runs for t in r['trades'] if t['ex']-t['en']==0)),
  max_dd_median=round(float(np.median([dd(r['eq']) for r in runs])),4),
  segments=seg_med(runs,cost))
def bootstrap(runs,cost=0.005):
 rng=np.random.default_rng(20261211); terms=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+t['f']*(t['r']-cost) for t in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(n_boot=int(len(terms)),p10=round(float(np.percentile(terms,10)),4),
  median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))
def tstat(x):
 x=np.asarray(x,float); x=x[np.isfinite(x)]
 if len(x)<2 or x.std(ddof=1)==0: return None
 return round(float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))),4)
def weekly(by_day,cost=0.005):
 wk={}
 for en,ts in by_day.items():
  dt=datetime.strptime(days[en],'%Y-%m-%d'); key=f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
  wk.setdefault(key,[]).extend([t['r']-cost for t in ts])
 means=np.array([np.mean(v) for v in wk.values()])
 return dict(weeks=len(wk),week_mean_net=round(float(means.mean()),4) if len(means) else None,
             week_t=tstat(means),week_terminal_eq=round(float(np.prod(1+means)),4) if len(means) else None),wk
def five(s,cs,bs):
 inc=round(s['terminal_median']-cs['terminal_median'],4)
 lines=dict(median_gt_1_44=s['terminal_median']>1.44,
  segments_both_gt_1=all((s['segments'][k]['median'] or 0)>1 for k in s['segments']),
  p10_gt_1=s['terminal_p10']>1.0,random_increment_gt_0_2=inc>0.2,
  bootstrap_p10_gt_1=bs['p10']>1.0)
 return inc,lines,int(sum(lines.values()))

results={}
for cat in ('ctrl_change','earn_up'):
 by_day,funnel=build(cat)
 ev=[t for v in by_day.values() for t in v]
 ctrl_by=control_candidates(sorted(by_day))
 # deterministic same-day eligible control (gross mean per signal day)
 ctrl_day_mean={en:float(np.mean([t['r'] for t in ts])) for en,ts in ctrl_by.items()}
 wk,wkmap=weekly(by_day)
 # weekly control aligned to same ISO weeks: mean of daily eligible means in week
 cwk={}
 for en,m in ctrl_day_mean.items():
  dt=datetime.strptime(days[en],'%Y-%m-%d'); key=f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
  cwk.setdefault(key,[]).append(m)
 cmeans=np.array([np.mean(cwk[k]) for k in wkmap if k in cwk])
 smeans=np.array([np.mean(wkmap[k]) for k in wkmap if k in cwk])
 diff=smeans-cmeans
 out=dict(funnel=funnel)
 for cost in (0.0025,0.005,0.01):
  runs=[run_basket(by_day,s,cost) for s in range(30)]
  ctrl=[run_basket(ctrl_by,s,cost) for s in range(30)]
  s,cs=summarize(runs,cost),summarize(ctrl,cost)
  rs=np.array([t['r']-cost for t in ev])
  out[f'cost_{cost}']=dict(summary=s,control=cs,
   event=dict(n=len(ev),mean_net=round(float(rs.mean()),4),med_net=round(float(np.median(rs)),4),
              hit=round(float(np.mean(rs>0)),4),event_t=tstat(rs)))
 runs=[run_basket(by_day,s) for s in range(30)]
 ctrl=[run_basket(ctrl_by,s) for s in range(30)]
 s,cs,bs=summarize(runs),summarize(ctrl),bootstrap(runs)
 inc,lines,pc=five(s,cs,bs)
 out.update(bootstrap=bs,random_increment=inc,lines=lines,pass_count=pc,
  weekly=wk,control_weekly=dict(weeks=len(cmeans),
   week_mean_gross=round(float(cmeans.mean()),4),week_t=tstat(cmeans),
   week_terminal_eq=round(float(np.prod(1+cmeans)),4),
   excess_week_mean=round(float(diff.mean()),4),excess_t=tstat(diff)),
  sample_sufficient=bool(funnel['buyable']>=30 and wk['weeks']>=10))
 # odd/even split-half by code last digit
 halves={}
 for name,par in (('odd',1),('even',0)):
  sub={en:[t for t in ts if int(t['code'][-1])%2==par] for en,ts in by_day.items()}
  sub={en:ts for en,ts in sub.items() if ts}
  csub={en:[t for t in ts if int(t['code'][-1])%2==par] for en,ts in ctrl_by.items() if en in sub}
  csub={en:ts for en,ts in csub.items() if ts}
  hr=[run_basket(sub,sd) for sd in range(30)]; hc=[run_basket(csub,sd) for sd in range(30)]
  hs,hcs,hbs=summarize(hr),summarize(hc),bootstrap(hr)
  hinc,hlines,hpc=five(hs,hcs,hbs)
  halves[name]=dict(n_events=sum(len(v) for v in sub.values()),summary=hs,control=hcs,
                    bootstrap=hbs,random_increment=hinc,lines=hlines,pass_count=hpc)
 out['split_half']=halves
 out['formal_pass']=int(pc==5 and all(h['pass_count']==5 for h in halves.values()))
 results[cat]=out
 print(cat,json.dumps(out,ensure_ascii=False))
# merged event layer (both grids pooled, diagnostic)
print('MERGED buyable',sum(results[c]['funnel']['buyable'] for c in results),
      'formal_pass_total',sum(results[c]['formal_pass'] for c in results))
json.dump(results,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
print('DONE 2666')
