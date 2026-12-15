#!/usr/bin/env python3
"""4662: score-board collector anomaly injection (synthetic only).
Empty board / out-of-range score / missing code all rejected; real collection stays 4647 09:00-09:25; score exclusion-only."""
def collect(board_date,today,collect_hhmm,rows):
    if board_date!=today: return ('REJECT_STALE_WHOLE_DAY',[])
    if not ('09:00'<=collect_hhmm<='09:25'): return ('REJECT_OUTSIDE_WINDOW',[])
    if not rows: return ('REJECT_EMPTY_BOARD',[])
    seen=set()
    for code,score in rows:
        if not code or code in seen or score is None or not (0<=score<=100): return ('REJECT_BAD_ROW',[])
        seen.add(code)
    return ('OK',[(c,s,s<60) for c,s in rows])
cases={'synthetic_empty':[],'synthetic_score_over_100':[('600001',100.1)],'synthetic_score_negative':[('600001',-1)],'synthetic_missing_code':[('',72.5)],'synthetic_missing_score':[('600001',None)],'synthetic_good':[('600001',72.5),('000002',58.0)]}
for name,rows in cases.items():
    st,led=collect('2026-12-16','2026-12-16','09:10',rows)
    print(name,st,"rows=",len(led),"excluded_lt60=",[c for c,s,x in led if x])
    assert (st=='OK')==(name=='synthetic_good')
print("real_rows_collected=0 real_window=09:00-09:25_item4647 score_use=exclusion_only trial_count_this_run=0 formal_pass=0")
