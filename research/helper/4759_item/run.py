#!/usr/bin/env python3
"""4759 Score-board <60 exclusion gate x 09:27 pick-flow integration drill
(extends 4756 frozen acceptance criteria).

ALL candidates and ledgers below are SYNTHETIC. No real board was opened,
no real pick is made. Score is exclusion-only (<60 excluded on ACCEPT day),
never a buy signal and never a ranking key (>=65 buy signal falsified).
On stale / 0-row / field-missing days the whole gate is inactive
fail-closed: flow falls back to hard-filters-only with an explicit
score_gate_unavailable notice; no candidate may be described as having
passed the score gate, and picks_from_board=0.
Acceptance logic copied from 4756 run.py (7 fields, critical completeness
1.0, stale whole-day reject, 0-row fail-closed).
"""
from datetime import datetime

FIELDS = ["collect_time", "board_date", "code", "score", "is_lt60",
          "stale_verdict", "source"]
CRITICAL = FIELDS[:-1]
OVERALL_MIN, SOURCE_MIN = 0.99, 0.95
WINDOW = (9 * 60, 9 * 60 + 25)  # 09:00-09:25 CST collection window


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
    if not rows:
        return None, {}
    per = {f: sum(cell_ok(f, r.get(f)) for r in rows) / len(rows)
           for f in FIELDS}
    return sum(per.values()) / len(FIELDS), per


def accept(rows, today):
    if not rows:
        return "ZERO_ROW_FAIL_CLOSED", ["rows=0"]
    reasons = []
    overall, per = completeness(rows)
    for f in CRITICAL:
        if per[f] < 1.0:
            reasons.append(f"critical {f} {per[f]:.4f}<1.0")
    if per["source"] < SOURCE_MIN:
        reasons.append(f"source {per['source']:.4f}<{SOURCE_MIN}")
    if overall < OVERALL_MIN:
        reasons.append(f"overall {overall:.4f}<{OVERALL_MIN}")
    codes = [r.get("code") for r in rows]
    if len(set(codes)) != len(codes):
        reasons.append("duplicate code")
    for i, r in enumerate(rows):
        if set(r.keys()) != set(FIELDS):
            reasons.append(f"row{i}: field set mismatch"); continue
        try:
            ct = datetime.fromisoformat(r["collect_time"])
        except Exception:
            reasons.append(f"row{i}: bad collect_time"); continue
        if r["board_date"] != today or ct.date().isoformat() != today:
            reasons.append(f"row{i}: stale board_date {r['board_date']}")
        if not (WINDOW[0] <= ct.hour * 60 + ct.minute <= WINDOW[1]):
            reasons.append(f"row{i}: collect_time outside 09:00-09:25")
        if r["stale_verdict"] != "fresh":
            reasons.append(f"row{i}: stale_verdict={r['stale_verdict']}")
        if cell_ok("score", r["score"]) and r["is_lt60"] != (r["score"] < 60):
            reasons.append(f"row{i}: is_lt60 inconsistent")
    return ("REJECT_WHOLE_DAY" if reasons else "ACCEPT"), reasons


def gate(rows, verdict, code):
    if verdict != "ACCEPT":
        return "GATE_INACTIVE_FAIL_CLOSED"
    for r in rows:
        if r["code"] == code:
            return "EXCLUDE_LT60" if r["is_lt60"] \
                else "PASS_GATE_NOT_BUY_SIGNAL"
    return "UNKNOWN_NOT_LISTED"


def hard_filter(c):
    """Independent hard filters, run regardless of score gate.
    Point-in-time isST missing (None) -> fail-closed exclude."""
    if not c["main_board"]:
        return "HARD_EXCLUDE_NON_MAIN_BOARD"
    if c["is_st"] is None:
        return "HARD_EXCLUDE_ISST_MISSING_FAIL_CLOSED"
    if c["is_st"]:
        return "HARD_EXCLUDE_ST"
    if c["price"] < 3:
        return "HARD_EXCLUDE_PRICE_LT3"
    if c["sealed_limit_up"]:
        return "HARD_EXCLUDE_SEALED_LIMIT_UP"
    return "HARD_PASS"


def pick_flow(candidates, rows, today, reason_code):
    """09:27 flow drill. Returns dispositions; never selects by score.
    Final pick requires a non-score strategy signal, absent in this
    synthetic drill -> pick=None, picks_from_board=0 in every case."""
    verdict, why = accept(rows, today)
    active = verdict == "ACCEPT"
    notice = ("score_gate_active_exclusion_only" if active else
              "score_gate_unavailable_fail_closed_fallback_hard_filters_only"
              "_do_not_claim_score_gate_passed")
    disp = []
    for c in candidates:
        h = hard_filter(c)
        g = gate(rows, verdict, c["code"]) if h == "HARD_PASS" \
            else "NOT_REACHED_HARD_EXCLUDED"
        if h != "HARD_PASS":
            final = h
        elif g == "EXCLUDE_LT60":
            final = "EXCLUDED_BY_SCORE_GATE"
        elif g == "PASS_GATE_NOT_BUY_SIGNAL":
            final = "ELIGIBLE_FOR_NON_SCORE_REVIEW_NOT_BUY_SIGNAL"
        elif g == "UNKNOWN_NOT_LISTED":
            final = "ELIGIBLE_SCORE_UNKNOWN_EXPLICIT_NOT_PASSED_GATE"
        else:  # GATE_INACTIVE_FAIL_CLOSED
            final = "ELIGIBLE_HARD_FILTERS_ONLY_SCORE_GATE_UNAVAILABLE"
        disp.append((c["code"], h, g, final))
    return {"verdict": verdict, "why": why, "gate_active": active,
            "notice": notice, "disp": disp, "pick": None,
            "picks_from_board": 0, "score_used_as_buy_signal": False,
            "reason_code": None if active else reason_code}


TODAY = "2026-12-16"  # synthetic drill date; real 09:27 flow not run
# Synthetic candidates (fictional flags/prices, labelled synthetic)
CANDS = [
    {"code": "000001", "main_board": True,  "is_st": False, "price": 10.0, "sealed_limit_up": False},
    {"code": "600000", "main_board": True,  "is_st": False, "price": 10.0, "sealed_limit_up": False},
    {"code": "000002", "main_board": True,  "is_st": False, "price": 10.0, "sealed_limit_up": False},
    {"code": "600001", "main_board": True,  "is_st": False, "price": 10.0, "sealed_limit_up": False},
    {"code": "300001", "main_board": False, "is_st": False, "price": 10.0, "sealed_limit_up": False},
    {"code": "600002", "main_board": True,  "is_st": None,  "price": 10.0, "sealed_limit_up": False},
    {"code": "000003", "main_board": True,  "is_st": False, "price": 2.5,  "sealed_limit_up": False},
]
base = {"collect_time": "2026-12-16T09:05:00+08:00", "board_date": TODAY,
        "code": "000001", "score": 59.9, "is_lt60": True,
        "stale_verdict": "fresh", "source": "SYNTHETIC"}
normal = [base, dict(base, code="600000", score=60.0, is_lt60=False),
          dict(base, code="000002", score=88.0, is_lt60=False)]
CASES = [
    ("case1_normal", normal, None),
    ("case2_stale", [dict(r, board_date="2026-12-15") for r in normal],
     "stale_rejected"),
    ("case3_zero_row", [], "window_not_open"),
    ("case4_field_missing",
     [dict(base), dict(base, code="600000", score=None, is_lt60=False),
      dict(base, code="000002", score=88.0, is_lt60=False, source="")],
     "validation_failed"),
]

print(f"synthetic_candidates={len(CANDS)} synthetic_ledger_cases=4 "
      f"real_board_opened=0 real_pick_made=0")
results = {}
for name, rows, rc in CASES:
    r = pick_flow(CANDS, rows, TODAY, rc)
    results[name] = r
    ov, _ = completeness(rows)
    print(f"{name} ledger_rows={len(rows)} verdict={r['verdict']} "
          f"completeness={'None' if ov is None else format(ov, '.4f')} "
          f"gate_active={r['gate_active']} reason_code={r['reason_code']}")
    print(f"{name} notice={r['notice']}")
    for code, h, g, final in r["disp"]:
        print(f"{name} cand {code} hard={h} gate={g} final={final}")
    elig = [d[0] for d in r["disp"] if d[3].startswith("ELIGIBLE")]
    excl = [d[0] for d in r["disp"] if d[3] == "EXCLUDED_BY_SCORE_GATE"]
    print(f"{name} eligible={elig} score_excluded={excl} "
          f"pick={r['pick']} picks_from_board={r['picks_from_board']} "
          f"score_used_as_buy_signal={r['score_used_as_buy_signal']}")

# Invariant checks (drill assertions, counted)
checks = []
d1 = {d[0]: d for d in results["case1_normal"]["disp"]}
checks.append(("normal_lt60_excluded", d1["000001"][3] == "EXCLUDED_BY_SCORE_GATE"))
checks.append(("normal_eq60_pass_not_buy", d1["600000"][2] == "PASS_GATE_NOT_BUY_SIGNAL"))
checks.append(("normal_highest88_not_auto_picked",
               results["case1_normal"]["pick"] is None
               and d1["000002"][2] == "PASS_GATE_NOT_BUY_SIGNAL"))
checks.append(("normal_unlisted_unknown_not_passed",
               d1["600001"][2] == "UNKNOWN_NOT_LISTED"
               and "NOT_PASSED_GATE" in d1["600001"][3]))
for name in ("case2_stale", "case3_zero_row", "case4_field_missing"):
    r = results[name]
    gate_labels = {d[2] for d in r["disp"] if d[1] == "HARD_PASS"}
    checks.append((f"{name}_gate_inactive_only",
                   gate_labels == {"GATE_INACTIVE_FAIL_CLOSED"}
                   and not r["gate_active"]))
    checks.append((f"{name}_fallback_notice_explicit",
                   "score_gate_unavailable_fail_closed" in r["notice"]
                   and "do_not_claim_score_gate_passed" in r["notice"]))
    checks.append((f"{name}_no_score_exclusion_or_pass",
                   all(d[3] != "EXCLUDED_BY_SCORE_GATE" for d in r["disp"])
                   and r["picks_from_board"] == 0))
checks.append(("hard_filters_independent_all_cases", all(
    {d[0]: d for d in results[n]["disp"]}["300001"][3]
    == "HARD_EXCLUDE_NON_MAIN_BOARD"
    and {d[0]: d for d in results[n]["disp"]}["600002"][3]
    == "HARD_EXCLUDE_ISST_MISSING_FAIL_CLOSED"
    and {d[0]: d for d in results[n]["disp"]}["000003"][3]
    == "HARD_EXCLUDE_PRICE_LT3" for n in results)))
checks.append(("score_never_buy_signal_all_cases", all(
    not r["score_used_as_buy_signal"] and r["pick"] is None
    for r in results.values())))
for label, ok in checks:
    print(f"check {label}={'PASS' if ok else 'FAIL'}")
print(f"checks_pass={sum(ok for _, ok in checks)}/{len(checks)}")
assert all(ok for _, ok in checks)
print("rule=score exclusion-only; stale/0-row/missing -> gate inactive "
      "fail-closed, fallback hard-filters-only with explicit notice, "
      "never claim score gate passed, never pick by score")
print("real_ledger_rows=0 (2026-12-16 09:00-09:25 first collection not yet "
      "run at drill time; unverified) board_coverage=unverified")
print("trial_count_this_run=0 formal_pass=0")
