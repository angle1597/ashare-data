#!/usr/bin/env python3
"""4199 W4纯跳空2026H2负周集中度描述: 负周贡献占比/最差3周剔除后均值与周t(只描述不设门不调参, formal_pass=0)。
口径全复用4194/4189: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%; pure=O[t+2]/C[t+1]-1毛段成本不分摊。
本项只取2026H2(入场日2026-07起)纯跳空周序列: 入场日ISO年-周分组, 周内等权平均得周均值w_i。
负周贡献占比两口径并列(避免分母歧义):
 (a)净口径 sum(w_i<0)/sum(全部w_i) —— 正周抵消使分母变小, 可>100%;
 (b)毛口径 |sum(w_i<0)|/(|sum(w_i<0)|+sum(w_i>0)) —— 负周占全部周绝对贡献的份额, 在[0,100%]。
最差3周=周均值最小的3周(预固定3, 非扫描); 剔除后报剩余周的周均值/周sd/周se/周t, 并附剩余逐笔纯跳空均值与n。
周t=mean(w)/(sd(ddof=1)/sqrt(周数))。只描述, 不设门/不调参/不扫阈值/不跑五线与奇偶分半, 试验计数=1。
数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4194/4189 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (毛段, 成本不分摊); WEEK 入场日ISO年-周分组, 周内等权平均; 周t=mean(w)/(sd(ddof=1)/sqrt(周数))")
print("CONTRIB (a)净口径=sum(负周w)/sum(全部w) 可>100% (b)毛口径=|sum(负周w)|/(|sum(负周w)|+sum(正周w))")
print("WORST3 周均值最小3周(预固定), 剔除后报剩余周均值/周t + 剩余逐笔均值; 只描述不设门不调参")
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
p=np.array([x["pure"] for x in h2])
byw=defaultdict(list)
for x in h2: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x)
keys=sorted(byw); w=np.array([np.mean([x["pure"] for x in byw[k]]) for k in keys]); ks=np.array([len(byw[k]) for k in keys])
def wt(ww):
    sd=float(ww.std(ddof=1)); se=sd/np.sqrt(len(ww)); return float(ww.mean()),sd,float(se),float(ww.mean()/se)
wm,sd,se,t=wt(w)
print(f"RECON n_all={len(trades)} vs4189_n=110 diff={len(trades)-110} n_2026H2={len(h2)} vs4194_53 diff={len(h2)-53} h2_entry_range={h2[0]['entry']}..{h2[-1]['entry']}")
print(f"H2_ALL n={len(h2)} entry_days={len(set(x['entry'] for x in h2))} weeks={len(w)} pure_mean%={p.mean()*100:+.3f} pure_median%={np.median(p)*100:+.3f} pure_win%={np.mean(p>0)*100:.1f} week_mean%={wm*100:+.3f} week_sd%={sd*100:.3f} week_se%={se*100:.3f} pure_week_t={t:+.3f} neg_weeks={int((w<0).sum())}/{len(w)}")
print("REF4194 2026H2整体 pure_mean%=-1.520 n=53 weeks=20 week_mean%=-1.487 week_sd%=1.603 pure_week_t=-4.149 neg_weeks=16/20")
print("WEEKS_SORTED_ASC "+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={ks[i]},m%={w[i]*100:+.3f}" for i in np.argsort(w)))
neg=w[w<0]; pos=w[w>0]
print(f"NEG neg_weeks={len(neg)}/{len(w)} neg_week_share%={len(neg)/len(w)*100:.1f} pos_weeks={len(pos)} zero_weeks={int((w==0).sum())}")
print(f"SUM sum_all_week_pp={w.sum()*100:+.3f} sum_neg_week_pp={neg.sum()*100:+.3f} sum_pos_week_pp={pos.sum()*100:+.3f} mean_neg_week%={neg.mean()*100:+.3f} mean_pos_week%={pos.mean()*100:+.3f}")
print(f"CONTRIB net_share%={neg.sum()/w.sum()*100:.1f} (sum_neg/sum_all, 正周抵消故>100%) gross_share%={abs(neg.sum())/(abs(neg.sum())+pos.sum())*100:.1f} (|sum_neg|/(|sum_neg|+sum_pos)) pos_offset_of_neg%={pos.sum()/abs(neg.sum())*100:.1f}")
# 逐笔口径对照: 负笔贡献
pn=p[p<0]; pp=p[p>0]
print(f"TRADE_LEVEL neg_trades={len(pn)}/{len(p)} sum_neg_trade_pp={pn.sum()*100:+.3f} sum_pos_trade_pp={pp.sum()*100:+.3f} net_share%={pn.sum()/p.sum()*100:.1f} gross_share%={abs(pn.sum())/(abs(pn.sum())+pp.sum())*100:.1f}")
order=np.argsort(w)
for m in (1,3,5):
    idx=order[:m]; rest=np.delete(w,idx)
    rm,rsd,rse,rt=wt(rest)
    rest_keys=set(keys[i] for i in idx)
    rest_trades=[x for x in h2 if datetime.date.fromisoformat(x["entry"]).isocalendar()[:2] not in rest_keys]
    rp_arr=np.array([x["pure"] for x in rest_trades])
    print(f"EXCL_WORST{m} worst="+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={ks[i]},m%={w[i]*100:+.3f}" for i in idx)
          +f" worst_sum_pp={w[idx].sum()*100:+.3f} worst_share_of_neg_gross%={abs(w[idx].sum())/abs(neg.sum())*100:.1f} worst_share_of_net%={w[idx].sum()/w.sum()*100:.1f} worst_trades={int(ks[idx].sum())}/{len(h2)}"
          +f" | rest_weeks={len(rest)} rest_week_mean%={rm*100:+.3f} rest_week_sd%={rsd*100:.3f} rest_week_se%={rse*100:.3f} rest_week_t={rt:+.3f} rest_neg_weeks={int((rest<0).sum())}/{len(rest)} rest_n={len(rest_trades)} rest_pure_mean%={rp_arr.mean()*100:+.3f} rest_pure_median%={np.median(rp_arr)*100:+.3f}")
# 对称对照: 剔最好3周(只描述集中度对称性, 非门)
idx=order[-3:]; rest=np.delete(w,idx); rm,rsd,rse,rt=wt(rest)
print(f"EXCL_BEST3 best="+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={ks[i]},m%={w[i]*100:+.3f}" for i in idx)
      +f" best_sum_pp={w[idx].sum()*100:+.3f} | rest_weeks={len(rest)} rest_week_mean%={rm*100:+.3f} rest_week_t={rt:+.3f} rest_neg_weeks={int((rest<0).sum())}/{len(rest)}")
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 剔最差3周为事后描述, 不可读作可执行过滤(入场前不可知哪周最差)")
print("formal_pass=0")
