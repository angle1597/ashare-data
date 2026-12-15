#!/usr/bin/env python3
"""4657: score-board collector dry-run on synthetic boards only.
Real collection stays 4647 at 09:00-09:25; score<60 is exclusion-only, never a buy signal."""
def collect(board_date,today,collect_hhmm,rows):
    if board_date!=today: return ('REJECT_STALE_WHOLE_DAY',[])
    if not ('09:00'<=collect_hhmm<='09:25'): return ('REJECT_OUTSIDE_WINDOW',[])
    seen=set()
    for code,score in rows:
        if code in seen or score is None or not (0<=score<=100): return ('REJECT_BAD_ROW',[])
        seen.add(code)
    ledger=[(c,s,s<60) for c,s in rows]
    return ('OK',ledger)
syn=[('600001',72.5),('000002',58.0),('600003',60.0)]
for name,args in {'synthetic_fresh':('2026-12-16','2026-12-16','09:10',syn),
 'synthetic_stale':('2026-12-15','2026-12-16','09:10',syn),
 'synthetic_late':('2026-12-16','2026-12-16','09:26',syn),
 'synthetic_duplicate':('2026-12-16','2026-12-16','09:10',syn+[('600001',61.0)])}.items():
    st,led=collect(*args); print(name,st,"rows=",len(led),"excluded_lt60=",[c for c,s,x in led if x])
print("real_rows_collected=0 real_window=09:00-09:25_item4647 score_use=exclusion_only trial_count_this_run=0 formal_pass=0")
