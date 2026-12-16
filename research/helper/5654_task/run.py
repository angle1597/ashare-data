#!/usr/bin/env python3
"""5654 只读统计：本地 gap 文件沪深拆分与 amount/turnover/isST 字段有无。
不回填、不解冻、不联网。"""
import csv, gzip, collections, pathlib

D = pathlib.Path.home() / "workspace/data-3y"
SH = ("600", "601", "603", "605")
SZ = ("000", "001", "002", "003")

gap_files = ["gap_sina.csv", "gap_20261214.csv", "gap_20261215.csv", "gap_20261216.csv"]
per_date = collections.Counter()
per_date_sh = collections.Counter()
per_date_sz = collections.Counter()
codes_sh, codes_sz = set(), set()
total = sh = sz = other = 0
for fn in gap_files:
    with open(D / fn, newline="") as f:
        r = csv.DictReader(f)
        print(f"{fn} columns={r.fieldnames}")
        n = 0
        for row in r:
            n += 1
            code = row["symbol"][2:]
            per_date[row["date"]] += 1
            if code.startswith(SH):
                sh += 1; per_date_sh[row["date"]] += 1; codes_sh.add(code)
            elif code.startswith(SZ):
                sz += 1; per_date_sz[row["date"]] += 1; codes_sz.add(code)
            else:
                other += 1
        print(f"{fn} rows={n}")
        total += n
print(f"gap_total={total} sh_rows={sh} sz_rows={sz} other={other}")
print(f"sh_share={sh/total:.4f} sz_share={sz/total:.4f}")
print(f"sh_codes={len(codes_sh)} sz_codes={len(codes_sz)}")
for d in sorted(per_date):
    print(f"date {d} total={per_date[d]} sh={per_date_sh[d]} sz={per_date_sz[d]}")
print("gap files have isST/amount/turnover columns: NO (see columns above); "
      "only OHLC+volume_shares+prev_close")

# 主表尾部：缺口期与缺口前一日的 isST/amount/turnover 空值
main = D / "ashare_mainboard_daily_20231212_20261211.csv.gz"
stats = collections.defaultdict(lambda: [0, 0, 0, 0])  # rows, isST空, amount空, turnover空
with gzip.open(main, "rt", newline="") as f:
    r = csv.DictReader(f)
    print(f"main columns={r.fieldnames}")
    for row in r:
        if row["date"] >= "2026-12-08":
            s = stats[row["date"]]
            s[0] += 1
            for i, k in enumerate(("isST", "amount", "turnover"), 1):
                if row[k] in ("", None):
                    s[i] += 1
for d in sorted(stats):
    s = stats[d]
    print(f"main {d} rows={s[0]} isST_empty={s[1]} amount_empty={s[2]} turnover_empty={s[3]}")
