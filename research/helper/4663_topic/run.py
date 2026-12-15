#!/usr/bin/env python3
"""4663: top20 calculator boundary tests (synthetic only).
All-flagged / zero-flagged / missing-day -> INSUFFICIENT, no conclusion; real verdict needs 120 trading days."""
def entry_rate_diff(days,min_days=120):
    if any(d is None for d in days): return ('INSUFFICIENT_MISSING_DAY',len(days),None)
    if len(days)<min_days: return ('INSUFFICIENT',len(days),None)
    fp=sum(d[0] for d in days); fi=sum(d[1] for d in days); up=sum(d[2] for d in days); ui=sum(d[3] for d in days)
    if fp==0 or up==0: return ('INSUFFICIENT_ZERO_POOL',len(days),None)
    return ('READY',len(days),round(fi/fp-ui/up,6))
cases={'synthetic_all_flagged_120d':[(1000,20,0,0)]*120,'synthetic_zero_flagged_120d':[(0,0,1000,20)]*120,'synthetic_missing_day_120d':[(100,10,900,10)]*119+[None],'synthetic_short_119d':[(100,10,900,10)]*119}
for name,days in cases.items():
    r=entry_rate_diff(days); print(name,"=",r); assert r[0].startswith('INSUFFICIENT') and r[2] is None
print("real_oos_days=0/120 verdict=none_yet no_chasing=1 trial_count_this_run=0 formal_pass=0")
