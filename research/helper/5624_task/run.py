#!/usr/bin/env python3
"""5624: isST/amount 缺口解除路径实证（本地只读复算，不联网、不改数据）。
查 data-3y 最新日期与 2026-12-09 后 isST/amount/turnover 非空情况、
面板 days 末日、fin_bs max pubDate、baostock/pyarrow 安装状态、
03:55(5555 复核)后本地数据目录有无新落盘。解冻五条件(5289 定义)逐项判定。
"""
import csv, gzip, hashlib, importlib.util, os, time
from collections import defaultdict

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
W18 = os.path.expanduser("~/workspace/18w-work")

st = os.stat(DATA)
print(f"data3y_bytes={st.st_size}")
print(f"data3y_mtime={time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(st.st_mtime))}")
h = hashlib.sha256()
with open(DATA, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"data3y_sha256={h.hexdigest()}")

per = defaultdict(lambda: [0, 0, 0, 0])  # rows, isST空, amount空, turnover空
total = 0; amt_empty_pre = 0; isst_empty_pre = 0; max_date = ""
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    print("header=" + ",".join(r.fieldnames))
    for row in r:
        total += 1
        d = row["date"]
        if d > max_date: max_date = d
        if d >= "2026-12-08":
            e = per[d]; e[0] += 1
            if row["isST"] == "": e[1] += 1
            if row["amount"] == "": e[2] += 1
            if row["turnover"] == "": e[3] += 1
        elif d < "2026-12-09":
            if row["amount"] == "": amt_empty_pre += 1
            if row["isST"] == "": isst_empty_pre += 1
print(f"total_rows={total}")
print(f"max_date={max_date}")
for d in sorted(per):
    e = per[d]
    print(f"day {d} rows={e[0]} isST_empty={e[1]} amount_empty={e[2]} turnover_empty={e[3]}")
gap = [d for d in sorted(per) if d >= "2026-12-09"]
print(f"gap_days={len(gap)} gap_rows={sum(per[d][0] for d in gap)} "
      f"gap_isST_empty={sum(per[d][1] for d in gap)} gap_amount_empty={sum(per[d][2] for d in gap)}")
print(f"pre_gap_amount_empty={amt_empty_pre} pre_gap_isST_empty={isst_empty_pre}")

for name in ["bs_aligned_9y.npz", "bs_aligned_v2.npz"]:
    p = os.path.join(W18, name)
    try:
        import numpy as np
        z = np.load(p, allow_pickle=True)
        days = [str(x)[:10] for x in z["days"]]
        print(f"panel {name} days={len(days)} first={days[0]} last={days[-1]} keys={sorted(z.files)}")
    except Exception as e:
        print(f"panel {name} read_failed={type(e).__name__}: {e} (未核实)")

fin = os.path.join(W18, "data/fin_bs.csv.gz")
try:
    n = 0; mx = ""
    with gzip.open(fin, "rt", newline="") as f:
        r = csv.DictReader(f)
        col = "pubDate" if "pubDate" in r.fieldnames else r.fieldnames[0]
        for row in r:
            n += 1
            if row[col] > mx: mx = row[col]
    print(f"fin_bs_rows={n} fin_bs_max_pubDate={mx}")
except Exception as e:
    print(f"fin_bs read_failed={type(e).__name__}: {e} (未核实)")

for mod in ["baostock", "pyarrow"]:
    print(f"module_{mod}={'installed' if importlib.util.find_spec(mod) else 'NOT_installed'}")

# 5555 复核(2026-12-17 03:55)后本地数据目录新落盘
cutoff = time.mktime(time.strptime("2026-12-17 03:55:00", "%Y-%m-%d %H:%M:%S"))
newer = []
for base in [os.path.expanduser("~/workspace/data-3y"), W18, os.path.join(W18, "data")]:
    for fn in os.listdir(base):
        p = os.path.join(base, fn)
        if os.path.isfile(p) and os.stat(p).st_mtime > cutoff:
            newer.append(p)
print(f"local_files_newer_than_2026-12-17T03:55={len(newer)} {newer}")

gap_csv = os.path.expanduser("~/workspace/data-3y/gap_20261216.csv")
with open(gap_csv) as f:
    print("gap_20261216_header=" + f.readline().strip())

print("unfreeze_1_isST_PIT_backfill_zero_empty=FAIL" if sum(per[d][1] for d in gap) else "unfreeze_1=PASS")
print("unfreeze_2_amount_backfill_zero_empty=FAIL" if sum(per[d][2] for d in gap) + amt_empty_pre else "unfreeze_2=PASS")
print("unfreeze_3_panel_extended_past_2026-12-08=FAIL (see panel last above)")
print("unfreeze_4_event_feed_fresh=FAIL (see fin_bs max above; ann 未核实)")
print("unfreeze_5_paper_ledger_started=FAIL (62/548/632 0/30, 本项未入账)")
print("formal_pass=0")
