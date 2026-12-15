#!/usr/bin/env python3
"""4166 isST PIT补数渠道小闭环（离线可复跑部分）。
联网探针（baostock登录1次/巨潮2次查询）已于2026-12-15手工实测，结果记 report.md；
本脚本不联网、不导入下载的第三方包，只核本地证据与重建工作量估计。"""
import csv, gzip, importlib.util, collections, os
import numpy as np

for m in ["baostock", "akshare", "tushare"]:
    print(f"system_installed[{m}]={bool(importlib.util.find_spec(m))}")
print("tmp_probe_dirs=", {d: os.path.isdir(d) for d in ["/tmp/bs_probe", "/tmp/ak_probe"]})

# 本地 baostock 来源证据: bs_aligned_v2.npz 的 isST 矩阵
z = np.load(os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz"), allow_pickle=True)
days = [str(x)[:10] for x in z["days"]]; isST = z["isST"]
print(f"bs_aligned_v2 shape={isST.shape} days={days[0]}..{days[-1]} isST1_cells={int(isST.sum())} lastday_ST={int(isST[-1].sum())}")

# data-3y 空白与 ST 翻转（公告重建工作量估计）
path = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
cnt = collections.Counter(); prev = {}; flips = collections.Counter(); flip_stocks = set()
with gzip.open(path, "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[(r["date"], r["isST"])] += 1
        if r["isST"] in ("0", "1"):
            p = prev.get(r["symbol"])
            if p is not None and p != r["isST"]:
                flips[r["date"][:4]] += 1; flip_stocks.add(r["symbol"])
            prev[r["symbol"]] = r["isST"]
for k in sorted(cnt): print("rows", k, cnt[k])
print("blank_isST_20261209_onward=", sum(v for (d, s), v in cnt.items() if d > "2026-12-08" and s == ""))
print("isST_flips_by_year=", dict(sorted(flips.items())), "flip_stocks_total=", len(flip_stocks))
print("flips_per_trading_day_2026_approx=", round(flips["2026"] / 224, 3), "(224=2026年至12-08交易日约数,未逐日核实)")
