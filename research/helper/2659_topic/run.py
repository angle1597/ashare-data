#!/usr/bin/env python3
"""2659 float-market-cap tertile diagnostic for R1 (S9) vs equal-weight benchmark.
Rule frozen as in 2649: Friday S9 pool lu40>=6 & ret20>=0 (BASE main-board,
C[t]>=3, non-ST[t] PIT, R[t]<0.095); t+1 limit-up; buy t+2 open (skip sealed/
missing, 100-share lot vs 10000); exit en+5 close, defer missing/limit-down.
Period: Fridays 2021-01-01..last with exit in data (data to 2026-12-08).
Float mkt cap, point-in-time BEFORE signal Friday: C[t-1] * liqaShare from
fin_bs.csv.gz latest pubDate < Friday (tie: latest statDate; liqaShare>0).
Tertile cutoffs each Friday from that Friday's BASE stocks with valid cap;
small/mid/large assigned by those cutoffs. Benchmark: same signal weeks,
BASE stocks in same tertile, same t+2 open->en+5 close, gross (net0.5 also).
Weekly equal-weight per tertile, compounded; costs 0.25/0.5/1% on rule.
Five-line mapping per tertile (diagnostic): L1 term>bench gross; L2 both
2021-23 & 2024-26 terms>1; L3 weekly t>=2; L4 term-bench>0.2; L5 bootstrap
weekly p10>1. Odd/even code-last-digit split-half run for every tertile.
Diagnostic only: formal_pass=0 regardless; no threshold scan, 1 frozen rule.
"""
import hashlib, json, os
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
# PIT liqaShare panel: effective first trading day strictly after pubDate,
# so panel[t] only contains pubDate < days[t]. Forward-fill; also pub age panel.
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy()
fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate'])
sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); pub_ord=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
n_fin_used=0
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))  # first day > pubDate
 if t>=T: continue
 liqa[t,i]=liq; pub_ord[t,i]=po; n_fin_used+=1
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]; pub_ord[t,m]=pub_ord[t-1,m]
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
weeks=[]; funnel=dict(base=0,base_cap_valid=0,s9_pool=0,s9_sig=0,trades=0,trades_classified=0,
                      bench_classified_stockweeks=0,stale400_classified_trades=0)
cut_small=[]; cut_large=[]
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 cap=C[t-1]*liqa[t]  # price day before signal; shares published before signal
 cap_ok=base&np.isfinite(cap)&(cap>0)
 tert=np.full(N,-1,dtype=int); cuts=None
 if cap_ok.sum()>=30:
  q1,q2=np.quantile(cap[cap_ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[cap_ok&(cap<=q1)]=0; tert[cap_ok&(cap>q1)&(cap<=q2)]=1; tert[cap_ok&(cap>q2)]=2
  cut_small.append(q1/1e8); cut_large.append(q2/1e8)  # yi yuan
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
  age=int(day_ord[t]-pub_ord[t,i]) if np.isfinite(pub_ord[t,i]) else None
  trades.append(dict(code=syms[i][-6:],r=float(C[ex[i],i]/ep-1),tert=int(tert[i]),
                     cap_yi=float(cap[i]/1e8) if np.isfinite(cap[i]) else None,pub_age=age))
 bench={}
 for k in range(3):
  bm=base&ok&np.isfinite(C[ex0])&(tert==k)
  bench[k]=dict(r=float(np.mean(C[ex0,bm]/O[en,bm]-1)) if bm.sum() else None,n=int(bm.sum()))
  funnel['bench_classified_stockweeks']+=int(bm.sum())
 funnel['base']+=int(base.sum()); funnel['base_cap_valid']+=int(cap_ok.sum())
 funnel['s9_pool']+=int(s9.sum()); funnel['s9_sig']+=int((s9&t1lu).sum())
 funnel['trades']+=len(trades); funnel['trades_classified']+=sum(x['tert']>=0 for x in trades)
 funnel['stale400_classified_trades']+=sum(x['tert']>=0 and x['pub_age'] is not None and x['pub_age']>400 for x in trades)
 weeks.append(dict(friday=days[t],trades=trades,bench=bench,cuts_yi=cuts))
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(sel,cost=0.005,seed=2659):
 """sel: list of (friday,[trade r],bench gross r or None) signal weeks"""
 wk=[float(np.mean(rs))-cost for _,rs,_ in sel]
 bn=[bb for _,_,bb in sel if bb is not None]
 exc=[w-bb for w,(_,_,bb) in zip(wk,sel) if bb is not None]
 term=float(np.prod([1+w for w in wk])) if wk else None
 bterm=float(np.prod([1+x for x in bn])) if bn else None
 bterm_net=float(np.prod([1+x-cost for x in bn])) if bn else None
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_),w in zip(sel,wk) if cond(f)]; bv=[bb for (f,_,bb) in sel if cond(f) and bb is not None]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4) if v else None,
               bench_terminal=round(float(np.prod([1+x for x in bv])),4) if bv else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_ in sel)):
  v=[w for (f,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=round(float(np.prod([1+x for x in v])),4)
 rng=np.random.default_rng(seed); boot=None
 if wk:
  idx=rng.integers(0,len(wk),size=(10000,len(wk)))
  boot=round(float(np.percentile(np.prod(1+np.asarray(wk)[idx],axis=1),10)),4)
 eq=np.cumprod([1+w for w in wk]) if wk else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 beq=np.cumprod([1+x for x in bn]) if bn else np.array([])
 bdd=float((beq/np.maximum.accumulate(beq)-1).min()) if len(beq) else None
 allr=[r-cost for _,rs,_ in sel for r in rs]
 lines=dict(L1_term_gt_bench=bool(term and bterm and term>bterm),
  L2_both_seg_gt1=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3_weekly_t_ge2=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4_term_minus_bench_gt02=bool(term and bterm and term-bterm>0.2),
  L5_boot_p10_gt1=bool(boot and boot>1))
 return dict(signal_weeks=len(sel),trades=len(allr),
  weekly_net_mean=round(float(np.mean(wk)),4) if wk else None,
  weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  bench_weekly_mean=round(float(np.mean(bn)),4) if bn else None,
  bench_weekly_t=round(tstat(bn),4) if tstat(bn) is not None else None,
  excess_mean=round(float(np.mean(exc)),4) if exc else None,
  excess_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  terminal=round(term,4) if term else None,bench_terminal_gross=round(bterm,4) if bterm else None,
  bench_terminal_net_samecost=round(bterm_net,4) if bterm_net else None,
  term_minus_bench=round(term-bterm,4) if term and bterm else None,
  max_dd_weekly=round(dd,4) if dd is not None else None,
  bench_max_dd_weekly=round(bdd,4) if bdd is not None else None,
  segments=seg,yearly=yearly,boot_p10=boot,
  event_net_mean=round(float(np.mean(allr)),4) if allr else None,
  event_net_median=round(float(np.median(allr)),4) if allr else None,
  event_win=round(float(np.mean(np.asarray(allr)>0)),4) if allr else None,
  lines=lines,lines_pass=int(sum(lines.values())))
def sel(tert=None,parity=None):
 out=[]
 for w in weeks:
  rs=[x['r'] for x in w['trades'] if (tert is None or x['tert']==tert)
      and (parity is None or int(x['code'][-1])%2==parity)]
  if rs:
   bb=w['bench'][tert]['r'] if tert is not None else None
   if tert is None:  # pooled bench: n-weighted across tertiles
    tot=sum(w['bench'][k]['n'] for k in range(3))
    bb=sum(w['bench'][k]['r']*w['bench'][k]['n'] for k in range(3) if w['bench'][k]['r'] is not None)/tot if tot else None
   out.append((w['friday'],rs,bb))
 return out
names={0:'small',1:'mid',2:'large'}
res=dict(meta=dict(task='2659 float-cap tertile diagnostic R1 S9 vs equal weight',formal_pass=0,
 diagnostic_only=True,
 cap_def='C[t-1]*liqaShare latest pubDate<Friday (fin_bs.csv.gz); tertile cuts from BASE valid-cap stocks each Friday',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2 isST; fin_bs liqaShare rows_used={n_fin_used}',
 fridays_total=len(fridays),friday_first=days[fridays[0]],friday_last=days[fridays[-1]],funnel=funnel,
 cut_median_yi=dict(small_max=round(float(np.median(cut_small)),2),large_min=round(float(np.median(cut_large)),2)),
 trials='1 frozen rule x 3 tertiles + 3 benchmarks + 3 costs + odd/even split; no scan'))
for k in range(3):
 res[names[k]]=dict(costs={str(c):stats(sel(k),c) for c in (0.0025,0.005,0.01)},
                    odd=stats(sel(k,1)),even=stats(sel(k,0)),
                    trade_share=round(res_share:=sum(x['tert']==k for w in weeks for x in w['trades'])/max(funnel['trades_classified'],1),4),
                    cap_yi_median_trades=round(float(np.median([x['cap_yi'] for w in weeks for x in w['trades'] if x['tert']==k])),2))
res['pooled']=dict(costs={str(c):stats(sel(None),c) for c in (0.0025,0.005,0.01)},
                   odd=stats(sel(None,1)),even=stats(sel(None,0)))
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2659 float-cap tertiles fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} data_end={days[-1]}")
emit(f"funnel {json.dumps(funnel)} cut_median_yi={res['meta']['cut_median_yi']}")
for nm in ('small','mid','large','pooled'):
 extra=f" share={res[nm]['trade_share']} cap_med_yi={res[nm]['cap_yi_median_trades']}" if nm!='pooled' else ''
 for c,st in res[nm]['costs'].items():
  emit(f"{nm} cost={c} weeks={st['signal_weeks']} trades={st['trades']}{extra} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} bench_wk_mean={st['bench_weekly_mean']} bench_wk_t={st['bench_weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench_gross={st['bench_terminal_gross']} bench_net={st['bench_terminal_net_samecost']} diff={st['term_minus_bench']} maxDD={st['max_dd_weekly']} benchDD={st['bench_max_dd_weekly']} seg={st['segments']} yearly={st['yearly']} boot_p10={st['boot_p10']} ev_mean={st['event_net_mean']} ev_med={st['event_net_median']} win={st['event_win']} lines={st['lines_pass']}/5 {st['lines']}")
 for pn in ('odd','even'):
  st=res[nm][pn]
  emit(f"{nm} {pn} cost=0.005 weeks={st['signal_weeks']} trades={st['trades']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal_gross']} diff={st['term_minus_bench']} seg={st['segments']} boot_p10={st['boot_p10']} ev_mean={st['event_net_mean']} lines={st['lines_pass']}/5 {st['lines']}")
emit("formal_pass=0 (diagnostic only)")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
