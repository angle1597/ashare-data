#!/usr/bin/env python3
"""4672: 10日+50%事件随机命中率K1重算，解释0.221% vs 0.217%口径差。

基准: 随机主板股日(isST==0, close>=3), close[t+10]/close[t]-1>=50%。
变体: (a)含ST(isST in {0,1}, NaN仍fail-closed剔除) (b)close<3不剔
      (c)未来10日内最高close触及+50% (d)close[t+10]/open[t+1]-1>=50%
      (e)10日含入场日 close[t+9]/close[t]-1>=50%
所有口径统一要求t+10行存在(同分母可比, e亦然); 未来以个股自身行序计
(停牌日无行则顺延, 与全市场日历口径可能有差, 未核实)。
trial/变体数: 1基准+5变体=6个口径, 无参数搜索。
"""
import os
import pandas as pd
import numpy as np

PATH = os.environ.get(
    "ASHARE_DAILY",
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
)

df = pd.read_csv(PATH, usecols=["date", "code", "open", "close", "isST"],
                 dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["code", "date"]).reset_index(drop=True)

print(f"file={PATH}")
print(f"rows={len(df)} codes={df['code'].nunique()} "
      f"date {df['date'].min().date()}~{df['date'].max().date()}")
nan_st = df["isST"].isna()
print(f"isST NaN rows={nan_st.sum()}"
      + (f" from {df.loc[nan_st, 'date'].min().date()}" if nan_st.any() else ""))
print(f"isST value counts: {df['isST'].value_counts(dropna=False).to_dict()}")

g = df.groupby("code", sort=False)
df["close_t10"] = g["close"].shift(-10)
df["close_t9"] = g["close"].shift(-9)
df["open_t1"] = g["open"].shift(-1)
# 未来10日最高close: 对close做10日rolling max后shift(-10)
df["max_close_next10"] = g["close"].transform(
    lambda s: s.rolling(10).max().shift(-10))

has_future = df["close_t10"].notna() & (df["close"] > 0)
base_filt = has_future & (df["isST"] == 0) & (df["close"] >= 3)

variants = [
    ("base 基准 isST==0,close>=3,close[t+10]/close[t]>=+50%",
     base_filt, df["close_t10"] / df["close"] - 1 >= 0.50),
    ("(a) 含ST isST in {0,1}(NaN仍剔),close>=3",
     has_future & df["isST"].isin([0, 1]) & (df["close"] >= 3),
     df["close_t10"] / df["close"] - 1 >= 0.50),
    ("(b) close<3不剔 isST==0,无价格下限",
     has_future & (df["isST"] == 0),
     df["close_t10"] / df["close"] - 1 >= 0.50),
    ("(c) 未来10日内最高close触及+50% max(close[t+1..t+10])/close[t]",
     base_filt, df["max_close_next10"] / df["close"] - 1 >= 0.50),
    ("(d) 次日开盘基准 close[t+10]/open[t+1]>=+50%",
     base_filt & (df["open_t1"] > 0),
     df["close_t10"] / df["open_t1"] - 1 >= 0.50),
    ("(e) 10日含入场日 close[t+9]/close[t]>=+50%(分母同基准,要求t+10存在)",
     base_filt, df["close_t9"] / df["close"] - 1 >= 0.50),
]

print(f"\nfunnel: rows={len(df)} has_t+10&close>0={has_future.sum()} "
      f"base_denom={base_filt.sum()}")
print("\nvariant | numerator | denominator | hit_rate% | diff_vs_base_pp | rel_diff_vs_base%")
base_rate = None
for name, filt, hit in variants:
    denom = int(filt.sum())
    numer = int((filt & hit).sum())
    rate = numer / denom * 100 if denom else float("nan")
    if base_rate is None:
        base_rate = rate
        print(f"{name} | {numer} | {denom} | {rate:.4f}% | 0.0000 | 0.00")
    else:
        print(f"{name} | {numer} | {denom} | {rate:.4f}% | "
              f"{rate - base_rate:+.4f} | {(rate / base_rate - 1) * 100:+.2f}")

print("\nhistorical reference: 0.221% vs 0.217%, diff=0.004pp, rel~1.8%")
print("trial/variant count: 6 (1 base + 5 variants), no parameter search")
print("formal_pass=0 (calibration/audit item, not a strategy)")
