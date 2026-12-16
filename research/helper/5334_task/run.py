#!/usr/bin/env python3
"""5334 纸面 HOLD 数据门复核10: 复用 5329 脚本查 data-3y 最新文件 isST/amount 缺口,
与 5329 基线逐项 diff (5329缺口19146行), 复核解冻五条件是否有变化. 只记录, formal_pass=0.
不解冻、不前向填充、不以现名冒充 PIT isST、不报过线. fail-closed."""
import csv, glob, gzip, hashlib, os, re
from collections import Counter, defaultdict

HOME = os.path.expanduser("~")
CSV_GZ = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
W = f"{HOME}/workspace/18w-work"

# 5329 基线 (5329 report/output 实测值, 缺口19146)
BASE = dict(size=88107735,
            sha256="f943c5e4c2c7383afe77057ffd07feb56a3a3eb7ffcaa09c424e2e79ae01e680",
            rows=2322809, trading_days=730, range_end="2026-12-16",
            isST_miss=19146, amount_miss=21274, both_miss=19146, turnover_miss=21274,
            gap_days=["2026-12-09", "2026-12-10", "2026-12-11",
                      "2026-12-14", "2026-12-15", "2026-12-16"],
            pre_gap_amount_miss=2128, pre_gap_isST_miss=0,
            panel_end="2026-12-08", fin_pub_max="2026-11-02",
            ann_signal_max="2026-12-01")

# data-3y 最新文件 (按 mtime)
files = sorted(glob.glob(f"{HOME}/workspace/data-3y/*"),
               key=lambda p: os.path.getmtime(p), reverse=True)
print("data-3y newest5 (mtime_epoch size name):")
for p in files[:5]:
    print(f"  {int(os.path.getmtime(p))} {os.path.getsize(p)} {os.path.basename(p)}")

h = hashlib.sha256()
with open(CSV_GZ, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
size, sha = os.path.getsize(CSV_GZ), h.hexdigest()
print(f"file={CSV_GZ}")
print(f"size={size} sha256={sha}")

per = defaultdict(lambda: [0, 0, 0, 0, 0, Counter()])  # rows,isSTmiss,amtmiss,both,turnmiss,source
rows = 0
with gzip.open(CSV_GZ, "rt", newline="") as f:
    r = csv.DictReader(f)
    print("fields=" + ",".join(r.fieldnames))
    for x in r:
        rows += 1
        a = per[x["date"]]
        a[0] += 1
        im = x["isST"].strip() == ""
        am = x["amount"].strip() == ""
        a[1] += im; a[2] += am; a[3] += im and am
        a[4] += x["turnover"].strip() == ""
        a[5][x["source"]] += 1

days = sorted(per)
tot = dict(isST_miss=sum(per[d][1] for d in days),
           amount_miss=sum(per[d][2] for d in days),
           both_miss=sum(per[d][3] for d in days),
           turnover_miss=sum(per[d][4] for d in days))
print(f"rows={rows} trading_days={len(days)} range={days[0]}..{days[-1]}")
print(f"total_miss isST={tot['isST_miss']} amount={tot['amount_miss']} "
      f"both={tot['both_miss']} turnover={tot['turnover_miss']}")
print("per_day_last15 date rows isST_miss amount_miss both_miss turnover_miss source")
for d in days[-15:]:
    a = per[d]
    print(d, a[0], a[1], a[2], a[3], a[4], dict(a[5]))
gap_days = [d for d in days if per[d][1] > 0]
print(f"isST_gap_days={gap_days}")
gap_isST = sum(per[d][1] for d in gap_days)
gap_amt = sum(per[d][2] for d in gap_days)
gap_rows = sum(per[d][0] for d in gap_days)
print(f"gap_window {gap_days[0]}..{gap_days[-1]} days={len(gap_days)} rows={gap_rows} "
      f"isST_miss={gap_isST} amount_miss={gap_amt} all_rows_missing={gap_isST == gap_rows == gap_amt}")
for lo, hi in [("2026-12-09", "2026-12-15"), ("2026-12-09", "2026-12-16")]:
    s = [per[d] for d in days if lo <= d <= hi]
    print(f"window {lo}..{hi} days={len(s)} rows={sum(a[0] for a in s)} "
          f"isST_miss={sum(a[1] for a in s)} amount_miss={sum(a[2] for a in s)}")
pre = [(d, per[d][2]) for d in days if d < "2026-12-09" and per[d][2]]
pre_amt = sum(v for _, v in pre)
pre_isST = sum(per[d][1] for d in days if d < "2026-12-09")
print(f"pre_gap_amount_miss days={len(pre)} rows={pre_amt} "
      f"max_day={max(pre, key=lambda x: x[1]) if pre else None}")
print(f"pre_gap_isST_miss={pre_isST}")

# frozen panel / event-feed coverage
import numpy as np
panel_ends = []
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    d = np.load(p, allow_pickle=True)
    panel_ends.append(str(d['days'][-1])[:10])
    print(f"panel {os.path.basename(p)} days={len(d['days'])} {str(d['days'][0])[:10]}..{panel_ends[-1]} syms={len(d['syms'])}")
import pandas as pd
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", usecols=["pubDate", "statDate"])
fin_pub = str(fin.pubDate.max())
print(f"fin_bs rows={len(fin)} pubDate_max={fin_pub} statDate_max={fin.statDate.max()}")
ANN = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
mx, tot_ann = None, 0
for fn in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv")):
    df = pd.read_csv(fn, usecols=["signal_date"])
    tot_ann += len(df); m = str(df.signal_date.max())
    mx = m if mx is None or m > mx else mx
print(f"ann_classified rows={tot_ann} signal_date_max={mx}")

checks = {
    "62(5200_task/run.py)": f"{HOME}/workspace/5200_task/run.py",
    "548": f"{W}/548_qturn_lowcold.py",
    "632": f"{W}/632_bidincseq_lowcold.py",
}
for name, p in checks.items():
    src = open(p).read()
    print(f"code {name}: isST_refs={len(re.findall(r'isST|ISST', src))} "
          f"amount_field_refs={len(re.findall(r'amount', src))} amt_proxy_CxV={'Cf*np.nan_to_num(V)' in src}")

# diff vs 5329 baseline
now = dict(size=size, sha256=sha, rows=rows, trading_days=len(days),
           range_end=days[-1], gap_days=gap_days,
           pre_gap_amount_miss=pre_amt, pre_gap_isST_miss=pre_isST,
           panel_end=max(panel_ends), fin_pub_max=fin_pub, ann_signal_max=mx, **tot)
print("diff_vs_5329:")
changed = []
for k in BASE:
    same = now[k] == BASE[k]
    if not same:
        changed.append(k)
    print(f"  {k}: 5329={BASE[k]} now={now[k]} {'SAME' if same else 'CHANGED'}")
print(f"changed_keys={changed}")

# 解冻五条件 (fail-closed, 与 5329 同口径)
cond = [
    ("1_gap_isST_backfilled_to_0", gap_isST == 0),
    ("2_gap_amount_backfilled_to_0", gap_amt == 0),
    ("3_panel_extended_past_2026-12-08", max(panel_ends) > "2026-12-08"),
    ("4_feeds_fresh(fin_pub>2026-11-02 and ann>2026-12-01)",
     fin_pub > "2026-11-02" and mx > "2026-12-01"),
]
for name, ok in cond:
    print(f"unfreeze_cond {name}: {'MET' if ok else 'NOT_MET'}")
print(f"unfreeze_cond 5_paper_ledger_started: {'MET' if all(ok for _, ok in cond) else 'NOT_MET'}"
      " (gate inference; paper 0/30 until 1-4 all met)")
print(f"verdict: {'UNCHANGED vs 5329; ' if not changed else 'CHANGED vs 5329; '}"
      f"HOLD continues (fail-closed); isST/amount gap {gap_days[0]}..{gap_days[-1]} "
      f"{len(gap_days)} days {gap_isST} rows all missing, panel ends {max(panel_ends)}, "
      f"fin_bs pub<={fin_pub}, ann signal<={mx}; paper 0/30")
# 对账断言 (与5329基线一致; 若实测变化此处会失败并暴露差异)
assert gap_isST == 19146, f"gap isST {gap_isST} != 19146"
assert gap_amt == 19146 and gap_rows == 19146
assert tot == dict(isST_miss=19146, amount_miss=21274, both_miss=19146, turnover_miss=21274), tot
assert pre_amt == 2128 and pre_isST == 0
assert rows == 2322809 and len(days) == 730 and days[-1] == "2026-12-16"
assert changed == [], changed
print("assertions: ALL PASS (gap=19146, totals, pre_gap, rows/days, changed=[])")
print("formal_pass=0")
