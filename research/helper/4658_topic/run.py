#!/usr/bin/env python3
"""4658: top20 four-hypothesis rolling entry-rate-difference calculator + synthetic self-test.
Real verdict needs 120 trading days (4654 freeze); below that INSUFFICIENT, no conclusion, no chasing."""
def entry_rate_diff(days,min_days=120):
    # days: list of (flagged_pool, flagged_in_top20, unflagged_pool, unflagged_in_top20)
    if len(days)<min_days: return ('INSUFFICIENT',len(days),None)
    fp=sum(d[0] for d in days); fi=sum(d[1] for d in days); up=sum(d[2] for d in days); ui=sum(d[3] for d in days)
    if fp==0 or up==0: return ('INSUFFICIENT_ZERO_POOL',len(days),None)
    return ('READY',len(days),round(fi/fp-ui/up,6))
syn120=[(100,10,900,10)]*120   # synthetic: flagged 10% vs unflagged 1.1111%
syn10=[(100,10,900,10)]*10
print("synthetic_120d=",entry_rate_diff(syn120))
print("synthetic_10d=",entry_rate_diff(syn10))
print("real_oos_days=0/120 verdict=none_yet same_day_consistency_is_not_validation=1 trial_count_this_run=0 formal_pass=0")
