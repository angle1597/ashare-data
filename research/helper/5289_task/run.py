#!/usr/bin/env python3
"""5289 纸面 HOLD 数据门复核: data-3y isST/amount 缺口实测 + 三池(62/548/632)可判定性.
只记录, formal_pass=0. 不前向填充、不以现名冒充 PIT isST. fail-closed."""
import csv, glob, gzip, hashlib, os, re
from collections import Counter, defaultdict

HOME = os.path.expanduser("~")
CSV_GZ = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
W = f"{HOME}/workspace/18w-work"

h = hashlib.sha256()
with open(CSV_GZ, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"file={CSV_GZ}")
print(f"size={os.path.getsize(CSV_GZ)} sha256={h.hexdigest()}")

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
print(f"rows={rows} trading_days={len(days)} range={days[0]}..{days[-1]}")
print(f"total_miss isST={sum(per[d][1] for d in days)} amount={sum(per[d][2] for d in days)} "
      f"both={sum(per[d][3] for d in days)} turnover={sum(per[d][4] for d in days)}")
print("per_day_last15 date rows isST_miss amount_miss both_miss turnover_miss source")
for d in days[-15:]:
    a = per[d]
    print(d, a[0], a[1], a[2], a[3], a[4], dict(a[5]))
gap_days = [d for d in days if per[d][1] > 0]
print(f"isST_gap_days={gap_days}")
for lo, hi in [("2026-12-09", "2026-12-15"), ("2026-12-09", "2026-12-16")]:
    s = [per[d] for d in days if lo <= d <= hi]
    print(f"window {lo}..{hi} days={len(s)} rows={sum(a[0] for a in s)} "
          f"isST_miss={sum(a[1] for a in s)} amount_miss={sum(a[2] for a in s)}")
pre = [(d, per[d][2]) for d in days if d < "2026-12-09" and per[d][2]]
print(f"pre_gap_amount_miss days={len(pre)} rows={sum(v for _, v in pre)} "
      f"max_day={max(pre, key=lambda x: x[1]) if pre else None}")
print(f"pre_gap_isST_miss={sum(per[d][1] for d in days if d < '2026-12-09')}")

# frozen panel / event-feed coverage
import numpy as np
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    d = np.load(p, allow_pickle=True)
    print(f"panel {os.path.basename(p)} days={len(d['days'])} {str(d['days'][0])[:10]}..{str(d['days'][-1])[:10]} syms={len(d['syms'])}")
import pandas as pd
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", usecols=["pubDate", "statDate"])
print(f"fin_bs rows={len(fin)} pubDate_max={fin.pubDate.max()} statDate_max={fin.statDate.max()}")
ANN = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
mx, tot = None, 0
for fn in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv")):
    df = pd.read_csv(fn, usecols=["signal_date"])
    tot += len(df); m = str(df.signal_date.max())
    mx = m if mx is None or m > mx else mx
print(f"ann_classified rows={tot} signal_date_max={mx}")

# frozen-code field usage (amount field vs proxy)
checks = {
    "62(5200_task/run.py)": f"{HOME}/workspace/5200_task/run.py",
    "548": f"{W}/548_qturn_lowcold.py",
    "632": f"{W}/632_bidincseq_lowcold.py",
}
for name, p in checks.items():
    src = open(p).read()
    print(f"code {name}: isST_refs={len(re.findall(r'isST|ISST', src))} "
          f"amount_field_refs={len(re.findall(r'amount', src))} amt_proxy_CxV={'Cf*np.nan_to_num(V)' in src}")

print("verdict: HOLD continues (fail-closed); isST gap 2026-12-09..2026-12-16 all rows missing, "
      "panel ends 2026-12-08, fin_bs pub<=2026-11-02, ann signal<=2026-12-01; paper 0/30")
print("formal_pass=0")
