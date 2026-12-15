#!/usr/bin/env python3
"""4592: 评分板<60台账12-16首采窗判定(续4587)。窗2026-12-16 09:00-09:25 Asia/Shanghai;未到fail-closed 0行,不采过期版。"""
from datetime import datetime, timezone, timedelta
now=datetime.now(timezone(timedelta(hours=8)))
start=datetime(2026,12,16,9,0,tzinfo=timezone(timedelta(hours=8)))
end=datetime(2026,12,16,9,25,tzinfo=timezone(timedelta(hours=8)))
print(f"now_cst={now:%Y-%m-%d %H:%M:%S} window=2026-12-16 09:00-09:25 CST")
state="TARGET_WINDOW_NOT_YET_OPEN" if now<start else ("OPEN" if now<=end else "WINDOW_PASSED")
print(f"state={state} collected_rows=0 collect_days=0 score_use=exclusion_only formal_pass=0")
