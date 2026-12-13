#!/usr/bin/env python3
"""2155 enum alignment audit: 2129 generator actual values vs 2150 frozen enums.
Dry-run only: no generator change, no network, no orders. Actual values extracted
2026-12-14 via PAT from research/helper/2129_任务/run.py (code is source of truth);
2150 spec from research/helper/2150_任务/report.md."""
import re
from collections import Counter
from datetime import date

# ---- 2150 frozen spec (report.md enum table + field table, verbatim values) ----
SPEC = {
 "leg": {"62","W4","PANIC"},
 "data_status": {"CONSTRUCTED_DRYRUN","PENDING","VERIFIED","UNVERIFIED"},  # R both row kinds
 "prev_state": {"CONTINUE","REDUCE","STOP","RECOVER"},
 "state": {"CONTINUE","REDUCE","STOP","RECOVER","PENDING"},
 "verdict": {"FALSE_STOP","AVOIDED_LOSS","CENSORED"},  # or None
 "action": {"RECORD_ONLY"}, "row_kind": {"MONTH_CHECK","TRADE_EXIT"},
}
SPEC_REQUIRED_NONNONE = {"leg","data_status","prev_state","state","row_kind","notes"}  # month rows
# check_date/ind_through: C = PENDING may be None, else required valid YYYY-MM-DD

# ---- 2129 generator actuals (run.py line refs) ----
ACTUAL = {
 # L13 LEGS=["62","W4","PANIC"]; HIST leg values same set
 "leg": {"62","W4","PANIC"},
 # make_row L36-46: dict.fromkeys(FIELDS) then update() never sets data_status;
 # EXEC_FIELDS L22 lists it as month-end exec field -> always None in dry-run
 "data_status": {None},
 # next_state L24-30 + BASE_W L15 + HIST prev/state columns
 "prev_state": {"CONTINUE","HALVE","STOP","RECOVER"},
 "state": {"CONTINUE","HALVE","STOP","RECOVER","PENDING"},
 # episode_accounting L77 verdict; make_row leaves row verdict None until month-end
 "verdict": {"MISSED_GAIN","AVOIDED_LOSS",None},
}
EPISODE_LABELS = {"MISSED","AVOIDED"}          # EPISODES L258-264 embedded labels
EPISODE_CENSORED = {0,1}                        # separate flag; co-occurs: ("W4",..,"AVOIDED",1),("PANIC",..,"AVOIDED",1)
CENSORED_COOCUR = [("W4","AVOIDED",1),("PANIC","AVOIDED",1)]
# make_row call sites: landing L310 check_date="UNVERIFIED"; template L315 check_date=ind_through="UNVERIFIED"
DATE_ACTUAL = {"check_date": {"<valid YYYY-MM-DD hist>","UNVERIFIED"},
               "ind_through": {"<valid YYYY-MM-DD hist/landing>","UNVERIFIED"}}
EPISODE_ID_ACTUAL = {None}   # never assigned in run.py; type not evidenced
NOTES_ACTUAL = {"hist_dryrun_not_shadow_sample","landing_recorded_not_counted_2124",
                "first_counted_shadow_month_indicators_pending"}
HALVE_ROWS = 3+11+13  # 2129 report month counts 62/W4/PANIC HALVE (CONT/HALVE/STOP/RECOVER per leg)
HIST_ROWS = 174

checks=[]
def chk(name,cond,detail=""):
    checks.append(cond); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

print("ALIGN2155 field | generator_actual | spec2150 | verdict")
rows=[]
for f in ["leg","data_status","prev_state","state","verdict"]:
    act, spec = ACTUAL[f], SPEC[f]
    act_nonnone = {v for v in act if v is not None}
    outside = act_nonnone - spec
    dead = spec - act_nonnone
    none_conflict = (None in act) and (f in SPEC_REQUIRED_NONNONE)
    verdict = "ALIGNED" if not outside and not none_conflict else "MISMATCH"
    rows.append((f,outside,dead,none_conflict))
    print(f"ALIGN2155 {f} actual={sorted(str(v) for v in act)} spec={sorted(spec)} "
          f"outside_spec={sorted(outside) or '-'} dead_spec_values={sorted(dead) or '-'} "
          f"none_vs_required={none_conflict} -> {verdict}")

# date placeholder vs 2150 C-rule (valid date or, PENDING only, None)
def spec_date_ok(v, pending):
    if v is None: return pending
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v): return False
    try: date.fromisoformat(v); return True
    except ValueError: return False
print(f"ALIGN2155 check_date actual_incl_UNVERIFIED spec=C(valid date; PENDING may None) "
      f"UNVERIFIED_ok_nonpending={spec_date_ok('UNVERIFIED',False)} UNVERIFIED_ok_pending={spec_date_ok('UNVERIFIED',True)} -> MISMATCH")
print(f"ALIGN2155 ind_through same -> MISMATCH (2027-01 template)")
print(f"ALIGN2155 episode_id actual={{None}} spec=str|None -> UNVERIFIED_TYPE (no assignment in generator)")
print(f"ALIGN2155 notes actual={sorted(NOTES_ACTUAL)} spec=str required -> ALIGNED")
print(f"ALIGN2155 episode_labels={sorted(EPISODE_LABELS)} censored_flag={sorted(EPISODE_CENSORED)} cooccur={CENSORED_COOCUR} "
      f"-> CENSORED is orthogonal flag, not a verdict value")
print(f"IMPACT2155 HALVE month rows={HALVE_ROWS}/{HIST_ROWS} would BAD_ENUM under 2150; "
      f"data_status=None on all {HIST_ROWS} hist +3 landing +3 template rows vs 2150 R")

# ---- dry-run negative tests: mini 2150-enum validator fed generator actuals/mutations ----
def spec_enum_ok(field, v):
    if v is None: return field not in SPEC_REQUIRED_NONNONE
    return v in SPEC[field]
neg = [
 ("leg_PANIC_accepted",        spec_enum_ok("leg","PANIC"), True),
 ("leg_62_W4_accepted",        spec_enum_ok("leg","62") and spec_enum_ok("leg","W4"), True),
 ("state_HALVE_rejected",      spec_enum_ok("state","HALVE"), False),
 ("prev_HALVE_rejected",       spec_enum_ok("prev_state","HALVE"), False),
 ("state_REDUCE_accepted_dead",spec_enum_ok("state","REDUCE"), True),   # spec accepts, generator never emits
 ("verdict_MISSED_GAIN_rejected", spec_enum_ok("verdict","MISSED_GAIN"), False),
 ("verdict_AVOIDED_LOSS_accepted",spec_enum_ok("verdict","AVOIDED_LOSS"), True),
 ("verdict_FALSE_STOP_accepted_dead",spec_enum_ok("verdict","FALSE_STOP"), True),
 ("verdict_CENSORED_accepted_dead",  spec_enum_ok("verdict","CENSORED"), True),
 ("verdict_None_accepted",     spec_enum_ok("verdict",None), True),
 ("data_status_None_rejected", spec_enum_ok("data_status",None), False),
 ("data_status_CONSTRUCTED_accepted_dead", spec_enum_ok("data_status","CONSTRUCTED_DRYRUN"), True),
 ("data_status_VERIFIED_accepted_dead",    spec_enum_ok("data_status","VERIFIED"), True),
 ("check_date_UNVERIFIED_rejected", spec_date_ok("UNVERIFIED",False), False),
 ("check_date_None_pending_accepted", spec_date_ok(None,True), True),
 ("check_date_None_nonpending_rejected", spec_date_ok(None,False), False),
 ("leg_lowercase_panic_rejected", spec_enum_ok("leg","panic"), False),
 ("episode_label_MISSED_rejected_as_verdict", spec_enum_ok("verdict","MISSED"), False),
]
for name, got, want in neg:
    print(f"NEG2155 {name} validator={'accept' if got else 'reject'} expected={'accept' if want else 'reject'}")
    chk(name, got==want)

chk("leg_aligned", ACTUAL["leg"]==SPEC["leg"])
chk("state_mismatch_is_HALVE_vs_REDUCE", ACTUAL["state"]-SPEC["state"]=={"HALVE"} and SPEC["state"]-ACTUAL["state"]=={"REDUCE"})
chk("verdict_mismatch_MISSED_GAIN", "MISSED_GAIN" in ACTUAL["verdict"]-SPEC["verdict"])
chk("data_status_all_none", ACTUAL["data_status"]=={None})
chk("censored_orthogonal", len(CENSORED_COOCUR)==2 and all(v=="AVOIDED" and c==1 for _,v,c in CENSORED_COOCUR))
print(f"SUM2155 mismatches=state/prev(HALVE vs REDUCE),verdict(MISSED_GAIN vs FALSE_STOP/CENSORED),"
      f"data_status(None vs R+4 dead values),date_placeholder(UNVERIFIED); aligned=leg,notes,verdict_None,AVOIDED_LOSS; "
      f"unverified=episode_id_type,row_kind/action(no 2129 counterpart) checks {sum(checks)}/{len(checks)} no_generator_change no_pass_claim")
assert all(checks)
