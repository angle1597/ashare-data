#!/usr/bin/env python3
"""4214 W4纯跳空2026H2左尾笔构成描述: <=-3%笔的时段/供给档/周分布(4209口径,只描述不设门不调参,formal_pass=0)。
口径全复用4209/4194/4189: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%; pure=O[t+2]/C[t+1]-1毛段成本不分摊。
2026H2(入场日2026-07起)n=53, 左尾=pure<=-3%(4209固定描述阈值)共10笔。
供给档=4189/4194口径: 候选/日=入场日t+1当日首板涨停+非ST+价>=3+rp60<=0.5且gap有限股票数(cand),
 预固定档0-4/5-9/10-14/15-19/20+; k=同ISO周笔数(4209周分组)。
构成: 入场月份/时段、供给档、k档、ISO周、逐笔清单, 均与全体53笔对照份额。只描述不设门不调参不扫阈值,试验计数=1。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict, Counter
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4209/4194/4189 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (毛段,成本不分摊); LEFT pure<=-3% (4209固定描述阈值,非门非扫描)")
print("SUPPLY 供给档=4189/4194候选/日(cand=入场日带前候选数)预固定0-4/5-9/10-14/15-19/20+; k=同ISO周笔数(4209周分组)")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0); 竞价以开盘代理滑点未核实")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
trades=[]; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        c1,c2,o2=Ov[ti+1,j],Cv[ti+2,j],Ov[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (c1,Cv[ti+1,j],c2,o2)): continue
        gross=float(c2/c1-1)
        trades.append(dict(entry=entry,exit=days[ti+2],code=codes[j],
            pure=float(o2/Cv[ti+1,j]-1),gross=gross,net=gross-0.005,cand=int(ok3.sum())))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
h2=[x for x in trades if x["entry"]>="2026-07-01" and x["entry"][:4]=="2026"]
byw=defaultdict(list)
for x in h2: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x)
for x in h2:
    y,w=datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]
    x["week"]=f"{y}W{w:02d}"; x["k"]=len(byw[(y,w)]); x["month"]=x["entry"][:7]
    c=x["cand"]; x["bin"]="0-4" if c<=4 else "5-9" if c<=9 else "10-14" if c<=14 else "15-19" if c<=19 else "20+"
left=[x for x in h2 if x["pure"]<=-0.03]
p=np.array([x["pure"] for x in h2]); pl=np.array([x["pure"] for x in left])
print(f"RECON n_all={len(trades)} vs4189_n=110 diff={len(trades)-110} n_2026H2={len(h2)} vs4209_53 diff={len(h2)-53} left_le_-3%={len(left)} vs4209_10 diff={len(left)-10} h2_entry_range={h2[0]['entry']}..{h2[-1]['entry']}")
print(f"H2_ALL n={len(h2)} weeks={len(byw)} pure_mean%={p.mean()*100:+.3f} pure_median%={np.median(p)*100:+.3f} neg_trades={int((p<0).sum())}/{len(h2)}")
print(f"LEFT n={len(left)} share_of_53%={len(left)/len(h2)*100:.1f} pure_mean%={pl.mean()*100:+.3f} pure_median%={np.median(pl)*100:+.3f} min%={pl.min()*100:+.3f} max%={pl.max()*100:+.3f} sum_pp={pl.sum()*100:+.3f} share_of_all_sum_pp%={pl.sum()/p.sum()*100:.1f} (all_sum_pp={p.sum()*100:+.3f})")
print("REF4209 2026H2 n=53 pure_mean%=-1.520 pure_median%=-1.480 <=-3% 10/53 share%=18.9 sum_pp=-50.213 neg_trades=39/53 weeks=20")
def comp(label, keys_all, keys_left, order):
    print(f"COMP {label} key left_n left_share% all_n all_share% left_rate_in_group%")
    ca,cl=Counter(keys_all),Counter(keys_left)
    for k in order:
        a,l=ca.get(k,0),cl.get(k,0)
        print(f"{label} {k} left={l}/{len(left)} share%={l/len(left)*100:.1f} | all={a}/{len(h2)} share%={a/len(h2)*100:.1f} | rate%={l/a*100:.1f}" if a else f"{label} {k} left={l}/{len(left)} share%={l/len(left)*100:.1f} | all=0/{len(h2)} share%=0.0 | rate%=nan")
months=sorted(set(x["month"] for x in h2))
comp("MONTH",[x["month"] for x in h2],[x["month"] for x in left],months)
# 时段: 2026Q3(7-9月) vs Q4(10-12月), 入场月归属
def q(x): return "2026Q3" if int(x["month"][5:7])<=9 else "2026Q4"
comp("QUARTER",[q(x) for x in h2],[q(x) for x in left],["2026Q3","2026Q4"])
comp("SUPPLY_BIN",[x["bin"] for x in h2],[x["bin"] for x in left],["0-4","5-9","10-14","15-19","20+"])
print(f"CAND left_cand_values={sorted(x['cand'] for x in left)} left_cand_mean={np.mean([x['cand'] for x in left]):.2f} left_cand_median={np.median([x['cand'] for x in left]):.1f} all_cand_mean={np.mean([x['cand'] for x in h2]):.2f} all_cand_median={np.median([x['cand'] for x in h2]):.1f} nonleft_cand_mean={np.mean([x['cand'] for x in h2 if x['pure']>-0.03]):.2f}")
comp("K_WEEK_SIZE",[str(x["k"]) for x in h2],[str(x["k"]) for x in left],[str(k) for k in sorted(set(x["k"] for x in h2))])
print(f"K left_k_values={sorted(x['k'] for x in left)} left_k_mean={np.mean([x['k'] for x in left]):.2f} all_k_mean={np.mean([x['k'] for x in h2]):.2f}")
weeks=sorted(byw)
comp("ISO_WEEK",[x["week"] for x in h2],[x["week"] for x in left],[f"{y}W{w:02d}" for y,w in weeks])
lw=Counter(x["week"] for x in left)
print(f"WEEK_SUMMARY left_weeks={len(lw)}/{len(byw)} weeks_with_left_share%={len(lw)/len(byw)*100:.1f} max_left_in_week={max(lw.values())} left_week_list="+" ".join(f"{k}:{v}" for k,v in sorted(lw.items())))
print(f"ENTRY_DATES left_entry_dates={len(set(x['entry'] for x in left))} all_entry_dates={len(set(x['entry'] for x in h2))} left_dates="+" ".join(f"{d}:{c}" for d,c in sorted(Counter(x['entry'] for x in left).items())))
print("LEFT_LIST entry code pure% week k cand supply_bin")
for x in sorted(left,key=lambda x:x["pure"]):
    print(f"LEFT {x['entry']} {x['code']} pure%={x['pure']*100:+.3f} {x['week']} k={x['k']} cand={x['cand']} bin={x['bin']}")
print("LEFT_LIST_BY_DATE "+" ".join(f"{x['entry']}:{x['code']}:{x['pure']*100:+.3f}%:{x['week']}:k={x['k']}:cand={x['cand']}:{x['bin']}" for x in sorted(left,key=lambda x:(x['entry'],x['code']))))
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 左尾10笔小样本, 构成份额为样本描述不外推")
print("formal_pass=0")
