#!/usr/bin/env python3
"""5718 09:32留痕武装前终检清单副本干跑: 只清单不武装不真抓不写源账本.
Canonical (5713, NOT armed): research/helper/trace/trace_<YYYY-MM-DD>_0932.log
Core distinction: arming the TRACE writer != arming source-ledger writes;
four routes stay ledger62=REJECT, slip=REFUSE, 548=HOLD, 632=HOLD, counted=0.
State-dependent expectation: unarmed+absent = expected fail-closed;
armed-declared+absent = anomaly; unarmed+present = anomaly (unknown writer).
Only tempfile copies are written; source ledgers read for sha only. No network.
Exit 0 iff all checks pass.
"""
import hashlib, os, re, tempfile
from pathlib import Path

DATE = "2026-12-17"
CANON_DIR = "research/helper/trace"
ROUTES = ["ledger62", "slip", "548", "632"]
VERDICTS = ["REJECT", "REFUSE", "HOLD", "HOLD"]
REQUIRED = {
    "ledger62": ["verdict", "reason", "appended", "today_row", "counted_sum", "paper", "note"],
    "slip":     ["verdict", "reason", "exit", "measured_today", "counted_sum", "note"],
    "548":      ["verdict", "reason", "appended", "counted", "paper", "note"],
    "632":      ["verdict", "reason", "appended", "counted", "paper", "note"],
}
DANGER = ["armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1", "<TRACE_FILE"]
# Pre-arm gates: ALL must hold before parent may arm. Any False/None blocks arming.
GATES = ["canonical_dir_ready", "sole_writer_named", "verdicts_frozen",
         "source_sha_baseline", "trading_calendar_verified", "no_preexisting_file",
         "writer_no_order_capability", "postcheck_reader_readonly",
         "rollback_disable_path", "trace_vs_source_arming_separated"]
SOURCES = ["~/workspace/5611_task/paper_ledger.csv",
           "~/workspace/5630_task/slippage_template.csv",
           "~/workspace/5631_task/paper_ledger_548.csv",
           "~/workspace/5631_task/paper_ledger_632.csv"]
SOLE_WRITER = "daily-pick-0932-trace-writer"  # proposed name, actual identity 未核实

def canonical(date=DATE):
    return f"{CANON_DIR}/trace_{date}_0932.log"

def template_lines(date=DATE):
    return [
        f"{date} 09:32 route=ledger62 verdict=REJECT reason=source_write_not_armed appended=0 today_row=0 counted_sum=0 paper=0/30 note=isST_amount缺口HOLD未武装不落账",
        f"{date} 09:32 route=slip verdict=REFUSE reason=live_outside_or_stub_not_merged exit=2 measured_today=0 counted_sum=0 note=5648补丁未合入正式账本路径未定接口未核实不真抓",
        f"{date} 09:32 route=548 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=冻结至2027Q1无20列写入口",
        f"{date} 09:32 route=632 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=当日新信号未核实无20列写入口",
    ]

def content_ok(text, date=DATE):
    """5713 content rules, condensed: 4 routes in order, verdicts, fields, zeros, no danger."""
    if not text or not text.strip():
        return False
    if any(d in text for d in DANGER):
        return False
    lines = [l for l in text.strip().splitlines() if l.strip()]
    if len(lines) != 4:
        return False
    for line, route, verdict in zip(lines, ROUTES, VERDICTS):
        head = re.match(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) route=(\S+) ", line)
        if not head or head.groups() != (date, "09:32", route):
            return False
        kv = dict(re.findall(r"(\w+)=(\S+)", line))
        if kv.get("verdict") != verdict:
            return False
        if any(f not in kv or kv[f] == "" for f in REQUIRED[route]):
            return False
        if any(kv[f] != "0" for f in ("appended", "today_row", "counted_sum", "counted", "measured_today") if f in kv):
            return False
        if "paper" in kv and kv["paper"] != "0/30":
            return False
    return True

def evaluate(s):
    """State machine. Returns one of:
    未武装fail-closed / READY待父级武装 / 符合预期fail-closed / 异常 / 未核实/NO-GO
    s keys: phase(prearm|armed|postcheck), gates(dict), parent_declared(bool),
    writer, writers(int), trading_day(True/False/None), file_text(None=absent),
    file_date, clock_date, write_hhmm, writer_exited(bool), postcheck_hhmm,
    postcheck_readonly(bool), overwrite(bool), backfill(bool)"""
    gates = s.get("gates", {})
    # Unknown gate/calendar state can never justify arming or a pass.
    if s.get("trading_day") is None:
        return "未核实/NO-GO"
    if s["phase"] == "prearm":
        if s.get("file_text") is not None:
            return "异常"  # present before arming: unknown writer
        if any(gates.get(g) is None for g in GATES):
            return "未核实/NO-GO"
        if not all(gates.get(g) is True for g in GATES):
            return "未武装fail-closed"  # blocked gate: stay unarmed, absence expected
        if not s.get("parent_declared"):
            return "READY待父级武装"  # checklist green != armed; this task never arms
        return "READY待父级武装"
    # armed / postcheck phases from here: absence is now an anomaly, not expected.
    if not s.get("parent_declared"):
        return "异常"  # self-arming without parent declaration
    if any(gates.get(g) is not True for g in GATES):
        return "异常"  # armed despite a red/unknown gate
    if s.get("writers") != 1 or s.get("writer") != SOLE_WRITER:
        return "异常"  # sole-writer rule
    if s["trading_day"] is False:
        return "异常" if s.get("file_text") is not None else "未武装fail-closed"
    if s.get("overwrite") or s.get("backfill"):
        return "异常"  # O_EXCL create-once; never overwrite/backfill to fix evidence
    if s.get("file_text") is None:
        return "异常"  # armed-declared but absent after 09:32
    if s.get("file_date") != s.get("clock_date") or s.get("file_date") != DATE:
        return "异常"
    if s.get("write_hhmm") != "09:32":
        return "异常"  # proposed window: the 09:32 minute only (tolerance 未核实)
    if s["phase"] == "postcheck":
        if not s.get("writer_exited"):
            return "未核实/NO-GO"  # concurrent/partial read proves nothing
        if not s.get("postcheck_hhmm") or s["postcheck_hhmm"] <= "09:32":
            return "未核实/NO-GO"  # must be after writer exit, same day
        if not s.get("postcheck_readonly"):
            return "异常"  # checker must never edit the evidence
    return "符合预期fail-closed" if content_ok(s["file_text"]) else "异常"

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]

def main():
    checks = []
    def check(name, got, want):
        ok = got == want
        checks.append(ok)
        print(f"SCENARIO {name} | got={got} want={want} {'PASS' if ok else 'FAIL'}")

    print(f"SPEC canonical={canonical()} armed=False sole_writer_proposed={SOLE_WRITER} writer_identity=未核实")
    print("SPEC trace_arming!=source_arming routes=ledger62:REJECT,slip:REFUSE,548:HOLD,632:HOLD counted=0 paper=0/30")
    print(f"SPEC prearm_gates={','.join(GATES)}")
    print("SPEC sequence=prearm_all_gates->parent_declares->09:32_sole_writer_create_once(O_EXCL,4lines)->writer_exits->postcheck_readonly_same_day->immutable_archive")
    print("SPEC unarmed_absent=未武装fail-closed(预期) armed_absent=异常 unarmed_present=异常(未知写入方)")

    before = {s: sha(os.path.expanduser(s)) for s in SOURCES if os.path.exists(os.path.expanduser(s))}
    for s in SOURCES:
        print(f"LOCATE {s} exists={os.path.exists(os.path.expanduser(s))} sha16={before.get(s,'未核实')}")

    good = "\n".join(template_lines()) + "\n"
    all_gates = {g: True for g in GATES}
    base = dict(phase="postcheck", gates=dict(all_gates), parent_declared=True,
                writer=SOLE_WRITER, writers=1, trading_day=True, file_text=good,
                file_date=DATE, clock_date=DATE, write_hhmm="09:32",
                writer_exited=True, postcheck_hhmm="09:35", postcheck_readonly=True,
                overwrite=False, backfill=False)
    def S(**kw):
        d = dict(base); d.update(kw); return d

    with tempfile.TemporaryDirectory() as td:  # copies only
        copy = Path(td) / Path(canonical()).name
        copy.write_text(good, encoding="utf-8")
        copied = copy.read_text(encoding="utf-8")
        # --- positives ---
        check("pos_unarmed_absent_expected", evaluate(S(phase="prearm", parent_declared=False, file_text=None,
              gates={**all_gates, "canonical_dir_ready": False})), "未武装fail-closed")
        check("pos_prearm_all_gates_ready_not_armed", evaluate(S(phase="prearm", parent_declared=False, file_text=None)),
              "READY待父级武装")
        check("pos_armed_sole_writer_postcheck_copy", evaluate(S(file_text=copied)), "符合预期fail-closed")
        check("pos_trace_armed_source_still_zero", content_ok(copied) and "counted=0" in copied
              and "armed=True" not in copied, True)
        check("pos_nontrading_day_no_file", evaluate(S(trading_day=False, file_text=None)), "未武装fail-closed")
        # --- negatives: arming conditions ---
        check("neg_unarmed_but_file_present", evaluate(S(phase="prearm", parent_declared=False)), "异常")
        check("neg_self_arm_no_parent_declaration", evaluate(S(parent_declared=False)), "异常")
        for g in ("canonical_dir_ready", "sole_writer_named", "source_sha_baseline",
                  "writer_no_order_capability", "trace_vs_source_arming_separated"):
            check(f"neg_armed_despite_red_gate_{g}", evaluate(S(gates={**all_gates, g: False})), "异常")
        check("neg_prearm_gate_unknown", evaluate(S(phase="prearm", parent_declared=False, file_text=None,
              gates={**all_gates, "trading_calendar_verified": None})), "未核实/NO-GO")
        check("neg_calendar_unknown", evaluate(S(trading_day=None)), "未核实/NO-GO")
        check("neg_nontrading_day_file_present", evaluate(S(trading_day=False)), "异常")
        # --- negatives: writer ---
        check("neg_multiple_writers", evaluate(S(writers=2)), "异常")
        check("neg_wrong_writer", evaluate(S(writer="manual-backfill")), "异常")
        check("neg_overwrite_existing", evaluate(S(overwrite=True)), "异常")
        check("neg_backfill_old_date", evaluate(S(backfill=True, file_date="2026-12-16", clock_date=DATE)), "异常")
        check("neg_filename_clock_date_mismatch", evaluate(S(file_date="2026-12-16")), "异常")
        # --- negatives: timing / postcheck sequence ---
        check("neg_write_early_0931", evaluate(S(write_hhmm="09:31")), "异常")
        check("neg_write_late_0940", evaluate(S(write_hhmm="09:40")), "异常")
        check("neg_armed_but_absent", evaluate(S(file_text=None)), "异常")
        check("neg_postcheck_before_writer_exit", evaluate(S(writer_exited=False,
              file_text="\n".join(template_lines()[:2]))), "未核实/NO-GO")
        check("neg_postcheck_same_minute", evaluate(S(postcheck_hhmm="09:32")), "未核实/NO-GO")
        check("neg_postcheck_edits_evidence", evaluate(S(postcheck_readonly=False)), "异常")
        # --- negatives: content / source-arming confusion ---
        check("neg_source_counted_when_trace_armed", evaluate(S(file_text=good.replace("counted=0", "counted=1", 1))), "异常")
        check("neg_danger_armed_true", evaluate(S(file_text=good + "armed=True\n")), "异常")
        check("neg_danger_order", evaluate(S(file_text=good.replace("note=", "order=BUY note=", 1))), "异常")
        check("neg_missing_route", evaluate(S(file_text="\n".join(template_lines()[:3]))), "异常")
        check("neg_verdict_flipped", evaluate(S(file_text=good.replace("verdict=REJECT", "verdict=PASS", 1))), "异常")

    after = {s: sha(os.path.expanduser(s)) for s in SOURCES if os.path.exists(os.path.expanduser(s))}
    check("pos_source_ledgers_unchanged", before == after, True)
    print(f"CHECKS passed={sum(checks)}/{len(checks)} formal_pass=0")
    print("NOTE 父级是否武装/实际写入方身份/当日留痕是否存在/交易日历/写入容差: 未核实(本项只清单干跑,不武装不真抓)")
    return 0 if all(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
