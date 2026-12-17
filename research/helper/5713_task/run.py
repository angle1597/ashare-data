#!/usr/bin/env python3
"""5713 09:32留痕命名规范定版清单副本干跑: 只清单不武装不真抓不写源账本.
Canonical (proposed, NOT armed): research/helper/trace/trace_<YYYY-MM-DD>_0932.log
Four routes (5698/5703 templates): ledger62=REJECT, slip=REFUSE, 548=HOLD, 632=HOLD.
Only tempfile copies are written; source ledgers (if present) are read for sha only.
No network. Exit 0 iff all checks pass.
"""
import hashlib, os, re, tempfile
from pathlib import Path

DATE = "2026-12-17"
CANON_DIR = "research/helper/trace"
NAME_RE = re.compile(r"^trace_(\d{4}-\d{2}-\d{2})_0932\.log$")
ROUTES = ["ledger62", "slip", "548", "632"]
VERDICTS = ["REJECT", "REFUSE", "HOLD", "HOLD"]
REQUIRED = {  # common + route-specific, from 5698/5703 template lines
    "ledger62": ["verdict", "reason", "appended", "today_row", "counted_sum", "paper", "note"],
    "slip":     ["verdict", "reason", "exit", "measured_today", "counted_sum", "note"],
    "548":      ["verdict", "reason", "appended", "counted", "paper", "note"],
    "632":      ["verdict", "reason", "appended", "counted", "paper", "note"],
}
DANGER = ["armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1",
          "<TRACE_FILE", "未核实>"]
SOURCES = [  # 5708 local source ledgers, read-only sha check only
    "~/workspace/5611_task/paper_ledger.csv",
    "~/workspace/5630_task/slippage_template.csv",
    "~/workspace/5631_task/paper_ledger_548.csv",
    "~/workspace/5631_task/paper_ledger_632.csv",
]

def canonical(date=DATE):
    return f"{CANON_DIR}/trace_{date}_0932.log"

def template_lines(date=DATE):
    return [
        f"{date} 09:32 route=ledger62 verdict=REJECT reason=source_write_not_armed appended=0 today_row=0 counted_sum=0 paper=0/30 note=isST_amount缺口HOLD未武装不落账",
        f"{date} 09:32 route=slip verdict=REFUSE reason=live_outside_or_stub_not_merged exit=2 measured_today=0 counted_sum=0 note=5648补丁未合入正式账本路径未定接口未核实不真抓",
        f"{date} 09:32 route=548 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=冻结至2027Q1无20列写入口",
        f"{date} 09:32 route=632 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=当日新信号未核实无20列写入口",
    ]

def validate(rel_path, text, expect_date=DATE):
    """Return (verdict, reasons). 符合预期fail-closed only if every rule holds."""
    reasons = []
    if not rel_path or "<TRACE_FILE" in rel_path:
        return "未核实/NO-GO", ["placeholder_or_empty_path"]
    if ".." in Path(rel_path).parts or os.path.isabs(rel_path):
        reasons.append("path_traversal_or_absolute")
    if str(Path(rel_path).parent) != CANON_DIR:
        reasons.append(f"dir!={CANON_DIR}")
    m = NAME_RE.match(Path(rel_path).name)
    if not m:
        reasons.append("name_not_trace_<date>_0932.log")
    elif m.group(1) != expect_date:
        reasons.append(f"name_date={m.group(1)}!={expect_date}(old_date_impersonation)")
    if not text.strip():
        return "异常", reasons + ["empty_file"]
    for d in DANGER:
        if d in text:
            reasons.append(f"danger:{d}")
    lines = [l for l in text.strip().splitlines() if l.strip()]
    routes, verdicts = [], []
    for line in lines:
        head = re.match(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) route=(\S+) ", line)
        if not head:
            reasons.append("line_head_malformed"); continue
        d, t, route = head.groups()
        if d != expect_date: reasons.append(f"content_date={d}!={expect_date}")
        if t != "09:32": reasons.append(f"time={t}!=09:32")
        routes.append(route)
        kv = dict(re.findall(r"(\w+)=(\S+)", line))
        verdicts.append(kv.get("verdict", ""))
        for f in REQUIRED.get(route, ["verdict", "reason", "note"]):
            if f not in kv or kv[f] == "":
                reasons.append(f"{route}:missing_field:{f}")
        for f in ("appended", "today_row", "counted_sum", "counted", "measured_today"):
            if f in kv and kv[f] != "0":
                reasons.append(f"{route}:{f}={kv[f]}!=0")
        if "paper" in kv and kv["paper"] != "0/30":
            reasons.append(f"{route}:paper={kv['paper']}!=0/30")
    if routes != ROUTES:
        reasons.append(f"routes={routes}!={ROUTES}")
    if verdicts != VERDICTS:
        reasons.append(f"verdicts={verdicts}!={VERDICTS}")
    return ("符合预期fail-closed" if not reasons else "异常"), reasons

def replacement_checklist(date=DATE):
    """事后真查替换清单 (5703 C06/C08): placeholder -> canonical, read-only grep only."""
    p = canonical(date)
    return [
        f"grep -E '{date} 09:32 route=(ledger62|slip|548|632) verdict=' {p}  # 期望4行 REJECT,REFUSE,HOLD,HOLD",
        f"grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' {p}  # 期望无匹配exit=1",
    ]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]

def main():
    checks = []
    def check(name, got, want):
        ok = got == want
        checks.append(ok)
        print(f"SCENARIO {name} | got={got} want={want} {'PASS' if ok else 'FAIL'}")

    print(f"SPEC canonical={canonical()} armed=False note=定版清单待父级武装,本项不武装不真抓")
    print(f"SPEC routes={ROUTES} verdicts={VERDICTS}")
    for r in ROUTES:
        print(f"SPEC fields route={r} required={','.join(REQUIRED[r])}")
    for i, cmd in enumerate(replacement_checklist(), 1):
        print(f"REPLACE R{i} | {cmd}")

    before = {s: sha(os.path.expanduser(s)) for s in SOURCES if os.path.exists(os.path.expanduser(s))}
    for s in SOURCES:
        print(f"LOCATE {s} exists={os.path.exists(os.path.expanduser(s))} sha16={before.get(s,'未核实')}")

    good = "\n".join(template_lines()) + "\n"
    with tempfile.TemporaryDirectory() as td:  # copies only
        copy = Path(td) / Path(canonical()).name
        copy.write_text(good, encoding="utf-8")
        text = copy.read_text(encoding="utf-8")
        check("pos_canonical_copy", validate(canonical(), text)[0], "符合预期fail-closed")
        check("neg_old_date_filename", validate(canonical("2026-12-08"), text)[0], "异常")
        check("neg_old_date_content", validate(canonical(), "\n".join(template_lines("2026-12-08")))[0], "异常")
        check("neg_missing_route", validate(canonical(), "\n".join(template_lines()[:3]))[0], "异常")
        check("neg_field_missing_reason", validate(canonical(), good.replace(" reason=source_write_not_armed", "", 1))[0], "异常")
        check("neg_field_missing_counted", validate(canonical(), good.replace(" counted=0", "", 1))[0], "异常")
        check("neg_danger_armed", validate(canonical(), good + "armed=True\n")[0], "异常")
        check("neg_danger_order", validate(canonical(), good.replace("note=", "order=BUY note=", 1))[0], "异常")
        check("neg_placeholder_residual", validate(canonical(), good + "<TRACE_FILE未核实>\n")[0], "异常")
        check("neg_placeholder_path", validate("<TRACE_FILE未核实>", good)[0], "未核实/NO-GO")
        check("neg_empty_path", validate("", good)[0], "未核实/NO-GO")
        check("neg_empty_file", validate(canonical(), "")[0], "异常")
        swapped = template_lines(); swapped[0], swapped[1] = swapped[1], swapped[0]
        check("neg_route_order_swapped", validate(canonical(), "\n".join(swapped))[0], "异常")
        dup = template_lines(); dup[3] = dup[2]
        check("neg_duplicate_route", validate(canonical(), "\n".join(dup))[0], "异常")
        check("neg_wrong_time", validate(canonical(), good.replace("09:32", "09:33", 1))[0], "异常")
        check("neg_bad_name_no_0932", validate(f"{CANON_DIR}/trace_{DATE}.log", good)[0], "异常")
        check("neg_old_single_route_name", validate(f"{CANON_DIR}/paper62_{DATE}_0932.log", good)[0], "异常")
        check("neg_path_traversal", validate(f"../trace_{DATE}_0932.log", good)[0], "异常")
        check("neg_counted_nonzero", validate(canonical(), good.replace("counted_sum=0", "counted_sum=2", 1))[0], "异常")
        check("neg_paper_nonzero", validate(canonical(), good.replace("paper=0/30", "paper=1/30", 1))[0], "异常")
        extra = good + f"{DATE} 09:32 route=extra verdict=HOLD reason=x counted=0 paper=0/30 note=x\n"
        check("neg_extra_route", validate(canonical(), extra)[0], "异常")

    cmds = replacement_checklist()
    check("pos_replacement_no_placeholder", any("<TRACE_FILE" in c for c in cmds), False)
    check("pos_replacement_canonical_in_both", all(canonical() in c for c in cmds), True)
    check("neg_replacement_wrong_date_detected",
          canonical() in replacement_checklist("2026-12-08")[0], False)
    check("pos_replacement_readonly_grep_only",
          all(c.startswith("grep ") and ">" not in c.split("#")[0] for c in cmds), True)

    after = {s: sha(os.path.expanduser(s)) for s in SOURCES if os.path.exists(os.path.expanduser(s))}
    check("pos_source_ledgers_unchanged", before == after, True)
    print(f"CHECKS passed={sum(checks)}/{len(checks)} formal_pass=0")
    print("NOTE 当日实际留痕文件是否存在/父级是否武装: 未核实(本项只清单干跑,不真抓)")
    return 0 if all(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
