#!/usr/bin/env python3
"""5375 632量比组中位反转构成审计(续5370):量比<1组21笔均值优势与中位反转的逐笔构成.
只审计不改冻结,formal_pass=0,新试验0,不立过滤,不报过线.
口径复用5370:量比=V[en]/V[en-1];gap/intra/day/net/dlog/contrib同5370;
LT1=量比<1组21笔,GE1=量比>=1组14笔;头部3笔=contrib最负3笔.
审计分解:两组分位/符号计数/偏度、成对胜率(21x14)、中位定义笔、
均值差逐笔贡献(x-GE1均值)/21、头部3笔/极端笔份额、剔头部3笔与修剪均值敏感性、
taken=0构成、jackknife单笔影响.修剪/剔除仅为构成诊断,不是过滤规则.
依赖18w-work冻结脚本632(截断exec,不改原文件)+本地缓存."""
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
    vr=V[en,i]/V[en-1,i]
    rows.append(dict(date=x['date'],sym=x['sym'],code=x['sym'][-6:],yr=x['yr'],en=en,i=i,
                     gap=O[en,i]/Cf[en-1,i]-1,intra=Cf[en,i]/O[en,i]-1,vol_ratio=float(vr),
                     r_fro=x['r'],net=x['r']-0.005,taken=taken[key(x)],
                     dlog=float(dlog),contrib=taken[key(x)]/30*float(dlog)))
    rows[-1]['day']=(1+rows[-1]['gap'])*(1+rows[-1]['intra'])-1
lt=[r for r in rows if r['vol_ratio']<1]; ge=[r for r in rows if r['vol_ratio']>=1]
assert len(lt)==21 and len(ge)==14,(len(lt),len(ge))
srt=sorted(rows,key=lambda z:z['contrib']); top3=srt[:3]
assert [(r['code'],r['date']) for r in top3]==[('603398','2024-08-16'),('600039','2022-04-22'),('002061','2025-04-09')]
assert all(r in lt for r in top3)
# 复现5370两组均/中位差
expect={'gap':(-0.004428,0.001919),'intra':(0.009292,-0.007409),'day':(0.004813,-0.008955),
        'net':(0.020507,0.003027),'dlog':(-0.009399,0.007201),'contrib':(-0.002960,0.004540)}
FIELDS=['gap','intra','day','net','dlog','contrib']
for f in FIELDS:
    md=np.mean([r[f] for r in lt])-np.mean([r[f] for r in ge])
    xd=np.median([r[f] for r in lt])-np.median([r[f] for r in ge])
    assert abs(md-expect[f][0])<2e-6 and abs(xd-expect[f][1])<2e-6,(f,md,xd)
print("[5370 REPRODUCED] LT1 n=21 GE1 n=14 top3 all in LT1; mean/med diffs match 5370 within 2e-6")
def skew(a):
    a=np.asarray(a,float); m=a.mean(); s=a.std(ddof=0)
    return float(((a-m)**3).mean()/s**3) if s>0 else float('nan')
# 1) 两组分布:分位/符号/偏度/成对胜率
for f in FIELDS:
    for tag,sub in [('LT1',lt),('GE1',ge)]:
        a=np.array([r[f] for r in sub])
        print(f"[DIST {f} {tag}] n={len(sub)} mean={a.mean():+.6f} med={np.median(a):+.6f} sd={a.std(ddof=1):.6f} skew={skew(a):+.4f} "
              f"p10={np.percentile(a,10):+.6f} p25={np.percentile(a,25):+.6f} p75={np.percentile(a,75):+.6f} p90={np.percentile(a,90):+.6f} "
              f"min={a.min():+.6f} max={a.max():+.6f} pos={int((a>0).sum())}/{len(sub)} zero={int((a==0).sum())} neg={int((a<0).sum())}/{len(sub)} sum={a.sum():+.6f}")
    la=np.array([r[f] for r in lt]); ga=np.array([r[f] for r in ge])
    wins=sum(float((x>ga).sum()+0.5*(x==ga).sum()) for x in la); pairs=len(la)*len(ga)
    print(f"[PAIRWISE {f}] LT1>GE1 wins={wins:.1f}/{pairs} rate={wins/pairs:.4f} "
          f"mean_diff={la.mean()-ga.mean():+.6f} med_diff={np.median(la)-np.median(ga):+.6f} reversal={bool((la.mean()-ga.mean())*(np.median(la)-np.median(ga))<0)}")
# 2) 中位定义笔(LT1第11笔;GE1第7/8笔平均)
for f in FIELDS:
    ls=sorted(lt,key=lambda z:z[f]); gs=sorted(ge,key=lambda z:z[f])
    lm=ls[10]; g1,g2=gs[6],gs[7]
    print(f"[MEDIAN-TRADE {f}] LT1#11={lm['code']}@{lm['date']} val={lm[f]:+.6f} vol={lm['vol_ratio']:.4f} taken={lm['taken']}/30 | "
          f"GE1#7={g1['code']}@{g1['date']} val={g1[f]:+.6f} taken={g1['taken']}/30 GE1#8={g2['code']}@{g2['date']} val={g2[f]:+.6f} taken={g2['taken']}/30 "
          f"GE1_med={(g1[f]+g2[f])/2:+.6f}")
    # 中位邻域:LT1第9-13,GE1第6-9
    print(f"  [MED-NBHD {f}] LT1#9-13="+" ".join(f"{r['code']}@{r['date']}:{r[f]:+.4f}" for r in ls[8:13])+
          " | GE1#6-9="+" ".join(f"{r['code']}@{r['date']}:{r[f]:+.4f}" for r in gs[5:9]))
# 3) 均值差逐笔贡献分解:LT1每笔 (x-GE1均值)/21,和=均值差;头部3笔与极端笔份额
for f in FIELDS:
    gm=np.mean([r[f] for r in ge]); md=np.mean([r[f] for r in lt])-gm
    contrib_i={id(r):(r[f]-gm)/21 for r in lt}
    top3c=sum(contrib_i[id(r)] for r in top3)
    rest_c=md-top3c
    # 与均值差同向的LT1笔数及其贡献和
    same=[r for r in lt if contrib_i[id(r)]*md>0]
    print(f"[MEANDIFF-DECOMP {f}] mean_diff={md:+.6f} top3_contrib={top3c:+.6f} share_of_diff={top3c/md if md!=0 else float('nan'):+.4f} "
          f"rest18_contrib={rest_c:+.6f} LT1_same_sign={len(same)}/21 same_sign_sum={sum(contrib_i[id(r)] for r in same):+.6f} "
          f"opp_sign_sum={sum(contrib_i[id(r)] for r in lt if contrib_i[id(r)]*md<0):+.6f}")
    ranked=sorted(lt,key=lambda z:contrib_i[id(z)]*np.sign(md),reverse=True)
    print(f"  [MEANDIFF-TOP {f}] "+" ".join(f"{r['code']}@{r['date']}:x={r[f]:+.4f},c={contrib_i[id(r)]:+.6f}{'*' if r in top3 else ''},taken={r['taken']}" for r in ranked[:5]))
    print(f"  [MEANDIFF-BOTTOM {f}] "+" ".join(f"{r['code']}@{r['date']}:x={r[f]:+.4f},c={contrib_i[id(r)]:+.6f},taken={r['taken']}" for r in ranked[-3:]))
# 头部3笔占LT1组内和的份额(同号时才可读)
for f in FIELDS:
    tot=sum(r[f] for r in lt); t3=sum(r[f] for r in top3)
    print(f"[TOP3-SHARE-LT1SUM {f}] LT1_sum={tot:+.6f} top3_sum={t3:+.6f} share={t3/tot if tot!=0 else float('nan'):+.4f} rest18_sum={tot-t3:+.6f} rest18_mean={(tot-t3)/18:+.6f}")
# 4) 剔头部3笔后(LT1余18 vs GE1 14)与修剪均值敏感性(仅诊断)
lt18=[r for r in lt if r not in top3]
for f in FIELDS:
    print(f"[EX-TOP3 {f}] LT18 mean={np.mean([r[f] for r in lt18]):+.6f} med={np.median([r[f] for r in lt18]):+.6f} "
          f"mean_diff_vs_GE1={np.mean([r[f] for r in lt18])-np.mean([r[f] for r in ge]):+.6f} "
          f"med_diff_vs_GE1={np.median([r[f] for r in lt18])-np.median([r[f] for r in ge]):+.6f}")
def trimmed(a,k):
    a=np.sort(np.asarray(a,float)); return float(a[k:len(a)-k].mean()) if len(a)>2*k else float('nan')
for f in FIELDS:
    for k in [1,2,3]:
        print(f"[TRIM k={k} {f}] LT1_trimmean={trimmed([r[f] for r in lt],k):+.6f} GE1_trimmean={trimmed([r[f] for r in ge],k):+.6f} "
              f"diff={trimmed([r[f] for r in lt],k)-trimmed([r[f] for r in ge],k):+.6f}")
# 5) taken构成:LT1内taken=0笔对事件层均值(net/intra)的影响;contrib中taken=0恒为0
for tag,sub in [('LT1',lt),('GE1',ge)]:
    z=[r for r in sub if r['taken']==0]; nz=[r for r in sub if r['taken']>0]
    print(f"[TAKEN {tag}] taken0={len(z)}/{len(sub)} taken_mean={np.mean([r['taken'] for r in sub]):.4f} taken_med={np.median([r['taken'] for r in sub]):.1f} "
          f"zero_codes={','.join(r['code']+'@'+r['date'] for r in z) if z else 'none'}")
    for f in ['intra','net','dlog']:
        if z and nz:
            print(f"  [TAKEN-SPLIT {tag} {f}] taken0_mean={np.mean([r[f] for r in z]):+.6f} taken0_med={np.median([r[f] for r in z]):+.6f} "
                  f"taken>0_mean={np.mean([r[f] for r in nz]):+.6f} taken>0_med={np.median([r[f] for r in nz]):+.6f}")
# taken加权均值(权重=taken/30,仅taken>0笔有 basket 暴露)对照事件等权
for f in ['intra','net','dlog']:
    for tag,sub in [('LT1',lt),('GE1',ge)]:
        w=np.array([r['taken'] for r in sub],float); a=np.array([r[f] for r in sub])
        print(f"[TAKEN-WEIGHTED {f} {tag}] wmean={float((w*a).sum()/w.sum()):+.6f} eqmean={a.mean():+.6f}")
    wl=np.array([r['taken'] for r in lt],float); wg=np.array([r['taken'] for r in ge],float)
    print(f"[TAKEN-WEIGHTED-DIFF {f}] diff={float((wl*np.array([r[f] for r in lt])).sum()/wl.sum()-(wg*np.array([r[f] for r in ge])).sum()/wg.sum()):+.6f}")
# 6) jackknife:逐一剔除LT1一笔后均值差/中位差范围与符号翻转笔
for f in FIELDS:
    gm=np.mean([r[f] for r in ge]); gmed=np.median([r[f] for r in ge])
    md0=np.mean([r[f] for r in lt])-gm; xd0=np.median([r[f] for r in lt])-gmed
    loo=[]
    for r in lt:
        sub=[z for z in lt if z is not r]
        loo.append((r,np.mean([z[f] for z in sub])-gm,np.median([z[f] for z in sub])-gmed))
    flip_mean=[r['code']+'@'+r['date'] for r,m,x in loo if m*md0<0]
    flip_med=[r['code']+'@'+r['date'] for r,m,x in loo if x*xd0<0]
    most=max(loo,key=lambda t:abs(t[1]-md0))
    print(f"[JACKKNIFE-LT1 {f}] mean_diff_range=[{min(m for _,m,_ in loo):+.6f},{max(m for _,m,_ in loo):+.6f}] flip_mean_by={flip_mean if flip_mean else 'none'} "
          f"med_diff_range=[{min(x for _,_,x in loo):+.6f},{max(x for _,_,x in loo):+.6f}] flip_med_by={flip_med if flip_med else 'none'} "
          f"max_influence={most[0]['code']}@{most[0]['date']} mean_diff_without={most[1]:+.6f}")
# 7) LT1逐笔表(按intra降序)与GE1逐笔表(按intra降序)
for tag,sub in [('LT1',lt),('GE1',ge)]:
    print(f"[PER-EVENT {tag} intra desc] *date code vol gap intra day net dlog taken contrib")
    for r in sorted(sub,key=lambda z:-z['intra']):
        star='*' if r in top3 else ' '
        print(f" {star}{r['date']} {r['code']} vol={r['vol_ratio']:.4f} gap={r['gap']:+.4f} intra={r['intra']:+.4f} day={r['day']:+.4f} "
              f"net={r['net']:+.4f} dlog={r['dlog']:+.6f} taken={r['taken']}/30 contrib={r['contrib']:+.6f}")
# P2表所需:段/年/周t(沿5370)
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
print("formal_pass=0 (632 volume-ratio group median-reversal composition audit only; frozen unchanged, no filter, paper HOLD 0/30)")
print("DONE 5375")
