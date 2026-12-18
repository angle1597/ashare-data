#!/usr/bin/env python3
"""6552: freeze scoreboard missing-edition decision clock. No collection."""
def decide(state, hhmm, retry_count, max_retries=2, cutoff="15:00"):
    if state=="ON_FILE": return "no_missing_row_onfile"
    if hhmm < cutoff and retry_count < max_retries and state=="COLLECT_FAILED": return "pending"
    if hhmm < cutoff and state=="NOT_ATTEMPTED": return "pending"
    if hhmm >= cutoff: return "write_missing_row"
    return "write_missing_row"  # retry exhausted
cases=[("NOT_ATTEMPTED","09:30",0),("NOT_ATTEMPTED","15:01",0),("COLLECT_FAILED","10:30",0),
       ("COLLECT_FAILED","13:30",2),("COLLECT_FAILED","15:01",1),("ON_FILE","09:05",0)]
for s,t,r in cases: print(s,t,f"retry={r}/2","->",decide(s,t,r))
print("cutoff=15:00 Asia/Shanghai retry_times=10:30,13:30 max_retries=2")
print("formal_pass=0")
