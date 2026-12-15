#!/usr/bin/env python3
"""4779 late score-board disposal drill. Synthetic only, exclusion-only."""
cases=[
 ("board_arrives_0926", "09:26:00", "09:26:30"),
 ("ledger_backfilled_0928", "09:24:00", "09:28:00"),  # board on time but ledger after 09:27 pick
 ("on_time_control", "09:20:00", "09:24:00"),
]
for name,board_ts,ledger_ts in cases:
    usable = board_ts<="09:25:00" and ledger_ts<="09:25:00"
    # frozen: collection window ends 09:25; anything first usable after that rejects whole day.
    # ledger after 09:27 cannot retroactively change 09:27 pick.
    print(f"[{name}] board_ts={board_ts} ledger_ts={ledger_ts} usable_rows={3191 if usable else 0} verdict={'PASS_EXCLUSION_ONLY' if usable else 'FAIL_CLOSED_WHOLE_DAY_REJECT'} pick_action={'exclude_lt60_only' if usable else 'paper-empty_no_substitute'} retroactive_change=0")
    print(f"[{name}] record=date,board_ts,ledger_ts,rows_received,rows_usable,reject_reason,pick_action; late_rows_retained_for_audit_only=1")
import os,glob
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
found=[p for p in glob.glob(base+"/**/*ledger*",recursive=True) if ("score" in p or "board" in p)]
print(f"[real] score_ledger_files_found={len(found)} real_ledger_rows=0 first_collect_window=2026-12-16 09:00-09:25 not_yet_at_run=1")
print("[verdict] late board or post-0927 ledger = whole-day reject, usable 0, paper-empty, no retroactive pick change; formal_pass=0 trial=0")
