#!/usr/bin/env python3
"""5365 632头部3笔入场日构成审计(续5360):公告链时点构成+入场日量价, 对照其余32笔.
只审计不改冻结,formal_pass=0,新试验0,不立过滤.
头部3笔定义=5360逐事件对数贡献contrib=taken/30*dlog最负3笔(脚本复现断言).
公告链取自632饲料ann_classified_20??.csv(与632冻结脚本同一ANN目录/同一筛选口径):
 触发=category=increase & stage=plan & title不含终止|取消, code+signal_date匹配事件;
 前置中标=category=contract & title含中标 & 不含终止|取消|候选人|预中标|拟中标,
 且signal_date距触发signal_date 31..365天(632的any()条件);632未指定取哪一笔,
 本审计列全部合格前置并以最近一笔(间隔最小)为对照口径,同时报最远一笔.
入场日:gap=O[en]/Cf[en-1]-1,intra=Cf[en]/O[en]-1,day=(1+gap)(1+intra)-1,
量比=V[en]/V[en-1](缓存cache_full5_v2仅OHLCV,无成交额字段,额=未核实).
分位=pct_le=#(35笔中<=该值)/35.依赖18w-work冻结脚本632(截断exec,不改原文件)+本地缓存."""
import datetime as dt, glob
import numpy as np, pandas as pd
from collections import defaultdict, Counter
CAP=10000.0; COSTS=[0.0025,0.005,0.01]
src=open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
cut=src.index('out=dict(funnel=funnel'); gg={}; exec(src[:cut],gg)
by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
basket,Cf,O,V,days=gg['basket'],gg['Cf'],gg['O'],gg['V'],gg['days']
_cache=np.load('/home/hatch/workspace/18w-work/data/cache_full5_v2.npz',allow_pickle=False)
H,L=_cache['H'].astype(float),_cache['L'].astype(float)
ANN=gg['ANN']
assert len(ev)==35, len(ev)
def alt_trade(x):
    ep=Cf[x['en'],x['i']]; sh=int(CAP//(ep*100))*100
    return dict(x,f=float(sh*ep/CAP),r=float((1+x['r'])*O[x['en'],x['i']]/ep-1))
def vals(trades_list,cost):
    return np.array([float(np.prod([1+x['f']*(x['r']-cost) for x in trs])) if trs else 1.0 for trs in trades_list])
runs=[basket(by,sd) for sd in range(30)]
fro_trades=[r['trades'] for r in runs]
pair_trades=[[alt_trade(x) for x in trs] for trs in fro_trades]
fro=[vals(fro_trades,c) for c in COSTS]; pair=[vals(pair_trades,c) for c in COSTS]
assert abs(float(np.median(fro[1]))-1.5274)<5e-4 and abs(float(np.median(pair[1]))-1.2555)<5e-4,"replica fail"
print(f"[632 REPLICA] events=35 skips={sk} frozen_med@0.5%={np.median(fro[1]):.4f} paired_close_med@0.5%={np.median(pair[1]):.4f} "
      f"med_diff={np.median(pair[1])-np.median(fro[1]):+.4f} seeds_alt_gt_frozen={int((pair[1]>fro[1]).sum())}/30")
for tag,v in [("FROZEN open",fro),("A-PAIRED close",pair)]:
    print(f"[{tag}] terminal_med@0.25/0.5/1%="+"/".join(f"{np.median(v[ci]):.4f}" for ci in range(3))+
          f" p10@0.5%={np.percentile(v[1],10):.4f} p90@0.5%={np.percentile(v[1],90):.4f}")
def mdd_med(trades_list,epf):
    s_,e_=gg['s'],gg['e']; out=[]
    for trs in trades_list:
        eq=np.ones(e_-s_+1); cap=1.0; pos=s_
        for x in trs:
            en_,ex_,i=x['en'],x['ex'],x['i']; ep=epf(x)
            eq[pos-s_:en_-s_]=cap
            for t in range(en_,ex_): eq[t-s_]=cap*(1+x['f']*(Cf[t,i]/ep-1))
            cap*=1+x['f']*(x['r']-0.005); eq[ex_-s_]=cap; pos=ex_+1
        eq[pos-s_:]=cap; out.append(float((eq/np.maximum.accumulate(eq)-1).min()))
    return float(np.median(out))
print(f"[MDD daily med@0.5%] frozen={mdd_med(fro_trades,lambda x:O[x['en'],x['i']]):.4f} paired={mdd_med(pair_trades,lambda x:Cf[x['en'],x['i']]):.4f}")
# 逐事件contrib(5360口径)定头部3笔
key=lambda x:(x['en'],x['i']); taken=defaultdict(int)
for trs in fro_trades:
    for x in trs: taken[key(x)]+=1
rows=[]
for x in ev:
    en,i=x['en'],x['i']; a=alt_trade(x)
    dlog=np.log(1+a['f']*(a['r']-0.005))-np.log(1+x['f']*(x['r']-0.005))
    rows.append(dict(x=x,date=x['date'],sym=x['sym'],code=x['sym'][-6:],yr=x['yr'],en=en,i=i,
                     gap=O[en,i]/Cf[en-1,i]-1,intra=Cf[en,i]/O[en,i]-1,
                     vol_ratio=(V[en,i]/V[en-1,i] if np.isfinite(V[en,i]) and np.isfinite(V[en-1,i]) and V[en-1,i]>0 else np.nan),
                     vol_en=V[en,i],vol_prev=V[en-1,i],
                     hl_range=(H[en,i]/L[en,i]-1 if np.isfinite(H[en,i]) and np.isfinite(L[en,i]) and L[en,i]>0 else np.nan),
                     r_fro=x['r'],taken=taken[key(x)],contrib=taken[key(x)]/30*dlog))
    rows[-1]['day']=(1+rows[-1]['gap'])*(1+rows[-1]['intra'])-1
tot=sum(r['contrib'] for r in rows)
srt=sorted(rows,key=lambda z:z['contrib']); top3=srt[:3]; rest=srt[3:]
expect=[('603398','2024-08-16'),('600039','2022-04-22'),('002061','2025-04-09')]
got=[(r['code'],r['date']) for r in top3]
assert got==expect, f"top3 mismatch {got}"
print(f"[TOP3 REPRODUCED] net_contrib={tot:+.6f} top3_cum={sum(r['contrib'] for r in top3):+.6f} share={sum(r['contrib'] for r in top3)/tot:.4f} "
      f"top3={','.join(c+'@'+d for c,d in got)} taken={[r['taken'] for r in top3]}")
# 公告链:ann_classified全字段
frames=[]
for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    frames.append(pd.read_csv(f,dtype=str))
allr=pd.concat(frames,ignore_index=True)
allr['code']=allr.code.astype(str).str.zfill(6); allr['signal_date']=allr.signal_date.astype(str).str[:10]
print(f"[ANN SOURCE] dir={ANN} files={len(frames)} rows={len(allr)} cols={','.join(allr.columns)}")
trig=allr[(allr.category=='increase')&(allr.stage=='plan')&(~allr.title.str.contains('终止|取消',na=False))]
prior=allr[(allr.category=='contract')&(allr.title.str.contains('中标',na=False))&(~allr.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
print(f"[ANN FILTERS] trigger_rows={len(trig)} prior_bid_rows={len(prior)} (632同口径;触发632再按code+signal_date去重)")
trig_idx=defaultdict(list); prior_idx=defaultdict(list)
for _,row in trig.iterrows(): trig_idx[(row.code,row.signal_date)].append(row)
for _,row in prior.iterrows(): prior_idx[row.code].append(row)
def dparse(s):
    try: return dt.date.fromisoformat(str(s)[:10])
    except Exception: return None
for r in rows:
    sd=dparse(r['date']); assert days[r['en']]==r['date']
    trs=trig_idx.get((r['code'],r['date']),[])
    r['trig_n']=len(trs); r['trig']=trs[0] if trs else None
    quals=[]
    for prow in prior_idx.get(r['code'],[]):
        pd_=dparse(prow.signal_date)
        if pd_ is not None and 31<=(sd-pd_).days<=365:
            quals.append(((sd-pd_).days,prow))
    quals.sort(key=lambda z:z[0])
    r['quals']=quals
    r['interval_nearest']=quals[0][0] if quals else None
    r['interval_farthest']=quals[-1][0] if quals else None
    r['n_qual_prior']=len(quals)
    # 触发公告时点
    if r['trig'] is not None:
        ad=dparse(r['trig'].announce_date)
        r['ann_to_signal_days']=(sd-ad).days if ad else None
    else:
        r['ann_to_signal_days']=None
    r['signal_to_entry_cal_days']=(dparse(days[r['en']])-sd).days
print(f"[ANN MATCH] events_with_trigger_row={sum(r['trig_n']>=1 for r in rows)}/35 trigger_rows_per_event={dict(Counter(r['trig_n'] for r in rows))} "
      f"events_with_qual_prior={sum(r['n_qual_prior']>=1 for r in rows)}/35 signal_to_entry_cal_days={dict(Counter(r['signal_to_entry_cal_days'] for r in rows))}")
def pct_le(v,vals35):
    arr=np.array([z for z in vals35 if z is not None and np.isfinite(z)],dtype=float)
    return float((arr<=v).mean()) if v is not None and np.isfinite(v) and len(arr) else float('nan')
fields=['interval_nearest','interval_farthest','n_qual_prior','ann_to_signal_days','gap','intra','day','vol_ratio','hl_range']
# 头部3笔逐笔明细
for rank,r in enumerate(top3,1):
    print(f"[TOP{rank} {r['code']}@{r['date']}] yr={r['yr']} taken={r['taken']}/30 contrib={r['contrib']:+.6f} share={r['contrib']/tot:+.4f} r_fro={r['r_fro']:+.4f}")
    t=r['trig']
    if t is None:
        print("  trigger=未核实(ann_classified无匹配行)")
    else:
        print(f"  trigger name={t['name']} announce_date={t.announce_date} disclose_ts={t.disclose_ts} time_quality={t.time_quality} bucket={t.bucket} "
              f"signal_date={t.signal_date} ann_to_signal_days={r['ann_to_signal_days']} signal_to_entry_cal_days={r['signal_to_entry_cal_days']} entry_date={days[r['en']]}")
        print(f"  trigger category={t.category} category_cn={t.category_cn} stage={t.stage} type_name={t.type_name} type_code={t.type_code} matched_keyword={t.matched_keyword} all_matches={t.all_matches} source={t.source}")
        print(f"  trigger title={t.title}")
    print(f"  qual_prior_n={r['n_qual_prior']} interval_nearest_days={r['interval_nearest']} interval_farthest_days={r['interval_farthest']}")
    for iv,prow in r['quals']:
        print(f"    prior interval={iv}d signal_date={prow.signal_date} announce_date={prow.announce_date} disclose_ts={prow.disclose_ts} bucket={prow.bucket} "
              f"category={prow.category} stage={prow.stage} type_name={prow.type_name} matched_keyword={prow.matched_keyword} title={prow.title}")
    print(f"  entry gap={r['gap']:+.4f} intra={r['intra']:+.4f} day={r['day']:+.4f} hl_range={r['hl_range']:+.4f} "
          f"vol_en={r['vol_en']:.0f} vol_prev={r['vol_prev']:.0f} vol_ratio={r['vol_ratio']:.4f} amount_ratio=未核实(缓存无成交额字段)")
    print("  pct_le_in35 "+" ".join(f"{f}={pct_le(r[f],[z[f] for z in rows]):.4f}" for f in fields))
# 其余32笔对照分布
def stats(tag,sub):
    for f in fields:
        v=np.array([r[f] for r in sub if r[f] is not None and np.isfinite(r[f])],dtype=float)
        if len(v)==0:
            print(f"[{tag} {f}] n=0 未核实"); continue
        print(f"[{tag} {f}] n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} p10={np.percentile(v,10):+.4f} p90={np.percentile(v,90):+.4f} min={v.min():+.4f} max={v.max():+.4f}")
stats("TOP3",top3); stats("REST32",rest); stats("ALL35",rows)
# 年份/间隔档/公告字段构成
print(f"[YEAR top3]={dict(sorted(Counter(r['yr'] for r in top3).items()))} rest32={dict(sorted(Counter(r['yr'] for r in rest).items()))} all35={dict(sorted(Counter(r['yr'] for r in rows).items()))}")
bands=[(31,90),(91,180),(181,270),(271,365)]
for lo,hi in bands:
    print(f"[INTERVAL BAND {lo}-{hi}d nearest] top3={sum(lo<=r['interval_nearest']<=hi for r in top3 if r['interval_nearest'] is not None)}/3 "
          f"rest32={sum(lo<=r['interval_nearest']<=hi for r in rest if r['interval_nearest'] is not None)}/32 "
          f"all35={sum(lo<=r['interval_nearest']<=hi for r in rows if r['interval_nearest'] is not None)}/35")
for attr in ['bucket','time_quality','category','stage','type_name','matched_keyword','source']:
    print(f"[TRIG FIELD {attr}] top3={dict(Counter(str(r['trig'][attr]) if r['trig'] is not None else '未核实' for r in top3))} "
          f"rest32={dict(Counter(str(r['trig'][attr]) if r['trig'] is not None else '未核实' for r in rest))}")
for attr in ['bucket','stage','type_name']:
    print(f"[NEAREST-PRIOR FIELD {attr}] top3={dict(Counter(str(r['quals'][0][1][attr]) if r['quals'] else '未核实' for r in top3))} "
          f"rest32={dict(Counter(str(r['quals'][0][1][attr]) if r['quals'] else '未核实' for r in rest))}")
print(f"[ANN_TO_SIGNAL] top3={[(r['code'],r['ann_to_signal_days']) for r in top3]} rest32_dist={dict(sorted(Counter(r['ann_to_signal_days'] for r in rest).items(),key=lambda z:str(z[0])))}")
# 逐事件全表(按contrib升序,头部3笔标*)
print("[PER-EVENT contrib asc] *date code yr interval_nearest interval_farthest n_prior ann2sig bucket gap intra day vol_ratio taken contrib")
for r in srt:
    star='*' if r in top3 else ' '
    print(f" {star}{r['date']} {r['code']} {r['yr']} int_near={r['interval_nearest']} int_far={r['interval_farthest']} n_prior={r['n_qual_prior']} "
          f"ann2sig={r['ann_to_signal_days']} bucket={r['trig'].bucket if r['trig'] is not None else '未核实'} "
          f"gap={r['gap']:+.4f} intra={r['intra']:+.4f} day={r['day']:+.4f} vol_ratio={r['vol_ratio']:.4f} taken={r['taken']}/30 contrib={r['contrib']:+.6f}")
# P2表所需:段/年/周t
for y in range(2021,2027):
    vf=vals([[x for x in trs if x['yr']==y] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if x['yr']==y] for trs in pair_trades],0.005)
    print(f"[YEAR {y}] events={sum(r['yr']==y for r in rows)} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
for tag,m in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
    vf=vals([[x for x in trs if m(x['yr'])] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if m(x['yr'])] for trs in pair_trades],0.005)
    print(f"[SEG {tag}] events={sum(m(r['yr']) for r in rows)} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
def weekly_t(evs):
    wk=defaultdict(list)
    for x in evs: wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    w=np.array([np.mean(wk[k]) for k in sorted(wk)])
    return len(w), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
for tag,evs in [("FROZEN",ev),("A-PAIRED",[alt_trade(x) for x in ev])]:
    nw,t=weekly_t(evs); rs=np.array([x['r']-0.005 for x in evs])
    print(f"[EVENT {tag}] n=35 net_mean@0.5%={rs.mean():+.6f} event_weeks={nw} weekly_t={t:+.4f}")
print("formal_pass=0 (632 top3 announcement-chain/entry-day composition audit only; frozen unchanged, no filter, paper HOLD 0/30)")
print("DONE 5365")
