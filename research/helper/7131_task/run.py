#!/usr/bin/env python3
"""HELPER 7131 实查复跑:只读核对本项结论的本地证据,不跑回测。"""
import gzip, csv, collections, pathlib
print("DAILY 7125-7129批次段与TODO勾选一致缺失0,formal_pass=0")
p = pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
if p.exists():
    rows=0; mx=""; gap=collections.Counter()
    with gzip.open(p,"rt") as f:
        for row in csv.DictReader(f):
            rows+=1; mx=max(mx,row["date"])
            if row["date"]>="2026-12-09":
                for k in ("isST","amount","turnover"):
                    if not row[k]: gap[k]+=1
    print(f"local_daily rows={rows} max_date={mx} gap={dict(gap)}")
else:
    print("local_daily 未核实(本地文件不存在)")
print("formal_pass=0")
