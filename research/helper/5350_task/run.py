#!/usr/bin/env python3
"""5350 牛熊分段表现:2021-22/2023-24/2025-26三段,只记录事实,主线三条(62/548/632).
事前分段(日历两年一段,不调参):S1=2021-01-01..2022-12-31,S2=2023-01-01..2024-12-31,
S3=2025-01-01..2026-11-30(冻结窗末,2026非全年).不以牛熊标签调参,不立开关.
口径(不改冻结定义,复用5273/5281):
 62: 沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29);
     段主口径=段首重启(30种子中位,成本三列,MDD种子中位/最差);辅=全程中位曲线连续切分比值/MDD.
 548/632: 沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,cap*=1+f*(r-cost));
     段终值=段内入场年被选中交易因子连乘30种子中位(无交易记1.0);段MDD/切片比值=
     每种子全程日盯市曲线(持仓Cf/open盯市,成本离场日扣)按日历段切分年初归一峰值重置中位.
 等权对照:主板mret(5200口径)日收益连乘,无成本.
formal_pass=0(只审计记录事实,不报过线,不改冻结)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS=[0.0025,0.005,0.01]
SEGS=[("2021-22","2021-01-01","2022-12-31",{2021,2022}),
      ("2023-24","2023-01-01","2024-12-31",{2023,2024}),
      ("2025-26","2025-01-01","2026-11-30",{2025,2026})]
YEARS=list(range(2021,2027))

def mdd_of(c):
    c=np.asarray(c,float); pk=np.maximum.accumulate(c)
    return float((c/pk-1).min())
def weekly_t(x):
    x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))

# ================= 62 =================
src=open('/home/hatch/workspace/5200_task/run.py').read()
g={}; exec(src[:src.index('# --- stratification')],g)
run,days,mret=g['run'],g['days'],g['mret']
o=g['o']
assert abs(float(np.median(o['fin'][:,1]))-2.7307)<5e-4
print(f"[62 FULL] trades_med={np.median(o['ntr']):.0f} weeks={len(g['ex'])} weekly_excess_t={weekly_t(g['ex']):+.4f}")
for ci,c in enumerate(COSTS):
    f=o['fin'][:,ci]
    print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} mdd_worst_seed={o['mdd'][:,ci].min():.4f}")
cur=np.median(o['curves'][:,:,1],axis=0); dd=days[o['s']:o['e']+1]
print(f"[62 CONT median-curve @0.5%] terminal={cur[-1]:.4f} full_mdd={mdd_of(cur):.4f}")

def eqw_slice(d0,d1):
    idx=[i for i,d in enumerate(days) if d0<=d<=d1]
    curve=np.concatenate([[1.0],np.cumprod(1+mret[idx])])
    return curve[-1],mdd_of(curve),len(idx)

for tag,d0,d1,yrs in SEGS:
    oo=run(start=d0,end=d1)
    meds=[float(np.median(oo['fin'][:,ci])) for ci in range(3)]
    idx=[i for i,d in enumerate(dd) if d0<=d<=d1]
    sv=cur[idx[0]-1] if idx[0]>0 else 1.0
    seg=np.concatenate([[sv],cur[idx]])/sv
    et,em,en=eqw_slice(d0,d1)
    print(f"[EQW SEG {tag}] terminal={et:.4f} mdd={em:.4f} days={en} (mainboard EQW mret, no cost)")
    print(f"[62 SEG {tag}] restart_med@0.25/0.5/1%={meds[0]:.4f}/{meds[1]:.4f}/{meds[2]:.4f} "
          f"restart_mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} restart_mdd_worst={oo['mdd'][:,1].min():.4f} "
          f"trades_med={np.median(oo['ntr']):.0f} burst={oo['burst']}/{oo['sigdays']} "
          f"cont_slice_ratio@0.5%={seg[-1]:.4f} cont_slice_mdd={mdd_of(seg):.4f} excess_vs_eqw_restart@0.5%={meds[1]-et:+.4f}")

EXPECT62={2021:1.1985,2022:1.1476,2023:1.0513,2024:1.1425,2025:1.5663,2026:0.8494}
for y in YEARS:
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    med=float(np.median(oo['fin'][:,1]))
    assert abs(med-EXPECT62[y])<5e-4,f"62 year {y} replica {med}"
    et,em,en=eqw_slice(f"{y}-01-01",min(f"{y}-12-31","2026-11-30"))
    print(f"[YEAR {y}] 62_restart_med@0.5%={med:.4f} eqw_terminal={et:.4f} eqw_mdd={em:.4f} eqw_days={en}")
for tag,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
    oo=run(**kw)
    print(f"[62 TWOSEG {tag}] med@0.5%={np.median(oo['fin'][:,1]):.4f} mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f}")

# ================= 548 / 632 =================
for name,path,expect_n,expect_med,expect_seg in [
        ('548 qturn-lowcold','/home/hatch/workspace/18w-work/548_qturn_lowcold.py',153,1.9259,(1.3065,1.4433)),
        ('632 bidincseq-lowcold','/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py',35,1.5274,(1.1941,1.2830))]:
    src=open(path).read(); gg={}
    exec(src[:src.index('out=dict(funnel=funnel')],gg)
    by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
    assert len(ev)==expect_n
    basket,Cf,O,ddays=gg['basket'],gg['Cf'],gg['O'],gg['days']
    s_idx,e_idx=gg['s'],gg['e']
    runs=[basket(by,sd) for sd in range(30)]
    def prod_med(tl,cost):
        vals=[]
        for trs in tl:
            v=1.0
            for x in trs: v*=1+x['f']*(x['r']-cost)
            vals.append(v)
        return float(np.median(vals)),float(np.percentile(vals,10)),float(np.percentile(vals,90))
    curves=[]
    for r in runs:
        eq=np.ones(e_idx-s_idx+1); cap=1.0; pos=s_idx
        for x in r['trades']:
            en,ex,i=x['en'],x['ex'],x['i']
            eq[pos-s_idx:en-s_idx]=cap
            for t in range(en,ex): eq[t-s_idx]=cap*(1+x['f']*(Cf[t,i]/O[en,i]-1))
            cap*=1+x['f']*(x['r']-0.005); eq[ex-s_idx]=cap; pos=ex+1
        eq[pos-s_idx:]=cap; curves.append(eq)
    curves=np.array(curves)
    assert np.allclose(curves[:,-1],[r['terminal'] for r in runs],atol=1e-9)
    full_mdds=np.array([mdd_of(c) for c in curves])
    wk=defaultdict(list)
    for x in ev: wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    wseries=np.array([np.mean(wk[k]) for k in sorted(wk)])
    meds=[prod_med([r['trades'] for r in runs],c) for c in COSTS]
    assert abs(meds[1][0]-expect_med)<5e-4
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f} taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    for c,(md,p10,p90) in zip(COSTS,meds):
        print(f"  cost{c*100:.2f}% med={md:.4f} p10={p10:.4f} p90={p90:.4f}")
    print(f"  full_mdd_daily_mark@0.5% med={np.median(full_mdds):.4f} worst_seed={full_mdds.min():.4f}")
    ctrl_by=gg['control'](5); cruns=[basket(ctrl_by,1000+sd) for sd in range(30)]
    cmed=float(np.median([r['terminal'] for r in cruns]))
    print(f"  control_random_med@0.5%={cmed:.4f} increment={meds[1][0]-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    for tag,m in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
        md,_,_=prod_med([[x for x in r['trades'] if m(x['yr'])] for r in runs],0.005)
        print(f"[{name} TWOSEG {tag}] med@0.5%={md:.4f} (expect {expect_seg[0] if tag=='2021-23' else expect_seg[1]})")
    win_days=ddays[s_idx:e_idx+1]
    for tag,d0,d1,yrs in SEGS:
        ev_s=[x for x in ev if x['yr'] in yrs]
        taken_s=[[x for x in r['trades'] if x['yr'] in yrs] for r in runs]
        smeds=[prod_med(taken_s,c)[0] for c in COSTS]
        idx=[i for i,d in enumerate(win_days) if d0<=d<=d1]
        ratios=[]; smdds=[]
        for c in curves:
            sv=c[idx[0]-1] if idx[0]>0 else 1.0
            seg=np.concatenate([[sv],c[idx]])/sv
            ratios.append(seg[-1]); smdds.append(mdd_of(seg))
        ev_mean=float(np.mean([x['r']-0.005 for x in ev_s])) if ev_s else float('nan')
        et,em,en=eqw_slice(d0,d1)
        print(f"[{name} SEG {tag}] events={len(ev_s)} taken_med={np.median([len(t) for t in taken_s]):.0f} "
              f"med@0.25/0.5/1%={smeds[0]:.4f}/{smeds[1]:.4f}/{smeds[2]:.4f} "
              f"cont_slice_ratio_med@0.5%={np.median(ratios):.4f} mdd_daily_med@0.5%={np.median(smdds):.4f} mdd_worst_seed={np.min(smdds):.4f} "
              f"event_net_mean@0.5%={ev_mean:+.4f} excess_vs_eqw@0.5%={smeds[1]-et:+.4f}")
    for y in YEARS:
        ev_y=[x for x in ev if x['yr']==y]
        taken_y=[[x for x in r['trades'] if x['yr']==y] for r in runs]
        ymed=prod_med(taken_y,0.005)[0]
        print(f"[{name} YEAR {y}] events={len(ev_y)} taken_med={np.median([len(t) for t in taken_y]):.0f} med@0.5%={ymed:.4f}")

print('formal_pass=0 (three-segment factual audit only; no new trials, no definition change, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
