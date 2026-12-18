#!/usr/bin/env python3
"""6698 16:30后日线/isST缺口实查: 只读本地日线, 数最新日与2026-12-09~17缺口. 不跑收益."""
import csv, gzip, os, collections, hashlib
from datetime import datetime, timezone, timedelta
HERE=os.path.dirname(os.path.abspath(__file__))
PATH=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
now=datetime.now(timezone(timedelta(hours=8)))
lines=[f"now_shanghai={now:%Y-%m-%d %H:%M:%S} gate=2026-12-18 16:30 gate_reached={now>=datetime(2026,12,18,16,30,tzinfo=timezone(timedelta(hours=8)))}",
f"data={os.path.basename(PATH)} exists={os.path.exists(PATH)}"]
if os.path.exists(PATH):
    st=os.stat(PATH); lines.append(f"file_size={st.st_size} mtime_shanghai={datetime.fromtimestamp(st.st_mtime,timezone(timedelta(hours=8))):%Y-%m-%d %H:%M:%S}")
    per=collections.defaultdict(lambda:[0,0,0,0])  # rows,isST,amount,turnover nonempty
    total=0
    with gzip.open(PATH,"rt",encoding="utf-8",newline="") as f:
        r=csv.DictReader(f)
        for row in r:
            total+=1; d=row["date"]; a=per[d]; a[0]+=1
            if row.get("isST","").strip()!="": a[1]+=1
            if row.get("amount","").strip()!="": a[2]+=1
            if row.get("turnover","").strip()!="": a[3]+=1
    dates=sorted(per); gap=[d for d in dates if "2026-12-09"<=d<="2026-12-17"]
    gap_rows=sum(per[d][0] for d in gap); gap_empty=sum(per[d][0]-per[d][1] for d in gap)
    complete=[d for d in dates if per[d][1]==per[d][0]]
    lines += [f"total_rows={total} date_min={dates[0]} date_max={dates[-1]} trading_days={len(dates)}",
    f"has_2026-12-18={'2026-12-18' in per} rows_2026-12-18={per.get('2026-12-18',[0])[0]}",
    f"isST_complete_days={len(complete)}/{len(dates)} last_complete_day={complete[-1] if complete else 'none'}",
    f"gap_2026-12-09_17_days={len(gap)} gap_rows={gap_rows} gap_isST_empty={gap_empty} baseline_gap_empty=22336 gap_changed={gap_empty!=22336}"]
    for d in gap: lines.append(f"gap_day {d} rows={per[d][0]} isST_nonempty={per[d][1]} amount_nonempty={per[d][2]} turnover_nonempty={per[d][3]}")
    verdict="gap_unchanged_hold" if gap_empty==22336 and dates[-1]=="2026-12-17" else "changed_recheck_needed"
    lines.append(f"verdict={verdict} unlock_62_548_632={gap_empty==0}")
lines.append("note=count_only no_new_source_no_repeat_acceptance returns_not_run")
lines.append("formal_pass=0")
out="\n".join(lines)+"\n"; open(os.path.join(HERE,"output.txt"),"w").write(out); print(out,end="")
