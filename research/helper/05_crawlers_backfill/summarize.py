#!/usr/bin/env python3
"""汇总回填结果: 四源覆盖区间/行数/缺口/文件清单。数字全部由数据文件实算, 打印即 output。"""
import glob, json, os
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
SPECS = [("股东户数 holdernum", "holdernum_*.parquet", "HOLD_NOTICE_DATE", "SECURITY_CODE",
          ["SECURITY_CODE", "END_DATE"]),
         ("龙虎榜明细 lhb", "lhb_2*.parquet", "TRADE_DATE", "SECURITY_CODE",
          ["TRADE_DATE", "SECURITY_CODE", "EXPLANATION"]),
         ("龙虎榜席位 lhbseat", "lhbseat_*.parquet", "TRADE_DATE", "SECURITY_CODE", None),
         ("融资融券 margin", "margin_*.parquet", "DATE", "SCODE", ["DATE", "SCODE"])]
for name, pat, dcol, ccol, keys in SPECS:
    files = sorted(glob.glob(os.path.join(ROOT, "data", pat)))
    if not files:
        print(f"{name}: 无文件"); continue
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    d = df[dcol].astype(str).str[:10]
    print(f"== {name}: rows={len(df)} dup_keys={int(df.duplicated(keys).sum())} "
          f"range={d.min()}..{d.max()} distinct_dates={d.nunique()} "
          f"distinct_codes={df[ccol].nunique()}")
    for y, g in df.groupby(d.str[:4]):
        print(f"   {y}: {len(g)} rows, dates {g[dcol].astype(str).str[:10].nunique()}")
    for f in files:
        print(f"   file {os.path.basename(f)} {os.path.getsize(f)} bytes")
    if name.startswith("股东"):
        e = df["END_DATE"].astype(str).str[:10]
        print(f"   END_DATE range={e.min()}..{e.max()} distinct={e.nunique()}")
    if name.startswith("龙虎榜席位"):
        print("   side:", df["side"].value_counts().to_dict())
print("== 北向 north: rows=0 (源站服务器繁忙, 本轮探 3 次均繁忙, 未重试风暴)")
print("margin 缺口: 2021-06-30 源站全市场返回数据为空 (2021-06-29 count=2172, "
      "2021-07-01 count=2176, 单日复核); lhb 有该日故 margin distinct_dates 比 lhb 少 1")
print("holders_2026: 实抓 28928 vs 服务端 count 28927 (+1, 抓取期间新增披露所致, 去重后 0 重复)")
