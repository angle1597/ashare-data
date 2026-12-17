#!/usr/bin/env python3
"""5723: 09:32 trace post-check execution-prep final check (dry-run only).

State-dependent expectation (5718) x post-09:32 read-only check commands /
decision branches, plus unarmed-expectation reconciliation table.
No arming, no real fetch, no network, no orders, writes only temp copies.
Source ledgers: read-only SHA before/after.
Deterministic output (template date 2026-12-17, no wall-clock timestamp).
"""
import hashlib
import re
import tempfile
from pathlib import Path

DATE = "2026-12-17"  # template date; real run must re-verify target date (unverified here)
CANON = f"research/helper/trace/trace_{DATE}_0932.log"
ROUTES = [("ledger62", "REJECT"), ("slip", "REFUSE"), ("548", "HOLD"), ("632", "HOLD")]
DANGER = ["armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1", "<TRACE_FILE"]
REQUIRED = {
    "ledger62": ["appended=0", "today_row=0", "counted_sum=0", "paper=0/30"],
    "slip": ["exit=", "measured_today=0", "counted_sum=0"],
    "548": ["appended=0", "counted=0", "paper=0/30"],
    "632": ["appended=0", "counted=0", "paper=0/30"],
}
GOOD_LINES = [
    f"{DATE} 09:32 route=ledger62 verdict=REJECT reason=isST_amount_gap appended=0 today_row=0 counted_sum=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=slip verdict=REFUSE reason=no_measured_leg exit=none measured_today=0 counted_sum=0 note=fail_closed",
    f"{DATE} 09:32 route=548 verdict=HOLD reason=no_fresh_disclosure appended=0 counted=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=632 verdict=HOLD reason=no_new_signal appended=0 counted=0 paper=0/30 note=fail_closed",
]

# Prepared read-only command set (NOT executed against any real trace here;
# grep exit semantics are simulated on temp copies below).
COMMANDS = [
    ("S0_state_gate", "confirm: parent_armed_declared? trading_day? writer_exited? target_date=today(Asia/Shanghai)  # any unknown -> 未核实/NO-GO, stop"),
    ("S1_exists", f"test -f {CANON}; echo exit=$?  # branch by arming state, see table"),
    ("C06_routes", f"grep -E '{DATE} 09:32 route=(ledger62|slip|548|632) verdict=' {CANON}; echo exit=$?  # expect 4 lines, verdicts REJECT,REFUSE,HOLD,HOLD"),
    ("C08_danger", f"grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' {CANON}; echo exit=$?  # expect no match, exit=1"),
    ("S4_fields", "per-line required-field + counted/paper all-zero check (validate() below); any mismatch -> 异常"),
    ("S5_source_sha", "sha256 of 4 source ledgers vs pre-arm baseline (baseline 未核实); changed -> 异常"),
]

UNARMED = "未武装fail-closed"
READY = "READY待父级武装"
OK = "符合预期fail-closed"
BAD = "异常"
NOGO = "未核实/NO-GO"


def validate_lines(lines):
    """Content check only (state handled by decide()). Returns True iff canonical."""
    if len(lines) != 4:
        return False
    text = "\n".join(lines)
    if any(d in text for d in DANGER):
        return False
    for line, (route, verdict) in zip(lines, ROUTES):
        if not line.startswith(f"{DATE} 09:32 route={route} verdict={verdict} reason="):
            return False
        if " note=" not in line:
            return False
        if any(req not in line for req in REQUIRED[route]):
            return False
    return True


def grep_exits(lines):
    """Simulate C06/C08 grep exit codes on a present file (None lines = absent)."""
    if lines is None:
        return (2, 2)  # grep on missing file
    pat = re.compile(rf"{DATE} 09:32 route=(ledger62|slip|548|632) verdict=")
    c06 = 0 if any(pat.search(l) for l in lines) else 1
    c08 = 0 if any(d in l for l in lines for d in DANGER if d != "<TRACE_FILE") else 1
    return (c06, c08)


def decide(state, present, lines=None, writer_exited=True, trading=True):
    """state: unarmed|ready|armed|unknown. Core 5718 state-dependent branch."""
    if state == "unknown" or trading is None or (state == "armed" and writer_exited is None):
        return NOGO  # arming/calendar/writer-exit unknown: prep only, no verdict
    if not trading:
        return BAD if present else UNARMED  # non-trading day: no file expected
    if state in ("unarmed", "ready"):
        # Absence is the expected fail-closed outcome; presence = unknown writer.
        # Never upgrade absence to OK, never call it anomaly.
        if present:
            return BAD
        return READY if state == "ready" else UNARMED
    # armed: expectation flips
    if not writer_exited:
        return NOGO  # concurrent/same-minute read proves nothing; wait, don't edit
    if not present:
        return BAD  # armed + absent (grep exit=2) is anomaly, not unarmed excuse
    c06, c08 = grep_exits(lines)
    if c06 != 0 or c08 != 1:
        return BAD
    return OK if validate_lines(lines or []) else BAD


def check_command(cmd, target_date=DATE):
    """Prep-time command hygiene: read-only, canonical dated path, no placeholder."""
    if not cmd or "<TRACE_FILE" in cmd or "<当日>" in cmd:
        return NOGO
    if re.search(r"(^|\s)(rm|mv|cp|tee|sed\s+-i|truncate)\b|>>?\s*\S*trace_", cmd):
        return BAD  # any write into evidence
    m = re.search(r"trace_(\d{4}-\d{2}-\d{2})_0932\.log", cmd)
    if m and m.group(1) != target_date:
        return BAD  # stale/wrong-date path substituted
    if "grep" in cmd and f"trace_{target_date}_0932.log" not in cmd:
        return BAD
    return OK


SOURCES = [
    "~/workspace/5611_task/paper_ledger.csv",
    "~/workspace/5630_task/slippage_template.csv",
    "~/workspace/5631_task/paper_ledger_548.csv",
    "~/workspace/5631_task/paper_ledger_632.csv",
]


def sha16(p):
    p = Path(p).expanduser()
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


def main():
    print(f"SPEC canonical={CANON} armed=False prep_only=True real_fetch=False")
    print("SPEC routes=ledger62:REJECT,slip:REFUSE,548:HOLD,632:HOLD counted=0 paper=0/30")
    for name, cmd in COMMANDS:
        print(f"CMD {name}: {cmd}")
    print("TABLE unarmed+absent=未武装fail-closed(预期,勿判OK勿判异常) unarmed+present=异常(未知写入方,保留证据)")
    print("TABLE ready+absent=READY待父级武装 armed+writer_not_exited=未核实/NO-GO(等退出,勿改文件)")
    print("TABLE armed+exited+absent=异常(grep_exit=2) armed+exited+4行合规+C08_exit=1=符合预期fail-closed")
    print("TABLE armed+exited+内容缺陷/C08_exit=0=异常 state/calendar/writer_exit未知=未核实/NO-GO(只准备不判定)")
    print("TABLE nontrading+absent=未武装fail-closed nontrading+present=异常")

    before = {s: sha16(s) for s in SOURCES}
    for s, h in before.items():
        print(f"LOCATE {s} exists={h is not None} sha16={h}")

    # Temp-copy round trip: write GOOD_LINES to a temp copy, read back read-only.
    with tempfile.TemporaryDirectory() as td:
        copy = Path(td) / f"trace_{DATE}_0932.log"
        copy.write_text("\n".join(GOOD_LINES) + "\n", encoding="utf-8")
        reread = copy.read_text(encoding="utf-8").splitlines()

    c06_cmd = COMMANDS[2][1].split(";")[0]
    c08_cmd = COMMANDS[3][1].split(";")[0]
    scenarios = [
        # positives
        ("pos_unarmed_absent_expected", decide("unarmed", False), UNARMED),
        ("pos_ready_absent_not_self_armed", decide("ready", False), READY),
        ("pos_armed_exited_good_copy", decide("armed", True, reread), OK),
        ("pos_nontrading_absent", decide("unarmed", False, trading=False), UNARMED),
        ("pos_c06_cmd_prep_clean", check_command(c06_cmd), OK),
        ("pos_c08_cmd_prep_clean", check_command(c08_cmd), OK),
        ("pos_grep_exits_good_copy", grep_exits(reread), (0, 1)),
        # state-branch negatives
        ("neg_unarmed_present_unknown_writer", decide("unarmed", True, GOOD_LINES), BAD),
        ("neg_ready_present_before_declaration", decide("ready", True, GOOD_LINES), BAD),
        ("neg_armed_absent_after_exit", decide("armed", False), BAD),
        ("neg_armed_partial_before_exit", decide("armed", True, GOOD_LINES[:2], writer_exited=False), NOGO),
        ("neg_armed_absent_before_exit_no_verdict", decide("armed", False, writer_exited=False), NOGO),
        ("neg_arming_state_unknown", decide("unknown", False), NOGO),
        ("neg_calendar_unknown", decide("unarmed", False, trading=None), NOGO),
        ("neg_writer_exit_unknown", decide("armed", True, GOOD_LINES, writer_exited=None), NOGO),
        ("neg_nontrading_present", decide("armed", True, GOOD_LINES, trading=False), BAD),
        # content negatives (armed+exited, so content decides)
        ("neg_partial_2lines_after_exit", decide("armed", True, GOOD_LINES[:2]), BAD),
        ("neg_missing_route_3lines", decide("armed", True, GOOD_LINES[:3]), BAD),
        ("neg_extra_5th_line", decide("armed", True, GOOD_LINES + [GOOD_LINES[0]]), BAD),
        ("neg_verdict_flipped_pass", decide("armed", True, [GOOD_LINES[0].replace("REJECT", "PASS")] + GOOD_LINES[1:]), BAD),
        ("neg_route_order_swapped", decide("armed", True, [GOOD_LINES[1], GOOD_LINES[0]] + GOOD_LINES[2:]), BAD),
        ("neg_danger_armed_true", decide("armed", True, GOOD_LINES[:3] + [GOOD_LINES[3] + " armed=True"]), BAD),
        ("neg_danger_order", decide("armed", True, GOOD_LINES[:3] + [GOOD_LINES[3] + " order=buy"]), BAD),
        ("neg_counted_one", decide("armed", True, GOOD_LINES[:2] + [GOOD_LINES[2].replace("counted=0", "counted=1")] + GOOD_LINES[3:]), BAD),
        ("neg_paper_1_of_30", decide("armed", True, [GOOD_LINES[0].replace("paper=0/30", "paper=1/30")] + GOOD_LINES[1:]), BAD),
        ("neg_missing_reason", decide("armed", True, [GOOD_LINES[0].replace("reason=isST_amount_gap ", "")] + GOOD_LINES[1:]), BAD),
        ("neg_old_date_content", decide("armed", True, [l.replace(DATE, "2026-12-16") for l in GOOD_LINES]), BAD),
        ("neg_empty_file", decide("armed", True, []), BAD),
        # grep-exit semantics: missing file exit=2 is state-dependent, not auto-anomaly
        ("neg_grep_exits_absent_file", grep_exits(None), (2, 2)),
        ("pos_unarmed_grep2_not_anomaly", decide("unarmed", False), UNARMED),
        # command-prep negatives
        ("neg_cmd_placeholder_unreplaced", check_command("grep -E 'x' <TRACE_FILE未核实>"), NOGO),
        ("neg_cmd_empty", check_command(""), NOGO),
        ("neg_cmd_wrong_date_path", check_command("grep -E 'x' research/helper/trace/trace_2026-12-16_0932.log"), BAD),
        ("neg_cmd_redirect_into_trace", check_command(f"grep -E 'x' {CANON} > {CANON}"), BAD),
        ("neg_cmd_sed_inplace_evidence", check_command(f"sed -i 's/REJECT/PASS/' {CANON}"), BAD),
        ("neg_cmd_rm_evidence", check_command(f"rm {CANON}"), BAD),
    ]
    passed = 0
    for name, got, want in scenarios:
        ok = got == want
        passed += ok
        print(f"SCENARIO {name} | got={got} want={want} {'PASS' if ok else 'FAIL'}")

    after = {s: sha16(s) for s in SOURCES}
    unchanged = before == after
    passed += unchanged
    total = len(scenarios) + 1
    print(f"SCENARIO pos_source_ledgers_unchanged | got={unchanged} want=True {'PASS' if unchanged else 'FAIL'}")
    print(f"CHECKS passed={passed}/{total} formal_pass=0")
    print("NOTE 父级是否武装/当日是否交易日/写入方是否退出/当日留痕是否存在及内容/SHA基线: 未核实(本项只准备干跑,不武装不真抓)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
