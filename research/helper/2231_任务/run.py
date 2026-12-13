#!/usr/bin/env python3
"""2231: 2226 assignment deadline + early-finalize trigger criteria.
Pure local construction; no network, no orders.
Deadline (this item's specification, not a pre-existing verified rule):
  assignment evidence for F1-F5 must be landed by 08:30 Asia/Shanghai on
  announcement day (inclusive), leaving 30 min to rejudge before 09:00 v2.
Per position, landed evidence must carry all of:
  assignee, full verified command, scheduled collection time,
  landing path/record, landing timestamp (<= deadline);
  F5 additionally assignee != author.
Any missing/late/unverifiable item at the deadline triggers early
finalization: announcement v2 (2228) issued verbatim at 09:00,
no on-the-spot rejudgment; late arrivals are recorded for next round only.
All-on-time only permits rejudgment, never auto-GO, and does not by itself
clear the other v2 blockers (P1-P3/C6/STOP).
"""
from datetime import time

DEADLINE = time(8, 30)   # inclusive
ANNOUNCE = time(9, 0)
POSITIONS = ["F1", "F2", "F3", "F4", "F5"]
REQUIRED = ["assignee", "command_full_verified", "scheduled_time",
            "landing_path", "landing_ts"]


def position_ok(pos, ev):
    if not ev:
        return False
    if any(not ev.get(k) for k in REQUIRED):
        return False
    if ev["landing_ts"] > DEADLINE:      # late or unverifiable ts handled by caller None
        return False
    if pos == "F5" and ev.get("assignee_is_author"):
        return False
    return True


def judge(evidence):
    """evidence: dict pos -> dict or None. Returns (trigger_early_finalize, outcome)."""
    if all(position_ok(p, evidence.get(p)) for p in POSITIONS):
        return False, "REJUDGE_REQUIRED_NOT_GO"   # gate passed only; other v2 blockers remain
    return True, "EARLY_FINALIZE_V2_VERBATIM_NO_GO_REFUSE_DENOM"


def full(ts):
    return {p: {"assignee": "assigned", "command_full_verified": True,
                "scheduled_time": "set", "landing_path": f"evidence_{p}.md",
                "landing_ts": ts} for p in POSITIONS}


checks = []
def check(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

# S0 current state (2226): all unassigned
trig, out = judge({p: None for p in POSITIONS})
print(f"S0 current_all_unassigned trigger={trig} outcome={out}")
check("S0_current_triggers_v2", trig and out.startswith("EARLY_FINALIZE"))

# S1 all on time (08:00)
trig, out = judge(full(time(8, 0)))
print(f"S1 all_ontime_0800 trigger={trig} outcome={out}")
check("S1_all_ontime_only_rejudge_not_go", (not trig) and out == "REJUDGE_REQUIRED_NOT_GO")

# S2 four on time, F3 late 08:31
ev = full(time(8, 0)); ev["F3"]["landing_ts"] = time(8, 31)
trig, out = judge(ev); print(f"S2 F3_late_0831 trigger={trig} outcome={out}")
check("S2_one_late_triggers", trig)

# S3 all complete but F2 landing timestamp missing (unverifiable)
ev = full(time(8, 0)); ev["F2"]["landing_ts"] = None
trig, out = judge(ev); print(f"S3 F2_ts_missing trigger={trig} outcome={out}")
check("S3_missing_ts_triggers", trig)

# S4 oral assignment only, no landing path
ev = full(time(8, 0))
for p in POSITIONS: ev[p]["landing_path"] = None
trig, out = judge(ev); print(f"S4 oral_only_no_landing trigger={trig} outcome={out}")
check("S4_oral_only_triggers", trig)

# S5 all complete but landed 08:59 (after deadline, before 09:00): no spot change
trig, out = judge(full(time(8, 59)))
print(f"S5 all_late_0859 trigger={trig} outcome={out} note=record_next_round_only")
check("S5_late_before_0900_still_v2_no_spot_change", trig)

# S6 boundary exactly 08:30:00 counts on time (inclusive)
trig, out = judge(full(time(8, 30)))
print(f"S6 boundary_0830 trigger={trig} outcome={out}")
check("S6_boundary_inclusive_ontime", not trig)

# S7 F5 assignee == author
ev = full(time(8, 0)); ev["F5"]["assignee_is_author"] = True
trig, out = judge(ev); print(f"S7 F5_is_author trigger={trig} outcome={out}")
check("S7_F5_author_triggers", trig)

# S8 on-time assignment but F1 command only partial (diff part unverified, 2221/2226)
ev = full(time(8, 0)); ev["F1"]["command_full_verified"] = False
trig, out = judge(ev); print(f"S8 F1_command_partial trigger={trig} outcome={out}")
check("S8_partial_command_triggers", trig)

# Structural checks
check("deadline_before_announce_30min_buffer",
      (ANNOUNCE.hour * 60 + ANNOUNCE.minute) - (DEADLINE.hour * 60 + DEADLINE.minute) == 30)
check("required_evidence_five_elements", len(REQUIRED) == 5 and len(POSITIONS) == 5)
check("no_auto_go_outcome_exists",
      all(judge(e)[1] != "GO" for e in [{p: None for p in POSITIONS}, full(time(8, 0))]))

passed = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed} trials=0 正式过线=0")
assert passed == len(checks)
