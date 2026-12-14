#!/usr/bin/env python3
"""2888 公告窄口(R2)信号滑点: 入场价 开盘 vs 当日均价(VWAP) vs 收盘 三口径敏感性.
原定义出处: 18w-work/46_ann_narrow_prereg.md (2026-12-11冻结) + HELPER_TODO保留R2行:
两格 ctrl_change(控股权变更)+earn_up(业绩预增), PIT signal_date(盘前<09:15当日,否则下一交易日),
同code+category+signal_date去重, signal_date入场, en+5收盘卖(缺失/跌停顺延<=60日),
合格: 前收>=3/入场日非ST(PIT)/开盘相对前收(-9.5%,+9.5%)/1万100股整手, net=f*(r-cost).
篮子: 时序空仓随机抽1, seeds0-29, 下一入场>上一出场; 对照同信号日历随机合格主板股.
本项唯一变量=入场价口径: open(原定义) / vwap=amt/(100*V)(amt元,V手; raw价,
按 open_raw=close_bs*O/C 缩放到复权尺度: entry=O*vwap_raw/open_raw) / close(信号日收盘,
可执行但用全天信息, 仅滑点对照). 三口径同事件集(VWAP缺失剔除计数), 同种子同抽选.
滑点=entry/open-1 逐笔分布. 成本0.25/0.5/1%, 0.5%主判五线+代码末位奇偶分半.
试验数: 1冻结规则x2格+合并 x3入场口径 x3成本; 无阈值扫描/不换分半.
"""
import hashlib, json, os, math
import numpy as np, pandas as pd
from datetime import datetime
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
OUT=os.path.dirname(os.path.abspath(__file__)); CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605','cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf','bs SHA STOP'
print('SHA GATE PASSED panel+bs')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=[d[k].astype(float) for k in ('O','C','H','L','V')]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)
isST=b['isST'].astype(bool); amt=b['amt'].astype(float); cb=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'panel {days[0]}..{days[-1]} T={T} N={N}')
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
# VWAP sanity: raw vwap vs close_bs, within [L,H] scaled
with np.errstate(invalid='ignore',divide='ignore'):
 VW=amt/(100.0*V)
 m=np.isfinite(VW)&(VW>0)&np.isfinite(cb)&(cb>0)&np.isfinite(C)&(C>0)
 print('vwap/close_bs median',round(float(np.median((VW[m]/cb[m]))),6),
       'within_[L,H]_frac',round(float(np.mean(((VW[m]/cb[m])>=(L[m]/C[m]))&((VW[m]/cb[m])<=(H[m]/C[m])))),6))

frames=[]
for y in range(2021,2027):
 f=f'{ANN}/ann_classified_{y}.csv'; print(f,'sha',sha(f)[:12])
 frames.append(pd.read_csv(f,dtype=str,usecols=['code','signal_date','category','stage']))
cls=pd.concat(frames,ignore_index=True)
print('classified rows',len(cls),'signal range',cls.signal_date.min(),cls.signal_date.max())

def exit_day(en,i):
 ex=en+5
 for _ in range(60):
  if ex>=T: return None
  if np.isfinite(C[ex,i]) and R[ex,i]>-0.095: return ex
  ex+=1
 return None
def make_trade(en,i):
 """returns trade with 3 entry prices (adj scale) or (None,why)."""
 if en<1 or en+5>=T: return None,'window'
 prev=C[en-1,i]; o=O[en,i]
 if not np.isfinite(prev) or prev<3: return None,'price_lt3_or_missing'
 if isST[en,i]: return None,'st'
 if not np.isfinite(o) or o<=0: return None,'no_open'
 rel=o/prev-1
 if rel>=0.095: return None,'limup_open'
 if rel<=-0.095: return None,'limdown_open'
 if not np.isfinite(C[en,i]) or C[en,i]<=0: return None,'no_close'
 vw=VW[en,i]
 if not np.isfinite(vw) or vw<=0 or not np.isfinite(cb[en,i]) or cb[en,i]<=0:
  return None,'no_vwap'
 open_raw=cb[en,i]*o/C[en,i]
 e_vwap=o*vw/open_raw
 ex=exit_day(en,i)
 if ex is None: return None,'exit_void'
 tr=dict(en=int(en),ex=int(ex),i=int(i),sym=syms[i],code=syms[i][-6:],date=days[en])
 for name,e in (('open',o),('vwap',e_vwap),('close',C[en,i])):
  sh=int(CAP//(e*100))*100
  if sh<=0: return None,f'lot0_{name}'
  tr[f'f_{name}']=float(sh*e/CAP); tr[f'r_{name}']=float(C[ex,i]/e-1)
  tr[f'slip_{name}']=float(e/o-1)
 return tr,None

def build(cat):
 sub=cls[cls.category==cat].copy(); raw=len(sub)
 sub=sub.dropna(subset=['signal_date']); sub['code6']=sub.code.astype(str).str.zfill(6)
 sub=sub.drop_duplicates(['code6','signal_date'],keep='first')
 funnel=dict(raw=raw,dedup=len(sub)); by_day={}; skips={}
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

last_digit=np.array([int(s[-1]) for s in syms])
def control_candidates(signal_days):
 """light: {en: eligible idx array}; trade built on draw (OOM-safe).
 Eligibility pre-filter same as make_trade entry checks; exit/lot/vwap
 failures redraw with same rng (noted deviation vs materialized control)."""
 by_day={}
 for en in signal_days:
  if en<1 or en+5>=T: continue
  prev=C[en-1]; o=O[en]
  with np.errstate(invalid='ignore',divide='ignore'): rel=o/prev-1
  ok=np.isfinite(prev)&(prev>=3)&(~isST[en])&np.isfinite(o)&(o>0)&(rel>-0.095)&(rel<0.095) \
     &np.isfinite(C[en])&(C[en]>0)&np.isfinite(VW[en])&(VW[en]>0)&np.isfinite(cb[en])&(cb[en]>0)
  idx=np.where(ok)[0]
  if len(idx): by_day[en]=idx
 return by_day
def run_ctrl(ctrl_idx,seed,entry='open',cost=0.005):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0; eq=[1.0]
 for en in sorted(ctrl_idx):
  if en<=free: continue
  idx=ctrl_idx[en]; tr=None
  for _ in range(50):
   i=int(idx[int(rng.integers(0,len(idx)))])
   tr,why=make_trade(en,i)
   if tr: break
  if not tr: continue
  taken.append(tr); free=tr['ex']
  cap*=1+tr[f'f_{entry}']*(tr[f'r_{entry}']-cost); eq.append(cap)
 return dict(seed=seed,terminal=cap,trades=taken,eq=np.array(eq))

def run_basket(by_day,seed,entry='open',cost=0.005):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0; eq=[1.0]
 for en in sorted(by_day):
  if en<=free: continue
  lst=by_day[en]; tr=lst[int(rng.integers(0,len(lst)))]
  taken.append(tr); free=tr['ex']
  cap*=1+tr[f'f_{entry}']*(tr[f'r_{entry}']-cost); eq.append(cap)
 return dict(seed=seed,terminal=cap,trades=taken,eq=np.array(eq))
def seg_year(runs,entry,cost):
 def med(mask):
  vals=[];ns=[]
  for r in runs:
   ts=[t for t in r['trades'] if mask(t['date'])]; ns.append(len(ts))
   vals.append(float(np.prod([1+t[f'f_{entry}']*(t[f'r_{entry}']-cost) for t in ts])) if ts else np.nan)
  return dict(median=round(float(np.nanmedian(vals)),4),n_median=int(np.median(ns)))
 return dict(seg_2021_23=med(lambda dt:dt<'2024-01-01'),seg_2024_26=med(lambda dt:dt>='2024-01-01'),
             yearly={str(y):med(lambda dt,y=y:dt.startswith(str(y))) for y in range(2021,2027)})
def summarize(runs,entry,cost):
 terms=np.array([r['terminal'] for r in runs])
 def dd(eq):
  peak=np.maximum.accumulate(eq); return float((eq/np.maximum(peak,1e-12)-1).min())
 return dict(terminal_median=round(float(np.median(terms)),4),
  terminal_p10=round(float(np.percentile(terms,10)),4),
  terminal_p90=round(float(np.percentile(terms,90)),4),
  n_trades_median=int(np.median([len(r['trades']) for r in runs])),
  hold0_total=int(sum(1 for r in runs for t in r['trades'] if t['ex']-t['en']==0)),
  max_dd_median=round(float(np.median([dd(r['eq']) for r in runs])),4),
  max_dd_worst=round(float(np.min([dd(r['eq']) for r in runs])),4),
  **seg_year(runs,entry,cost))
def bootstrap(runs,entry,cost=0.005):
 rng=np.random.default_rng(20261211); terms=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+t[f'f_{entry}']*(t[f'r_{entry}']-cost) for t in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(n_boot=int(len(terms)),p10=round(float(np.percentile(terms,10)),4),
  median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))
def tstat(x):
 x=np.asarray(x,float); x=x[np.isfinite(x)]
 if len(x)<2 or x.std(ddof=1)==0: return None
 return round(float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))),4)
def weekly(by_day,entry,cost=0.005):
 wk={}
 for en,ts in by_day.items():
  dt=datetime.strptime(days[en],'%Y-%m-%d'); key=f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
  wk.setdefault(key,[]).extend([t[f'r_{entry}']-cost for t in ts])
 means=np.array([np.mean(v) for v in wk.values()])
 return dict(weeks=len(wk),week_mean_net=round(float(means.mean()),6),
             week_t=tstat(means),week_terminal_eq=round(float(np.prod(1+means)),4)),wk
def five(s,cs,bs):
 inc=round(s['terminal_median']-cs['terminal_median'],4)
 lines=dict(median_gt_1_44=s['terminal_median']>1.44,
  segments_both_gt_1=s['seg_2021_23']['median']>1 and s['seg_2024_26']['median']>1,
  p10_gt_1=s['terminal_p10']>1.0,random_increment_gt_0_2=inc>0.2,
  bootstrap_p10_gt_1=bs['p10']>1.0)
 return inc,lines,int(sum(lines.values()))
def slip_dist(ev,entry):
 s=np.array([t[f'slip_{entry}'] for t in ev])
 return dict(n=len(s),mean=round(float(s.mean()),6),median=round(float(np.median(s)),6),
  p10=round(float(np.percentile(s,10)),6),p90=round(float(np.percentile(s,90)),6),
  p1=round(float(np.percentile(s,1)),6),p99=round(float(np.percentile(s,99)),6),
  frac_pos=round(float(np.mean(s>0)),4),frac_abs_gt_1pct=round(float(np.mean(np.abs(s)>0.01)),4),
  frac_abs_gt_3pct=round(float(np.mean(np.abs(s)>0.03)),4))

results={}
pools={}
for cat in ('ctrl_change','earn_up'):
 by_day,funnel=build(cat); pools[cat]=by_day
merged={}
for cat in pools:
 for en,ts in pools[cat].items(): merged.setdefault(en,[]).extend(ts)
pools['merged']=merged
print('merged buyable',sum(len(v) for v in merged.values()),'signal_days',len(merged))

for cat,by_day in pools.items():
 ev=[t for v in by_day.values() for t in v]
 ctrl_by=control_candidates(sorted(by_day))
 out=dict(n_events=len(ev),signal_days=len(by_day),
          signal_range=[days[min(by_day)],days[max(by_day)]])
 if cat!='merged': out['funnel']=None
 for entry in ('open','vwap','close'):
  eout=dict(slip=slip_dist(ev,entry))
  for cost in (0.0025,0.005,0.01):
   runs=[run_basket(by_day,s,entry,cost) for s in range(30)]
   ctrl=[run_ctrl(ctrl_by,s,entry,cost) for s in range(30)]
   s,cs=summarize(runs,entry,cost),summarize(ctrl,entry,cost)
   rs=np.array([t[f'r_{entry}']-cost for t in ev])
   eout[f'cost_{cost}']=dict(summary=s,control_median=cs['terminal_median'],
    event=dict(n=len(ev),mean_net=round(float(rs.mean()),6),
     med_net=round(float(np.median(rs)),6),hit=round(float(np.mean(rs>0)),4),
     event_t=tstat(rs)))
  runs=[run_basket(by_day,s,entry) for s in range(30)]
  ctrl=[run_ctrl(ctrl_by,s,entry) for s in range(30)]
  s,cs,bs=summarize(runs,entry,0.005),summarize(ctrl,entry,0.005),bootstrap(runs,entry)
  inc,lines,pc=five(s,cs,bs)
  wk,_=weekly(by_day,entry)
  cwk=dict(note='control weekly from 30-seed basket trades pooled')
  _ct={}
  for r in ctrl:
   for t in r['trades']: _ct.setdefault(t['en'],[]).append(t)
  cwk.update(weekly(_ct,entry)[0])
  eout.update(bootstrap=bs,random_increment=inc,lines=lines,pass_count=pc,
              weekly=wk,control_weekly=cwk)
  halves={}
  for name,par in (('odd',1),('even',0)):
   sub={en:[t for t in ts if int(t['code'][-1])%2==par] for en,ts in by_day.items()}
   sub={en:ts for en,ts in sub.items() if ts}
   csub={en:idx[last_digit[idx]%2==par] for en,idx in ctrl_by.items() if en in sub}
   csub={en:idx for en,idx in csub.items() if len(idx)}
   hr=[run_basket(sub,sd,entry) for sd in range(30)]
   hc=[run_ctrl(csub,sd,entry) for sd in range(30)]
   hs,hcs,hbs=summarize(hr,entry,0.005),summarize(hc,entry,0.005),bootstrap(hr,entry)
   hinc,hlines,hpc=five(hs,hcs,hbs)
   halves[name]=dict(n_events=sum(len(v) for v in sub.values()),
    terminal_median=hs['terminal_median'],p10=hs['terminal_p10'],
    seg=[hs['seg_2021_23']['median'],hs['seg_2024_26']['median']],
    control_median=hcs['terminal_median'],bootstrap_p10=hbs['p10'],
    random_increment=hinc,lines=hlines,pass_count=hpc)
  eout['split_half']=halves
  eout['formal_pass']=int(pc==5 and all(h['pass_count']==5 for h in halves.values()))
  out[entry]=eout
  print(cat,entry,'term_med@0.5%',s['terminal_median'],'p10',s['terminal_p10'],
        'ctrl',cs['terminal_median'],'pass',pc,'halves',
        halves['odd']['pass_count'],halves['even']['pass_count'],
        'slip_mean',eout['slip']['mean'],'slip_med',eout['slip']['median'],
        'event_mean_net',eout['cost_0.005']['event']['mean_net'],'wk_t',wk['week_t'])
 results[cat]=out
print('formal_pass_total',sum(results[c][e]['formal_pass'] for c in results for e in ('open','vwap','close')))
json.dump(results,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
print('DONE 2888')
