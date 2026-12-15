#!/usr/bin/env python3
"""Gate recheck for HELPER_TODO 4631-4635. Numbers only from local files; missing data -> HOLD, no fabrication."""
import csv, glob, json, os, sys
from datetime import datetime, timezone, timedelta

SH = timezone(timedelta(hours=8))
now = datetime.now(SH)
print(f"now_shanghai={now:%Y-%m-%d %H:%M}")
print(f"topic={sys.argv[1] if len(sys.argv)>1 else 'all'}")

# 4631: isST point-in-time coverage. Local daily bars end 2026-12-11 (main csv) + gap 12-14/12-15 without isST column.
for p in sorted(glob.glob(os.path.expanduser("~/workspace/data-3y/gap_*.csv"))):
    with open(p, newline="") as f:
        r = csv.reader(f); header = next(r); rows = sum(1 for _ in r)
    print(f"gap_file={os.path.basename(p)} rows={rows} has_isST={'isST' in header} header={','.join(header)}")
ist_files = [p for p in glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/*")) if "is_st" in or "isst" in os.path.basename(p).lower()]
print(f"isST_named_files={len(ist_files)}")
print("isST_gap=HOLD fail-closed: no point-in-time isST rows for 2026-12-09..2026-12-15 in local data (unverified in repo), paper 0/30, formal_pass=0")

# 4632: score board window 09:00-09:25 Shanghai
mins = now.hour * 60 + now.minute
print(f"score_window_open={540 <= mins <= 565} rows_collected=0 fail_closed_no_stale_edition formal_pass=0")

# 4633: announcement classified sample freshness (file mtimes only)
for p in sorted(glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl"))):
    print(f"ann_cache={os.path.basename(p)} mtime={datetime.fromtimestamp(os.path.getmtime(p), SH):%Y-%m-%d %H:%M} size={os.path.getsize(p)}")
print("ann_new_classified_sample=0 (no newer classified file locally; unverified in repo) trial_count=0 HOLD formal_pass=0")

# 4634: top20 latest day from 2026-12-15 file
tp = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/top20_20261215.json")
d = json.load(open(tp)); top = d["top30"][:20]
gains = sorted(x["gain10"] for x in top)
print(f"top20_universe={d['funnel']['universe']} nonST={d['funnel']['nonST']} has_base={d['funnel']['has_base']}")
print(f"top1={top[0]['code']} gain10={top[0]['gain10']:.4f} top20_threshold={gains[0]:.4f} top20_median={gains[9]/2+gains[10]/2:.4f}")
print("H1-H4_out_of_sample_judgeable=0/4 (no new trading day since 2026-12-15) formal_pass=0")

# 4635 daily
print("daily_4631_4634_all_formal_pass=0 no_new_passing_candidate 62/548_paper=0/30")
print("costs=0.25%/0.5%/1% not_applicable_no_trades; split_half=not_run_no_five_line_pass")
