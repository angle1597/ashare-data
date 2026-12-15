#!/usr/bin/env python3
"""4652 Score-board ledger schema freeze + fail-closed validator self-test.
Synthetic rows only (labelled); no real collection before 2026-12-16 09:00-09:25 window.
Score is exclusion-only (<60 excluded), never a buy signal."""
from datetime import datetime
FIELDS = ["collect_time","board_date","code","score","is_lt60","stale_verdict","source"]
def validate(rows, today):
    errs=[]
    for i,r in enumerate(rows):
        if list(r.keys())!=FIELDS: errs.append(f"row{i}: field order/set mismatch"); continue
        try: ct=datetime.fromisoformat(r["collect_time"])
        except Exception: errs.append(f"row{i}: bad collect_time"); continue
        if r["board_date"]!=today: errs.append(f"row{i}: stale board_date {r['board_date']} != {today} -> reject whole day")
        if not (9*60 <= ct.hour*60+ct.minute <= 9*60+25): errs.append(f"row{i}: collect_time outside 09:00-09:25")
        if not (isinstance(r["code"],str) and len(r["code"])==6 and r["code"].isdigit()): errs.append(f"row{i}: bad code")
        if not isinstance(r["score"],(int,float)): errs.append(f"row{i}: score not numeric")
        elif r["is_lt60"] != (r["score"]<60): errs.append(f"row{i}: is_lt60 inconsistent with score")
        if r["stale_verdict"] not in ("fresh","stale_rejected"): errs.append(f"row{i}: bad stale_verdict")
    return errs
today="2026-12-16"
empty=[]
print("schema_fields=",FIELDS)
print("empty_ledger_rows=0 errors=",validate(empty,today),"-> fail-closed 0 rows is valid state, no picks from it")
synthetic_ok=[{"collect_time":"2026-12-16T09:05:00+08:00","board_date":today,"code":"000001","score":59.9,"is_lt60":True,"stale_verdict":"fresh","source":"SYNTHETIC"}]
print("synthetic_fresh_lt60 errors=",validate(synthetic_ok,today))
synthetic_stale=[dict(synthetic_ok[0],board_date="2026-12-15")]
print("synthetic_stale errors=",validate(synthetic_stale,today))
synthetic_badflag=[dict(synthetic_ok[0],score=80,is_lt60=True)]
print("synthetic_bad_is_lt60 errors=",validate(synthetic_badflag,today))
synthetic_late=[dict(synthetic_ok[0],collect_time="2026-12-16T09:40:00+08:00")]
print("synthetic_late_collect errors=",validate(synthetic_late,today))
print("rule=stale board_date rejects whole day; score<60 exclusion only, never buy signal; missing board -> 0 rows")
print("trial_count_this_run=0 formal_pass=0 real_rows_collected=0 (window not open at run time)")
