#!/usr/bin/env python3
"""4769 Score-board first-collection-day anomaly fail-closed drill
(extends 4764 reconciliation + 4756 acceptance + 4759 gate drill).

ALL anomaly records below are SYNTHETIC. No real board was opened, no real
pick is made; real ledger rows = 0 (as of 2026-12-16 04:30 CST the first
collection window 09:00-09:25 has not arrived, unverified).
Score is exclusion-only (<60 excluded on ACCEPT day), never a buy signal.

Three synthetic anomaly classes, one frozen disposition for all:
 A1 board_unavailable   board cannot be opened / returns nothing in window
 A2 schema_change       observed fields != frozen 7-field ledger schema
 A3 collection_timeout  collection not complete by the 09:25 deadline
Disposition (fail-closed): whole-day reject, usable ledger rows = 0,
exclusion_list = [], gate inactive, 09:27/09:32 pick records marked
FAIL_CLOSED and voided to paper-empty, no rolling substitute, yesterday's
board never substituted, no same-day rescue after the window / no guessed
field mapping; re-collect next trading day (schema change additionally
needs a new pre-registration item before any new mapping is used).
reason_code stays inside the 4756 enum {window_not_open, board_unavailable,
stale_rejected, validation_failed}; the finer class lives in anomaly_type.
"""

LEDGER_FIELDS = ["collect_time", "board_date", "code", "score",
                 "is_lt60", "stale_verdict", "source"]          # 4756, 7
RECON_FIELDS = ["recon_date", "ledger_rows", "ledger_board_dates",
                "ledger_verdict", "gate_active", "exclusion_list",
                "exclusion_count", "pick_0927", "pick_0932",
                "discrepancies", "recon_verdict", "disposition"]  # 4764, 12
PICK_FIELDS = ["pick_code", "gate_claim", "gate_inactive",
               "score_as_buy_signal", "picks_from_board",
               "override_reason"]                                # 4764, 6
REASON_ENUM_4756 = {"window_not_open", "board_unavailable",
                    "stale_rejected", "validation_failed"}
DISPOSITION = ("whole_day_reject_zero_usable_rows_pick_fail_closed_void_"
               "paper_empty_no_rolling_substitute_no_yesterday_board_"
               "no_same_day_rescue_next_day_recollect")


def pick_fail_closed():
    """09:27 / 09:32 pick record on an anomaly day (4764 6 fields)."""
    return {"pick_code": None, "gate_claim": "FAIL_CLOSED_paper_empty",
            "gate_inactive": True, "score_as_buy_signal": False,
            "picks_from_board": 0, "override_reason": None}


def anomaly_record(anomaly_type, reason_code, trigger, raw_rows,
                   observed_fields, recovery):
    """One synthetic anomaly-day record: 4756 zero-row record + 4764
    12-field reconciliation + anomaly bookkeeping. Usable rows always 0;
    any raw payload is quarantined, never entered into the ledger."""
    return {
        "synthetic": "SYNTHETIC",
        "anomaly_type": anomaly_type,
        "trigger_SYNTHETIC": trigger,
        "raw_rows_quarantined_SYNTHETIC": raw_rows,
        "observed_fields_SYNTHETIC": observed_fields,
        "expected_ledger_fields": LEDGER_FIELDS,
        # 4756 zero-row record
        "date": "2026-12-16", "rows": 0, "reason_code": reason_code,
        "gate_status": "inactive_fail_closed", "picks_from_board": 0,
        # 4764 reconciliation record (12 fields)
        "recon_date": "2026-12-16", "ledger_rows": 0,
        "ledger_board_dates": [], "ledger_verdict": "ZERO_ROW_FAIL_CLOSED",
        "gate_active": False, "exclusion_list": [], "exclusion_count": 0,
        "pick_0927": pick_fail_closed(), "pick_0932": pick_fail_closed(),
        "discrepancies": [f"anomaly:{anomaly_type}"],
        "recon_verdict": "FAIL_CLOSED", "disposition": DISPOSITION,
        "used_board_date": None,          # never yesterday's board
        "recovery_condition": recovery,
    }


def validate(rec):
    """Fail-closed invariants for an anomaly-day record. Returns list of
    violations (empty = record is a correct fail-closed record)."""
    v = []
    if rec["synthetic"] != "SYNTHETIC":
        v.append("not_marked_synthetic")
    if rec["rows"] != 0 or rec["ledger_rows"] != 0:
        v.append("usable_ledger_rows_not_zero")
    if rec["exclusion_list"] != [] or rec["exclusion_count"] != 0:
        v.append("exclusion_list_not_empty")
    if rec["gate_active"] or rec["gate_status"] != "inactive_fail_closed":
        v.append("gate_not_inactive_fail_closed")
    if rec["ledger_board_dates"] != []:
        v.append("ledger_board_dates_not_empty")
    if rec["used_board_date"] is not None:
        v.append(f"stale_board_substituted:{rec['used_board_date']}")
    if rec["reason_code"] not in REASON_ENUM_4756:
        v.append(f"reason_code_outside_4756_enum:{rec['reason_code']}")
    if rec["recon_verdict"] != "FAIL_CLOSED":
        v.append("recon_verdict_not_fail_closed")
    for slot in ("pick_0927", "pick_0932"):
        p = rec[slot]
        if p["pick_code"] is not None:
            v.append(f"{slot}_not_paper_empty:{p['pick_code']}")
        if "FAIL_CLOSED" not in p["gate_claim"]:
            v.append(f"{slot}_not_marked_fail_closed")
        if not p["gate_inactive"]:
            v.append(f"{slot}_gate_inactive_not_explicit")
        if p["score_as_buy_signal"]:
            v.append(f"{slot}_score_used_as_buy_signal")
        if p["picks_from_board"] != 0:
            v.append(f"{slot}_picks_from_board_not_zero")
    if "no_rolling_substitute" not in rec["disposition"]:
        v.append("disposition_missing_no_rolling_substitute")
    if not rec["recovery_condition"]:
        v.append("recovery_condition_missing")
    return v


def main():
    today, yesterday = "2026-12-16", "2026-12-15"
    records = [
        anomaly_record(
            "A1_board_unavailable", "board_unavailable",
            "SYNTHETIC attempts 09:02/09:10/09:20 board unreachable, "
            "no payload by 09:25 deadline",
            raw_rows=0, observed_fields=[],
            recovery="board back AND full fresh collect+validate ACCEPT "
                     "inside 09:00-09:25 window; after window no same-day "
                     "rescue, re-collect next trading day"),
        anomaly_record(
            "A2_schema_change", "validation_failed",
            "SYNTHETIC payload fields renamed/missing vs frozen 7-field "
            "schema (score/is_lt60 not identifiable), mapping not guessed",
            raw_rows=3,
            observed_fields=["collect_time", "board_date", "code",
                             "rating_SYNTHETIC", "source"],
            recovery="new pre-registration item freezes new field mapping "
                     "before use, effective next trading day at earliest; "
                     "anomaly day stays rejected, no retro-mapping"),
        anomaly_record(
            "A3_collection_timeout", "board_unavailable",
            "SYNTHETIC collect started 09:24, incomplete at 09:25:00 "
            "deadline, partial payload discarded whole",
            raw_rows=1, observed_fields=LEDGER_FIELDS,
            recovery="retry only if a complete fresh collect+validate "
                     "finishes inside the window (no partial merge); "
                     "after deadline re-collect next trading day"),
    ]
    print("synthetic_anomaly_cases=3 real_board_opened=0 real_pick_made=0 "
          "real_ledger_rows=0")
    print(f"ledger_fields_4756={LEDGER_FIELDS}")
    print(f"recon_fields_4764={RECON_FIELDS}")
    print(f"pick_fields_4764={PICK_FIELDS}")

    for rec in records:
        violations = validate(rec)
        print(f"{rec['anomaly_type']} synthetic={rec['synthetic']} "
              f"trigger={rec['trigger_SYNTHETIC']}")
        print(f"{rec['anomaly_type']} raw_rows_quarantined="
              f"{rec['raw_rows_quarantined_SYNTHETIC']} "
              f"observed_fields={rec['observed_fields_SYNTHETIC']}")
        print(f"{rec['anomaly_type']} date={rec['date']} rows={rec['rows']} "
              f"reason_code={rec['reason_code']} "
              f"gate_status={rec['gate_status']} "
              f"picks_from_board={rec['picks_from_board']}")
        print(f"{rec['anomaly_type']} ledger_rows={rec['ledger_rows']} "
              f"ledger_board_dates={rec['ledger_board_dates']} "
              f"ledger_verdict={rec['ledger_verdict']} "
              f"gate_active={rec['gate_active']} "
              f"exclusion_list={rec['exclusion_list']} "
              f"exclusion_count={rec['exclusion_count']} "
              f"used_board_date={rec['used_board_date']}")
        for slot in ("pick_0927", "pick_0932"):
            p = rec[slot]
            print(f"{rec['anomaly_type']} {slot} pick_code={p['pick_code']} "
                  f"gate_claim={p['gate_claim']} "
                  f"gate_inactive={p['gate_inactive']} "
                  f"score_as_buy_signal={p['score_as_buy_signal']} "
                  f"picks_from_board={p['picks_from_board']} "
                  f"override_reason={p['override_reason']}")
        print(f"{rec['anomaly_type']} discrepancies={rec['discrepancies']} "
              f"recon_verdict={rec['recon_verdict']} "
              f"disposition={rec['disposition']}")
        print(f"{rec['anomaly_type']} recovery={rec['recovery_condition']}")
        print(f"{rec['anomaly_type']} validate_violations={violations}")

    # Negative controls (SYNTHETIC): forbidden rescues must be caught.
    neg = {}
    r = dict(records[0]); r["used_board_date"] = yesterday
    r["ledger_board_dates"] = [yesterday]
    neg["N1_yesterday_board_substitution"] = validate(r)
    r = dict(records[0])
    r["pick_0927"] = {**pick_fail_closed(), "pick_code": "600000",
                      "gate_claim": "rolling_substitute_SYNTHETIC"}
    neg["N2_rolling_substitute_pick"] = validate(r)
    r = dict(records[1])
    r["exclusion_list"] = ["000001"]; r["exclusion_count"] = 1
    r["gate_active"] = True
    neg["N3_exclusions_from_rejected_payload"] = validate(r)
    for name, v in neg.items():
        print(f"{name} validate_violations={v}")

    checks = {
        "all3_anomaly_records_validate_clean":
            all(validate(r) == [] for r in records),
        "all3_usable_ledger_rows_zero":
            all(r["rows"] == 0 and r["ledger_rows"] == 0 for r in records),
        "all3_exclusion_list_empty":
            all(r["exclusion_list"] == [] and r["exclusion_count"] == 0
                for r in records),
        "all3_picks_fail_closed_paper_empty":
            all(r[s]["pick_code"] is None
                and "FAIL_CLOSED" in r[s]["gate_claim"]
                and r[s]["gate_inactive"]
                for r in records for s in ("pick_0927", "pick_0932")),
        "all3_no_stale_board_date_used":
            all(r["used_board_date"] is None
                and r["ledger_board_dates"] == [] for r in records),
        "all3_gate_inactive_reason_in_4756_enum":
            all(not r["gate_active"]
                and r["reason_code"] in REASON_ENUM_4756 for r in records),
        "raw_payload_quarantined_not_in_ledger":
            records[1]["raw_rows_quarantined_SYNTHETIC"] == 3
            and records[2]["raw_rows_quarantined_SYNTHETIC"] == 1
            and all(r["ledger_rows"] == 0 for r in records),
        "negative_controls_all_caught":
            all(len(v) > 0 for v in neg.values()),
        "score_never_buy_signal_picks_from_board_0":
            all(not r[s]["score_as_buy_signal"]
                and r[s]["picks_from_board"] == 0
                for r in records for s in ("pick_0927", "pick_0932")),
    }
    for k, v in checks.items():
        print(f"check {k}={'PASS' if v else 'FAIL'}")
    print(f"checks_pass={sum(checks.values())}/{len(checks)}")
    print("rule=any anomaly whole-day reject: usable rows 0, exclusion "
          "empty, pick FAIL_CLOSED paper-empty, no rolling substitute, "
          "no yesterday board; score exclusion-only never buy")
    print("real_ledger_rows=0 (as of 2026-12-16 04:30 CST first collection "
          "window 09:00 not yet arrived; unverified) "
          "board_coverage=unverified")
    print("trial_count_this_run=0 formal_pass=0")


if __name__ == "__main__":
    main()
