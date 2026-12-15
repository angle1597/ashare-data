#!/usr/bin/env python3
"""4774 score-board first-collect-day timeline checklist synthetic drill (续4769).
All scenarios SYNTHETIC. Score gate is exclusion-only, never a buy signal.
Timeline nodes (frozen): 09:00 collect start / 09:25 deadline /
09:27 pick / 09:32 review. Each node fail-closed.
Real ledger inventory is local-only, limited scope, no board opened.
"""
import os

TODAY = "2026-12-16"
YESTERDAY = "2026-12-15"
DEADLINE = "09:25:00"
PICK_0927 = "09:27:00"
REVIEW_0932 = "09:32:00"

TIMELINE = [
    # node, time, required evidence, fail-closed action if missing/late
    ("T1_collect_start", "09:00:00", "collect attempt started, board_date==today expected",
     "no start by window -> gate inactive_fail_closed, reason_code per 4756 enum"),
    ("T2_collect_deadline", DEADLINE, "complete payload + 4756 validation ACCEPT + ledger persisted",
     "incomplete/late/stale/invalid -> whole-day reject, gate inactive, exclusion_list=[], no partial use, no yesterday board"),
    ("T3_pick_0927", PICK_0927, "persisted ledger on disk before 09:27, gate state explicit in pick record",
     "ledger not persisted -> cannot claim gate; FAIL_CLOSED paper-empty, no waiting, no in-memory-only claim"),
    ("T4_review_0932", REVIEW_0932, "4764 R1-R9 reconcile ledger vs 09:27 vs 09:32 records",
     "any inconsistency -> FAIL_CLOSED, void paper-empty, no rolling substitute, no retro-edit ledger"),
]

REASON_CODES_4756 = {"window_not_open", "board_unavailable", "stale_rejected", "validation_failed"}


def pick_record(code, claim, gate_inactive):
    return dict(pick_code=code, gate_claim=claim, gate_inactive=gate_inactive,
                score_as_buy_signal=False, picks_from_board=0, override_reason=None)


FAIL_PICK = lambda: pick_record(None, "FAIL_CLOSED_paper_empty", True)


def evaluate(s):
    """s: synthetic scenario dict. Returns timeline verdict record."""
    disc = []
    # T2: deadline + freshness + validation
    complete_on_time = s["collect_complete_at"] is not None and s["collect_complete_at"] <= DEADLINE
    if not complete_on_time:
        disc.append("T2_not_complete_by_0925")
    if s["board_date"] != TODAY:
        disc.append(f"T2_stale_board_date:{s['board_date']}")
    if s["validation"] != "ACCEPT":
        disc.append(f"T2_validation_not_accept:{s['validation']}")
    # T3: ledger persisted before 09:27
    persisted_before_0927 = s["ledger_persisted_at"] is not None and s["ledger_persisted_at"] < PICK_0927
    if complete_on_time and s["board_date"] == TODAY and s["validation"] == "ACCEPT" and not persisted_before_0927:
        disc.append("T3_ledger_not_persisted_before_0927")
    gate_active = complete_on_time and s["board_date"] == TODAY and s["validation"] == "ACCEPT" and persisted_before_0927
    exclusion = sorted(s["lt60_codes"]) if gate_active else []
    if gate_active:
        p27 = pick_record(s["pick_0927"], "PASS_GATE_NOT_BUY_SIGNAL", False)
        p32 = pick_record(s["pick_0932"], "PASS_GATE_NOT_BUY_SIGNAL", False)
        p32["override_reason"] = s.get("override_reason")
        # T4 / 4764 R4,R8
        for tag, p in (("0927", p27), ("0932", p32)):
            if p["pick_code"] in exclusion:
                disc.append(f"R4_{tag}_pick_in_excluded:{p['pick_code']}")
        if p27["pick_code"] and p32["pick_code"] and p27["pick_code"] != p32["pick_code"] and not p32["override_reason"]:
            disc.append("R8_0932_pick_changed_without_override_reason")
    else:
        p27, p32 = FAIL_PICK(), FAIL_PICK()
    recon = "RECON_OK" if (gate_active and not disc) else "FAIL_CLOSED"
    if recon == "FAIL_CLOSED":
        # void both picks, no rolling substitute, no retro-edit
        p27, p32 = FAIL_PICK(), FAIL_PICK()
        if not gate_active:
            exclusion = []
    return dict(name=s["name"], synthetic="SYNTHETIC", trigger=s["trigger"],
                collect_complete_at=s["collect_complete_at"], board_date=s["board_date"],
                validation=s["validation"], ledger_persisted_at=s["ledger_persisted_at"],
                gate_active=gate_active, exclusion_list=exclusion, exclusion_count=len(exclusion),
                pick_0927=p27, pick_0932=p32, discrepancies=disc, recon_verdict=recon,
                reason_code=s.get("reason_code"),
                disposition=("proceed_exclusion_only_not_buy_signal" if recon == "RECON_OK" else
                             "fail_closed_void_paper_empty_no_rolling_substitute_no_yesterday_board_no_late_rescue_no_retro_edit_next_day_recollect"))


SCENARIOS = [
    dict(name="S0_on_time_complete", trigger="SYNTHETIC collect 09:00-09:12 complete, ACCEPT, ledger persisted 09:13",
         collect_complete_at="09:12:00", board_date=TODAY, validation="ACCEPT",
         ledger_persisted_at="09:13:00", lt60_codes=["000001"], pick_0927="600000", pick_0932="600000",
         reason_code=None),
    dict(name="S1_not_complete_by_0925", trigger="SYNTHETIC collect still incomplete at 09:25:00 deadline, payload completes 09:26",
         collect_complete_at="09:26:00", board_date=TODAY, validation="ACCEPT",
         ledger_persisted_at="09:26:30", lt60_codes=["000001"], pick_0927="600000", pick_0932="600000",
         reason_code="board_unavailable"),
    dict(name="S2_board_date_stale", trigger="SYNTHETIC on-time payload but board_date is yesterday",
         collect_complete_at="09:10:00", board_date=YESTERDAY, validation="REJECT_WHOLE_DAY",
         ledger_persisted_at="09:11:00", lt60_codes=["000001"], pick_0927="600000", pick_0932="600000",
         reason_code="stale_rejected"),
    dict(name="S3_ledger_not_persisted_before_0927", trigger="SYNTHETIC ACCEPT in memory 09:12 but ledger persisted 09:28, after 09:27 pick node",
         collect_complete_at="09:12:00", board_date=TODAY, validation="ACCEPT",
         ledger_persisted_at="09:28:00", lt60_codes=["000001"], pick_0927="600000", pick_0932="600000",
         reason_code="validation_failed"),
    dict(name="S4_0932_review_inconsistent", trigger="SYNTHETIC on-time ACCEPT+persisted, 09:27 pick 600000, 09:32 pick changed to 000002 without override_reason (4764 R8)",
         collect_complete_at="09:12:00", board_date=TODAY, validation="ACCEPT",
         ledger_persisted_at="09:13:00", lt60_codes=["000001"], pick_0927="600000", pick_0932="000002",
         override_reason=None, reason_code=None),
]


def validate(r):
    """Invariants every timeline record must satisfy."""
    v = []
    if r["recon_verdict"] == "FAIL_CLOSED":
        for tag in ("pick_0927", "pick_0932"):
            if r[tag]["pick_code"] is not None:
                v.append(f"{tag}_not_paper_empty:{r[tag]['pick_code']}")
            if r[tag]["gate_claim"] != "FAIL_CLOSED_paper_empty":
                v.append(f"{tag}_not_marked_fail_closed")
    if not r["gate_active"] and r["exclusion_list"]:
        v.append("exclusion_list_not_empty_while_gate_inactive")
    if r["gate_active"] and r["collect_complete_at"] > DEADLINE:
        v.append("gate_active_on_late_payload")
    if r["gate_active"] and r["board_date"] != TODAY:
        v.append(f"gate_active_on_stale_board:{r['board_date']}")
    if r["gate_active"] and not (r["ledger_persisted_at"] and r["ledger_persisted_at"] < PICK_0927):
        v.append("gate_active_without_ledger_persisted_before_0927")
    for tag in ("pick_0927", "pick_0932"):
        if r[tag]["score_as_buy_signal"] is not False:
            v.append(f"{tag}_score_as_buy_signal")
        if r[tag]["picks_from_board"] != 0:
            v.append(f"{tag}_picks_from_board_nonzero")
    if r["reason_code"] is not None and r["reason_code"] not in REASON_CODES_4756:
        v.append(f"reason_code_outside_4756_enum:{r['reason_code']}")
    return v


def negative_controls():
    """Forbidden rescues must be caught by validate()."""
    base = evaluate(SCENARIOS[1])  # S1 late, FAIL_CLOSED
    n1 = dict(base, gate_active=True, exclusion_list=["000001"])  # use 09:26 late payload
    n2 = evaluate(SCENARIOS[2])
    n2 = dict(n2, pick_0927=pick_record("600000", "passed_gate", False))  # claim gate while stale/inactive
    n3 = evaluate(SCENARIOS[4])
    n3 = dict(n3, pick_0932=pick_record("600001", "PASS_GATE_NOT_BUY_SIGNAL", False))  # rolling substitute after void
    return [("N1_use_late_0926_payload_to_open_gate", n1),
            ("N2_claim_gate_passed_while_inactive", n2),
            ("N3_rolling_substitute_after_void", n3)]


def real_ledger_inventory():
    """Local-only inventory, depth<=3 under goal hidden_files; filename must
    contain ledger and (score|board). Counts data rows for csv/jsonl if found."""
    root = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath[len(root):].count(os.sep)
        if depth >= 3:
            dirnames[:] = []
        for fn in filenames:
            low = fn.lower()
            if "ledger" in low and ("score" in low or "board" in low):
                found.append(os.path.join(dirpath, fn))
    rows = 0
    for p in found:
        if p.endswith((".csv", ".jsonl")):
            with open(p, encoding="utf-8", errors="ignore") as f:
                rows += sum(1 for line in f if line.strip())
    return root, sorted(found), rows


def main():
    results = [evaluate(s) for s in SCENARIOS]
    root, ledger_files, ledger_rows = real_ledger_inventory()
    print(f"synthetic_scenarios={len(results)} real_board_opened=0 real_pick_made=0")
    print(f"real_ledger_inventory_scope={root} depth<=3 filename~ledger+(score|board)")
    print(f"real_ledger_files_found={len(ledger_files)} real_ledger_rows={ledger_rows} files={ledger_files}")
    for node, t, ev, act in TIMELINE:
        print(f"timeline {node} at={t} evidence={ev} | fail_closed={act}")
    for r in results:
        print(f"{r['name']} synthetic=SYNTHETIC trigger={r['trigger']}")
        print(f"{r['name']} collect_complete_at={r['collect_complete_at']} board_date={r['board_date']} "
              f"validation={r['validation']} ledger_persisted_at={r['ledger_persisted_at']} reason_code={r['reason_code']}")
        print(f"{r['name']} gate_active={r['gate_active']} exclusion_list={r['exclusion_list']} exclusion_count={r['exclusion_count']}")
        for tag in ("pick_0927", "pick_0932"):
            p = r[tag]
            print(f"{r['name']} {tag} pick_code={p['pick_code']} gate_claim={p['gate_claim']} "
                  f"gate_inactive={p['gate_inactive']} score_as_buy_signal={p['score_as_buy_signal']} "
                  f"picks_from_board={p['picks_from_board']} override_reason={p['override_reason']}")
        print(f"{r['name']} discrepancies={r['discrepancies']} recon_verdict={r['recon_verdict']} disposition={r['disposition']}")
        print(f"{r['name']} validate_violations={validate(r)}")
    negs = negative_controls()
    for name, rec in negs:
        print(f"{name} synthetic=SYNTHETIC validate_violations={validate(rec)}")

    by = {r["name"]: r for r in results}
    checks = [
        ("S0_on_time_RECON_OK_gate_active_exclusion_lt60_only",
         by["S0_on_time_complete"]["recon_verdict"] == "RECON_OK"
         and by["S0_on_time_complete"]["gate_active"] is True
         and by["S0_on_time_complete"]["exclusion_list"] == ["000001"]
         and by["S0_on_time_complete"]["pick_0927"]["gate_claim"] == "PASS_GATE_NOT_BUY_SIGNAL"),
        ("S1_late_by_0925_fail_closed_no_late_rescue",
         by["S1_not_complete_by_0925"]["recon_verdict"] == "FAIL_CLOSED"
         and by["S1_not_complete_by_0925"]["gate_active"] is False
         and "T2_not_complete_by_0925" in by["S1_not_complete_by_0925"]["discrepancies"]),
        ("S2_stale_board_date_fail_closed_exclusion_empty",
         by["S2_board_date_stale"]["recon_verdict"] == "FAIL_CLOSED"
         and by["S2_board_date_stale"]["exclusion_list"] == []
         and by["S2_board_date_stale"]["reason_code"] == "stale_rejected"),
        ("S3_ledger_not_persisted_before_0927_fail_closed",
         by["S3_ledger_not_persisted_before_0927"]["recon_verdict"] == "FAIL_CLOSED"
         and "T3_ledger_not_persisted_before_0927" in by["S3_ledger_not_persisted_before_0927"]["discrepancies"]
         and by["S3_ledger_not_persisted_before_0927"]["gate_active"] is False),
        ("S4_0932_inconsistent_fail_closed_void_no_rolling",
         by["S4_0932_review_inconsistent"]["recon_verdict"] == "FAIL_CLOSED"
         and any(d.startswith("R8_") for d in by["S4_0932_review_inconsistent"]["discrepancies"])
         and by["S4_0932_review_inconsistent"]["pick_0927"]["pick_code"] is None
         and by["S4_0932_review_inconsistent"]["pick_0932"]["pick_code"] is None),
        ("all_fail_closed_picks_paper_empty_marked",
         all(r[t]["pick_code"] is None and r[t]["gate_claim"] == "FAIL_CLOSED_paper_empty"
             for r in results if r["recon_verdict"] == "FAIL_CLOSED" for t in ("pick_0927", "pick_0932"))),
        ("all_records_validate_clean", all(validate(r) == [] for r in results)),
        ("negative_controls_all_caught", all(validate(rec) != [] for _, rec in negs)),
        ("score_never_buy_signal_picks_from_board_zero",
         all(r[t]["score_as_buy_signal"] is False and r[t]["picks_from_board"] == 0
             for r in results for t in ("pick_0927", "pick_0932"))),
        ("real_ledger_rows_zero_local_inventory", ledger_rows == 0 and len(ledger_files) == 0),
    ]
    for name, ok in checks:
        print(f"check {name}={'PASS' if ok else 'FAIL'}")
    print(f"checks_passed={sum(ok for _, ok in checks)}/{len(checks)}")
    print("trial_count_this_run=0 formal_pass=0")


if __name__ == "__main__":
    main()
