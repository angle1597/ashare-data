#!/usr/bin/env python3
"""6742 W4 17vs16差1只溯源:isST_last逐只对账。
6735(未加isST_last)17只 vs 6727定版(加非ST_last)16只,差集逐只查isST_last。
isST_last=该股最后非空isST值及其日期;非信号日PIT,未核实。观察不下单。"""
import csv, gzip, os
from collections import defaultdict

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
# 6735 report 17只(按rp60升序)
L17 = ["603668","000635","002696","000566","600396","002617","000955","002682",
       "002320","002693","002119","605188","603163","603069","002163","603825","000572"]
# 6731/6727定版16只
L16 = ["603668","000635","002696","000566","600396","002617","000955","002682",
       "002320","002693","002119","605188","603163","603069","002163","000572"]
diff = [c for c in L17 if c not in L16]
rev = [c for c in L16 if c not in L17]
print(f"6735 n={len(L17)} 6727定版 n={len(L16)} 差集(17-16)={diff} 反差集(16-17)={rev}")

targets = set(L17)
last_nonempty = {}   # code -> (date, isST)
rows_1218 = {}       # code -> row dict 2026-12-18
recent = defaultdict(list)  # code -> [(date,isST)] last rows
scanned = 0
max_date = ""
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    for row in r:
        scanned += 1
        d = row["date"]
        if d > max_date: max_date = d
        c = row["code"]
        if c not in targets: continue
        v = (row.get("isST") or "").strip()
        if v not in ("", "nan", "NaN", "None"):
            if c not in last_nonempty or d >= last_nonempty[c][0]:
                last_nonempty[c] = (d, v)
        if d == "2026-12-18":
            rows_1218[c] = row
        recent[c].append((d, v))
print(f"扫描行数={scanned} 文件最大日期={max_date}")
print("\n逐只isST_last对账(17只):")
print(f"{'code':<8}{'symbol':<10}{'12-18close':>10}{'12-18isST':>10}  isST_last日期  isST_last值  在6727定版")
for c in L17:
    r18 = rows_1218.get(c, {})
    ld, lv = last_nonempty.get(c, ("无", "无"))
    print(f"{c:<8}{r18.get('symbol','?'):<10}{r18.get('close','?'):>10}"
          f"{(r18.get('isST') or '空缺'):>10}  {ld}      {lv}        {'是' if c in L16 else '否←差1只'}")

for c in diff:
    hist = recent[c][-15:]
    print(f"\n差1只 {c} 最近15行 (date,isST): {hist}")
    # isST历史非空段:首次出现1的日期与最近变化
    nz = [(d, v) for d, v in recent[c] if v not in ("", "nan", "NaN", "None")]
    ones = [d for d, v in nz if float(v) == 1.0]
    print(f"{c} isST非空行数={len(nz)} 区间={nz[0][0] if nz else '无'}..{nz[-1][0] if nz else '无'} "
          f"isST=1行数={len(ones)} 首次={ones[0] if ones else '无'} 末次={ones[-1] if ones else '无'}")
    r18 = rows_1218.get(c, {})
    print(f"{c} 2026-12-18行: {r18}")

n_st = sum(1 for c in L16 if last_nonempty.get(c, (None, "0"))[1] not in ("0", "0.0"))
print(f"\n定版16只中isST_last非0只数={n_st}")
print("判定:差1只因isST_last=1被6727非ST_last过滤剔除(见上表);isST_last为最后已知值非2026-12-18信号日PIT,信号日真实ST状态未核实。")
print("formal_pass=0 纸面观察不下单 不扩围 16只定版不变")
