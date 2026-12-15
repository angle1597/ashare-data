#!/usr/bin/env python3
"""4604: 最新日主板top20(10交易日涨幅)事前特征对照(续4599)。只提假设不追涨;isST缺失段标注未核实。"""
import pandas as pd
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(path, usecols=["date","code","close","isST"], dtype={"code":str})
dates=sorted(df["date"].unique())
last, base = dates[-1], dates[-11]
print(f"latest_date={last} base_date_10td_ago={base} trading_days_total={len(dates)}")
a=df[df.date==last].set_index("code"); b=df[df.date==base].set_index("code")
j=a.join(b[["close"]], rsuffix="_base").dropna(subset=["close","close_base"])
joined_n=len(j)
j=j[(j.close>=3)]
j["ret10"]=j.close/j.close_base-1
top=j.sort_values("ret10",ascending=False).head(20)
print(f"funnel universe_rows_latest={len(a)} joined={joined_n} price_ge3={len(j)} top20={len(top)}")
for i,(code,r) in enumerate(top.iterrows(),1):
    print(f"rank{i} code={code} close={r.close} ret10={r.ret10:+.4f} isST={r.isST}")
print(f"top1_ret10={top.ret10.iloc[0]:+.4f} top20_median_ret10={top.ret10.median():+.4f} threshold_rank20={top.ret10.iloc[-1]:+.4f}")
print("hypotheses_H1_H4=同日一致性不算验证 oos_judgeable=0/4 trials_added=0 verdict=OBSERVE_ONLY formal_pass=0")
