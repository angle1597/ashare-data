#!/usr/bin/env python3
"""2723 R2 announcement-narrow slippage sensitivity (full sample).
Frozen definition (not new): 18w-work/46_ann_narrow_prereg.md + 46_ann_narrow.py
(2026-12-11), as reused in 2666. Two grids only: ctrl_change, earn_up.
PIT signal_date (pre-open<09:15 same day, else next trading day); dedup
code+category+signal_date; buy signal_date open (=next executable open after
announcement); sell en+5 close, defer on missing/limit-down close (<=60d);
eligible: prev close>=3, non-ST PIT entry day, open vs prev close in
(-9.5%,+9.5%), 100-share lot vs 10000. Basket: chronological, when flat pick 1
random candidate that day, seeds 0-29, next entry > prev exit. Control: same
signal calendar, random eligible main-board stock, same entry/exit, seeds 0-29.
THIS RUN ONLY VARIES entry slippage: fill price = open*(1+s),
s in {0, 0.003, 0.006, 0.010}; lot sizing and invested fraction f recomputed
at the slipped price (same trade set; if slipped price makes lot 0, f=0 and
counted). Gross r_s = exit_close/(open*(1+s))-1. Net factor per trade
1+f*(r_s-cost), cost in {0.0025,0.005,0.01} round trip. Control gets the
same slippage+cost. No parameter is tuned; slippage grid is the task's.
Five lines (original 46, at cost 0.5%): terminal median>1.44; both segments
2021-23/2024-26 >1; p10>1; increment vs control median>0.2; bootstrap p10>1.
Split-half (code last digit odd/even, each half same five lines vs own control)
computed at s=0.006/cost0.5%; a candidate is claimed only if full-sample five
lines AND both halves pass. Rolling OOS: rule is frozen (nothing to fit), so
reported as forward half-year windows 2023H1..2026H2 basket medians at
s=0 and s=0.006 (cost 0.5%) plus per-year event means -- labelled as such.
Trial count: 1 frozen rule (2 grids) x 4 slippage x 3 costs = 24 configs
(+2 controls x same grid, + split-half); no threshold scan, no new grid.
Replication gate: s=0/cost0.5% must reproduce 46号 terminal medians
ctrl 0.0484 / earn 0.371 (buyable 2210/2435); else STOP and report.
Announcements: ann_classified_2021..2026.csv (45598 rows, same classified dir
as 2666; Dec-2026 announcements not in local table = unverified, panel to
2026-12-08). Paper only.
"""
import hashlib, json, os, math
import numpy as np, pandas as pd
from datetime import datetime
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
OUT=os.path.dirname(os.path.abspath(__file__)); CAP=10000.0
SLIPS=(0.0,0.003,0.006,0.010); COSTS=(0.0025,0.005,0.01)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605','cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf','bs SHA STOP'
print('SHA GATE PASSED panel+bs')
frames=[]
for y in range(2021,2027):
 p=f'{ANN}/classified/ann_classified_{y}.csv'
 print('ann_csv',y,sha(p))
 frames.append(pd.read_csv(p,dtype=str,usecols=['code','signal_date','category','stage']))
cls=pd.concat(frames,ignore_index=True)
print('classified rows',len(cls),cls.category.value_counts().to_dict())
print('signal_date range',cls.signal_date.min(),cls.signal_date.max())
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446),(T,N)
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
 return dict(en=int(en),ex=int(ex),i=int(i),code=syms[i][-6:],
  o=float(o),cex=float(C[ex,i]),date=days[en]),None
def r_of(tr,slip): return tr['cex']/(tr['o']*(1+slip))-1
def f_of(tr,slip):
 px=tr['o']*(1+slip); sh=int(CAP//(px*100))*100
 return sh*px/CAP
def fac(tr,slip,cost): return 1+f_of(tr,slip)*(r_of(tr,slip)-cost)

def build(cat):
 sub=cls[cls.category==cat].copy(); raw=len(sub)
 sub=sub.dropna(subset=['signal_date'])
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

def run_basket(by_day,seed,slip,cost):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0; eq=[1.0]
 for en in sorted(by_day):
  if en<=free: continue
  lst=by_day[en]; tr=lst[int(rng.integers(0,len(lst)))]
  taken.append(tr); free=tr['ex']; cap*=fac(tr,slip,cost); eq.append(cap)
 return dict(seed=seed,terminal=cap,trades=taken,eq=np.array(eq))

def seg_med(runs,slip,cost,defs):
 out={}
 for name,m in defs:
  vals=[]; ns=[]
  for r in runs:
   ts=[t for t in r['trades'] if m(t['date'])]; ns.append(len(ts))
   vals.append(float(np.prod([fac(t,slip,cost) for t in ts])) if ts else np.nan)
  med=float(np.nanmedian(vals)) if np.isfinite(np.nanmedian(vals)) else None
  out[name]=dict(median=round(med,4) if med is not None else None,n_median=int(np.median(ns)))
 return out
SEG=(('2021-23',lambda dt:dt<'2024-01-01'),('2024-26',lambda dt:dt>='2024-01-01'))
def summarize(runs,slip,cost):
 terms=np.array([r['terminal'] for r in runs])
 def dd(eq):
  peak=np.maximum.accumulate(eq); return float((eq/np.maximum(peak,1e-12)-1).min())
 return dict(terminal_median=round(float(np.median(terms)),4),
  terminal_p10=round(float(np.percentile(terms,10)),4),
  terminal_p90=round(float(np.percentile(terms,90)),4),
  n_trades_median=int(np.median([len(r['trades']) for r in runs])),
  hold0_total=int(sum(1 for r in runs for t in r['trades'] if t['ex']-t['en']==0)),
  max_dd_median=round(float(np.median([dd(r['eq']) for r in runs])),4),
  segments=seg_med(runs,slip,cost,SEG))
def bootstrap(runs,slip,cost):
 rng=np.random.default_rng(20261211); terms=[]
 for r in runs:
  if not r['trades']: continue
  a=np.array([fac(t,slip,cost) for t in r['trades']])
  idx=rng.integers(0,len(a),size=(500,len(a))); terms.extend(np.prod(a[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(n_boot=int(len(terms)),p10=round(float(np.percentile(terms,10)),4),
  median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))
def tstat(x):
 x=np.asarray(x,float); x=x[np.isfinite(x)]
 if len(x)<2 or x.std(ddof=1)==0: return None
 return round(float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))),4)
def weekly(by_day,slip,cost):
 wk={}
 for en,ts in by_day.items():
  dt=datetime.strptime(days[en],'%Y-%m-%d'); key=f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
  wk.setdefault(key,[]).extend([r_of(t,slip)-cost for t in ts])
 means=np.array([np.mean(v) for v in wk.values()])
 return dict(weeks=len(wk),week_mean_net=round(float(means.mean()),4),
  week_t=tstat(means),week_terminal_eq=round(float(np.prod(1+means)),4)),wk
def five(s,cs,bs):
 inc=round(s['terminal_median']-cs['terminal_median'],4)
 lines=dict(median_gt_1_44=s['terminal_median']>1.44,
  segments_both_gt_1=all((s['segments'][k]['median'] or 0)>1 for k in s['segments']),
  p10_gt_1=s['terminal_p10']>1.0,random_increment_gt_0_2=inc>0.2,
  bootstrap_p10_gt_1=bs['p10']>1.0)
 return inc,lines,int(sum(lines.values()))

results={}
EXPECT={'ctrl_change':(2210,0.0484),'earn_up':(2435,0.371)}
for cat in ('ctrl_change','earn_up'):
 by_day,funnel=build(cat)
 ev=[t for v in by_day.values() for t in v]
 ctrl_by=control_candidates(sorted(by_day))
 out=dict(funnel=funnel,grid={})
 for slip in SLIPS:
  lot0=sum(1 for t in ev if f_of(t,slip)==0)
  for cost in COSTS:
   runs=[run_basket(by_day,s,slip,cost) for s in range(30)]
   ctrl=[run_basket(ctrl_by,s,slip,cost) for s in range(30)]
   s,cs=summarize(runs,slip,cost),summarize(ctrl,slip,cost)
   rs=np.array([r_of(t,slip)-cost for t in ev])
   wk,_=weekly(by_day,slip,cost)
   entry=dict(summary=s,control=cs,weekly=wk,lot0_at_slip=lot0,
    event=dict(n=len(ev),mean_net=round(float(rs.mean()),4),
     med_net=round(float(np.median(rs)),4),hit=round(float(np.mean(rs>0)),4),
     event_t=tstat(rs)))
   if cost==0.005:
    bs=bootstrap(runs,slip,cost); inc,lines,pc=five(s,cs,bs)
    entry.update(bootstrap=bs,random_increment=inc,lines=lines,pass_count=pc)
   out['grid'][f'slip{slip}_cost{cost}']=entry
   print(cat,f'slip={slip} cost={cost}','term_med',s['terminal_median'],
    'p10',s['terminal_p10'],'p90',s['terminal_p90'],'ctrl_med',cs['terminal_median'],
    'ev_mean_net',entry['event']['mean_net'],'week_t',wk['week_t'],
    'seg',s['segments'],'dd',s['max_dd_median'],'lot0',lot0,
    ('pass '+str(entry.get('pass_count'))+'/5 inc '+str(entry.get('random_increment'))) if cost==0.005 else '')
 # replication gate vs 46
 base=out['grid']['slip0.0_cost0.005']['summary']['terminal_median']
 exp_n,exp_med=EXPECT[cat]
 ok=(funnel['buyable']==exp_n and abs(base-exp_med)<0.0005)
 out['replication_46']=dict(buyable=funnel['buyable'],expect_buyable=exp_n,
  terminal_median_s0=base,expect=exp_med,match=bool(ok))
 print(cat,'REPLICATION46',out['replication_46'])
 assert ok,'REPLICATION MISMATCH STOP'
 # decay ratios at cost 0.5%
 t0=base
 out['decay_cost005']={f'slip{s}':round(out['grid'][f'slip{s}_cost0.005']['summary']['terminal_median']/t0,4) if t0 else None for s in SLIPS}
 print(cat,'decay_vs_s0_cost005',out['decay_cost005'])
 # yearly: basket median (s=0,0.006) + event mean net
 years={}
 for y in range(2021,2027):
  defs=((str(y),lambda dt,y=y:dt[:4]==str(y)),)
  row={}
  for slip in (0.0,0.006):
   runs=[run_basket(by_day,s,slip,0.005) for s in range(30)]
   row[f'basket_med_slip{slip}']=seg_med(runs,slip,0.005,defs)[str(y)]
  yev=[t for t in ev if t['date'][:4]==str(y)]
  row['event_n']=len(yev)
  row['event_mean_net_s0']=round(float(np.mean([r_of(t,0)-0.005 for t in yev])),4) if yev else None
  row['event_mean_net_s006']=round(float(np.mean([r_of(t,0.006)-0.005 for t in yev])),4) if yev else None
  years[str(y)]=row
 out['yearly']=years; print(cat,'yearly',json.dumps(years,ensure_ascii=False))
 # rolling forward half-year windows (frozen rule, nothing fitted)
 wins={}
 for y in range(2023,2027):
  for h,(a,bnd) in enumerate((('01-01','07-01'),('07-01','01-01'))):
   lo=f'{y}-{a}'; hi=f'{y+1}-{bnd}' if h==1 else f'{y}-{bnd}'
   if lo>='2026-07-01' and cat=='earn_up': pass
   defs=((f'{y}H{h+1}',lambda dt,lo=lo,hi=hi:lo<=dt<hi),)
   row={}
   for slip in (0.0,0.006):
    runs=[run_basket(by_day,s,slip,0.005) for s in range(30)]
    row[f'slip{slip}']=seg_med(runs,slip,0.005,defs)[f'{y}H{h+1}']
   wins[f'{y}H{h+1}']=row
 out['rolling_halfyear_forward']=wins
 print(cat,'rolling_halfyear',json.dumps(wins,ensure_ascii=False))
 # split-half at slip 0.006 cost 0.5%
 halves={}
 for name,par in (('odd',1),('even',0)):
  sub={en:[t for t in ts if int(t['code'][-1])%2==par] for en,ts in by_day.items()}
  sub={en:ts for en,ts in sub.items() if ts}
  csub={en:[t for t in ts if int(t['code'][-1])%2==par] for en,ts in ctrl_by.items() if en in sub}
  csub={en:ts for en,ts in csub.items() if ts}
  hr=[run_basket(sub,sd,0.006,0.005) for sd in range(30)]
  hc=[run_basket(csub,sd,0.006,0.005) for sd in range(30)]
  hs,hcs,hbs=summarize(hr,0.006,0.005),summarize(hc,0.006,0.005),bootstrap(hr,0.006,0.005)
  hinc,hlines,hpc=five(hs,hcs,hbs)
  halves[name]=dict(n_events=sum(len(v) for v in sub.values()),summary=hs,control=hcs,
   bootstrap=hbs,random_increment=hinc,lines=hlines,pass_count=hpc)
  print(cat,'split_half_slip006',name,'n',halves[name]['n_events'],'term_med',hs['terminal_median'],'pass',hpc,'/5')
 out['split_half_slip006']=halves
 pc=out['grid']['slip0.006_cost0.005']['pass_count']
 out['formal_pass']=int(pc==5 and all(h['pass_count']==5 for h in halves.values()))
 print(cat,'formal_pass',out['formal_pass'])
 results[cat]=out
print('MERGED buyable',sum(results[c]['funnel']['buyable'] for c in results),
 'formal_pass_total',sum(results[c]['formal_pass'] for c in results))
json.dump(results,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
print('DONE 2723')
