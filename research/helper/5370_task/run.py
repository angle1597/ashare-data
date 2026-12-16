#!/usr/bin/env python3
"""5370 632入场日量比构成审计(续5365):35笔量比分布与intra/贡献关系及头部3笔量比<1对照.
只审计不改冻结,formal_pass=0,新试验0,不立量比过滤,不报过线.
口径复用5365/5360:35笔,头部3笔=5360贡献contrib=taken/30*dlog最负3笔
(603398/600039/002061,量比0.8922/0.9868/0.8960,intra+9.14/+5.58/+4.56%,冻结终值1.5274,脚本assert复现).
量比=V[en]/V[en-1];gap=O[en]/Cf[en-1]-1;intra=Cf[en]/O[en]-1;事件净收益=r_fro-0.005;
dlog=log(1+f_alt*(r_alt-0.005))-log(1+f*(r_fro-0.005))(收盘买配对-开盘买),contrib=taken/30*dlog.
缓存仅OHLCV无成交额字段,成交额比=未核实.依赖18w-work冻结脚本632(截断exec,不改原文件)+本地缓存."""
import datetime as dt
import numpy as np
from collections import defaultdict
CAP=10000.0; COSTS=[0.0025,0.005,0.01]
src=open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
cut=src.index('out=dict(funnel=funnel'); gg={}; exec(src[:cut],gg)
by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
basket,Cf,O,V,days=gg['basket'],gg['Cf'],gg['O'],gg['V'],gg['days']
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
key=lambda x:(x['en'],x['i']); taken=defaultdict(int)
for trs in fro_trades:
    for x in trs: taken[key(x)]+=1
rows=[]
for x in ev:
    en,i=x['en'],x['i']; a=alt_trade(x)
    dlog=np.log(1+a['f']*(a['r']-0.005))-np.log(1+x['f']*(x['r']-0.005))
    vr=(V[en,i]/V[en-1,i] if np.isfinite(V[en,i]) and np.isfinite(V[en-1,i]) and V[en-1,i]>0 else np.nan)
    rows.append(dict(date=x['date'],sym=x['sym'],code=x['sym'][-6:],yr=x['yr'],en=en,i=i,
                     gap=O[en,i]/Cf[en-1,i]-1,intra=Cf[en,i]/O[en,i]-1,vol_ratio=vr,
                     vol_en=V[en,i],vol_prev=V[en-1,i],r_fro=x['r'],net=x['r']-0.005,
                     taken=taken[key(x)],dlog=float(dlog),contrib=taken[key(x)]/30*float(dlog)))
    rows[-1]['day']=(1+rows[-1]['gap'])*(1+rows[-1]['intra'])-1
assert all(np.isfinite(r['vol_ratio']) for r in rows), "vol_ratio missing"
tot=sum(r['contrib'] for r in rows)
srt=sorted(rows,key=lambda z:z['contrib']); top3=srt[:3]; rest=srt[3:]
expect=[('603398','2024-08-16',0.8922,0.0914),('600039','2022-04-22',0.9868,0.0558),('002061','2025-04-09',0.8960,0.0456)]
got=[(r['code'],r['date']) for r in top3]
assert got==[(c,d) for c,d,_,_ in expect], f"top3 mismatch {got}"
for r,(c,d,vr,intra) in zip(top3,expect):
    assert abs(r['vol_ratio']-vr)<5e-4 and abs(r['intra']-intra)<5e-4, (r,vr,intra)
print(f"[TOP3 REPRODUCED] net_contrib={tot:+.6f} top3_cum={sum(r['contrib'] for r in top3):+.6f} share={sum(r['contrib'] for r in top3)/tot:.4f} "
      f"top3={','.join(c+'@'+d for c,d in got)} taken={[r['taken'] for r in top3]} "
      f"vol_ratio={[round(r['vol_ratio'],4) for r in top3]} intra={[round(r['intra'],4) for r in top3]}")
print("[AMOUNT RATIO] 未核实(缓存cache_full5_v2仅OHLCV,无成交额字段)")
# 量比分布:分位+分箱
vr=np.array([r['vol_ratio'] for r in rows])
qs=[0,10,25,50,75,90,100]
print("[VOL_RATIO DIST all35] n=35 mean=%.4f sd=%.4f "%(vr.mean(),vr.std(ddof=1))+
      " ".join(f"p{q}={np.percentile(vr,q):.4f}" for q in qs)+
      f" lt1={int((vr<1).sum())}/35 ge1={int((vr>=1).sum())}/35 lt0.8={int((vr<0.8).sum())} ge2={int((vr>=2).sum())}")
bins=[(0,0.5),(0.5,0.8),(0.8,1.0),(1.0,1.5),(1.5,2.5),(2.5,np.inf)]
def bin_label(lo,hi): return f"[{lo},{hi})" if np.isfinite(hi) else f"[{lo},inf)"
for lo,hi in bins:
    sub=[r for r in rows if lo<=r['vol_ratio']<hi]
    if sub:
        print(f"[VOL BIN {bin_label(lo,hi)}] n={len(sub)} share={len(sub)/35:.4f} top3_in={sum(r in top3 for r in sub)} "
              f"mean_intra={np.mean([r['intra'] for r in sub]):+.4f} med_intra={np.median([r['intra'] for r in sub]):+.4f} "
              f"mean_gap={np.mean([r['gap'] for r in sub]):+.4f} mean_day={np.mean([r['day'] for r in sub]):+.4f} "
              f"mean_net={np.mean([r['net'] for r in sub]):+.4f} med_net={np.median([r['net'] for r in sub]):+.4f} "
              f"mean_dlog={np.mean([r['dlog'] for r in sub]):+.6f} mean_contrib={np.mean([r['contrib'] for r in sub]):+.6f} sum_contrib={sum(r['contrib'] for r in sub):+.6f}")
    else:
        print(f"[VOL BIN {bin_label(lo,hi)}] n=0 share=0.0000 top3_in=0")
# 相关:Pearson+Spearman(秩)
def ranks(a):
    a=np.asarray(a,float); order=a.argsort(); r=np.empty(len(a),float); r[order]=np.arange(len(a))
    # 平均秩处理并列
    vals_sorted=a[order]; i=0
    while i<len(a):
        j=i
        while j+1<len(a) and vals_sorted[j+1]==vals_sorted[i]: j+=1
        if j>i: r[order[i:j+1]]=(i+j)/2
        i=j+1
    return r
def corr(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    return float(np.corrcoef(x,y)[0,1]), float(np.corrcoef(ranks(x),ranks(y))[0,1])
for f in ['intra','gap','day','net','dlog','contrib']:
    p,s=corr(vr,[r[f] for r in rows])
    print(f"[CORR vol_ratio vs {f}] n=35 pearson={p:+.4f} spearman={s:+.4f}")
# 剔头部3笔敏感性(只记录,不立过滤)
for f in ['intra','gap','day','net','dlog','contrib']:
    p,s=corr([r['vol_ratio'] for r in rest],[r[f] for r in rest])
    print(f"[CORR-REST32 vol_ratio vs {f}] n=32 pearson={p:+.4f} spearman={s:+.4f}")
# 量比<1 vs >=1 对照
for tag,sub in [("LT1",[r for r in rows if r['vol_ratio']<1]),("GE1",[r for r in rows if r['vol_ratio']>=1])]:
    print(f"[GROUP {tag}] n={len(sub)} share={len(sub)/35:.4f} top3_in={sum(r in top3 for r in sub)} "
          f"vol_mean={np.mean([r['vol_ratio'] for r in sub]):.4f} vol_med={np.median([r['vol_ratio'] for r in sub]):.4f} "
          f"gap_mean={np.mean([r['gap'] for r in sub]):+.4f} gap_med={np.median([r['gap'] for r in sub]):+.4f} "
          f"intra_mean={np.mean([r['intra'] for r in sub]):+.4f} intra_med={np.median([r['intra'] for r in sub]):+.4f} "
          f"day_mean={np.mean([r['day'] for r in sub]):+.4f} day_med={np.median([r['day'] for r in sub]):+.4f} "
          f"net_mean={np.mean([r['net'] for r in sub]):+.4f} net_med={np.median([r['net'] for r in sub]):+.4f} "
          f"dlog_mean={np.mean([r['dlog'] for r in sub]):+.6f} contrib_mean={np.mean([r['contrib'] for r in sub]):+.6f} contrib_sum={sum(r['contrib'] for r in sub):+.6f} "
          f"taken_mean={np.mean([r['taken'] for r in sub]):.4f}")
lt=[r for r in rows if r['vol_ratio']<1]; ge=[r for r in rows if r['vol_ratio']>=1]
for f in ['gap','intra','day','net','dlog','contrib']:
    print(f"[GROUP DIFF LT1-GE1 {f}] mean_diff={np.mean([r[f] for r in lt])-np.mean([r[f] for r in ge]):+.6f} med_diff={np.median([r[f] for r in lt])-np.median([r[f] for r in ge]):+.6f}")
# 头部3笔在分布中位置
def pct_le(v,arr): return float((np.asarray(arr)<=v).mean())
for rank,r in enumerate(top3,1):
    print(f"[TOP{rank} {r['code']}@{r['date']}] vol_ratio={r['vol_ratio']:.4f} pct_le35={pct_le(r['vol_ratio'],vr):.4f} "
          f"rank_asc={int((vr<r['vol_ratio']).sum())+1}/35 bin={[bin_label(lo,hi) for lo,hi in bins if lo<=r['vol_ratio']<hi][0]} "
          f"gap={r['gap']:+.4f} intra={r['intra']:+.4f} intra_pct_le={pct_le(r['intra'],[z['intra'] for z in rows]):.4f} "
          f"day={r['day']:+.4f} net={r['net']:+.4f} dlog={r['dlog']:+.6f} contrib={r['contrib']:+.6f} taken={r['taken']}/30")
print(f"[TOP3 VOL] mean={np.mean([r['vol_ratio'] for r in top3]):.4f} med={np.median([r['vol_ratio'] for r in top3]):.4f} all_lt1={all(r['vol_ratio']<1 for r in top3)} "
      f"rest32_mean={np.mean([r['vol_ratio'] for r in rest]):.4f} rest32_med={np.median([r['vol_ratio'] for r in rest]):.4f} rest32_lt1={sum(r['vol_ratio']<1 for r in rest)}/32")
# 逐事件表(量比升序,头部标*)
print("[PER-EVENT vol_ratio asc] *date code yr vol_ratio gap intra day net dlog taken contrib")
for r in sorted(rows,key=lambda z:z['vol_ratio']):
    star='*' if r in top3 else ' '
    print(f" {star}{r['date']} {r['code']} {r['yr']} vol_ratio={r['vol_ratio']:.4f} gap={r['gap']:+.4f} intra={r['intra']:+.4f} "
          f"day={r['day']:+.4f} net={r['net']:+.4f} dlog={r['dlog']:+.6f} taken={r['taken']}/30 contrib={r['contrib']:+.6f}")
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
print(f"[RANGE] events {min(r['date'] for r in rows)}..{max(r['date'] for r in rows)}")
print("formal_pass=0 (632 entry-day volume-ratio composition audit only; frozen unchanged, no volume filter, paper HOLD 0/30)")
print("DONE 5370")
