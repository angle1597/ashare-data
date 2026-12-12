#!/usr/bin/env python3
"""820 数据落地复查四十五: 12-10/11完整日线落地判定, 未落地不空跑.
完整标准: daily_bs含该日, 或data-3y该日amount/isST/turnover非空各>=3000.
另核面板cache_full5_v2的days最大日期(816/819等W4项所用面板).
前提一致性(811-814报告 vs HELPER_TODO ✅行及816-819行前提)由PAT get-file人工转录核对, 见report.md, 本脚本不联网.
"""
import csv, gzip, os, re
from collections import Counter, defaultdict
DAILY_BS=os.environ.get("DAILY_BS", os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet"))
DATA3Y=os.environ.get("DATA3Y", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
PANEL=os.environ.get("PANEL", os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"))
print("820 recheck45 landing check")
print(f"DAILY_BS={DAILY_BS} exists={os.path.exists(DAILY_BS)} size={os.path.getsize(DAILY_BS) if os.path.exists(DAILY_BS) else 'NA'}")
# parquet footer: no pyarrow; scan tail 4MB for date strings (column statistics min/max)
dates=Counter()
if os.path.exists(DAILY_BS):
    with open(DAILY_BS,'rb') as f:
        f.seek(max(0,os.path.getsize(DAILY_BS)-4*1024*1024)); tail=f.read()
    for m in re.finditer(rb'20\d\d-\d\d-\d\d', tail):
        dates[m.group().decode()]+=1
    if dates:
        print(f"daily_bs footer dates min={min(dates)} max={max(dates)} distinct={len(dates)}")
        for d in sorted(dates)[-5:]: print(f"  footer {d} count={dates[d]}")
    else: print("daily_bs footer dates: none found (unverified)")
print(f"PANEL={PANEL} exists={os.path.exists(PANEL)} size={os.path.getsize(PANEL) if os.path.exists(PANEL) else 'NA'}")
panel_days=[]
if os.path.exists(PANEL):
    try:
        import numpy as np
        z=np.load(PANEL)
        panel_days=[str(x) for x in z["days"]]
        close=z["C"]
        print(f"panel shape_days={len(panel_days)} syms={len(z['syms'])} days_min={min(panel_days)} days_max={max(panel_days)}")
        for d in panel_days[-5:]:
            i=panel_days.index(d)
            print(f"  panel {d} close_non_nan={int(np.isfinite(close[i]).sum())}")
    except Exception as e:
        print(f"panel read failed (unverified): {e!r}")
print(f"DATA3Y={DATA3Y} exists={os.path.exists(DATA3Y)} size={os.path.getsize(DATA3Y) if os.path.exists(DATA3Y) else 'NA'}")
want={"2026-12-08","2026-12-09","2026-12-10","2026-12-11"}
stats=defaultdict(Counter)
if os.path.exists(DATA3Y):
    with gzip.open(DATA3Y,'rt',newline='') as f:
        r=csv.DictReader(f)
        print("data3y fields=" + ",".join(r.fieldnames or []))
        for row in r:
            d=row.get("date","")
            if d in want:
                s=stats[d]; s["rows"]+=1
                for k in ["open","close","volume","amount","prev_close","isST","turnover"]:
                    if (row.get(k) or "").strip()!="": s[k+"_nn"]+=1
    for d in sorted(want):
        s=stats[d]
        print(f"data3y {d} rows={s['rows']} open_nn={s['open_nn']} close_nn={s['close_nn']} volume_nn={s['volume_nn']} amount_nn={s['amount_nn']} prev_close_nn={s['prev_close_nn']} isST_nn={s['isST_nn']} turnover_nn={s['turnover_nn']}")
for d in ["2026-12-10","2026-12-11"]:
    s=stats[d]
    complete = (d in dates) or (s["amount_nn"]>=3000 and s["isST_nn"]>=3000 and s["turnover_nn"]>=3000)
    print(f"VERDICT {d} complete={complete} in_daily_bs_footer={d in dates} in_panel_days={d in panel_days} amount_nn={s['amount_nn']} isST_nn={s['isST_nn']} turnover_nn={s['turnover_nn']}")
both=all((d in dates) or (stats[d]["amount_nn"]>=3000 and stats[d]["isST_nn"]>=3000 and stats[d]["turnover_nn"]>=3000) for d in ["2026-12-10","2026-12-11"])
print(f"VERDICT both_complete={both} action={'rerun' if both else 'no_rerun_check_premises_only'}")
