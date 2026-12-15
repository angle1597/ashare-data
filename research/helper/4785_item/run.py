#!/usr/bin/env python3
"""4785 synthetic drill (续4780): extension new-row entry signal_date under union calendar.
Synthetic calendar fragment only; no file modified, no returns tested.
Frozen rules from 4780: post-market -> next union trading day; pre-market -> same day;
post-market on last union day -> signal=None HOLD. Union calendar = 1505 days (4780).
Assumption (unverified): pre/post cutoff uses 09:30 open; ei_time source semantics unverified."""
from datetime import date, time

# Synthetic union-calendar fragment (labelled synthetic, NOT the real 1505-day calendar):
# Fri 2026-12-11, Mon 2026-12-14, Tue 2026-12-15, Wed 2026-12-16 (fragment last day).
# Sat 2026-12-12 / Sun 2026-12-13 are weekend, skipped (not in fragment).
UNION_FRAGMENT = [date(2026, 12, 11), date(2026, 12, 14), date(2026, 12, 15), date(2026, 12, 16)]
OPEN = time(9, 30)  # assumed cutoff, unverified

def signal_date(disclose_d, disclose_t):
    """4780 frozen rule. Returns (signal_date or None, judgement)."""
    if disclose_d in UNION_FRAGMENT and disclose_t < OPEN:
        return disclose_d, "pre-market on union trading day -> same day"
    nxt = [d for d in UNION_FRAGMENT if d > disclose_d]
    if nxt:
        if disclose_d in UNION_FRAGMENT:
            return nxt[0], "post-market on union trading day -> next union trading day"
        return nxt[0], "non-trading-day (weekend) disclose -> next union trading day"
    return None, "post-market on last union day (no next day) -> signal=None HOLD"

cases = [
    ("case1_pre_market", date(2026, 12, 14), time(8, 0)),
    ("case2_post_market", date(2026, 12, 14), time(18, 0)),
    ("case3_weekend", date(2026, 12, 12), time(10, 0)),
    ("case4_last_day_post_boundary", date(2026, 12, 16), time(18, 0)),
]

print("[synthetic] union_fragment=" + ",".join(d.isoformat() for d in UNION_FRAGMENT)
      + " weekend_skipped=2026-12-12,2026-12-13 fragment_last=2026-12-16")
print("[frozen_4780] union_days=1505 pre_market->same_day post_market->next_union_day last_day_post->None_HOLD")
for name, d, t in cases:
    sig, why = signal_date(d, t)
    print(f"[{name}] disclose={d.isoformat()} {t.strftime('%H:%M')} -> signal_date={sig} | {why}")
print("[unverified] ei_time source semantics, pre/post cutoff (assumed 09:30 open), intraday disclose handling not drilled")
print("[verdict] synthetic drill only, files_modified=0 returns_tested=0 formal_pass=0 trial=0")
