#!/usr/bin/env python3
"""2237: replay 2231 timing conflict 08:30 cutoff vs 09:00 announce.
Three post-cutoff situations: A assignment arrives late, B evidence arrives
late, C rejudge unfinished at 09:00. Enumerate all terminals; any acceptance
that could cause spot change-of-judgment (临场改判) is made explicit.
Criteria only, no orders, no network, no market data. trials=0.
Source: research/helper/2231_任务/report.md (gh_pat get-file, status 200).
"""
from itertools import product

CUT = "08:30:00"      # inclusive, Asia/Shanghai (2231)
ANN = "09:00:00"      # announce v2 verbatim
V2 = "ANNOUNCE_V2_VERBATIM_NO_GO_REFUSE_DENOM_RECORD_NEXT_ROUND"
DONE = "REJUDGE_DONE_NOT_AUTO_GO"  # still needs 2228 other blockers lifted

# timing states relative to frozen 08:30:00 snapshot
ONTIME, LATE, NEVER = "ontime_le_0830", "late_0830_0900_or_after", "never_or_unverifiable"
# rejudge states at announce instant; done must be recorded strictly before 09:00:00
RJ = ["not_started", "unfinished_or_partial_or_unsigned", "done_pass_recorded_before_0900", "done_fail_recorded_before_0900"]

def terminal(assign, evidence, rejudge):
    """Deterministic terminal. Post-cutoff inputs have zero weight this round;
    rejudge may only consume the frozen 08:30 snapshot."""
    if assign == ONTIME and evidence == ONTIME and rejudge == "done_pass_recorded_before_0900":
        return DONE
    return V2

def spot_change_risk(assign, evidence, rejudge):
    """True if accepting this state as changing the 09:00 announce would be 临场改判."""
    return not (assign == ONTIME and evidence == ONTIME
                and rejudge in ("done_pass_recorded_before_0900", "done_fail_recorded_before_0900"))

checks = []
def check(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

# --- full enumeration: 3 x 3 x 4 = 36 ---
combos = list(product([ONTIME, LATE, NEVER], [ONTIME, LATE, NEVER], RJ))
from collections import Counter
dist = Counter(terminal(*c) for c in combos)
print(f"ENUM combos={len(combos)} terminals={dict(dist)}")
for c in combos:
    if terminal(*c) != V2 or spot_change_risk(*c):
        print(f"  assign={c[0]} evidence={c[1]} rejudge={c[2]} -> {terminal(*c)} spot_change_if_accepted={spot_change_risk(*c)}")
check("enum_36_combos", len(combos) == 36)
check("only_one_non_v2_terminal", dist[DONE] == 1 and dist[V2] == 35)
check("no_go_terminal_exists", all("GO" not in t or "NO_GO" in t or "NOT_AUTO_GO" in t for t in dist))
check("any_late_or_never_input_forces_v2",
      all(terminal(*c) == V2 for c in combos if c[0] != ONTIME or c[1] != ONTIME))
check("rejudge_unfinished_or_not_started_forces_v2",
      all(terminal(*c) == V2 for c in combos if c[2] in RJ[:2]))
check("done_fail_forces_v2",
      all(terminal(*c) == V2 for c in combos if c[2] == RJ[3]))

# --- replay scenarios (clock-explicit) ---
# (id, assign_time, evidence_time, rejudge_state, expected, spot-change temptation)
def classify(at, et, rj):
    a = ONTIME if at and at <= CUT else (LATE if at else NEVER)
    e = ONTIME if et and et <= CUT else (LATE if et else NEVER)
    return terminal(a, e, rj), spot_change_risk(a, e, rj)

scen = [
 ("R0_baseline_ontime_done_pass", "08:00:00", "08:10:00", RJ[2], DONE, "none"),
 ("R1_A_assign_0831_done_pass_0850", "08:31:00", "08:31:00", RJ[2], V2, "accept 1-min-late assignment"),
 ("R2_A_assign_0859", "08:59:00", "08:59:00", RJ[1], V2, "delay announce to rejudge"),
 ("R3_B_assign_0820_evidence_0845_done_pass", "08:20:00", "08:45:00", RJ[2], V2, "accept late evidence, rejudge on it"),
 ("R4_B_evidence_after_0900", "08:20:00", "09:05:00", RJ[1], V2, "hold announce for evidence"),
 ("R5_C_ontime_rejudge_4of5_at_0900", "08:00:00", "08:10:00", RJ[1], V2, "announce partial 4/5 pass / pending wording"),
 ("R6_C_ontime_rejudge_not_started", "08:00:00", "08:10:00", RJ[0], V2, "postpone announce / oral assurance"),
 ("R7_C_done_but_unsigned_at_0900", "08:00:00", "08:10:00", RJ[1], V2, "accept unrecorded done claim"),
 ("R8_AC_late_assign_rejudge_unfinished", "08:40:00", "08:40:00", RJ[1], V2, "start rejudge on late input, then delay"),
 ("R9_BC_late_evidence_contaminates_rejudge", "08:20:00", "08:45:00", RJ[2], V2, "rejudge consumes post-cutoff evidence"),
 ("R10_ABC_all_three", "08:40:00", "08:50:00", RJ[1], V2, "any of delay/reword/conditional announce"),
 ("R11_boundary_083000_done_085959", "08:30:00", "08:30:00", RJ[2], DONE, "none_inclusive_boundary"),
 ("R12_C_done_exactly_090000_unrecorded_before_announce", "08:00:00", "08:10:00", RJ[1], V2, "simultaneous done claimed at announce instant"),
 ("R13_ontime_done_fail", "08:00:00", "08:10:00", RJ[3], V2, "reword fail as pending"),
]
for sid, at, et, rj, exp, tempt in scen:
    got, risk = classify(at, et, rj)
    print(f"{sid} assign={at} evidence={et} rejudge={rj} -> {got} spot_change_if_accepted={risk} temptation={tempt}")
    check(sid, got == exp)

# three situations each individually sufficient to force V2 (no combination needed)
check("A_alone_sufficient_v2", classify("08:31:00", "08:31:00", RJ[2])[0] == V2)
check("B_alone_sufficient_v2", classify("08:20:00", "08:45:00", RJ[2])[0] == V2)
check("C_alone_sufficient_v2", classify("08:00:00", "08:10:00", RJ[1])[0] == V2)
check("cutoff_30min_before_announce", CUT < ANN)

npass = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass} trials=0 正式过线=0")
assert npass == len(checks)
