#!/usr/bin/env python3
"""HELPER 23: regime split of items 7-18 main cells. State vars use signal-day-and-before only.
Proxy index = v2 mainboard equal-weight (local panel); SSE original values NOT verified."""
import csv, gzip, json, math, os, statistics as st
from collections import defaultdict
import numpy as np

HOME=os.path.expanduser("~")
HF=f"{HOME}/workspace/goals/goal-4/hidden_files"
OUT=os.path.dirname(os.path.abspath(__file__))
z=np.load(f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz",allow_pickle=True)
C,days=z['C'],list(z['days']); didx={d:i for i,d in enumerate(days)}
zb=np.load(f"{HOME}/workspace/18w-work/bs_aligned_v2.npz",allow_pickle=True)
amt=np.nansum(np.where(np.isfinite(zb['amt']),zb['amt'],0),axis=1)
# EW daily return: mean of valid stock returns, |r|<=0.25
R=np.full_like(C,np.nan); R[1:]=C[1:]/C[:-1]-1
R[~np.isfinite(R)]=np.nan; R[np.abs(R)>0.25]=np.nan
ew=np.nanmean(R,axis=1); ew[0]=0
idx=np.cumprod(1+ew)
def regime(sig):
    i=didx[sig]
    ma20=idx[i-19:i+1].mean() if i>=19 else np.nan
    ma60=idx[i-59:i+1].mean() if i>=59 else np.nan
    r5=idx[i]/idx[i-5]-1 if i>=5 else np.nan
    w=amt[max(0,i-249):i+1]; pct=(w<amt[i]).mean() if len(w)>=60 else np.nan
    return {
      'MA20': '上' if idx[i]>ma20 else '下',
      'MA60': '上' if idx[i]>ma60 else '下',
      '近5日': '<-2%' if r5<-0.02 else '-2~0%' if r5<0 else '0~2%' if r5<0.02 else '>2%',
      '成交额分位': '低(<33)' if pct<1/3 else '中(33-67)' if pct<2/3 else '高(>67)'}
def bench(entry,exitd):
    return idx[didx[exitd]]/idx[didx[entry]]-1
def rows(path):
    op=gzip.open if path.endswith('.gz') else open
    with op(path,'rt') as f: return list(csv.DictReader(f))
def prev_day(d): return days[didx[d]-1]
def add_day(d,k): return days[didx[d]+k]

items=[]  # (item,label,signal,entry,net,excess)
def load(item,label,recs): items.append((item,label,recs))
r=[x for x in rows(f"{HF}/helper-07/trades.csv") if x['group']=='buyable' and x['ret5']]
load('07','控股权变更持5',[ (prev_day(x['entry_date']),x['entry_date'],float(x['ret5'])-0.005,float(x['ret5'])-0.005-bench(x['entry_date'],x['exit5_date'])) for x in r])
r=[x for x in rows(f"{HF}/helper-08/trades.csv") if x['group']=='buyable' and x['ret5']]
load('08','业绩预增持5',[ (prev_day(x['entry_date']),x['entry_date'],float(x['ret5'])-0.005,float(x['ret5'])-0.005-bench(x['entry_date'],x['exit5_date'])) for x in r])
r=rows(f"{HF}/helper-run-20261211-1427/09-r1/trades_s9a.csv")
load('09','S9a池',[ (x['friday'],x['entry_date'],float(x['r_entry_net']),float(x['r_entry_net'])-bench(x['entry_date'],x['exit_date'])) for x in r])
r=rows(f"{HF}/helper-62deep/62_deep/trades.csv")
load('10/62','冷门D+门lag1持10(seed0)',[ (prev_day(x['entry']),x['entry'],float(x['r_net05']),float(x['r_net05'])-float(x['bench_hold'])) for x in r])
r=rows(f"{HF}/helper-11-panic-cold/work/trades.csv")
load('11','稳涨+恐慌(seed0)',[ (prev_day(x['entry']),x['entry'],float(x['net']),float(x['net'])-bench(x['entry'],x['exit'])) for x in r])
r=[x for x in rows(f"{HF}/helper-12-panic/out/events.csv") if x['kind']=='A_all' and x['hold']=='5']
load('12','恐慌全主板持5(事件)',[ (x['signal'],x['entry'],float(x['gross'])-0.005,float(x['gross'])-0.005-bench(x['entry'],x['exit'])) for x in r])
r=rows(f"{HF}/helper-13b/trades.csv")
load('13','竞价过滤冷门(1%成本)',[ (prev_day(x['entry_day']),x['entry_day'],float(x['r_net10']),float(x['r_net10'])-bench(x['entry_day'],x['exit_day'])) for x in r])
r=rows(f"{HF}/helper-14/trades_primary.csv")
load('14','尾盘放量H3',[ (x['date'],x['entry_date'],float(x['H3'])-0.005,float(x['H3_ex'])-0.005) for x in r])
r=rows(f"{HF}/helper-15/trades_primary.csv")
load('15','龙虎榜机构H5',[ (x['date'],x['entry_date'],float(x['H5'])-0.005,float(x['H5_ex'])-0.005) for x in r])
r=rows(f"{HF}/helper-16/trades_h20.csv")
load('16','股东户数降H20',[ (prev_day(x['entry_date']),x['entry_date'],float(x['ret'])-0.005,float(x['excess'])-0.005) for x in r])
r=[x for x in rows(f"{HF}/helper-18/trades.csv.gz") if x['group'].startswith('lo_') and x['ret5']]
load('18','融资暴跌组持5',[ (x['signal_date'],x['entry_date'],float(x['ret5'])-0.005,float(x['ret5'])-0.005-bench(x['entry_date'],add_day(x['entry_date'],5))) for x in r])

def week(d):
    import datetime; y,w,_=datetime.date.fromisoformat(d).isocalendar(); return f"{y}W{w:02d}"
def summ(recs):
    n=len(recs); net=[x[2] for x in recs]; ex=[x[3] for x in recs]
    wk=defaultdict(list)
    for x in recs: wk[week(x[1])].append(x[3])
    wm=[st.mean(v) for v in wk.values()]
    t=st.mean(wm)/(st.stdev(wm)/math.sqrt(len(wm))) if len(wm)>2 and st.stdev(wm)>0 else float('nan')
    return dict(n=n,weeks=len(wm),net=st.mean(net) if n else None,excess=st.mean(ex) if n else None,t_week_excess=t)

cells=[]; lines=[]
lines.append(f"EW proxy index terminal 2020-09-28..{days[-1]}: {idx[-1]:.4f}; 2021-01-04..2026-11-30: {idx[didx['2026-11-30']]/idx[didx['2021-01-04']]:.4f} (prior reports 1.3427)")
DIMS=['MA20','MA60','近5日','成交额分位']
for item,label,recs in items:
    recs=[x for x in recs if x[0] in didx and didx[x[0]]>=60]
    s=summ(recs); cells.append(dict(item=item,label=label,dim='全体',cell='全体',**s))
    lines.append(f"\n{item} {label} 全体 n={s['n']} 周={s['weeks']} 净均值={s['net']*100:.3f}% 超额={s['excess']*100:.3f}% 周t(超额)={s['t_week_excess']:.2f}")
    regs=[regime(x[0]) for x in recs]
    for dim in DIMS:
        vals=sorted(set(g[dim] for g in regs))
        for v in vals:
            sub=[x for x,g in zip(recs,regs) if g[dim]==v]; ss=summ(sub)
            cells.append(dict(item=item,label=label,dim=dim,cell=v,**ss))
            lines.append(f"  {dim}={v}: n={ss['n']} 周={ss['weeks']} 净={ss['net']*100:.3f}% 超额={ss['excess']*100:.3f}% 周t={ss['t_week_excess']:.2f}")
regime_cells=[c for c in cells if c['dim']!='全体']
lines.append(f"\ncount trials: 本轮状态格 {len(regime_cells)} 个 (11项x11格; 17无数据) + 全体 {len(items)}; 历史筛选约15000组未计入校正")
sig=[c for c in regime_cells if abs(c['t_week_excess'])>=2]
bonf=[c for c in regime_cells if abs(c['t_week_excess'])>=3.6]
lines.append(f"名义|周t|>=2 的状态格: {len(sig)}; Bonferroni(121格,|t|>=3.6近似)后: {len(bonf)}")
for c in sorted(sig,key=lambda c:-abs(c['t_week_excess'])):
    lines.append(f"  SIG {c['item']} {c['dim']}={c['cell']} n={c['n']} 周={c['weeks']} 净={c['net']*100:.3f}% 超额={c['excess']*100:.3f}% 周t={c['t_week_excess']:.2f}")
with open(f"{OUT}/regime_cells.csv","w",newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(cells[0].keys())); w.writeheader(); w.writerows(cells)
json.dump(dict(cells=cells,trials=len(regime_cells),bonferroni_survivors=len(bonf)),open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
txt="\n".join(lines)+"\n"; open(f"{OUT}/output.txt","w").write(txt); print(txt)
