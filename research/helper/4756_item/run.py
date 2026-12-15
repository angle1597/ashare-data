#!/usr/bin/env python3
"""4756 Score-board <60 exclusion ledger: post-first-collection acceptance
criteria preregistration (frozen 2026-12-16 ~04:05 CST, BEFORE the
09:00-09:25 first collection; criteria must not be changed after
collection to rescue a failed day).

Extends 4652 schema (7 fields). Score is exclusion-only (<60 excluded),
never a buy signal (>=65 as buy signal already falsified). All rows here
are SYNTHETIC self-test cases; real ledger rows = 0 (not yet collected).
"""
from datetime import datetime

FIELDS = ["collect_time", "board_date", "code", "score", "is_lt60",
          "stale_verdict", "source"]
CRITICAL = ["collect_time", "board_date", "code", "score", "is_lt60",
            "stale_verdict"]          # must be 100% complete & valid
OVERALL_MIN = 0.99                    # overall cell completeness threshold
SOURCE_MIN = 0.95                     # non-critical field threshold
WINDOW = (9 * 60, 9 * 60 + 25)        # collect window 09:00-09:25 CST


def cell_ok(field, v):
    if v is None or v == "":
        return False
    if field == "code":
        return isinstance(v, str) and len(v) == 6 and v.isdigit()
    if field == "score":
        return isinstance(v, (int, float)) and not isinstance(v, bool) \
            and 0 <= v <= 100
    if field == "is_lt60":
        return isinstance(v, bool)
    if field == "stale_verdict":
        return v in ("fresh", "stale_rejected")
    return True


def completeness(rows):
    """overall = valid cells / (rows*7); per-field = valid / rows.
    0 rows -> completeness undefined (None), never reported as 100%."""
    if not rows:
        return None, {}
    per = {f: sum(cell_ok(f, r.get(f)) for r in rows) / len(rows)
           for f in FIELDS}
    overall = sum(per.values()) / len(FIELDS)
    return overall, per


def accept(rows, today):
    """Return (verdict, reasons). verdict in
    {ACCEPT, REJECT_WHOLE_DAY, ZERO_ROW_FAIL_CLOSED}.
    Any validation error rejects the whole day: usable rows = 0,
    exclusion gate inactive (not 'passed'), no pick may cite the board."""
    if not rows:
        return "ZERO_ROW_FAIL_CLOSED", ["rows=0"]
    reasons = []
    overall, per = completeness(rows)
    for f in CRITICAL:
        if per[f] < 1.0:
            reasons.append(f"critical field {f} completeness {per[f]:.4f} < 1.0")
    if per["source"] < SOURCE_MIN:
        reasons.append(f"source completeness {per['source']:.4f} < {SOURCE_MIN}")
    if overall < OVERALL_MIN:
        reasons.append(f"overall completeness {overall:.4f} < {OVERALL_MIN}")
    codes = [r.get("code") for r in rows]
    if len(set(codes)) != len(codes):
        reasons.append("duplicate code in ledger")
    for i, r in enumerate(rows):
        if set(r.keys()) != set(FIELDS):
            reasons.append(f"row{i}: field set mismatch")
            continue
        try:
            ct = datetime.fromisoformat(r["collect_time"])
        except Exception:
            reasons.append(f"row{i}: bad collect_time")
            continue
        if r["board_date"] != today or ct.date().isoformat() != today:
            reasons.append(f"row{i}: stale board_date {r['board_date']} != {today}")
        if not (WINDOW[0] <= ct.hour * 60 + ct.minute <= WINDOW[1]):
            reasons.append(f"row{i}: collect_time outside 09:00-09:25")
        if r["stale_verdict"] != "fresh":
            reasons.append(f"row{i}: stale_verdict={r['stale_verdict']}")
        if cell_ok("score", r["score"]) and r["is_lt60"] != (r["score"] < 60):
            reasons.append(f"row{i}: is_lt60 inconsistent with score")
    return ("REJECT_WHOLE_DAY" if reasons else "ACCEPT"), reasons


def gate(rows, verdict, code):
    """<60 exclusion gate for one candidate code. Only on ACCEPT day.
    listed & <60 -> EXCLUDE; listed & >=60 -> PASS_GATE (not a buy signal);
    unlisted -> UNKNOWN (never described as passed; board coverage
    unverified); non-ACCEPT day -> GATE_INACTIVE_FAIL_CLOSED."""
    if verdict != "ACCEPT":
        return "GATE_INACTIVE_FAIL_CLOSED"
    for r in rows:
        if r["code"] == code:
            return "EXCLUDE_LT60" if r["is_lt60"] else "PASS_GATE_NOT_BUY_SIGNAL"
    return "UNKNOWN_NOT_LISTED"


def zero_row_record(date, reason_code):
    """Frozen 0-row record format. reason_code in {window_not_open,
    board_unavailable, stale_rejected, validation_failed}.
    0 rows must never be read as 'no stock scored <60'."""
    return {"date": date, "rows": 0, "reason_code": reason_code,
            "gate_status": "inactive_fail_closed", "picks_from_board": 0}


TODAY = "2026-12-16"
base = {"collect_time": "2026-12-16T09:05:00+08:00", "board_date": TODAY,
        "code": "000001", "score": 59.9, "is_lt60": True,
        "stale_verdict": "fresh", "source": "SYNTHETIC"}

# Case 1: normal synthetic ledger (3 rows: <60, =60, >60)
normal = [base,
          dict(base, code="600000", score=60.0, is_lt60=False),
          dict(base, code="000002", score=88.0, is_lt60=False)]
v, why = accept(normal, TODAY)
ov, per = completeness(normal)
print(f"case1_normal_synthetic rows={len(normal)} verdict={v} reasons={why}")
print(f"case1 completeness overall={ov:.4f} per_field=" +
      ",".join(f"{f}={per[f]:.4f}" for f in FIELDS))
print(f"case1 gate 000001(<60)={gate(normal, v, '000001')} "
      f"600000(=60)={gate(normal, v, '600000')} "
      f"999999(unlisted)={gate(normal, v, '999999')}")

# Case 2: stale board (yesterday's board_date) -> whole day rejected
stale = [dict(r, board_date="2026-12-15") for r in normal]
v, why = accept(stale, TODAY)
print(f"case2_stale_synthetic rows={len(stale)} verdict={v} reasons={why}")
print(f"case2 gate 000001={gate(stale, v, '000001')} usable_rows=0")

# Case 3: zero rows -> fail-closed record, completeness undefined
v, why = accept([], TODAY)
ov, per = completeness([])
print(f"case3_zero_row verdict={v} reasons={why} completeness={ov}")
print(f"case3 record={zero_row_record(TODAY, 'window_not_open')}")

# Case 4: field missing (one score=None, one source="") -> critical <100%
missing = [dict(base), dict(base, code="600000", score=None, is_lt60=False),
           dict(base, code="000002", score=88.0, is_lt60=False, source="")]
v, why = accept(missing, TODAY)
ov, per = completeness(missing)
print(f"case4_field_missing_synthetic rows={len(missing)} verdict={v} reasons={why}")
print(f"case4 completeness overall={ov:.4f} score={per['score']:.4f} "
      f"source={per['source']:.4f}")

print("rule=score<60 exclusion only, never buy signal; stale/missing/0-row "
      "-> gate inactive fail-closed, never 'passed'")
print("real_ledger_rows=0 (first collection window 2026-12-16 09:00-09:25 "
      "not yet open at freeze time; unverified)")
print("trial_count_this_run=0 formal_pass=0")
