#!/usr/bin/env python3
"""4189 W4纯跳空走弱与供给关系描述: 纯跳空分时段对候选/日档位(只描述不设门不调参, formal_pass=0)。
来源: 纯跳空口径复用4184 run.py(pure=O[t+2]/C[t+1]-1, 成本不分摊到段, 总净=毛-0.5%);
 候选/日与整数档复用4174 run.py(带前候选数, BINS 0-4/5-9/10-14/15-19/20+预固定)。
中心格同4184/4174: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%。
时段按入场日预固定同4184: 2024/2025/2026H1/2026H2。交叉格打印n/纯跳空均值/周t(及净均值对照)。
只描述, 不设门/不调参/不扫阈值/不跑五线与奇偶分半, 试验计数=1。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12起)。
周t: 入场日ISO年-周分组, 周内等权平均, t=mean/(sd(ddof=1)/sqrt(周数)); 周数<2记nan。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
BINS=[(0,5,"0-4"),(5,10,"5-9"),(10,15,"10-14"),(15,20,"15-19"),(20,10**9,"20+")]
SEGS=["2024","2025","2026H1","2026H2"]
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4184/4174 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (4184口径, 毛段, 成本不分摊; 总净=毛-0.5%); CAND 入场日带前候选数(4174/4169口径) BINS预固定 0-4/5-9/10-14/15-19/20+")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0); 竞价以开盘代理滑点未核实")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
trades=[]; cand_by_entry={}; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    if entry>="2024-01-01": cand_by_entry[entry]=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        c1,c2,o2=Ov[ti+1,j],Cv[ti+2,j],Ov[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (c1,Cv[ti+1,j],c2,o2)): continue
        gross=float(c2/c1-1)
        trades.append(dict(entry=entry,exit=days[ti+2],code=codes[j],
            pure=float(o2/Cv[ti+1,j]-1),t2=float(c2/o2-1),gross=gross,net=gross-0.005,
            cand=int(ok3.sum())))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
print(f"RECON n={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} vs4184/4174_n=110 diff={len(trades)-110}")
def seg_of(e):
    y,m=e[:4],e[5:7]
    return y if y in("2024","2025") else ("2026H1" if y=="2026" and m<="06" else "2026H2" if y=="2026" else "other")
def bin_of(c):
    for lo,hi,lab in BINS:
        if lo<=c<hi: return lab
def wk(trs,key):
    byw=defaultdict(list)
    for x in trs: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x[key])
    if not byw: return 0,float("nan"),float("nan")
    w=np.array([np.mean(v) for v in byw.values()])
    t=float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))) if len(w)>=2 and w.std(ddof=1)>0 else float("nan")
    return len(byw),float(w.mean()),t
def line(lab,trs):
    if not trs: print(f"{lab} n=0"); return
    p=np.array([x["pure"] for x in trs]); net=np.array([x["net"] for x in trs])
    nw,wm,wt=wk(trs,"pure"); _,_,nwt=wk(trs,"net")
    print(f"{lab} n={len(trs)} entry_days={len(set(x['entry'] for x in trs))} weeks={nw} cand_med={np.median([x['cand'] for x in trs]):.1f} pure_mean%={p.mean()*100:+.3f} pure_median%={np.median(p)*100:+.3f} pure_win%={np.mean(p>0)*100:.1f} pure_week_mean%={wm*100:+.3f} pure_week_t={wt:+.3f} net_mean%={net.mean()*100:+.3f} net_week_t={nwt:+.3f}")
line("ALL",trades)
for s in SEGS: line(f"SEG {s}",[x for x in trades if seg_of(x["entry"])==s])
for _,_,lab in BINS: line(f"BIN {lab}",[x for x in trades if bin_of(x["cand"])==lab])
print("CROSS seg x bin: 纯跳空(只描述, 格子小)")
for s in SEGS:
    for _,_,lab in BINS:
        line(f"CROSS {s} bin={lab}",[x for x in trades if seg_of(x["entry"])==s and bin_of(x["cand"])==lab])
# 供给背景: 各时段候选/日(4174口径分母=时段交易日)
for s in SEGS:
    seg_days=[d for d in days if seg_of(d)==s]
    seg_cand=[v for e,v in cand_by_entry.items() if seg_of(e)==s]
    print(f"SUPPLY {s} cand_per_day={sum(seg_cand)/len(seg_days):.2f} cand_median_day={np.median(seg_cand):.1f} seg_trading_days={len(seg_days)} cand_entry_days={len(seg_cand)}")
# 相关只描述
cand=np.array([x["cand"] for x in trades],float); pure=np.array([x["pure"] for x in trades])
print(f"CORR cand_vs_pure_all={np.corrcoef(cand,pure)[0,1]:+.3f} log1p_cand_vs_pure={np.corrcoef(np.log1p(cand),pure)[0,1]:+.3f}")
for s in SEGS:
    trs=[x for x in trades if seg_of(x["entry"])==s]
    if len(trs)>=3 and len(set(x['cand'] for x in trs))>1:
        print(f"CORR {s} cand_vs_pure={np.corrcoef([x['cand'] for x in trs],[x['pure'] for x in trs])[0,1]:+.3f} n={len(trs)}")
print("REF4184 纯跳空 全部-0.708%/周t=-1.338 2026H2-1.520%/周t=-4.149; REF4174 净均值档 0-4+0.051/5-9+1.485/10-14-0.095/15-19+2.354/20+-0.662; REF4169 候选/日4.71->20.80(引报告)")
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 档与时段高度相关, 交叉格差不可读作供给因果效应(未核实)")
print("formal_pass=0")
