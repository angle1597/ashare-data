#!/usr/bin/env python3
"""825 data-landing recheck46: 12-10/11 complete daily bars landed?
If not, spot-check 821-824 premises only, no empty rerun. Paper only."""
import os, gzip, csv
import numpy as np
from collections import defaultdict

print("825 recheck46 landing check")
panel = os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
d = np.load(panel); days = [str(x)[:10] for x in d["days"]]
print(f"PANEL exists={os.path.exists(panel)} size={os.path.getsize(panel)} days={len(days)} {days[0]}..{days[-1]}")
print(f"panel has 2026-12-10={'2026-12-10' in days} 2026-12-11={'2026-12-11' in days}")

bs = os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet")
print(f"DAILY_BS exists={os.path.exists(bs)} size={os.path.getsize(bs) if os.path.exists(bs) else 0}")
try:
    import pyarrow.parquet as pq
    md = pq.ParquetFile(bs).metadata
    print(f"daily_bs rows={md.num_rows} (footer date max check via 820 method: see report, unverified here if no stats)")
except Exception as e:
    print(f"daily_bs footer read failed: {e} 未核实")

data3y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print(f"DATA3Y exists={os.path.exists(data3y)} size={os.path.getsize(data3y) if os.path.exists(data3y) else 0}")
stats = defaultdict(lambda: [0,0,0,0])  # rows, amount_nn, isST_nn, turnover_nn
with gzip.open(data3y, "rt") as f:
    r = csv.DictReader(f)
    print("data3y fields=" + ",".join(r.fieldnames))
    for row in r:
        if row["date"] in ("2026-12-09","2026-12-10","2026-12-11"):
            s = stats[row["date"]]; s[0]+=1
            s[1]+= bool(row["amount"]); s[2]+= bool(row["isST"]); s[3]+= bool(row["turnover"])
for dt in sorted(stats):
    s=stats[dt]; print(f"data3y {dt} rows={s[0]} amount_nn={s[1]} isST_nn={s[2]} turnover_nn={s[3]}")
complete = all(stats[dt][1]>0 and stats[dt][2]>0 for dt in ("2026-12-10","2026-12-11")) and "2026-12-11" in days
print(f"VERDICT both_complete={complete} action={'rerun' if complete else 'no_rerun_check_premises_only'}")

# premises spot-check in sibling helper dirs (stage locally, research/helper in repo)
here = os.path.dirname(os.path.abspath(__file__))
checks = [
 ("821_w4_upper_aug", ["0.658", "-0.0646"]),
 ("822_cold_first_readback", ["selftest_pass=5/5"]),
 ("823_t2_hedge_residual", ["residual_share=0.0739", "hedge_multiple=13.53"]),
 ("824_w4_bigk_day", ["pool_mean=-0.0967", "days_kge8=5"]),
]
ok=0; tot=0
for name, needles in checks:
    p = os.path.join(here, "..", name, "output.txt")
    txt = open(p).read() if os.path.exists(p) else ""
    for nd in needles:
        tot+=1; hit = nd in txt; ok+=hit
        print(f"PREMISE {name} needle={nd} found={hit}")
print(f"PREMISES {ok}/{tot} consistent")
print("DONE825 descriptive recheck only, no candidate, no rerun if data not landed")
