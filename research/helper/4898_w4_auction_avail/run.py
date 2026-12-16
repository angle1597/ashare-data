#!/usr/bin/env python3
"""HELPER 4898: W4 竞价数据可用性复核（只核可用性，不测收益不调参）。
核本地与仓库 angle1597/ashare-data 已有竞价/auction 文件：
最新日期、时间戳字段、是否含 09:25 竞价量与封单、主板行数。
403/429 停并记录不绕。数字只取本脚本输出。"""
import json, os, re, subprocess, sys, urllib.request

sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
CACHE = "/tmp/auc4898"
os.makedirs(CACHE, exist_ok=True)
MAIN = r"^(600|601|603|605|000|001|002|003)"

def funnel(stage, n):
    print(f"[funnel] {stage}: {n}")

# 1) 仓库 Release `auction` 资产清单（PAT get-release）
out = subprocess.run([sys.executable, HELPER, "get-release", "angle1597", "ashare-data", "auction"],
                     capture_output=True, text=True)
d = json.loads(out.stdout)
print("get-release status:", d.get("status"))
if d.get("status") in (403, 429):
    print("STOP 403/429 记录不绕"); sys.exit(0)
p = d["payload"]; names = [a["name"] for a in p["assets"]]
print("release updated_at:", p["updated_at"], "assets returned:", len(names),
      "(注: API 单页上限可能截断, 全量资产数未核实)")
print("non-bf assets:", [n for n in names if not n.startswith("bf_")])
for kind in ["auc", "aucseries"]:
    ms = sorted({m.group(1) for n in names if (m := re.search(rf"_{kind}_(\d{{6}})", n))})
    funnel(f"release {kind} 月份 {ms[0]}..{ms[-1]}", len(ms))
shards = sorted({m.group(1) for n in names if (m := re.match(r"bf_(s\d+)_", n))})
print("bf shards seen:", shards)

# 2) 下载并核最新竞价过程序列 + 一片回填正式撮合
for f in ["aucseries_202612.parquet", "bf_s0_auc_202612.parquet"]:
    dst = os.path.join(CACHE, f)
    if not os.path.exists(dst):
        urllib.request.urlretrieve(
            f"https://github.com/angle1597/ashare-data/releases/download/auction/{f}", dst)
    df = pd.read_parquet(dst)
    print(f"\n== {f} shape={df.shape} cols={list(df.columns)}")
    print("dates:", sorted(df.date.astype(str).unique()))
    print("codes:", df.code.nunique(),
          "main-board codes:", df[df.code.str.match(MAIN)].code.nunique())
    print("nulls:", df.isna().sum().to_dict())
    if "time" in df:
        g = df.groupby("date").agg(rows=("code", "size"), codes=("code", "nunique"),
                                   tmin=("time", "min"), tmax=("time", "max"))
        print(g.to_string())
        sub = df[df.time.between("09:24:00", "09:25:59")]
        print("09:24-09:25 rows by date:")
        print(sub.groupby("date").agg(rows=("code", "size"), codes=("code", "nunique")).to_string())
        print("unmatched_dir values:", df.unmatched_dir.value_counts().to_dict())
        print("rows after 09:30 (午后/收盘竞价点):", int((df.time > "09:30:00").sum()))

# 3) 本地快照文件（15:36 / 13:29，不得冒充 09:25）
for path in [os.path.expanduser("~/workspace/goals/goal/hidden_files/repo-data/auction/auction_2026-12-14.parquet"),
             os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.parquet")]:
    df = pd.read_parquet(path)
    print(f"\n== local {os.path.basename(path)} shape={df.shape} cols={list(df.columns)}")
    print("date:", sorted(df.date.astype(str).unique()),
          "snapshot_time min/max:", df.snapshot_time.min(), df.snapshot_time.max(),
          "main-board rows:", int(df.code.astype(str).str.match(MAIN).sum()))

# 4) 本地样本与封单字段来源
s = pd.read_csv(os.path.expanduser("~/workspace/ashare-data/research/18w/data/sample_hf_auction_600519.csv"))
print(f"\nsample_hf_auction_600519: shape={s.shape} {s.date.min()}..{s.date.max()} cols={list(s.columns)}")
z = pd.read_parquet(os.path.expanduser("~/workspace/ashare-data/research/data/zt_pool_20261210.parquet"))
print(f"zt_pool_20261210: shape={z.shape} cols={list(z.columns)}")
print("\nformal_pass=0 (只核可用性, 不测收益)")
