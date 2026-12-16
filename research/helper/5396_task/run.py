#!/usr/bin/env python3
"""5396 纸面HOLD数据门复核17: isST/amount缺口最新行数与解冻条件, 只记录.
复用5391口径(data-3y全文件逐行计数+冻结面板+fin_bs/ann饲料+三池代码引用),
另加全字段空值计数与gap_*.csv清单. 与5391基线逐项diff. formal_pass=0.
不解冻、不前向填充、不以现名冒充PIT isST、不报过线. fail-closed."""
import csv, glob, gzip, hashlib, os, re
from collections import Counter, defaultdict

HOME = os.path.expanduser("~")
CSV_GZ = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
W = f"{HOME}/workspace/18w-work"

# 5391 基线 (5391 report/output 实测值, 与5386零变化)
BASE = dict(size=88107735,
            sha256="f943c5e4c2c7383afe77057ffd07feb56a3a3eb7ffcaa09c424e2e79ae01e680",
            rows=2322809, trading_days=730, range_end="2026-12-16",
            isST_miss=19146, amount_miss=21274, both_miss=19146, turnover_miss=21274,
            gap_days=["2026-12-09", "2026-12-10", "2026-12-11",
                      "2026-12-14", "2026-12-15", "2026-12-16"],
            pre_gap_amount_miss=2128, pre_gap_isST_miss=0,
            panel_end="2026-12-08", fin_pub_max="2026-11-02",
            ann_signal_max="2026-12-01")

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
import datetime as _dt
print(f"main_mtime_epoch={int(os.path.getmtime(CSV_GZ))} main_mtime_local={_dt.datetime.fromtimestamp(os.path.getmtime(CSV_GZ)).isoformat()}")

per = defaultdict(lambda: [0, 0, 0, 0, 0, Counter()])
field_miss = Counter()
rows = 0
with gzip.open(CSV_GZ, "rt", newline="") as f:
    r = csv.DictReader(f)
    fields = r.fieldnames
    print("fields=" + ",".join(fields))
    for x in r:
        rows += 1
        for k in fields:
            if x[k].strip() == "":
                field_miss[k] += 1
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
print("field_miss_all: " + " ".join(f"{k}={field_miss[k]}" for k in fields))
print(f"total_miss isST={tot['isST_miss']} amount={tot['amount_miss']} "
      f"both={tot['both_miss']} turnover={tot['turnover_miss']}")
src_tot = Counter()
for d in days:
    src_tot.update(per[d][5])
print(f"source_totals={dict(src_tot)}")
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
pre = [(d, per[d][2]) for d in days if d < gap_days[0] and per[d][2]]
pre_amt = sum(v for _, v in pre)
pre_isST = sum(per[d][1] for d in days if d < gap_days[0])
print(f"pre_gap_amount_miss days={len(pre)} rows={pre_amt} "
      f"max_day={max(pre, key=lambda x: x[1]) if pre else None}")
print(f"pre_gap_isST_miss={pre_isST}")
print(f"amount_decomp gap={gap_amt} + pre_gap={pre_amt} = {gap_amt + pre_amt} "
      f"== total {tot['amount_miss']}: {gap_amt + pre_amt == tot['amount_miss']}")

# gap_*.csv 增量源文件清单 (未并入主文件与否以主文件哈希判)
for p in sorted(glob.glob(f"{HOME}/workspace/data-3y/gap_*.csv")):
    with open(p, newline="") as f:
        rd = csv.DictReader(f)
        gdates = Counter()
        n = 0
        for x in rd:
            n += 1
            gdates[x.get("date", "?")] += 1
    print(f"gapfile {os.path.basename(p)} size={os.path.getsize(p)} rows={n} "
          f"fields={','.join(rd.fieldnames)} dates={dict(sorted(gdates.items()))}")

import numpy as np
panel_ends = []
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/turn_aligned_v2.npz"]:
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

now = dict(size=size, sha256=sha, rows=rows, trading_days=len(days),
           range_end=days[-1], gap_days=gap_days,
           pre_gap_amount_miss=pre_amt, pre_gap_isST_miss=pre_isST,
           panel_end=max(panel_ends), fin_pub_max=fin_pub, ann_signal_max=mx, **tot)
print("diff_vs_5391:")
changed = []
for k in BASE:
    same = now[k] == BASE[k]
    if not same:
        changed.append(k)
    print(f"  {k}: 5391={BASE[k]} now={now[k]} {'SAME' if same else 'CHANGED'}")
print(f"changed_keys={changed}")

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
print("affected: 62 signal>=2026-12-08/entry>=2026-12-09 undecidable; "
      "548 entry>2026-12-08 undecidable + fin_bs stale; "
      "632 entry>=2026-12-09 undecidable + ann stale; all paper 0/30 HOLD")
print(f"verdict: {'UNCHANGED vs 5391; ' if not changed else 'CHANGED vs 5391; '}"
      f"HOLD continues (fail-closed); isST/amount/turnover gap {gap_days[0]}..{gap_days[-1]} "
      f"{len(gap_days)} days {gap_isST} rows all missing, panel ends {max(panel_ends)}, "
      f"fin_bs pub<={fin_pub}, ann signal<={mx}; paper 0/30")
# 内部对账断言 (不冻结数值, 只查自洽)
assert sum(a[0] for a in per.values()) == rows
assert field_miss["isST"] == tot["isST_miss"] == gap_isST + pre_isST
assert field_miss["amount"] == tot["amount_miss"] == gap_amt + pre_amt
assert tot["both_miss"] == gap_isST  # 缺口段整日全空时成立, 变化则暴露
print("assertions: ALL PASS (rows sum, field_miss==totals, amount decomp, both==gap_isST)")
print("formal_pass=0")
