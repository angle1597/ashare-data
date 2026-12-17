#!/usr/bin/env python3
"""5733: 09:32 trace writer (5728) x post-check decide (5723) integration mock.

Writer product/refusal/crash states are fed into the 5723 state-dependent
decision branches on temp copies only. armed=True is a mock parameter only:
nothing is armed, installed, fetched, or written to source ledgers. No network.
Fields/verdicts/branches copied from 5728_task/report.md + run.py and
5723_task/report.md + run.py (pulled via PAT helper 2026-12-17).
Deterministic output (template date 2026-12-17, no wall-clock timestamp).
"""
import copy, hashlib, os, re, tempfile
from datetime import datetime
from pathlib import Path

DATE = "2026-12-17"
SOLE_WRITER = "daily-pick-0932-trace-writer"  # 5718 proposed; identity unverified
ROUTES = ["ledger62", "slip", "548", "632"]
VERDICTS = {"ledger62": "REJECT", "slip": "REFUSE", "548": "HOLD", "632": "HOLD"}
FIELDS = {"ledger62": ["appended", "today_row", "counted_sum", "paper"],
          "slip": ["exit", "measured_today", "counted_sum"],
          "548": ["appended", "counted", "paper"],
          "632": ["appended", "counted", "paper"]}
PINNED = {"appended": "0", "today_row": "0", "counted": "0", "counted_sum": "0",
          "measured_today": "0", "paper": "0/30", "exit": "none"}
DANGER = ["armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1", "<TRACE_FILE"]
TOKEN = re.compile(r"^[A-Za-z0-9_./-]+$")
GOOD_ROWS = [
    {"route": "ledger62", "verdict": "REJECT", "reason": "isST_amount_gap",
     "appended": "0", "today_row": "0", "counted_sum": "0", "paper": "0/30", "note": "fail_closed"},
    {"route": "slip", "verdict": "REFUSE", "reason": "no_measured_leg",
     "exit": "none", "measured_today": "0", "counted_sum": "0", "note": "fail_closed"},
    {"route": "548", "verdict": "HOLD", "reason": "no_fresh_disclosure",
     "appended": "0", "counted": "0", "paper": "0/30", "note": "fail_closed"},
    {"route": "632", "verdict": "HOLD", "reason": "no_new_signal",
     "appended": "0", "counted": "0", "paper": "0/30", "note": "fail_closed"}]
EXPECTED = [
    f"{DATE} 09:32 route=ledger62 verdict=REJECT reason=isST_amount_gap appended=0 today_row=0 counted_sum=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=slip verdict=REFUSE reason=no_measured_leg exit=none measured_today=0 counted_sum=0 note=fail_closed",
    f"{DATE} 09:32 route=548 verdict=HOLD reason=no_fresh_disclosure appended=0 counted=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=632 verdict=HOLD reason=no_new_signal appended=0 counted=0 paper=0/30 note=fail_closed"]
REQUIRED = {"ledger62": ["appended=0", "today_row=0", "counted_sum=0", "paper=0/30"],
            "slip": ["exit=", "measured_today=0", "counted_sum=0"],
            "548": ["appended=0", "counted=0", "paper=0/30"],
            "632": ["appended=0", "counted=0", "paper=0/30"]}
WRITTEN, REFUSED = "written_mock", "refused"
UNARMED, READY, OK, BAD, NOGO = "未武装fail-closed", "READY待父级武装", "符合预期fail-closed", "异常", "未核实/NO-GO"

# ---- 5728 writer (condensed, same gates/atomic create-once) ----
def validate_rows(rows):
    if not isinstance(rows, list) or len(rows) != 4:
        return "row_count"
    for row, route in zip(rows, ROUTES):
        if not isinstance(row, dict) or set(row) != {"route", "verdict", "reason", "note", *FIELDS[route]}:
            return f"keys_{route}"
        if row["route"] != route:
            return "route_order"
        if row["verdict"] != VERDICTS[route]:
            return f"verdict_{route}"
        for k in FIELDS[route]:
            if row[k] != PINNED[k]:
                return f"pinned_{route}_{k}"
        for k in ("reason", "note"):
            if not isinstance(row[k], str) or not TOKEN.match(row[k]):
                return f"token_{route}_{k}"
        if any(d in " ".join(f"{k}={v}" for k, v in row.items()) for d in DANGER):
            return f"danger_{route}"
    return None

def render(rows):
    return "\n".join(
        f"{DATE} 09:32 route={r['route']} verdict={r['verdict']} reason={r['reason']} "
        + " ".join(f"{k}={r[k]}" for k in FIELDS[r["route"]]) + f" note={r['note']}"
        for r in rows) + "\n"

def write_trace(root, clock_hhmm="09:32", writer_id=SOLE_WRITER,
                armed_declared=True, trading_day=True, rows=None, _failpoint=None):
    if armed_declared is None or trading_day is None:
        return (NOGO, "state_unknown")
    if armed_declared is not True:
        return (REFUSED, "unarmed_no_parent_declaration")
    if trading_day is not True:
        return (REFUSED, "non_trading_day")
    if writer_id != SOLE_WRITER:
        return (REFUSED, "not_sole_writer")
    if clock_hhmm != "09:32":
        return (REFUSED, "clock_not_0932")
    err = validate_rows(GOOD_ROWS if rows is None else rows)
    if err:
        return (REFUSED, err)
    root = Path(root); target = root / f"trace_{DATE}_0932.log"
    tmp = root / f".trace_{DATE}_0932.log.tmp-{writer_id}"
    if target.exists():
        return (REFUSED, "preexisting_preserve_evidence")
    with open(tmp, "x", encoding="utf-8") as f:
        f.write(render(GOOD_ROWS if rows is None else rows)); f.flush(); os.fsync(f.fileno())
    if _failpoint == "after_tmp":
        return (REFUSED, "crash_after_tmp_simulated")
    try:
        os.link(tmp, target)
    except FileExistsError:
        tmp.unlink(); return (REFUSED, "preexisting_preserve_evidence")
    tmp.unlink()
    dfd = os.open(root, os.O_RDONLY)
    try: os.fsync(dfd)
    finally: os.close(dfd)
    return (WRITTEN, target.name)

# ---- 5723 checker (same decide/grep/validate/command branches) ----
def validate_lines(lines):
    if len(lines) != 4 or any(d in "\n".join(lines) for d in DANGER):
        return False
    for line, route in zip(lines, ROUTES):
        if not line.startswith(f"{DATE} 09:32 route={route} verdict={VERDICTS[route]} reason="):
            return False
        if " note=" not in line or any(r not in line for r in REQUIRED[route]):
            return False
    return True

def grep_exits(lines):
    if lines is None:
        return (2, 2)
    pat = re.compile(rf"{DATE} 09:32 route=(ledger62|slip|548|632) verdict=")
    return (0 if any(pat.search(l) for l in lines) else 1,
            0 if any(d in l for l in lines for d in DANGER if d != "<TRACE_FILE") else 1)

def decide(state, present, lines=None, writer_exited=True, trading=True):
    if state == "unknown" or trading is None or (state == "armed" and writer_exited is None):
        return NOGO
    if not trading:
        return BAD if present else UNARMED
    if state in ("unarmed", "ready"):
        return BAD if present else (READY if state == "ready" else UNARMED)
    if not writer_exited:
        return NOGO
    if not present:
        return BAD
    c06, c08 = grep_exits(lines)
    if c06 != 0 or c08 != 1:
        return BAD
    return OK if validate_lines(lines or []) else BAD

def check_command(cmd):
    if not cmd or "<TRACE_FILE" in cmd or "<当日>" in cmd:
        return NOGO
    if re.search(r"(^|\s)(rm|mv|cp|tee|sed\s+-i|truncate)\b|>>?\s*\S*trace_", cmd):
        return BAD
    m = re.search(r"trace_(\d{4}-\d{2}-\d{2})_0932\.log", cmd)
    if m and m.group(1) != DATE:
        return BAD
    if "grep" in cmd and f"trace_{DATE}_0932.log" not in cmd:
        return BAD
    return OK

SOURCES = ["~/workspace/5611_task/paper_ledger.csv", "~/workspace/5630_task/slippage_template.csv",
           "~/workspace/5631_task/paper_ledger_548.csv", "~/workspace/5631_task/paper_ledger_632.csv"]
def sha16(p):
    p = Path(p).expanduser()
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None
def mut(i, k, v):
    rows = copy.deepcopy(GOOD_ROWS)
    if v is ...: del rows[i][k]
    else: rows[i][k] = v
    return rows

def main():
    print(f"SPEC integration=5728_writer_x_5723_decide canonical=research/helper/trace/trace_{DATE}_0932.log armed=False mock_only=True real_fetch=False")
    print("SPEC routes=ledger62:REJECT,slip:REFUSE,548:HOLD,632:HOLD counted=0 paper=0/30")
    print("FLOW writer_status+fs_state -> decide(state,present,lines,writer_exited,trading); writer_refused!=checker_pass")
    before = {s: sha16(s) for s in SOURCES}
    for s, h in before.items():
        print(f"LOCATE {s} exists={h is not None} sha16={h}")
    results = []
    def rec(name, got, want): results.append((name, got, want))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td); n = [0]
        def fresh():
            n[0] += 1; d = td / f"c{n[0]}"; d.mkdir(); return d
        def state_of(d):
            t = d / f"trace_{DATE}_0932.log"
            lines = t.read_text(encoding="utf-8").splitlines() if t.exists() else None
            return t.exists(), lines, sorted(p.name for p in d.iterdir())

        # P: armed mock write -> armed+exited checker OK (only OK branch)
        d = fresh(); st, _ = write_trace(d); pres, lines, names = state_of(d)
        rec("pos_write_then_armed_exited_ok", (st, decide("armed", pres, lines), grep_exits(lines), lines == EXPECTED, names),
            (WRITTEN, OK, (0, 1), True, [f"trace_{DATE}_0932.log"]))
        # same product, checker timing/state variants must NOT be OK
        rec("neg_good_file_writer_not_exited", decide("armed", pres, lines, writer_exited=False), NOGO)
        rec("neg_good_file_writer_exit_unknown", decide("armed", pres, lines, writer_exited=None), NOGO)
        rec("neg_good_file_unarmed_state", decide("unarmed", pres, lines), BAD)
        rec("neg_good_file_ready_state", decide("ready", pres, lines), BAD)
        rec("neg_good_file_nontrading", decide("armed", pres, lines, trading=False), BAD)
        rec("neg_good_file_state_unknown", decide("unknown", pres, lines), NOGO)
        rec("neg_good_file_calendar_unknown", decide("armed", pres, lines, trading=None), NOGO)
        # second write refused, bytes preserved, checker still OK
        raw = (d / f"trace_{DATE}_0932.log").read_bytes()
        st2, det2 = write_trace(d); pres, lines, _ = state_of(d)
        rec("pos_second_write_refused_bytes_kept_still_ok",
            (st2, det2, (d / f"trace_{DATE}_0932.log").read_bytes() == raw, decide("armed", pres, lines)),
            (REFUSED, "preexisting_preserve_evidence", True, OK))
        # post-write tampering: writer was good, checker must catch
        for name, fn in [
            ("neg_tamper_counted_one", lambda L: L[:2] + [L[2].replace("counted=0", "counted=1")] + L[3:]),
            ("neg_tamper_danger_armed_true", lambda L: L[:3] + [L[3].replace("note=fail_closed", "note=armed=True")]),
            ("neg_tamper_truncate_2lines", lambda L: L[:2]),
            ("neg_tamper_extra_5th_line", lambda L: L + [L[3]]),
            ("neg_tamper_old_date", lambda L: [l.replace(DATE, "2026-12-16") for l in L]),
            ("neg_tamper_verdict_pass", lambda L: [L[0].replace("REJECT", "PASS")] + L[1:]),
            ("neg_tamper_empty_file", lambda L: []),
        ]:
            d = fresh(); write_trace(d)
            (d / f"trace_{DATE}_0932.log").write_text("\n".join(fn(EXPECTED)) + ("\n" if fn(EXPECTED) else ""), encoding="utf-8")
            pres, lines, _ = state_of(d)
            rec(name, decide("armed", pres, lines), BAD)

        # refusal branches: nothing created; checker verdict depends on state
        refusal_cases = [
            ("unarmed", dict(armed_declared=False), "unarmed", UNARMED),
            ("nontrading", dict(trading_day=False), "armed", UNARMED),  # trading=False below
            ("wrong_writer", dict(writer_id="manual"), "armed", BAD),
            ("clock_0931", dict(clock_hhmm="09:31"), "armed", BAD),
            ("clock_0940", dict(clock_hhmm="09:40"), "armed", BAD),
            ("verdict_flip_rows", dict(rows=mut(0, "verdict", "PASS")), "armed", BAD),
            ("counted_one_rows", dict(rows=mut(2, "counted", "1")), "armed", BAD),
            ("danger_note_rows", dict(rows=mut(3, "note", "armed=True")), "armed", BAD),
            ("missing_slip_exit_rows", dict(rows=mut(1, "exit", ...)), "armed", BAD),
            ("paper_1of30_rows", dict(rows=mut(3, "paper", "1/30")), "armed", BAD),
        ]
        for name, kw, cstate, want in refusal_cases:
            d = fresh(); st, _ = write_trace(d, **kw); pres, lines, names = state_of(d)
            trading = False if name == "nontrading" else True
            rec(f"refuse_{name}_absent_checker", (st, pres, names, grep_exits(lines),
                decide(cstate, pres, lines, trading=trading)), (REFUSED, False, [], (2, 2), want))
        # refused product under unarmed checker is expected absence, never OK
        d = fresh(); write_trace(d, rows=mut(0, "verdict", "PASS")); pres, lines, _ = state_of(d)
        rec("refuse_bad_rows_unarmed_checker_not_ok", decide("unarmed", pres, lines), UNARMED)
        rec("refuse_bad_rows_ready_checker", decide("ready", pres, lines), READY)
        # unknown-state writer NO-GO + checker NO-GO, nothing created
        for name, kw in [("armed_unknown", dict(armed_declared=None)),
                         ("calendar_unknown", dict(trading_day=None))]:
            d = fresh(); st, _ = write_trace(d, **kw); pres, lines, names = state_of(d)
            rec(f"nogo_{name}_both_sides", (st, pres, names, decide("unknown", pres, lines)),
                (NOGO, False, [], NOGO))
        # crash after tmp: canonical absent, orphan tmp invisible to checker
        d = fresh(); st, det = write_trace(d, _failpoint="after_tmp"); pres, lines, names = state_of(d)
        rec("crash_after_tmp_armed_exited_bad", (st, det, pres, len(names), decide("armed", pres, lines)),
            (REFUSED, "crash_after_tmp_simulated", False, 1, BAD))
        rec("crash_after_tmp_not_exited_nogo", decide("armed", pres, lines, writer_exited=False), NOGO)
        # preexisting unknown file: writer preserves, checker BAD in both states
        d = fresh(); t = d / f"trace_{DATE}_0932.log"; t.write_text("unknown writer\n", encoding="utf-8")
        st, det = write_trace(d); pres, lines, _ = state_of(d)
        rec("preexisting_unknown_preserved_checker_bad",
            (st, t.read_text(encoding="utf-8"), decide("unarmed", pres, lines), decide("armed", pres, lines)),
            (REFUSED, "unknown writer\n", BAD, BAD))
        # preexisting byte-identical good file: writer refuses, checker content-OK
        # but provenance unverified (checker cannot prove sole-writer origin)
        d = fresh(); t = d / f"trace_{DATE}_0932.log"
        t.write_text("\n".join(EXPECTED) + "\n", encoding="utf-8")
        st, _ = write_trace(d); pres, lines, _ = state_of(d)
        rec("preexisting_identical_writer_refuses_checker_content_ok_provenance_unverified",
            (st, decide("armed", pres, lines)), (REFUSED, OK))
        # command hygiene on the canonical product path
        canon = f"research/helper/trace/trace_{DATE}_0932.log"
        rec("cmd_c06_canonical_ok", check_command(f"grep -E '{DATE} 09:32 route=(ledger62|slip|548|632) verdict=' {canon}"), OK)
        rec("cmd_placeholder_nogo", check_command("grep -E x <TRACE_FILE>"), NOGO)
        rec("cmd_sed_i_bad", check_command(f"sed -i s/x/y/ {canon}"), BAD)
        rec("cmd_wrong_date_bad", check_command("grep -E x research/helper/trace/trace_2026-12-16_0932.log"), BAD)
        rec("cmd_redirect_write_bad", check_command(f"echo x >> {canon}"), BAD)

    after = {s: sha16(s) for s in SOURCES}
    rec("pos_source_ledgers_sha_unchanged", after == before, True)
    passed = 0
    for name, got, want in results:
        ok = got == want; passed += ok
        print(f"SCENARIO {name} got={got!r} want={want!r} {'PASS' if ok else 'FAIL'}")
    print(f"SUMMARY checks={len(results)} passed={passed}/{len(results)} formal_pass=0 armed=False real_fetch=False source_ledgers_written=False")
    return 0 if passed == len(results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
