#!/usr/bin/env python3
"""4764 Score-board first-collection ledger x pick-record reconciliation
template pre-registration (extends 4756 acceptance + 4759 gate drill).

ALL ledgers and pick records below are SYNTHETIC. No real board was opened,
no real pick is made; real ledger rows = 0 (first collection window
2026-12-16 09:00-09:25 not yet run at drill time, unverified).
Score is exclusion-only (<60 excluded on ACCEPT day), never a buy signal.

Frozen three-party reconciliation (ledger / exclusion list / 09:27+09:32
pick records). Any discrepancy -> FAIL_CLOSED: affected pick voided to
paper-empty, no rolling substitute, no retro-edit of the ledger, file-only
correction note, re-collect next day. Checks:
 R1 ledger board_date(s) == recon_date (rows>0)
 R2 exclusion_list == {code: score<60} recomputed from ledger, count equal
 R3 gate_active iff ledger verdict==ACCEPT; inactive => exclusion_list==[]
 R4 neither 09:27 nor 09:32 pick code may be in exclusion_list
 R5 gate inactive => each pick record must explicitly carry
    gate_inactive=True and gate_claim != passed_gate/PASS_GATE_NOT_BUY_SIGNAL
 R6 gate active + pick not in ledger => gate_claim must be UNKNOWN_NOT_LISTED
 R7 gate active + pick in ledger score>=60 => gate_claim may only be
    PASS_GATE_NOT_BUY_SIGNAL; score_as_buy_signal must be False
 R8 09:27 vs 09:32 picks differ (both non-empty) => override_reason required
 R9 picks_from_board == 0 always
"""

RECON_FIELDS = ["recon_date", "ledger_rows", "ledger_board_dates",
                "ledger_verdict", "gate_active", "exclusion_list",
                "exclusion_count", "pick_0927", "pick_0932",
                "discrepancies", "recon_verdict", "disposition"]
PICK_FIELDS = ["pick_code", "gate_claim", "gate_inactive",
               "score_as_buy_signal", "picks_from_board", "override_reason"]


def reconcile(recon_date, rows, ledger_verdict, exclusion_list, picks):
    """rows: ledger rows (dicts board_date/code/score/is_lt60).
    picks: {'0927': pick_record, '0932': pick_record}."""
    disc = []
    gate_active = (ledger_verdict == "ACCEPT")
    board_dates = sorted({r["board_date"] for r in rows})
    by_code = {r["code"]: r for r in rows}
    # R1
    if rows and board_dates != [recon_date]:
        disc.append(f"R1_board_date_mismatch:{board_dates}!={recon_date}")
    # R2/R3
    recomputed = sorted(r["code"] for r in rows if r["score"] < 60) \
        if gate_active else []
    if sorted(exclusion_list) != recomputed:
        disc.append(f"R2_exclusion_list_mismatch:declared={sorted(exclusion_list)}"
                    f"_recomputed={recomputed}")
    if not gate_active and exclusion_list:
        disc.append("R3_inactive_gate_claims_exclusions")
    for slot in ("0927", "0932"):
        p = picks[slot]
        code = p["pick_code"]
        # R9
        if p["picks_from_board"] != 0:
            disc.append(f"R9_{slot}_picks_from_board!=0")
        if p["score_as_buy_signal"]:
            disc.append(f"R7_{slot}_score_used_as_buy_signal")
        if code is None:
            continue
        # R4
        if code in exclusion_list:
            disc.append(f"R4_{slot}_pick_in_excluded:{code}")
        # R5
        if not gate_active:
            if not p["gate_inactive"]:
                disc.append(f"R5_{slot}_gate_inactive_not_explicit")
            if p["gate_claim"] in ("passed_gate", "PASS_GATE_NOT_BUY_SIGNAL"):
                disc.append(f"R5_{slot}_claims_gate_passed_while_inactive")
        # R6/R7
        if gate_active:
            if code not in by_code and p["gate_claim"] != "UNKNOWN_NOT_LISTED":
                disc.append(f"R6_{slot}_unlisted_not_marked_unknown")
            if code in by_code and by_code[code]["score"] >= 60 \
                    and p["gate_claim"] not in ("PASS_GATE_NOT_BUY_SIGNAL",):
                disc.append(f"R7_{slot}_gate_claim_invalid:{p['gate_claim']}")
    # R8
    a, b = picks["0927"]["pick_code"], picks["0932"]["pick_code"]
    if a and b and a != b and not picks["0932"]["override_reason"]:
        disc.append(f"R8_0927_0932_pick_differs_no_override_reason:{a}!={b}")
    verdict = "RECON_OK" if not disc else "FAIL_CLOSED"
    disposition = ("records_consistent" if not disc else
                   "affected_pick_void_paper_empty_no_rolling_substitute_"
                   "no_ledger_retro_edit_file_only_correction_next_day_recollect")
    return {"recon_date": recon_date, "ledger_rows": len(rows),
            "ledger_board_dates": board_dates, "ledger_verdict": ledger_verdict,
            "gate_active": gate_active, "exclusion_list": sorted(exclusion_list),
            "exclusion_count": len(exclusion_list), "pick_0927": picks["0927"],
            "pick_0932": picks["0932"], "discrepancies": disc,
            "recon_verdict": verdict, "disposition": disposition}


def pick(code, claim, inactive=False, override=None):
    return {"pick_code": code, "gate_claim": claim, "gate_inactive": inactive,
            "score_as_buy_signal": False, "picks_from_board": 0,
            "override_reason": override}


def main():
    today = "2026-12-16"
    # SYNTHETIC ledger (same shape as 4759 normal case)
    rows = [{"board_date": today, "code": "000001", "score": 59.9, "is_lt60": True},
            {"board_date": today, "code": "600000", "score": 60.0, "is_lt60": False},
            {"board_date": today, "code": "000002", "score": 88.0, "is_lt60": False}]
    print("synthetic_cases=3 real_board_opened=0 real_pick_made=0 "
          "real_ledger_rows=0")
    print(f"recon_fields={RECON_FIELDS}")
    print(f"pick_fields={PICK_FIELDS}")

    cases = [
        ("case1_consistent", rows, "ACCEPT", ["000001"],
         {"0927": pick("600000", "PASS_GATE_NOT_BUY_SIGNAL"),
          "0932": pick("600000", "PASS_GATE_NOT_BUY_SIGNAL")}),
        ("case2_pick_in_excluded", rows, "ACCEPT", ["000001"],
         {"0927": pick("000001", "PASS_GATE_NOT_BUY_SIGNAL"),
          "0932": pick(None, "paper_empty")}),
        ("case3_gate_inactive_not_explicit", [], "ZERO_ROW_FAIL_CLOSED", [],
         {"0927": pick("600000", "passed_gate", inactive=False),
          "0932": pick("600000", "gate_inactive", inactive=True)}),
    ]
    results = {}
    for name, r, verdict, excl, picks in cases:
        res = reconcile(today, r, verdict, excl, picks)
        results[name] = res
        print(f"{name} ledger_rows={res['ledger_rows']} "
              f"board_dates={res['ledger_board_dates']} "
              f"ledger_verdict={res['ledger_verdict']} "
              f"gate_active={res['gate_active']} "
              f"exclusion_list={res['exclusion_list']} "
              f"exclusion_count={res['exclusion_count']}")
        print(f"{name} pick_0927={res['pick_0927']['pick_code']} "
              f"claim={res['pick_0927']['gate_claim']} "
              f"gate_inactive={res['pick_0927']['gate_inactive']} "
              f"pick_0932={res['pick_0932']['pick_code']} "
              f"claim={res['pick_0932']['gate_claim']} "
              f"gate_inactive={res['pick_0932']['gate_inactive']}")
        print(f"{name} discrepancies={res['discrepancies']} "
              f"recon_verdict={res['recon_verdict']} "
              f"disposition={res['disposition']}")

    checks = {
        "case1_recon_ok_no_discrepancy":
            results["case1_consistent"]["recon_verdict"] == "RECON_OK"
            and results["case1_consistent"]["discrepancies"] == [],
        "case1_exclusion_is_lt60_set":
            results["case1_consistent"]["exclusion_list"] == ["000001"]
            and results["case1_consistent"]["exclusion_count"] == 1,
        "case2_pick_in_excluded_fail_closed":
            results["case2_pick_in_excluded"]["recon_verdict"] == "FAIL_CLOSED"
            and any(d.startswith("R4_0927_pick_in_excluded:000001")
                    for d in results["case2_pick_in_excluded"]["discrepancies"]),
        "case3_inactive_not_explicit_fail_closed":
            results["case3_gate_inactive_not_explicit"]["recon_verdict"]
            == "FAIL_CLOSED"
            and any(d.startswith("R5_0927_gate_inactive_not_explicit")
                    for d in results["case3_gate_inactive_not_explicit"]
                    ["discrepancies"])
            and any(d.startswith("R5_0927_claims_gate_passed_while_inactive")
                    for d in results["case3_gate_inactive_not_explicit"]
                    ["discrepancies"]),
        "case3_explicit_0932_record_itself_clean":
            not any("_0932_" in d for d in
                    results["case3_gate_inactive_not_explicit"]["discrepancies"]),
        "fail_closed_disposition_void_no_substitute":
            all("affected_pick_void_paper_empty_no_rolling_substitute"
                in results[n]["disposition"]
                for n in ("case2_pick_in_excluded",
                          "case3_gate_inactive_not_explicit")),
        "score_never_buy_signal_picks_from_board_0":
            all(not p["score_as_buy_signal"] and p["picks_from_board"] == 0
                for res in results.values()
                for p in (res["pick_0927"], res["pick_0932"])),
    }
    for k, v in checks.items():
        print(f"check {k}={'PASS' if v else 'FAIL'}")
    print(f"checks_pass={sum(checks.values())}/{len(checks)}")
    print("rule=any discrepancy FAIL_CLOSED: pick void paper-empty, no rolling "
          "substitute, no ledger retro-edit; score exclusion-only never buy")
    print("real_ledger_rows=0 (2026-12-16 09:00-09:25 first collection not yet "
          "run at drill time; unverified) board_coverage=unverified")
    print("trial_count_this_run=0 formal_pass=0")


if __name__ == "__main__":
    main()
