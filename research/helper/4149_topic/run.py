#!/usr/bin/env python3
"""4149 股权激励草案公告41项数据源核查:行权价溢价字段可得性(只读本地)。"""
import glob, os, re, sys
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import pandas as pd

WS = os.path.expanduser("~/workspace")
KEYS = ["行权", "授予价", "考核", "溢价", "exercise", "premium", "target", "grant_price", "strike"]
def hit_cols(cols): return [c for c in cols if any(k in str(c).lower() for k in KEYS)]

# 1) 04原始公告分片
shards = sorted(glob.glob(f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/data_raw/ann_raw_*.parquet"))
rows = 0; cols = None; draft = 0; esop = 0; yuan = 0; digit = 0; nmin = nmax = None; types = {}
for p in shards:
    df = pd.read_parquet(p)
    rows += len(df); cols = list(df.columns)
    nd = df["notice_date"].astype(str)
    nmin = nd.min() if nmin is None else min(nmin, nd.min())
    nmax = nd.max() if nmax is None else max(nmax, nd.max())
    m = df["type_name"].astype(str).str.contains("股权激励计划", na=False) & df["title"].astype(str).str.contains("草案", na=False)
    sub = df[m]
    e = sub["title"].astype(str).str.contains("员工持股", na=False)
    esop += int(e.sum()); sub = sub[~e]; draft += len(sub)
    yuan += int(sub["title"].astype(str).str.contains("元/股", na=False).sum())
    digit += int(sub["title"].astype(str).str.contains(r"\d", na=False).sum())
    for k, v in sub["type_name"].value_counts().items(): types[k] = types.get(k, 0) + int(v)
print(f"ANN_SHARDS n={len(shards)} rows={rows} cols={cols} notice={nmin}..{nmax}")
print(f"FUNNEL draft_rows={draft} exclude_esop={esop} type={types}")
print(f"FIELD_AUDIT exercise_premium_target_columns={hit_cols(cols or [])} draft_title_with_yuan_per_share={yuan} draft_title_with_digit={digit}")

# 2) 近期公告增量 .crawl-tmp
for p in sorted(glob.glob(f"{WS}/.crawl-tmp/run/ann/data/*.parquet")):
    df = pd.read_parquet(p)
    print(f"CRAWL_ANN {os.path.basename(p)} rows={len(df)} cols={list(df.columns)} hit_cols={hit_cols(df.columns)}")
    if "title" in df.columns:
        m = df["title"].astype(str).str.contains("股权激励", na=False) & df["title"].astype(str).str.contains("草案", na=False)
        print(f"CRAWL_ANN incentive_draft_title_rows={int(m.sum())} title_with_yuan_per_share={int(df.loc[m,'title'].astype(str).str.contains('元/股',na=False).sum())}")

# 3) 41项事件表
ev = f"{WS}/goals/goal-4/hidden_files/helper-41/41_incentive/events_draft.csv"
if os.path.exists(ev):
    df = pd.read_csv(ev)
    print(f"EVENTS41 rows={len(df)} cols={list(df.columns)} hit_cols={hit_cols(df.columns)}")
else:
    print("EVENTS41 missing=未核实")

# 4) 本地结构化激励文件(文件名级)
cands = [p for p in glob.glob(f"{WS}/**/*incentive*", recursive=True) + glob.glob(f"{WS}/**/*股权激励*", recursive=True)
         if "helper-20261215-1117" not in p]
print(f"LOCAL_INCENTIVE_NAMED_FILES n={len(cands)}")
for p in sorted(cands)[:20]: print(" ", p.replace(WS, "~/workspace"))
print("CORE_BINS exercise_price_premium n=0 UNVERIFIED; performance_target n=0 UNVERIFIED")
print("formal_pass=0")
