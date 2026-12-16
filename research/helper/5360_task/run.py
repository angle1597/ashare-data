#!/usr/bin/env python3
"""5360 632入场价差构成审计(续5349):收盘买低0.2719的逐事件开盘跳空构成与30种子全变差机制.
只审计不改冻结,formal_pass=0,新试验0,不立过滤.
口径逐字复用5349的632 A配对:冻结=signal_date(en)开盘买/持5日(en+4收盘卖,封跌停顺延),
对照=同选中交易只换en收盘买,整手f按收盘价重算,离场日/价/成本/30种子不变.
分解:入场日 gap=O[en]/Cf[en-1]-1(开盘买不吃跳空,跳空只作构成/相关审计),
intra=Cf[en]/O[en]-1(开盘买多持有的一段,收盘买错过), (1+gap)(1+intra)-1=入场日全日涨跌.
逐事件对数贡献 dlog=log(1+f_alt*(r_alt-0.005))-log(1+f_fro*(r_fro-0.005)),按种子被选频次
加权 contrib=taken/30*dlog,35笔contrib之和=30种子平均log(alt/fro)差(恒等式,脚本断言).
再拆 dlog=入场价效应(固定f_fro只换r)+整手f效应(余项).去头部k笔为诊断分解,非新策略/过滤.
依赖18w-work冻结脚本632(截断exec,不改原文件)+本地缓存."""
import datetime as dt, itertools
import numpy as np
from collections import defaultdict
CAP=10000.0; COSTS=[0.0025,0.005,0.01]
src=open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
cut=src.index('out=dict(funnel=funnel'); gg={}; exec(src[:cut],gg)
by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
basket,Cf,O,C,R=gg['basket'],gg['Cf'],gg['O'],gg['C'],gg['R']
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
d=pair[1]-fro[1]
print(f"[632 REPLICA] events=35 skips={sk} taken_med={np.median([len(t) for t in fro_trades]):.0f}")
for tag,v in [("FROZEN open",fro),("A-PAIRED close",pair)]:
    print(f"[{tag}] terminal_med@0.25/0.5/1%="+"/".join(f"{np.median(v[ci]):.4f}" for ci in range(3))+
          f" p10@0.5%={np.percentile(v[1],10):.4f} p90@0.5%={np.percentile(v[1],90):.4f}")
print(f"[DIFF @0.5%] med_diff={np.median(pair[1])-np.median(fro[1]):+.4f} per_seed_diff_med={np.median(d):+.4f} "
      f"min={d.min():+.4f} max={d.max():+.4f} p10={np.percentile(d,10):+.4f} p90={np.percentile(d,90):+.4f} "
      f"seeds_alt_gt_frozen={int((d>0).sum())}/30 logdiff_mean={np.mean(np.log(pair[1]/fro[1])):+.6f} "
      f"logdiff_med={np.median(np.log(pair[1]/fro[1])):+.6f} logdiff_min={np.min(np.log(pair[1]/fro[1])):+.6f} logdiff_max={np.max(np.log(pair[1]/fro[1])):+.6f}")
# mdd日盯市(5349法)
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
# 逐事件构成
key=lambda x:(x['en'],x['i'])
taken=defaultdict(int)
for trs in fro_trades:
    for x in trs: taken[key(x)]+=1
rows=[]
for x in ev:
    en,i=x['en'],x['i']; a=alt_trade(x)
    gap=O[en,i]/Cf[en-1,i]-1; intra=Cf[en,i]/O[en,i]-1
    dlog=np.log(1+a['f']*(a['r']-0.005))-np.log(1+x['f']*(x['r']-0.005))
    price_eff=np.log(1+x['f']*(a['r']-0.005))-np.log(1+x['f']*(x['r']-0.005))
    tk=taken[key(x)]
    rows.append(dict(date=x['date'],sym=x['sym'],yr=x['yr'],gap=gap,intra=intra,day=(1+gap)*(1+intra)-1,
                     f_fro=x['f'],f_alt=a['f'],r_fro=x['r'],r_alt=a['r'],taken=tk,
                     dlog=dlog,price_eff=price_eff,lot_eff=dlog-price_eff,contrib=tk/30*dlog))
tot=sum(r['contrib'] for r in rows)
assert abs(tot-np.mean(np.log(pair[1]/fro[1])))<1e-9,"contrib identity fail"
print(f"[CONTRIB IDENTITY] sum_contrib={tot:+.6f} mean_logdiff={np.mean(np.log(pair[1]/fro[1])):+.6f} "
      f"price_eff_weighted={sum(r['taken']/30*r['price_eff'] for r in rows):+.6f} lot_eff_weighted={sum(r['taken']/30*r['lot_eff'] for r in rows):+.6f}")
for name,k in [("gap",'gap'),("intra",'intra'),("day",'day')]:
    v=np.array([r[k] for r in rows])
    print(f"[{name.upper()} events] n=35 mean={v.mean():+.6f} med={np.median(v):+.6f} share_up={(v>0).mean():.4f} "
          f"p10={np.percentile(v,10):+.4f} p90={np.percentile(v,90):+.4f} min={v.min():+.4f} max={v.max():+.4f}")
for a,b in [('gap','intra'),('gap','r_fro'),('intra','r_fro'),('intra','dlog'),('gap','contrib')]:
    print(f"[CORR {a} vs {b}] pearson={np.corrcoef([r[a] for r in rows],[r[b] for r in rows])[0,1]:+.4f}")
print("[PER-EVENT sorted by contrib asc] date sym yr gap intra day f_fro f_alt r_fro r_alt taken/30 dlog contrib share_of_tot")
for r in sorted(rows,key=lambda z:z['contrib']):
    print(f"  {r['date']} {r['sym']} {r['yr']} gap={r['gap']:+.4f} intra={r['intra']:+.4f} day={r['day']:+.4f} "
          f"f={r['f_fro']:.4f}->{r['f_alt']:.4f} r={r['r_fro']:+.4f}->{r['r_alt']:+.4f} taken={r['taken']}/30 "
          f"dlog={r['dlog']:+.6f} contrib={r['contrib']:+.6f} share={r['contrib']/tot:+.4f}")
neg=[r for r in rows if r['contrib']<0]; pos=[r for r in rows if r['contrib']>0]
print(f"[CONTRIB SIGN] neg_events={len(neg)} pos_events={len(pos)} zero={35-len(neg)-len(pos)} "
      f"sum_neg={sum(r['contrib'] for r in neg):+.6f} sum_pos={sum(r['contrib'] for r in pos):+.6f} net={tot:+.6f}")
srt=sorted(rows,key=lambda z:z['contrib'])
for k in [1,2,3,5,10]:
    print(f"[TOP{k} NEG CONTRIBUTORS] cum_contrib={sum(r['contrib'] for r in srt[:k]):+.6f} share_of_net={sum(r['contrib'] for r in srt[:k])/tot:.4f} "
          f"syms={','.join(r['sym'][-6:]+'@'+r['date'] for r in srt[:k])}")
# 跳空/日内分桶
def buckets(k,edges,labels):
    for lab,lo,hi in zip(labels,edges[:-1],edges[1:]):
        sub=[r for r in rows if lo<=r[k]<hi]
        if sub:
            print(f"[BUCKET {k} {lab}] n={len(sub)} gap_mean={np.mean([r['gap'] for r in sub]):+.4f} intra_mean={np.mean([r['intra'] for r in sub]):+.4f} "
                  f"intra_med={np.median([r['intra'] for r in sub]):+.4f} r_fro_mean={np.mean([r['r_fro'] for r in sub]):+.4f} "
                  f"contrib_sum={sum(r['contrib'] for r in sub):+.6f} share={sum(r['contrib'] for r in sub)/tot:+.4f} taken_mean={np.mean([r['taken'] for r in sub]):.2f}")
        else: print(f"[BUCKET {k} {lab}] n=0")
buckets('gap',[-9,-0.02,0,0.02,0.05,9],["<-2%","-2..0%","0..2%","2..5%",">=5%"])
buckets('intra',[-9,-0.02,0,0.02,0.05,9],["<-2%","-2..0%","0..2%","2..5%",">=5%"])
# 年/段贡献与终值
for y in range(2021,2027):
    sub=[r for r in rows if r['yr']==y]
    vf=vals([[x for x in trs if x['yr']==y] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if x['yr']==y] for trs in pair_trades],0.005)
    print(f"[YEAR {y}] events={len(sub)} contrib_sum={sum(r['contrib'] for r in sub):+.6f} share={sum(r['contrib'] for r in sub)/tot if sub else 0:+.4f} "
          f"gap_mean={np.mean([r['gap'] for r in sub]) if sub else 0:+.4f} intra_mean={np.mean([r['intra'] for r in sub]) if sub else 0:+.4f} "
          f"frozen_med={np.median(vf):.4f} paired_med={np.median(vp):.4f}")
for tag,m in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
    sub=[r for r in rows if m(r['yr'])]
    vf=vals([[x for x in trs if m(x['yr'])] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if m(x['yr'])] for trs in pair_trades],0.005)
    print(f"[SEG {tag}] events={len(sub)} contrib_sum={sum(r['contrib'] for r in sub):+.6f} share={sum(r['contrib'] for r in sub)/tot:+.4f} "
          f"frozen_med={np.median(vf):.4f} paired_med={np.median(vp):.4f}")
# 30种子全变差机制:选中重叠+每种子负贡献笔数
sets=[set(key(x) for x in trs) for trs in fro_trades]
jac=[len(a&b)/len(a|b) for a,b in itertools.combinations(sets,2)]
rowmap={(r['date'],r['sym']):r for r in rows}
# key(en,i)->row via ev order
k2r={key(x):r for x,r in zip(ev,rows)}
per_seed_neg=[]; per_seed_pos=[]
for trs in fro_trades:
    cs=[k2r[key(x)]['dlog'] for x in trs]
    per_seed_neg.append(sum(c<0 for c in cs)); per_seed_pos.append(sum(c>0 for c in cs))
print(f"[SEED MECHANISM] taken_per_seed min={min(len(t) for t in fro_trades)} med={np.median([len(t) for t in fro_trades]):.0f} max={max(len(t) for t in fro_trades)} "
      f"union_events={len(set().union(*sets))} intersection_events={len(set.intersection(*sets))} "
      f"events_taken_all30={sum(1 for r in rows if r['taken']==30)} events_taken_ge15={sum(1 for r in rows if r['taken']>=15)} "
      f"events_never_taken={sum(1 for r in rows if r['taken']==0)} pairwise_jaccard_mean={np.mean(jac):.4f} min={np.min(jac):.4f}")
print(f"[SEED CONTRIB SIGN] neg_trades_per_seed min={min(per_seed_neg)} med={np.median(per_seed_neg):.0f} max={max(per_seed_neg)} "
      f"pos_trades_per_seed min={min(per_seed_pos)} med={np.median(per_seed_pos):.0f} max={max(per_seed_pos)}")
for sd in range(30):
    print(f"  seed{sd} n={len(fro_trades[sd])} frozen={fro[1][sd]:.4f} paired={pair[1][sd]:.4f} diff={d[sd]:+.4f} logdiff={np.log(pair[1][sd]/fro[1][sd]):+.6f}")
# 去头部诊断(两臂同去,非过滤):差是否只靠头部几笔
for k in [1,3,5,10]:
    drop=set((r['date'],r['sym']) for r in srt[:k])
    vf=vals([[x for x in trs if (x['date'],x['sym']) not in drop] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if (x['date'],x['sym']) not in drop] for trs in pair_trades],0.005)
    print(f"[DROP-TOP{k}-NEG diag] frozen_med={np.median(vf):.4f} paired_med={np.median(vp):.4f} med_diff={np.median(vp)-np.median(vf):+.4f} "
          f"seeds_paired_gt_frozen={int((vp>vf).sum())}/30 mean_logdiff={np.mean(np.log(vp/vf)):+.6f}")
# 事件层周t(5349法)
def weekly_t(evs):
    wk=defaultdict(list)
    for x in evs: wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    w=np.array([np.mean(wk[k]) for k in sorted(wk)])
    return len(w), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
for tag,evs in [("FROZEN",ev),("A-PAIRED",[alt_trade(x) for x in ev])]:
    nw,t=weekly_t(evs); rs=np.array([x['r']-0.005 for x in evs])
    print(f"[EVENT {tag}] n=35 net_mean@0.5%={rs.mean():+.6f} net_med={np.median(rs):+.6f} event_weeks={nw} weekly_t={t:+.4f}")
print("formal_pass=0 (632 entry-price-diff composition audit only; frozen unchanged, no filter, paper HOLD 0/30)")
print("DONE 5360")
