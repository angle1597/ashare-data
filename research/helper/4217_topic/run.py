#!/usr/bin/env python3
"""4217 W4中心格2026H2失效原因: 对比2024/2025与2026H2的供给档、隔夜/日内收益、市场环境,
给出可证伪假设并用数据检验(只描述+检验假设, 不设门不调参不扫阈值, formal_pass=0)。
口径全复用4209/4214: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST(isST[t]==0), C[t]>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%往返成本。
收益段(毛段, 成本不分摊): 入场日日内 intra1=C[t+1]/O[t+1]-1, 纯跳空 pure=O[t+2]/C[t+1]-1,
 t+2日内 intra2=C[t+2]/O[t+2]-1; gross=(1+intra1)(1+pure)(1+intra2)-1, net=gross-0.5%。
供给: cand=入场日t+1当日带前候选数(首板+非ST+价>=3+rp60<=0.5且gap有限, 4214定义), 档0-4/5-9/10-14/15-19/20+。
市场环境代理(仅本地日线): 全宇宙等权日收益=当日各股close/prev_close-1的截面均值(有限值);
 涨停家数/日=当日ret>=9.8%家数。按入场日分期2024/2025/2026H1/2026H2(市场代理按交易日日期同期)。
可证伪假设(判据预固定于此, 非交易门):
 H1 供给暴增稀释: 2026H2 cand/交易日 与 中心格笔数/100交易日 均比2024、2025各高>=25%才算支持;
    任一指标未达则不支持(供给未暴增则稀释说不成立)。
 H2 隔夜跳空走弱: 2026H2 pure均值比2024、2025各低>=1.00pp, 且相对2024-25合并的pure落差
    占net落差>=50%, 才算支持; 否则不支持。
试验计数=1(两条预固定假设+分期描述, 无阈值扫描)。数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4209/4214 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述+检验2条预固定假设)")
print("SEG intra1=C[t+1]/O[t+1]-1 pure=O[t+2]/C[t+1]-1 intra2=C[t+2]/O[t+2]-1 (毛段成本不分摊) gross=(1+intra1)(1+pure)(1+intra2)-1 net=gross-0.5%")
print("SUPPLY cand=入场日带前候选数(4214定义) 档0-4/5-9/10-14/15-19/20+; cand/交易日=期内cand合计/期内rp60预热后可入场交易日数(elig_tdays, 入场日序号>=60)")
print("MKT_PROXY 等权日收益=当日全宇宙close/prev_close-1截面均值; 涨停家数/日=当日ret>=9.8%家数; 按交易日日期同期分期")
print("H1 供给暴增稀释: 2026H2 cand/交易日与笔数/100交易日均比2024、2025各高>=25%才支持, 否则不支持")
print("H2 隔夜跳空走弱: 2026H2 pure均值比2024、2025各低>=1.00pp且相对2024-25合并pure落差占net落差>=50%才支持, 否则不支持")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0经4209转引); 竞价以开盘代理滑点未核实")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
trades=[]; funnel=defaultdict(int); cand_by_entry={}; stage_by_entry={}
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    cand_by_entry[entry]=int(ok3.sum()); stage_by_entry[entry]=(int(lim.sum()),int(ok.sum()),int(ok2.sum()))
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        o1,c1,o2,c2=Ov[ti+1,j],Cv[ti+1,j],Ov[ti+2,j],Cv[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (o1,c1,o2,c2)): continue
        gross=float(c2/o1-1)
        trades.append(dict(entry=entry,exit=days[ti+2],code=codes[j],
            intra1=float(c1/o1-1),pure=float(o2/c1-1),intra2=float(c2/o2-1),
            gross=gross,net=gross-0.005,cand=int(ok3.sum())))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
h2=[x for x in trades if x["entry"]>="2026-07-01" and x["entry"][:4]=="2026"]
print(f"RECON n_all={len(trades)} vs4209_band110 diff={len(trades)-110} n_2026H2={len(h2)} vs4209_53 diff={len(h2)-53} "
      f"h2_pure_mean%={np.mean([x['pure'] for x in h2])*100:+.3f} vs4209_-1.520")
# 段恒等式自检
chk=max(abs((1+x['intra1'])*(1+x['pure'])*(1+x['intra2'])-1-x['gross']) for x in trades)
print(f"SEG_IDENTITY max_abs_err={chk:.2e}")
# 市场代理日序列
eq_ret=ret.mean(axis=1,skipna=True)          # 等权日收益
lim_cnt=limit.sum(axis=1)                    # 涨停家数/日
def period_of(d):
    y,m=d[:4],int(d[5:7])
    if y=="2024": return "2024"
    if y=="2025": return "2025"
    if y=="2026": return "2026H1" if m<=6 else "2026H2"
    return None
PERIODS=["2024","2025","2026H1","2026H2"]
stats={}
for P in PERIODS:
    tr=[x for x in trades if period_of(x["entry"])==P]
    pday=[d for d in days if period_of(d)==P]
    eday=[d for i,d in enumerate(days) if period_of(d)==P and 60<=i<=len(days)-3]
    cand_tot=sum(cand_by_entry.get(d,0) for d in eday)
    stg=[sum(stage_by_entry.get(d,(0,0,0))[k] for d in eday) for k in range(3)]
    cand_days=[cand_by_entry[d] for d in pday if cand_by_entry.get(d,0)>0]
    def arr(k): return np.array([x[k] for x in tr],dtype=float)
    net,pure,i1,i2=arr("net"),arr("pure"),arr("intra1"),arr("intra2")
    byw=defaultdict(list)
    for x in tr: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x["net"])
    wm=np.array([np.mean(v) for v in byw.values()]) if byw else np.array([])
    wt=float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm)>1 and wm.std(ddof=1)>0 else float("nan")
    bins=[(0,4),(5,9),(10,14),(15,19),(20,10**9)]; blab=["0-4","5-9","10-14","15-19","20+"]
    bin_n=[sum(1 for x in tr if lo<=x["cand"]<=hi) for lo,hi in bins]
    eq=np.array([eq_ret[d] for d in pday],dtype=float); eq=eq[np.isfinite(eq)]
    lc=np.array([lim_cnt[d] for d in pday],dtype=float)
    s=dict(n=len(tr),tdays=len(pday),cand_tot=cand_tot,cand_per_day=cand_tot/len(eday),elig_tdays=len(eday),stg=stg,
           cand_pos_days=len(cand_days),cand_pos_mean=float(np.mean(cand_days)) if cand_days else float("nan"),
           trades_per100=len(tr)/len(eday)*100,cand_trade_mean=float(np.mean([x["cand"] for x in tr])) if tr else float("nan"),
           net_mean=float(net.mean()) if len(net) else float("nan"),net_med=float(np.median(net)) if len(net) else float("nan"),
           weeks=len(wm),week_mean=float(wm.mean()) if len(wm) else float("nan"),
           week_sd=float(wm.std(ddof=1)) if len(wm)>1 else float("nan"),week_t=wt,
           neg_weeks=int((wm<0).sum()),i1=float(i1.mean()) if len(i1) else float("nan"),
           pure=float(pure.mean()) if len(pure) else float("nan"),pure_med=float(np.median(pure)) if len(pure) else float("nan"),
           i2=float(i2.mean()) if len(i2) else float("nan"),bin_n=bin_n,blab=blab,
           eq_mean=float(eq.mean()),eq_sd=float(eq.std(ddof=1)),eq_neg=float((eq<0).mean()),
           lim_mean=float(lc.mean()),lim_med=float(np.median(lc)),
           entry_range=(tr[0]["entry"],tr[-1]["entry"]) if tr else ("-","-"))
    stats[P]=s
    print(f"PERIOD {P} entry_range={s['entry_range'][0]}..{s['entry_range'][1]} tdays={s['tdays']} elig_tdays(rp60预热后)={s['elig_tdays']} n={s['n']} weeks={s['weeks']}")
    print(f"SUPPLY {P} cand_tot={s['cand_tot']} cand/day={s['cand_per_day']:.3f} cand_pos_days={s['cand_pos_days']} cand_mean_on_pos_days={s['cand_pos_mean']:.2f} "
          f"trades/100tdays={s['trades_per100']:.2f} cand_mean_per_trade={s['cand_trade_mean']:.2f} bins="+
          " ".join(f"{l}:{n}({n/s['n']*100:.1f}%)" if s['n'] else f"{l}:0" for l,n in zip(blab,bin_n)))
    print(f"RET {P} net_mean%={s['net_mean']*100:+.3f} net_median%={s['net_med']*100:+.3f} week_mean%={s['week_mean']*100:+.3f} week_sd%={s['week_sd']*100:.3f} "
          f"net_week_t={s['week_t']:+.3f} neg_weeks={s['neg_weeks']}/{s['weeks']}")
    print(f"SEG {P} intra1_mean%={s['i1']*100:+.3f} pure_mean%={s['pure']*100:+.3f} pure_median%={s['pure_med']*100:+.3f} intra2_mean%={s['i2']*100:+.3f} "
          f"seg_sum%={(s['i1']+s['pure']+s['i2'])*100:+.3f} (vs gross_mean%={(s['net_mean']+0.005)*100:+.3f}, 差为复利交叉项)")
    print(f"STAGE {P} limit_first/day={s['stg'][0]/s['elig_tdays']:.2f} nonST_price3/day={s['stg'][1]/s['elig_tdays']:.2f} rp60_le0.5/day={s['stg'][2]/s['elig_tdays']:.2f} rp60_pass_share_of_nonST%={s['stg'][2]/s['stg'][1]*100:.1f}")
    print(f"MKT {P} eq_daily_mean%={s['eq_mean']*100:+.3f} eq_daily_sd%={s['eq_sd']*100:.3f} eq_neg_day_share%={s['eq_neg']*100:.1f} "
          f"limit_cnt/day_mean={s['lim_mean']:.1f} limit_cnt/day_median={s['lim_med']:.0f}")
# 2024-25合并基线与落差分解
base=[x for x in trades if period_of(x["entry"]) in ("2024","2025")]
b={k:float(np.mean([x[k] for x in base])) for k in ("net","pure","intra1","intra2")}
h=stats["2026H2"]
print(f"BASE2024-25 n={len(base)} net_mean%={b['net']*100:+.3f} intra1%={b['intra1']*100:+.3f} pure%={b['pure']*100:+.3f} intra2%={b['intra2']*100:+.3f}")
dnet=(h['net_mean']-b['net'])*100; dpure=(h['pure']-b['pure'])*100
di1=(h['i1']-b['intra1'])*100; di2=(h['i2']-b['intra2'])*100
print(f"DIFF 2026H2-2024/25合并 net_pp={dnet:+.3f} intra1_pp={di1:+.3f} pure_pp={dpure:+.3f} intra2_pp={di2:+.3f} "
      f"pure_share_of_net_drop%={dpure/dnet*100:.1f} (dnet与dpure同号时读)")
for P in ("2024","2025","2026H1"):
    s=stats[P]
    print(f"DIFF 2026H2-{P} net_pp={(h['net_mean']-s['net_mean'])*100:+.3f} pure_pp={(h['pure']-s['pure'])*100:+.3f} "
          f"cand/day_ratio={h['cand_per_day']/s['cand_per_day']:.3f} trades/100_ratio={h['trades_per100']/s['trades_per100']:.3f}")
# 假设判定(预固定判据)
h1=all(h['cand_per_day']>=1.25*stats[P]['cand_per_day'] and h['trades_per100']>=1.25*stats[P]['trades_per100'] for P in ("2024","2025"))
h2ok=all(h['pure']<=stats[P]['pure']-0.01 for P in ("2024","2025")) and (dnet<0 and dpure/dnet>=0.5)
print(f"H1_VERDICT {'支持' if h1 else '不支持'} (cand/day 2026H2={h['cand_per_day']:.3f} vs2024={stats['2024']['cand_per_day']:.3f} vs2025={stats['2025']['cand_per_day']:.3f}; "
      f"trades/100 2026H2={h['trades_per100']:.2f} vs2024={stats['2024']['trades_per100']:.2f} vs2025={stats['2025']['trades_per100']:.2f})")
print(f"H2_VERDICT {'支持' if h2ok else '不支持'} (pure% 2026H2={h['pure']*100:+.3f} vs2024={stats['2024']['pure']*100:+.3f} vs2025={stats['2025']['pure']*100:+.3f}; "
      f"pure落差占net落差{dpure/dnet*100:.1f}%)")
s1=stats["2026H1"]
print(f"CONTRAST 2026H1 cand/day={s1['cand_per_day']:.3f} (vs2025 x{s1['cand_per_day']/stats['2025']['cand_per_day']:.2f}) trades/100={s1['trades_per100']:.2f} net_mean%={s1['net_mean']*100:+.3f} pure%={s1['pure']*100:+.3f} -- 供给已升而未失效, 供给暴增非充分条件(描述)")
print("NOTE 只描述+检验假设: 未设交易门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 分期样本量不等(2024为rp60预热后部分年), 机制因果未核实")
print("formal_pass=0")
