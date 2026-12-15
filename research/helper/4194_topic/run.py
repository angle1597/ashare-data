#!/usr/bin/env python3
"""4194 W4纯跳空2026H2各供给档周t稳健性描述: 4189交叉格小样本标注(只描述不设门不调参, formal_pass=0)。
来源: 4189 run.py(中心格/纯跳空/候选档/周t口径全复用)。本项只聚焦2026H2 x 供给档交叉格,
补周层面稳健性描述: 周均值sd/se、负周占比、留一周围t范围、单周最大笔数; 小样本格明确标注不可推断。
小样本标注口径(描述性, 非门): n<10 或 独立周数<5 标 SMALL(不可推断); 其余标 OK(仍只描述)。
中心格同4189/4184/4174: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%; pure=O[t+2]/C[t+1]-1毛段成本不分摊。
供给档预固定 0-4/5-9/10-14/15-19/20+(4174口径带前候选数)。时段按入场日, 2026H2=2026-07起。
只描述, 不设门/不调参/不扫阈值/不跑五线与奇偶分半, 试验计数=1。数据源仅本地 ~/workspace/data-3y 日线。
周t: 入场日ISO年-周分组, 周内等权平均, t=mean(周均值)/(sd(ddof=1)/sqrt(周数)); 周数<2记nan。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
BINS=[(0,5,"0-4"),(5,10,"5-9"),(10,15,"10-14"),(15,20,"15-19"),(20,10**9,"20+")]
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4189/4184/4174 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (4184口径, 毛段, 成本不分摊; 总净=毛-0.5%); CAND 入场日带前候选数(4174口径) BINS预固定 0-4/5-9/10-14/15-19/20+")
print("SMALL_RULE 描述性标注(非门): n<10 或 独立周数<5 => SMALL不可推断; 其余 OK(仍只描述不设门)")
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
print(f"RECON n_all={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} vs4189_n=110 diff={len(trades)-110} n_2026H2={len(h2)} vs4189_53 diff={len(h2)-53} h2_entry_range={h2[0]['entry']}..{h2[-1]['entry']}")
def bin_of(c):
    for lo,hi,lab in BINS:
        if lo<=c<hi: return lab
def week_stats(trs):
    byw=defaultdict(list)
    for x in trs: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x["pure"])
    if not byw: return dict(nw=0,wm=np.nan,sd=np.nan,se=np.nan,t=np.nan,neg=0,maxk=0,loo_min=np.nan,loo_max=np.nan,keys=[])
    keys=sorted(byw); w=np.array([np.mean(byw[k]) for k in keys])
    sd=float(w.std(ddof=1)) if len(w)>=2 else np.nan
    se=sd/np.sqrt(len(w)) if len(w)>=2 else np.nan
    t=float(w.mean()/se) if len(w)>=2 and sd>0 else np.nan
    loos=[]
    if len(w)>=3:
        for i in range(len(w)):
            ww=np.delete(w,i); s=ww.std(ddof=1)
            if s>0: loos.append(float(ww.mean()/(s/np.sqrt(len(ww)))))
    return dict(nw=len(w),wm=float(w.mean()),sd=sd,se=float(se) if np.isfinite(se) else np.nan,t=t,
                neg=int((w<0).sum()),maxk=max(len(v) for v in byw.values()),
                loo_min=min(loos) if loos else np.nan,loo_max=max(loos) if loos else np.nan,keys=keys,w=w)
def line(lab,trs):
    if not trs: print(f"{lab} n=0 SMALL"); return
    p=np.array([x["pure"] for x in trs]); net=np.array([x["net"] for x in trs]); s=week_stats(trs)
    small = len(trs)<10 or s["nw"]<5
    flag="SMALL不可推断" if small else "OK只描述"
    print(f"{lab} n={len(trs)} entry_days={len(set(x['entry'] for x in trs))} weeks={s['nw']} cand_med={np.median([x['cand'] for x in trs]):.1f} "
          f"pure_mean%={p.mean()*100:+.3f} pure_median%={np.median(p)*100:+.3f} pure_win%={np.mean(p>0)*100:.1f} "
          f"week_mean%={s['wm']*100:+.3f} week_sd%={s['sd']*100:.3f} week_se%={s['se']*100:.3f} pure_week_t={s['t']:+.3f} "
          f"neg_weeks={s['neg']}/{s['nw']} max_trades_per_week={s['maxk']} loo_week_t_range=[{s['loo_min']:+.3f},{s['loo_max']:+.3f}] "
          f"net_mean%={net.mean()*100:+.3f} flag={flag}")
    # 周明细只对2026H2各档打印, 便于核小样本脆弱性
    byw=defaultdict(list)
    for x in trs: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x["pure"])
    detail=" ".join(f"{k[0]}W{k[1]:02d}:k={len(byw[k])},m%={np.mean(byw[k])*100:+.3f}" for k in sorted(byw))
    print(f"  WEEKS {detail}")
line("H2_ALL 2026H2",h2)
for _,_,lab in BINS:
    line(f"H2_BIN {lab}",[x for x in h2 if bin_of(x["cand"])==lab])
# 对照: 全期供给档边际(4189复现, 只核对不展开)
for _,_,lab in BINS:
    trs=[x for x in trades if bin_of(x["cand"])==lab]; s=week_stats(trs)
    print(f"REF_ALL_BIN {lab} n={len(trs)} weeks={s['nw']} pure_mean%={np.mean([x['pure'] for x in trs])*100:+.3f} pure_week_t={s['t']:+.3f}")
print("REF4189 供给档边际纯跳空 0-4-0.634/5-9-0.931/10-14-0.591/15-19-0.639/20+-0.696 相关-0.036; 2026H2-1.520%/n=53/周t=-4.149; 2026H2交叉 0-4:-0.383%/2 5-9:-2.652%/3 10-14:-0.731%/15 15-19:-2.576%/3 20+:-1.772%/30/周t=-3.163")
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; SMALL格周t(含极端值)不可推断; 档与时段高度相关, 交叉差不可读作供给因果效应(未核实)")
print("formal_pass=0")
