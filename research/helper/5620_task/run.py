#!/usr/bin/env python3
"""5620 R2公告窄口事件重做: 既有定义(46号预注册/classify.py关键词)不新扫阈值.
两格 ctrl_change/earn_up, 2021-2026全主板公告(classified年分片), 三档成本0.25/0.5/1%,
两段2021-23/2024-26, 同信号日历随机对照, 代码末位奇偶分半五线.
引擎逐字沿用46_ann_narrow.py口径: signal_date开盘买/入场后第5交易日收盘卖(跌停顺延上限60)/
前收>=3/时点非ST/开盘未封板(+-9.5%)/单只1万整手/空仓当日随机1只种子0-29/成本往返扣.
assert复现46号@0.5%中位 ctrl 0.0484 / earn 0.3710. formal_pass按五线+双分半判定."""
import sys, os
sys.path.insert(0, os.path.expanduser('~/workspace/.pylibs'))
import hashlib, json, glob, datetime as dt
import numpy as np, pandas as pd
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
CAP=10000.0; COSTS=(0.0025,0.005,0.01)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days])
print(f'v2 T={T} N={N} days {days[0]}..{days[-1]}')

yr_files=sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.parquet'))
cls=pd.concat([pd.read_parquet(f) for f in yr_files],ignore_index=True)
print('classified files',len(yr_files),'rows',len(cls),cls.category.value_counts().to_dict())
print('announce',cls.announce_date.min(),cls.announce_date.max(),'signal',cls.signal_date.min(),cls.signal_date.max())
print('prefix3',cls.code.astype(str).str.zfill(6).str[:3].value_counts().to_dict())
cov=pd.read_csv(f'{ANN}/classified/coverage_by_month.csv')
print('coverage months',len(cov),'raw_rows',int(cov.raw_rows.sum()),'classified_month_sum',int(cov.classified_rows.sum()))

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
 r=C[ex,i]/o-1
 r10=(Cf[min(en+10,T-1),i]/o-1) if en+10<T else np.nan
 return dict(en=int(en),ex=int(ex),i=int(i),sym=syms[i],code=syms[i][-6:],f=float(sh*o/CAP),r=float(r),r10=float(r10),yr=int(yrs[en]),date=days[en]),None

def build(cat):
 sub=cls[cls.category==cat].copy(); raw=len(sub)
 sub=sub.dropna(subset=['signal_date']); sub['code6']=sub.code.astype(str).str.zfill(6)
 sub=sub.drop_duplicates(['code6','signal_date'],keep='first')
 funnel=dict(raw=int(raw),dedup=int(len(sub)),stage={k:int(v) for k,v in sub.stage.value_counts().items()})
 by_day={}; skips={}
 for _,row in sub.iterrows():
  sd=str(row.signal_date)[:10]
  if sd not in day_idx: skips['signal_not_in_calendar']=skips.get('signal_not_in_calendar',0)+1; continue
  if row.code6 not in code_idx: skips['code_not_in_universe']=skips.get('code_not_in_universe',0)+1; continue
  en=day_idx[sd]; i=code_idx[row.code6]
  tr,why=make_trade(en,i)
  if tr is None: skips[why]=skips.get(why,0)+1; continue
  by_day.setdefault(en,[]).append(tr)
 funnel['skips']=skips; funnel['buyable']=int(sum(len(v) for v in by_day.values())); funnel['signal_days']=len(by_day)
 funnel['buyable_by_year']={int(y):int(sum(1 for v in by_day.values() for t in v if t['yr']==y)) for y in range(2021,2027)}
 print(cat,'funnel',funnel,flush=True)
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

def run_basket(by_day,seed,cost):
 rng=np.random.default_rng(seed); taken=[]; free=-1; eq=[1.0]; cap=1.0
 for en in sorted(by_day):
  if en<=free: continue
  lst=by_day[en]; tr=lst[int(rng.integers(0,len(lst)))]
  taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost); eq.append(cap)
 return dict(seed=seed,terminal=cap,trades=taken,eq=np.array(eq))

def seg(runs,cost):
 out={}
 for name,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
  vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])])) if any(m(t['yr']) for t in r['trades']) else np.nan for r in runs]
  out[name]=dict(median=round(float(np.nanmedian(vals)),4),n_median=int(np.median([sum(1 for t in r['trades'] if m(t['yr'])) for r in runs])))
 return out

def summarize(runs,cost):
 terms=np.array([r['terminal'] for r in runs])
 def dd(eq):
  peak=np.maximum.accumulate(eq); return float((eq/np.maximum(peak,1e-12)-1).min())
 # weekly log t: median-terminal seed, trade log-factors summed by entry ISO week
 med_seed=runs[int(np.argsort(terms)[len(terms)//2])]
 wk={}
 for t in med_seed['trades']:
  y,w,_=dt.date.fromisoformat(t['date']).isocalendar(); wk[(y,w)]=wk.get((y,w),0.0)+np.log(max(1+t['f']*(t['r']-cost),1e-12))
 wv=np.array(list(wk.values())); wt=float(wv.mean()/(wv.std(ddof=1)/np.sqrt(len(wv)))) if len(wv)>2 and wv.std(ddof=1)>0 else None
 return dict(terminal_median=round(float(np.median(terms)),4),terminal_p10=round(float(np.percentile(terms,10)),4),
  terminal_p90=round(float(np.percentile(terms,90)),4),n_trades_median=int(np.median([len(r['trades']) for r in runs])),
  hold0_total=int(sum(1 for r in runs for t in r['trades'] if t['ex']-t['en']==0)),
  max_dd_median=round(float(np.median([dd(r['eq']) for r in runs])),4),segments=seg(runs,cost),
  weekly_t_medseed=round(wt,3) if wt is not None else None,weekly_n=len(wv))

def bootstrap(runs,cost):
 rng=np.random.default_rng(20261211); terms=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+t['f']*(t['r']-cost) for t in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(n_boot=int(len(terms)),p10=round(float(np.percentile(terms,10)),4),median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))

def evaluate(by_day,ctrl_by,cost=0.005):
 runs=[run_basket(by_day,s,cost) for s in range(30)]
 ctrl=[run_basket(ctrl_by,s,cost) for s in range(30)]
 s,cs,bs=summarize(runs,cost),summarize(ctrl,cost),bootstrap(runs,cost)
 inc=round(s['terminal_median']-cs['terminal_median'],4)
 # paired diff t across seeds (log terminal diff)
 dl=np.log(np.maximum([r['terminal'] for r in runs],1e-12))-np.log(np.maximum([r['terminal'] for r in ctrl],1e-12))
 diff_t=float(dl.mean()/(dl.std(ddof=1)/np.sqrt(len(dl)))) if dl.std(ddof=1)>0 else None
 lines=dict(median_gt_1_44=s['terminal_median']>1.44,segments_both_gt_1=all(s['segments'][k]['median']>1 for k in s['segments']),
  p10_gt_1=s['terminal_p10']>1.0,random_increment_gt_0_2=inc>0.2,bootstrap_p10_gt_1=bs['p10']>1.0)
 return dict(summary=s,control=cs,random_increment=inc,paired_logdiff_t=round(diff_t,3) if diff_t is not None else None,
             bootstrap=bs,lines=lines,pass_count=int(sum(lines.values())))

def parity_filter(by_day,parity):
 return {en:[t for t in v if int(t['code'][-1])%2==parity] for en,v in by_day.items() if any(int(t['code'][-1])%2==parity for t in v)}

results={}
for cat in ('ctrl_change','earn_up'):
 by_day,funnel=build(cat)
 ctrl_by=control_candidates(sorted(by_day))
 print(cat,'control_days',len(ctrl_by),flush=True)
 costs={}
 for cost in COSTS:
  costs[str(cost)]=evaluate(by_day,ctrl_by,cost)
  print(cat,'cost',cost,json.dumps(costs[str(cost)],ensure_ascii=False),flush=True)
 ev=[t for v in by_day.values() for t in v]
 rs=np.array([t['r']-0.005 for t in ev]); y=np.array([t['yr'] for t in ev])
 event=dict(n=len(ev),mean_net=round(float(np.mean(rs)),4),med_net=round(float(np.median(rs)),4),
  hit=round(float(np.mean(rs>0)),3),hit10_50pct=round(float(np.nanmean([t['r10']>=0.5 for t in ev])),4),
  seg21_mean=round(float(np.mean(rs[y<=2023])),4),seg24_mean=round(float(np.mean(rs[y>=2024])),4),
  by_year={int(yy):dict(n=int((y==yy).sum()),mean_net=round(float(np.mean(rs[y==yy])),4)) for yy in range(2021,2027) if (y==yy).any()})
 halves={}
 for name,par in (('odd',1),('even',0)):
  hb=parity_filter(by_day,par); hc=parity_filter(ctrl_by,par)
  halves[name]=evaluate(hb,hc,0.005)
  halves[name]['buyable']=int(sum(len(v) for v in hb.values())); halves[name]['signal_days']=len(hb)
  print(cat,'half',name,json.dumps(halves[name],ensure_ascii=False),flush=True)
 formal=int(costs['0.005']['pass_count']==5 and halves['odd']['pass_count']==5 and halves['even']['pass_count']==5)
 results[cat]=dict(funnel=funnel,costs=costs,event=event,halves=halves,formal_pass=formal)
 print(cat,'event',event,'formal_pass',formal,flush=True)

assert results['ctrl_change']['costs']['0.005']['summary']['terminal_median']==0.0484, 'repro ctrl fail'
assert results['earn_up']['costs']['0.005']['summary']['terminal_median']==0.371, 'repro earn fail'
print('REPRO 46 @0.5% OK ctrl=0.0484 earn=0.3710')
print('FORMAL_PASS', {k:v['formal_pass'] for k,v in results.items()})
json.dump(results,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'result.json'),'w'),ensure_ascii=False,indent=1)
print('DONE 5620')
