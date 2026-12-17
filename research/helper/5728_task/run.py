#!/usr/bin/env python3
"""5728: 09:32 trace writer minimal-design mock dry-run (copy only).

Design under test (5718 sole writer x 5723 post-check expectation):
  write_trace(root, date, clock_date, clock_hhmm, writer_id,
              armed_declared, trading_day, rows) -> (status, detail)
  - Caller never supplies a path: writer derives canonical
    trace_<date>_0932.log under root (mock root = temp copy dir only).
  - Caller supplies structured rows; writer validates against the frozen
    5713 spec (route order, verdicts, required fields, counted/paper zero,
    no danger strings) and renders lines itself. Any defect -> refuse,
    create nothing.
  - Atomic create-once: write tmp in same dir -> fsync tmp -> os.link(tmp,
    target) (fails if target exists, target appears complete or not at
    all) -> unlink tmp -> fsync dir. Never overwrite/append.
  - armed_declared=True here is a mock simulation parameter only: this run
    does not arm anything, install a writer, create the canonical dir,
    fetch data, write source ledgers, or place orders. No network.
Deterministic output (template date 2026-12-17, no wall-clock timestamp).
"""
import copy
import hashlib
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

DATE = "2026-12-17"  # template date; real date/calendar unverified here
SOLE_WRITER = "daily-pick-0932-trace-writer"  # 5718 proposed name; actual identity unverified
CANON = f"research/helper/trace/trace_{DATE}_0932.log"
ROUTES = ["ledger62", "slip", "548", "632"]
VERDICTS = {"ledger62": "REJECT", "slip": "REFUSE", "548": "HOLD", "632": "HOLD"}
# Frozen per-route field set + render order (5713). Values pinned where fail-closed.
FIELDS = {
    "ledger62": ["appended", "today_row", "counted_sum", "paper"],
    "slip": ["exit", "measured_today", "counted_sum"],
    "548": ["appended", "counted", "paper"],
    "632": ["appended", "counted", "paper"],
}
PINNED = {"appended": "0", "today_row": "0", "counted": "0", "counted_sum": "0",
          "measured_today": "0", "paper": "0/30", "exit": "none"}
DANGER = ["armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1", "<TRACE_FILE"]
TOKEN = re.compile(r"^[A-Za-z0-9_./-]+$")  # reason/note: single token, no space/newline injection

GOOD_ROWS = [
    {"route": "ledger62", "verdict": "REJECT", "reason": "isST_amount_gap",
     "appended": "0", "today_row": "0", "counted_sum": "0", "paper": "0/30", "note": "fail_closed"},
    {"route": "slip", "verdict": "REFUSE", "reason": "no_measured_leg",
     "exit": "none", "measured_today": "0", "counted_sum": "0", "note": "fail_closed"},
    {"route": "548", "verdict": "HOLD", "reason": "no_fresh_disclosure",
     "appended": "0", "counted": "0", "paper": "0/30", "note": "fail_closed"},
    {"route": "632", "verdict": "HOLD", "reason": "no_new_signal",
     "appended": "0", "counted": "0", "paper": "0/30", "note": "fail_closed"},
]
EXPECTED_LINES = [
    f"{DATE} 09:32 route=ledger62 verdict=REJECT reason=isST_amount_gap appended=0 today_row=0 counted_sum=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=slip verdict=REFUSE reason=no_measured_leg exit=none measured_today=0 counted_sum=0 note=fail_closed",
    f"{DATE} 09:32 route=548 verdict=HOLD reason=no_fresh_disclosure appended=0 counted=0 paper=0/30 note=fail_closed",
    f"{DATE} 09:32 route=632 verdict=HOLD reason=no_new_signal appended=0 counted=0 paper=0/30 note=fail_closed",
]

WRITTEN = "written_mock"
REFUSED = "refused"
NOGO = "未核实/NO-GO"


def validate_rows(rows):
    """Return error code or None. Strict: exact routes/order/keys/pinned values."""
    if not isinstance(rows, list) or len(rows) != 4:
        return "row_count"
    for row, route in zip(rows, ROUTES):
        if not isinstance(row, dict):
            return "row_type"
        want_keys = {"route", "verdict", "reason", "note", *FIELDS[route]}
        if set(row) != want_keys:
            return f"keys_{route}"
        if row["route"] != route:
            return "route_order"
        if row["verdict"] != VERDICTS[route]:
            return f"verdict_{route}"
        for k in FIELDS[route]:
            if row[k] != PINNED[k]:
                return f"pinned_{route}_{k}"
        for k in ("reason", "note"):
            v = row[k]
            if not isinstance(v, str) or not TOKEN.match(v):
                return f"token_{route}_{k}"
        text = " ".join(f"{k}={v}" for k, v in row.items())
        if any(d in text for d in DANGER):
            return f"danger_{route}"
    return None


def render(date, rows):
    lines = []
    for row in rows:
        route = row["route"]
        fields = " ".join(f"{k}={row[k]}" for k in FIELDS[route])
        lines.append(f"{date} 09:32 route={route} verdict={row['verdict']} "
                     f"reason={row['reason']} {fields} note={row['note']}")
    return "\n".join(lines) + "\n"


def write_trace(root, date=DATE, clock_date=DATE, clock_hhmm="09:32",
                writer_id=SOLE_WRITER, armed_declared=True, trading_day=True,
                rows=None, _failpoint=None):
    """Mock writer. Returns (status, detail); writes only under root (temp copy).

    armed_declared/trading_day: True/False/None(unknown). Unknown -> NO-GO,
    False -> refused. Nothing is created on any refusal.
    _failpoint='after_tmp' simulates a crash after tmp write, before link.
    """
    if armed_declared is None or trading_day is None:
        return (NOGO, "state_unknown")
    if armed_declared is not True:
        return (REFUSED, "unarmed_no_parent_declaration")
    if trading_day is not True:
        return (REFUSED, "non_trading_day")
    if writer_id != SOLE_WRITER:
        return (REFUSED, "not_sole_writer")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except (ValueError, TypeError):
        return (REFUSED, "bad_date")  # also blocks path traversal: path is derived
    if date != clock_date:
        return (REFUSED, "date_clock_mismatch")
    if clock_hhmm != "09:32":  # tolerance unverified: strict minute (5718)
        return (REFUSED, "clock_not_0932")
    err = validate_rows(GOOD_ROWS if rows is None else rows)
    if err:
        return (REFUSED, err)

    root = Path(root)
    target = root / f"trace_{date}_0932.log"
    tmp = root / f".trace_{date}_0932.log.tmp-{writer_id}"
    if target.exists():
        return (REFUSED, "preexisting_preserve_evidence")
    # Atomic create-once: complete tmp + fsync, then link (atomic appearance,
    # fails if target appeared meanwhile), unlink tmp, fsync dir.
    with open(tmp, "x", encoding="utf-8") as f:
        f.write(render(date, GOOD_ROWS if rows is None else rows))
        f.flush()
        os.fsync(f.fileno())
    if _failpoint == "after_tmp":
        return (REFUSED, "crash_after_tmp_simulated")  # tmp orphan, target absent
    try:
        os.link(tmp, target)
    except FileExistsError:
        tmp.unlink()
        return (REFUSED, "preexisting_preserve_evidence")
    tmp.unlink()
    dfd = os.open(root, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    return (WRITTEN, target.name)


def postcheck_5723(lines):
    """5723 armed+exited expectation on the mock product: OK iff canonical."""
    if lines != EXPECTED_LINES:
        return "异常"
    pat = re.compile(rf"{DATE} 09:32 route=(ledger62|slip|548|632) verdict=")
    c06 = 0 if sum(bool(pat.search(l)) for l in lines) == 4 else 1
    c08 = 0 if any(d in l for l in lines for d in DANGER if d != "<TRACE_FILE") else 1
    return "符合预期fail-closed" if (c06, c08) == (0, 1) else "异常"


SOURCES = [
    "~/workspace/5611_task/paper_ledger.csv",
    "~/workspace/5630_task/slippage_template.csv",
    "~/workspace/5631_task/paper_ledger_548.csv",
    "~/workspace/5631_task/paper_ledger_632.csv",
]


def sha16(p):
    p = Path(p).expanduser()
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


def mut(idx, key, value):
    rows = copy.deepcopy(GOOD_ROWS)
    if value is ...:
        del rows[idx][key]
    else:
        rows[idx][key] = value
    return rows


def main():
    print(f"SPEC canonical={CANON} sole_writer={SOLE_WRITER}(拟名,实际身份未核实) armed=False mock_only=True real_fetch=False")
    print("IFACE write_trace(root,date,clock_date,clock_hhmm,writer_id,armed_declared,trading_day,rows)->(status,detail) caller_supplies_no_path")
    print("IFACE rows=结构化四路dict;写入方按5713冻结规格校验后自行渲染,verdict/字段值不可由调用方翻转")
    print("ATOMIC tmp同目录(O_EXCL)->write+fsync->os.link(tmp,target)(已存在即失败,出现即完整)->unlink tmp->fsync目录;禁覆盖/追加")
    print("REFUSE 未武装/非交易日/非唯一写入方/时钟非09:32/日期不符/四路任一缺陷/目标已存在 -> 不创建任何文件;状态未知->未核实/NO-GO")
    print("SPEC routes=ledger62:REJECT,slip:REFUSE,548:HOLD,632:HOLD counted=0 paper=0/30")

    before = {s: sha16(s) for s in SOURCES}
    for s, h in before.items():
        print(f"LOCATE {s} exists={h is not None} sha16={h}")

    results = []

    def record(name, got, want):
        results.append((name, got, want))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        seq = [0]

        def fresh():
            seq[0] += 1
            d = td / f"case{seq[0]:02d}"
            d.mkdir()
            return d

        def target_of(d):
            return d / f"trace_{DATE}_0932.log"

        def refuse_case(name, want_status, **kw):
            d = fresh()
            status, detail = write_trace(d, **kw)
            clean = not target_of(d).exists() and not list(d.iterdir())
            record(name, (status, clean), (want_status, True))

        # --- positives: mock write + 5723 post-check expectation ---
        d = fresh()
        status, _ = write_trace(d)
        lines = target_of(d).read_text(encoding="utf-8").splitlines() if target_of(d).exists() else []
        record("pos_mock_write_complete", (status, len(lines)), (WRITTEN, 4))
        record("pos_product_matches_5723_expectation", postcheck_5723(lines), "符合预期fail-closed")
        record("pos_render_deterministic_exact", lines, EXPECTED_LINES)
        record("pos_no_tmp_leftover", [p.name for p in d.iterdir()], [target_of(d).name])
        # create-once: second write refused, original bytes preserved
        orig = target_of(d).read_bytes()
        status2, detail2 = write_trace(d)
        record("pos_second_write_refused_preserves",
               (status2, detail2, target_of(d).read_bytes() == orig),
               (REFUSED, "preexisting_preserve_evidence", True))
        # crash after tmp: canonical target never appears partial (atomic visibility)
        d = fresh()
        status3, _ = write_trace(d, _failpoint="after_tmp")
        record("pos_crash_before_link_target_absent",
               (status3, target_of(d).exists(), len(list(d.glob(".trace_*.tmp-*")))),
               (REFUSED, False, 1))  # orphan tmp only; post-check sees absence, not partial
        # preexisting unknown-writer file: refused, evidence byte-preserved
        d = fresh()
        target_of(d).write_text("unknown writer evidence\n", encoding="utf-8")
        status4, _ = write_trace(d)
        record("pos_preexisting_evidence_preserved",
               (status4, target_of(d).read_text(encoding="utf-8")),
               (REFUSED, "unknown writer evidence\n"))

        # --- negatives: state / writer / clock / date gates (create nothing) ---
        refuse_case("neg_unarmed", REFUSED, armed_declared=False)
        refuse_case("neg_arming_unknown", NOGO, armed_declared=None)
        refuse_case("neg_non_trading_day", REFUSED, trading_day=False)
        refuse_case("neg_calendar_unknown", NOGO, trading_day=None)
        refuse_case("neg_wrong_writer", REFUSED, writer_id="manual-operator")
        refuse_case("neg_second_writer", REFUSED, writer_id="daily-pick-0932-trace-writer-2")
        refuse_case("neg_empty_writer", REFUSED, writer_id="")
        refuse_case("neg_early_0931", REFUSED, clock_hhmm="09:31")
        refuse_case("neg_late_0940", REFUSED, clock_hhmm="09:40")
        refuse_case("neg_date_clock_mismatch", REFUSED, clock_date="2026-12-16")
        refuse_case("neg_bad_date_format", REFUSED, date="20261217", clock_date="20261217")
        refuse_case("neg_date_traversal", REFUSED, date="../2026-12-17", clock_date="../2026-12-17")

        # --- negatives: four-route payload defects (create nothing) ---
        refuse_case("neg_missing_route_3rows", REFUSED, rows=copy.deepcopy(GOOD_ROWS[:3]))
        refuse_case("neg_extra_route_5rows", REFUSED, rows=copy.deepcopy(GOOD_ROWS + [GOOD_ROWS[0]]))
        swapped = copy.deepcopy(GOOD_ROWS)
        swapped[0], swapped[1] = swapped[1], swapped[0]
        refuse_case("neg_route_order_swapped", REFUSED, rows=swapped)
        refuse_case("neg_verdict_flipped_pass", REFUSED, rows=mut(0, "verdict", "PASS"))
        refuse_case("neg_counted_one_548", REFUSED, rows=mut(2, "counted", "1"))
        refuse_case("neg_counted_sum_one_62", REFUSED, rows=mut(0, "counted_sum", "1"))
        refuse_case("neg_paper_1_of_30", REFUSED, rows=mut(3, "paper", "1/30"))
        refuse_case("neg_appended_one", REFUSED, rows=mut(0, "appended", "1"))
        refuse_case("neg_today_row_one", REFUSED, rows=mut(0, "today_row", "1"))
        refuse_case("neg_measured_today_one", REFUSED, rows=mut(1, "measured_today", "1"))
        refuse_case("neg_missing_reason", REFUSED, rows=mut(0, "reason", ...))
        refuse_case("neg_empty_reason", REFUSED, rows=mut(0, "reason", ""))
        refuse_case("neg_missing_note", REFUSED, rows=mut(2, "note", ...))
        refuse_case("neg_missing_slip_exit", REFUSED, rows=mut(1, "exit", ...))
        refuse_case("neg_extra_key_order", REFUSED, rows=mut(3, "order", "buy"))
        refuse_case("neg_danger_note_armed_true", REFUSED, rows=mut(3, "note", "armed=True"))
        refuse_case("neg_placeholder_reason", REFUSED, rows=mut(0, "reason", "<TRACE_FILE未核实>"))
        refuse_case("neg_newline_injection_reason", REFUSED,
                    rows=mut(0, "reason", "gap\n2026-12-17 09:32 route=632 verdict=PASS"))
        refuse_case("neg_space_field_injection_note", REFUSED,
                    rows=mut(2, "note", "ok counted=1"))
        refuse_case("neg_rows_not_list", REFUSED, rows="ledger62 REJECT")

    passed = 0
    for name, got, want in results:
        ok = got == want
        passed += ok
        print(f"SCENARIO {name} | got={got} want={want} {'PASS' if ok else 'FAIL'}")

    after = {s: sha16(s) for s in SOURCES}
    unchanged = before == after
    passed += unchanged
    total = len(results) + 1
    print(f"SCENARIO pos_source_ledgers_unchanged | got={unchanged} want=True {'PASS' if unchanged else 'FAIL'}")
    print(f"CHECKS passed={passed}/{total} formal_pass=0")
    print("NOTE 父级是否武装/实际写入方身份与权限/canonical目录/当日交易日历/写入容差/孤儿tmp处置/停用路径: 未核实(本项只副本mock,不武装不真抓不写源账本)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
