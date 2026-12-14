#!/usr/bin/env python3
"""2660 Industry concentration risk of R1 S9 selected trades (diagnostic, formal_pass=0).
Selected trades = helper2649 frozen R1 S9 forward trades, reproduced exactly:
 Friday pool lu40>=6 & ret20>=0 (main-board, C>=3, non-ST PIT, R<0.095);
 t+1 limit-up; buy t+2 open (skip sealed/missing, 100-share lot vs 10000);
 exit en+5 close deferring missing/limit-down. Fridays 2025-07-04..2026-11-27.
Industry = Shenwan level-1 F004V from local sw_rows_*.csv batches
 (2590,2595,2599,2604,2609,2614/out,2619,2624,2629,2634,2639,2644),
 latest VARYDATE <= signal Friday (PIT-style; VARYDATE semantics unverified
 per 2647, so this is a diagnostic assignment, not a PIT industry signal).
 No row on/before Friday -> UNMAPPED (incl. future-only rows, counted apart).
Coverage anchor (2647): claimed with-SW 2153, active-success 2153/2391=0.9005;
 locally reproducible rows cover fewer codes (printed) -> unmapped share here
 is an upper bound vs claimed coverage; gap codes' rows not in local files.
Variants (weekly equal-weight, cost deducted per signal week as in 2649):
 all / mapped_only / mapped_minus_largest_overall / all_minus_largest_overall /
 per_week_minus_week_max (alphabetical tie-break) / unmapped_only.
Largest overall = most frequent mapped industry across all S9 trades.
Emptied weeks (if any) compound as 0 return and are counted.
Trials: 1 frozen rule + 6 concentration variants x 3 costs + odd/even on
 all_minus_largest; no threshold scan, no new strategy.
"""
import csv, glob, hashlib, json, os, collections, bisect
import numpy as np
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
WS='/home/hatch/workspace'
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
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2025-07-01' and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
# --- Shenwan local mapping ---
sw_files=sorted(glob.glob(f'{WS}/helper*/sw_rows_*.csv')+glob.glob(f'{WS}/helper*/out/sw_rows_*.csv'))
sw_by_code=collections.defaultdict(list); sw_rows=0
for f in sw_files:
 for r in csv.DictReader(open(f,encoding='utf-8')):
  sw_by_code[r['code']].append((r['VARYDATE'],r['F004V'])); sw_rows+=1
for c in sw_by_code: sw_by_code[c].sort()
sw_codes=len(sw_by_code)
def industry(code,friday):
 lst=sw_by_code.get(code)
 if not lst: return None,'no_local_row'
 dates=[x[0] for x in lst]; i=bisect.bisect_right(dates,friday)-1
 if i<0: return None,'future_only_row'
 return lst[i][1],'mapped'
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
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1)) if bench_mask.sum() else None
 trades=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  code=syms[i][-6:]; ind,why=industry(code,days[t])
  trades.append(dict(code=code,r=float(C[ex[i],i]/ep-1),ind=ind,why=why))
 weeks.append(dict(friday=days[t],bench=bench,trades=trades))
sig=[w for w in weeks if w['trades']]
all_tr=[tr for w in sig for tr in w['trades']]
mapped=[tr for tr in all_tr if tr['ind']]
unmapped=[tr for tr in all_tr if not tr['ind']]
ind_counts=collections.Counter(tr['ind'] for tr in mapped)
largest,largest_n=ind_counts.most_common(1)[0]
# per-week concentration
wk_rows=[]; max_shares_mapped=[]; max_shares_all=[]; hhis=[]; tie_weeks=0
for w in sig:
 cnt=collections.Counter(tr['ind'] for tr in w['trades'] if tr['ind'])
 n=len(w['trades']); nm=sum(cnt.values())
 if cnt:
  mx=max(cnt.values()); tops=sorted(k for k,v in cnt.items() if v==mx)
  if len(tops)>1: tie_weeks+=1
  max_shares_mapped.append(mx/nm); max_shares_all.append(mx/n)
  hhis.append(sum((v/nm)**2 for v in cnt.values()))
  wk_rows.append(dict(friday=w['friday'],n=n,mapped=nm,unmapped=n-nm,
    top_industry=tops[0],top_n=mx,top_share_mapped=round(mx/nm,4),
    top_share_all=round(mx/n,4),n_industries=len(cnt),tie=len(tops)>1))
 else:
  wk_rows.append(dict(friday=w['friday'],n=n,mapped=0,unmapped=n,
    top_industry=None,top_n=0,top_share_mapped=None,top_share_all=0.0,
    n_industries=0,tie=False))
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def variant(sel_fn,cost=0.005):
 """sel_fn(week)->list of r. Weeks with empty selection compound as 0, counted."""
 wk=[]; emptied=0; ntr=0
 for w in sig:
  rs=sel_fn(w); ntr+=len(rs)
  if rs: wk.append(float(np.mean(rs))-cost)
  else: wk.append(0.0); emptied+=1
 term=float(np.prod([1+x for x in wk]))
 eq=np.cumprod([1+x for x in wk]); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 seg={}
 for nm,cond in [('2025H2',lambda x:x<'2026-01-01'),('2026',lambda x:x>='2026-01-01')]:
  v=[x for w,x in zip(sig,wk) if cond(w['friday'])]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4) if v else None)
 allr=[r-cost for w in sig for r in sel_fn(w)]
 return dict(weeks=len(wk),emptied_weeks=emptied,trades=ntr,
  weekly_mean=round(float(np.mean(wk)),4),weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  terminal=round(term,4),max_dd=round(dd,4),segments=seg,
  event_net_mean=round(float(np.mean(allr)),4) if allr else None,
  event_net_median=round(float(np.median(allr)),4) if allr else None,
  event_win=round(float(np.mean(np.asarray(allr)>0)),4) if allr else None)
def week_max_ind(w):
 cnt=collections.Counter(tr['ind'] for tr in w['trades'] if tr['ind'])
 if not cnt: return None
 mx=max(cnt.values()); return sorted(k for k,v in cnt.items() if v==mx)[0]
sels={
 'all':lambda w:[tr['r'] for tr in w['trades']],
 'mapped_only':lambda w:[tr['r'] for tr in w['trades'] if tr['ind']],
 'mapped_minus_largest':lambda w:[tr['r'] for tr in w['trades'] if tr['ind'] and tr['ind']!=largest],
 'all_minus_largest':lambda w:[tr['r'] for tr in w['trades'] if tr['ind']!=largest],
 'per_week_minus_week_max':lambda w:[tr['r'] for tr in w['trades'] if tr['ind']!=week_max_ind(w)],
 'unmapped_only':lambda w:[tr['r'] for tr in w['trades'] if not tr['ind']],
}
res=dict(meta=dict(task='2660 industry concentration R1 S9',formal_pass=0,
 source='2649 frozen R1 S9 trades reproduced; local sw_rows batches; 2647 coverage anchor',
 sw_files=[os.path.relpath(f,WS) for f in sw_files],sw_rows_local=sw_rows,sw_codes_local=sw_codes,
 claimed_with_sw_2647=2153,claimed_active_success_2647='2153/2391=0.9005',
 local_gap_vs_claimed=2153-sw_codes,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 trials='1 frozen rule + 6 variants x 3 costs + odd/even all_minus_largest; no scan'),
 signal_weeks=len(sig),trades=len(all_tr),mapped=len(mapped),unmapped=len(unmapped),
 unmapped_share=round(len(unmapped)/len(all_tr),4),
 unmapped_why=dict(collections.Counter(tr['why'] for tr in unmapped)),
 unique_codes=len({tr['code'] for tr in all_tr}),
 unique_mapped_codes=len({tr['code'] for tr in mapped}),
 industry_counts=dict(ind_counts.most_common()),
 largest_industry=largest,largest_n=largest_n,
 largest_share_mapped=round(largest_n/len(mapped),4),
 largest_share_all=round(largest_n/len(all_tr),4),
 largest_share_bounds_if_unmapped_all_or_none=[round(largest_n/len(all_tr),4),
   round((largest_n+len(unmapped))/len(all_tr),4)],
 per_week=dict(max_share_mapped_mean=round(float(np.mean(max_shares_mapped)),4),
   max_share_mapped_median=round(float(np.median(max_shares_mapped)),4),
   max_share_mapped_max=round(float(np.max(max_shares_mapped)),4),
   max_share_all_mean=round(float(np.mean(max_shares_all)),4),
   hhi_mapped_mean=round(float(np.mean(hhis)),4),tie_weeks=tie_weeks,
   weeks_top_share_mapped_ge50=int(sum(1 for x in max_shares_mapped if x>=0.5))),
 bench_terminal_gross=round(float(np.prod([1+w['bench'] for w in sig])),4),
 variants={k:{str(c):variant(fn,c) for c in (0.0025,0.005,0.01)} for k,fn in sels.items()},
 week_rows=wk_rows)
# odd/even on all_minus_largest (diagnostic split-half, 0.5%)
for nm,par in [('odd',1),('even',0)]:
 res[f'all_minus_largest_{nm}']=variant(
  lambda w,p=par:[tr['r'] for tr in w['trades'] if tr['ind']!=largest and int(tr['code'][-1])%2==p])
# sanity vs 2649: all @0.5% terminal 0.2378, trades 220, weeks 64
assert res['trades']==220 and res['signal_weeks']==64, (res['trades'],res['signal_weeks'])
assert abs(res['variants']['all']['0.005']['terminal']-0.2378)<0.0002, res['variants']['all']['0.005']
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2660 industry concentration R1 S9 signal_weeks={len(sig)} trades={len(all_tr)} mapped={len(mapped)} unmapped={len(unmapped)} unmapped_share={res['unmapped_share']} why={res['unmapped_why']}")
emit(f"sw_local files={len(sw_files)} rows={sw_rows} codes={sw_codes} claimed_with_sw_2647=2153 gap={2153-sw_codes} claimed_active_success=2153/2391=0.9005")
emit(f"unique_codes={res['unique_codes']} unique_mapped_codes={res['unique_mapped_codes']} bench_terminal_gross={res['bench_terminal_gross']}")
emit(f"industry_counts={json.dumps(res['industry_counts'],ensure_ascii=False)}")
emit(f"largest={largest} n={largest_n} share_mapped={res['largest_share_mapped']} share_all={res['largest_share_all']} bounds={res['largest_share_bounds_if_unmapped_all_or_none']}")
emit(f"per_week={res['per_week']}")
for k in sels:
 for c in ('0.0025','0.005','0.01'):
  v=res['variants'][k][c]
  emit(f"{k} cost={c} weeks={v['weeks']} emptied={v['emptied_weeks']} trades={v['trades']} wk_mean={v['weekly_mean']} wk_t={v['weekly_t']} term={v['terminal']} maxDD={v['max_dd']} seg={v['segments']} ev_mean={v['event_net_mean']} ev_med={v['event_net_median']} win={v['event_win']}")
for nm in ('odd','even'):
 v=res[f'all_minus_largest_{nm}']
 emit(f"all_minus_largest {nm} cost=0.005 trades={v['trades']} wk_t={v['weekly_t']} term={v['terminal']} seg={v['segments']} ev_mean={v['event_net_mean']}")
emit("formal_pass=0")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
