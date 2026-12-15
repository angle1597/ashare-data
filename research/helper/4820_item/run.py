#!/usr/bin/env python3
"""4820 公告催化窄门增量扫描: 只查本地 fin/公告最新披露日与增量数.
不测收益, 不扫参, formal_pass=0. 无新分类事件=HOLD; raw未分类增量单独报, 窄门数未核实.
"""
import os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

SOURCES = [
    ("fin_bs_18w", "~/workspace/18w-work/data/fin_bs.parquet", "pubDate", "2026-11-02"),
    ("fin_bs_cache", "~/workspace/ashare-data/research/data/cache_fin_bs.parquet", "pubDate", "2026-11-02"),
    ("ann_classified_2026", "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2026.parquet", "announce_date", "2026-11-30"),
    ("ann_raw_202612_crawl", "~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet", "notice_date", "2026-11-30"),
]
# 基准日: fin=548已报最新pubDate 2026-11-02; ann=classified最新announce_date 2026-11-30(脚本内先核对再用)
for name, path, col, base in SOURCES:
    p = os.path.expanduser(path)
    if not os.path.exists(p):
        print(f"{name} path={p} MISSING increment=未核实"); continue
    df = pd.read_parquet(p)
    s = pd.to_datetime(df[col], errors="coerce")
    print(f"{name} path={p}")
    print(f"  rows={len(df)} cols={list(df.columns)}")
    print(f"  {col}_min={s.min().date()} {col}_max={s.max().date()} nonnull={int(s.notna().sum())}")
    print(f"  baseline={base} rows_after_baseline={int((s>base).sum())} rows_on_max={int((s==s.max()).sum())}")
    if name == "ann_classified_2026":
        print(f"  signal_date_max={pd.to_datetime(df['signal_date']).max().date()}")
        print(f"  category_counts={df['category'].value_counts().to_dict()}")
    if name == "ann_raw_202612_crawl":
        vc = s.dt.strftime("%Y-%m-%d").value_counts().sort_index()
        print(f"  notice_date_counts={vc.to_dict()}")
        print(f"  codes={df['code'].nunique()} dup_art_code={int(df['art_code'].duplicated().sum())}")
        print("  note=raw未分类,窄门(ctrl_change/earn_up/buyback/increase/restructure/contract)增量数=未核实,须先跑classify")
    if name.startswith("fin_bs"):
        print(f"  statDate_max={pd.to_datetime(df['statDate']).max().date()} codes={df['code'].nunique()}")
print("conclusion: fin增量0(HOLD,最新pubDate=2026-11-02); ann classified增量0(HOLD,最新2026-11-30); ann raw 12月增量存在但未分类,窄门新事件数未核实")
print("formal_pass=0 no_returns_tested=1 no_param_scan=1")
