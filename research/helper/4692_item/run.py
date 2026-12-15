#!/usr/bin/env python3
"""4692: amount缺失18085行来源分布(续4686/4688)
口径: amount缺失=空/NaN; VWAP=amount/volume需两者齐备,缺一即该行VWAP不可证清,fail-closed剔除,不插补不估算。
缩放价判定: VWAP与close比值判缩放,amount缺则该行缩放不可证清。
"""
import pandas as pd, numpy as np, pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P, dtype={"code":str,"symbol":str,"source":str}, low_memory=False)
print("=== 漏斗 ===")
print(f"总行数={len(df)} 日期={df.date.min()}..{df.date.max()} 交易日数={df.date.nunique()} 码数={df.code.nunique()}")
for c in ["amount","volume","isST","turnover","close","open","prev_close"]:
    print(f"{c}缺失={df[c].isna().sum()} ({df[c].isna().mean()*100:.4f}%)")
miss=df[df.amount.isna()].copy()
print(f"amount缺失行={len(miss)} 占比={len(miss)/len(df)*100:.4f}%")
print(f"amount非缺失行={len(df)-len(miss)}")

print("\n=== 按source ===")
g=df.groupby("source",dropna=False).agg(n=("amount","size"),miss=("amount",lambda s:s.isna().sum()))
g["miss_rate%"]=g.miss/g.n*100; g["share_of_miss%"]=g.miss/len(miss)*100 if len(miss) else 0
print(g.sort_values("miss",ascending=False).to_string(float_format=lambda x:f"{x:.4f}"))

print("\n=== 按年 ===")
df["year"]=df.date.str[:4]; miss["year"]=miss.date.str[:4]
g=df.groupby("year").agg(n=("amount","size"),miss=("amount",lambda s:s.isna().sum())); g["miss_rate%"]=g.miss/g.n*100; g["share%"]=g.miss/len(miss)*100
print(g.to_string(float_format=lambda x:f"{x:.4f}"))

print("\n=== 按月(仅miss>0) ===")
df["ym"]=df.date.str[:7]
g=df.groupby("ym").agg(n=("amount","size"),miss=("amount",lambda s:s.isna().sum())); g["miss_rate%"]=g.miss/g.n*100
print(g[g.miss>0].to_string(float_format=lambda x:f"{x:.4f}"))
print(f"有缺失月份数={(g.miss>0).sum()}/{len(g)}")

print("\n=== 日期段:缺失日期的连续段(按交易日序号) ===")
daily=df.groupby("date").agg(n=("amount","size"),miss=("amount",lambda s:s.isna().sum()))
daily["rate%"]=daily.miss/daily.n*100
md=daily[daily.miss>0]
print(f"有amount缺失的交易日={len(md)}/{len(daily)} ({len(md)/len(daily)*100:.2f}%)")
print(f"缺失日期范围={md.index.min() if len(md) else 'NA'}..{md.index.max() if len(md) else 'NA'}")
# contiguous in trading-day index
idx=[daily.index.get_loc(d) for d in md.index]
segs=[]
if idx:
    s=p=idx[0]
    for i in idx[1:]:
        if i==p+1: p=i
        else: segs.append((s,p)); s=p=i
    segs.append((s,p))
print(f"连续段数={len(segs)}")
for s,p in sorted(segs,key=lambda x:-(x[1]-x[0]))[:15]:
    sub=daily.iloc[s:p+1]
    print(f"段 {daily.index[s]}..{daily.index[p]} 交易日={p-s+1} 缺失行={int(sub.miss.sum())} 日均缺失={sub.miss.mean():.1f} 日缺失率均值={sub['rate%'].mean():.3f}% max={sub['rate%'].max():.3f}%")
print("逐日缺失行数分布(仅miss>0日):")
print(md.miss.describe(percentiles=[.1,.25,.5,.75,.9,.95,.99]).to_string())
print("逐日缺失率%分布(仅miss>0日):")
print(md["rate%"].describe(percentiles=[.1,.25,.5,.75,.9,.95,.99]).to_string())
print("逐日缺失率分桶(全部交易日):")
bins=pd.cut(daily["rate%"],[-0.001,0,0.1,1,5,20,50,99.999,100.001],labels=["0%","(0,0.1%]","(0.1,1%]","(1,5%]","(5,20%]","(20,50%]","(50,100%)","100%"])
print(bins.value_counts().sort_index().to_string())
print("缺失最多20日:")
print(md.sort_values("miss",ascending=False).head(20).to_string(float_format=lambda x:f"{x:.4f}"))

print("\n=== 码集中度 ===")
bycode=miss.groupby("code").size().sort_values(ascending=False)
print(f"涉及码数={len(bycode)}/{df.code.nunique()} ({len(bycode)/df.code.nunique()*100:.2f}%)")
for k in [1,5,10,20,50,100,500]:
    if len(bycode)>=k: print(f"Top{k}码缺失={int(bycode.head(k).sum())} 占全部缺失={bycode.head(k).sum()/len(miss)*100:.2f}%")
print("单码缺失行数分布:"); print(bycode.describe(percentiles=[.5,.75,.9,.95,.99]).to_string())
print("缺失最多20码:"); print(bycode.head(20).to_string())
# per code rate
tot=df.groupby("code").size(); rate=(bycode/tot.loc[bycode.index]*100).sort_values(ascending=False)
print("单码缺失率%最高20:"); print(rate.head(20).to_string(float_format=lambda x:f"{x:.2f}"))
print(f"码前缀(前3位)分布:\n{miss.code.str[:3].value_counts().head(15).to_string()}")

print("\n=== 与volume/isST/turnover缺失重叠 ===")
for c in ["volume","isST","turnover","close","prev_close"]:
    both=int((df.amount.isna()&df[c].isna()).sum())
    print(f"amount缺 & {c}缺={both} 占amount缺={both/len(miss)*100:.2f}% ; {c}缺总数={int(df[c].isna().sum())} 其中amount也缺占={both/df[c].isna().sum()*100 if df[c].isna().sum() else 0:.2f}%")
print(f"amount缺但volume齐备={int((df.amount.isna()&df.volume.notna()).sum())}")
print(f"amount齐备但volume缺={int((df.amount.notna()&df.volume.isna()).sum())}")
print(f"VWAP可算(amount&volume齐备且volume>0)={int((df.amount.notna()&df.volume.notna()&(df.volume>0)).sum())} ({(df.amount.notna()&df.volume.notna()&(df.volume>0)).mean()*100:.4f}%)")
print(f"VWAP不可算={int((~(df.amount.notna()&df.volume.notna()&(df.volume>0))).sum())}")
print(f"volume=0行={int((df.volume==0).sum())} 其中amount缺={int(((df.volume==0)&df.amount.isna()).sum())} amount=0行={int((df.amount==0).sum())}")

print("\n=== close<3子集 ===")
sub=df[df.close<3]; subm=sub[sub.amount.isna()]
print(f"close<3行={len(sub)} 其中amount缺={len(subm)} 缺失率={len(subm)/len(sub)*100 if len(sub) else 0:.4f}% 占全部amount缺={len(subm)/len(miss)*100:.2f}%")
print(f"close>=3行={len(df)-len(sub)} amount缺={len(miss)-len(subm)} 缺失率={(len(miss)-len(subm))/(len(df)-len(sub))*100:.4f}%")
print(f"close缺失行={int(df.close.isna().sum())} 其中amount缺={int((df.close.isna()&df.amount.isna()).sum())}")
if len(subm): print(f"close<3且amount缺: 日期={subm.date.min()}..{subm.date.max()} 码数={subm.code.nunique()} source分布=\n{subm.source.value_counts(dropna=False).to_string()}")
# isST subset
for lab,m in [("isST=1",df.isST==1),("isST=0",df.isST==0),("isST缺",df.isST.isna())]:
    s=df[m]; print(f"{lab}: n={len(s)} amount缺={int(s.amount.isna().sum())} 率={s.amount.isna().mean()*100 if len(s) else 0:.4f}%")

print("\n=== VWAP门/缩放价不可证清窗口 ===")
full=daily[daily["rate%"]>=99.999]; part=daily[(daily.miss>0)&(daily["rate%"]<99.999)]
print(f"全缺日(rate=100%)={len(full)}")
if len(full): print(full.to_string())
print(f"部分缺日={len(part)} 其中rate>50%={int((part['rate%']>50).sum())} >20%={int((part['rate%']>20).sum())} >5%={int((part['rate%']>5).sum())} >1%={int((part['rate%']>1).sum())}")
# rolling windows: any 5/10/20 trading-day window containing miss, and windows fully clean
for w in [5,10,20,60]:
    roll=daily.miss.rolling(w).sum().dropna()
    print(f"{w}日窗口: 总={len(roll)} 含缺失行窗口={int((roll>0).sum())} ({(roll>0).mean()*100:.2f}%) 全清窗口={int((roll==0).sum())} 窗口缺失行max={int(roll.max())} median={roll.median():.0f}")
# by year clean days
daily2=daily.copy(); daily2["year"]=daily2.index.str[:4]
print(daily2.groupby("year").agg(days=("n","size"),miss_days=("miss",lambda s:(s>0).sum()),miss_rows=("miss","sum")).to_string())
print("\n判定: 任一含amount缺失的行,其VWAP与缩放价(VWAP/close)不可证清,必须fail-closed剔除该行(不插补);")
print("全缺日则整日横截面VWAP门不可证清;部分缺日仅缺失码不可证清,其余码可证清但横截面完整性打折,")
print("若策略要求当日全池VWAP门,则所有含缺失日(见上)整日不可证清,只能用全清日/全清窗口。")
print("DONE")
