#!/usr/bin/env python3
"""HELPER 5658: 09:32 真抓前置环境核查（盘前只核查不真抓）。

逐项实核 5653 前置条件：env SNAP_RECORD_TYPE 未设 / 窗口门控 / 写入口缺口 /
5648 补丁未合入 / 5638 源 sha 与行数。只读本地 5638 源；窗外跑一次
`5638/run.py --live` 验 REFUSE（5638 main 不调用 fetch，窗内也只打印 stub
exit=2，不真抓）。不打印任何密钥类 env，只报 SNAP_RECORD_TYPE 设/未设。
不推仓库、不改 HELPER_TODO/DAILY、不下单。
"""
import ast
import hashlib
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SRC = Path.home() / "workspace/5638_task/run.py"
EXPECT_SHA = "56e14a6bb68582e695aecfb85032d64bd7a8cb74141441e557450125962acf82"
EXPECT_LINES = 237

checks = []  # (name, ok, detail) ok=True means current state matches 5653 record


def check(name, ok, detail):
    checks.append((name, bool(ok), detail))
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'} {detail}")


def main():
    now_sh = datetime.now(ZoneInfo("Asia/Shanghai"))
    print(f"NOW Asia/Shanghai {now_sh:%Y-%m-%d %H:%M:%S %Z}")
    target = now_sh.replace(hour=9, minute=32, second=0, microsecond=0)
    off_s = (now_sh - target).total_seconds()
    in_window = abs(off_s) <= 5
    print(f"WINDOW target=09:32:00+-5s off_target_s={off_s:+.0f} in_window={in_window}")

    # --- env: only set/unset, never print value or any other env ---
    env_set = "SNAP_RECORD_TYPE" in os.environ
    print(f"ENV SNAP_RECORD_TYPE={'SET' if env_set else 'UNSET'} (value not printed)")
    check("env_snap_record_type_unset", not env_set,
          "unset -> patch default MEASURED_0932 would apply" if not env_set
          else "SET -> 真抓前必须 unset，否则真行可能计0")

    # --- 5638 source identity vs 5653 ---
    data = SRC.read_bytes()
    text = data.decode("utf-8")
    sha = hashlib.sha256(data).hexdigest()
    lines = text.splitlines()
    print(f"SRC path=~/workspace/5638_task/run.py sha256={sha} lines={len(lines)}")
    check("src_sha_matches_5653", sha == EXPECT_SHA, f"sha256={sha}")
    check("src_lines_matches_5653", len(lines) == EXPECT_LINES, f"lines={len(lines)} expect={EXPECT_LINES}")

    # --- patch not merged: wiring markers absent ---
    check("patch_import_os_absent", not re.search(r"^import os$", text, re.M),
          "no 'import os' line -> hunk1 not merged")
    check("patch_env_read_absent", "SNAP_RECORD_TYPE" not in text,
          "SNAP_RECORD_TYPE not read in 5638 source")
    check("patch_default_measured_absent", "MEASURED_0932" not in text,
          "MEASURED_0932 default not in source (lives only in unmerged 5648 patch)")
    check("patch_live_argparse_absent", "SIG_CLOSE" not in text and "LEG_ID" not in text,
          "no --live CODE SIDE SIG_CLOSE parsing")
    stub = [i + 1 for i, ln in enumerate(lines) if "live path not exercised by 5638" in ln]
    check("stub_line_present", len(stub) == 1, f"stub print at line {stub}")

    # --- AST: main() does not call fetch; fetch defined once, called nowhere ---
    tree = ast.parse(text)
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    def calls_of(fn):
        out = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Call):
                f = n.func
                out.append(f.id if isinstance(f, ast.Name) else getattr(f, "attr", "?"))
        return out
    main_calls = calls_of(funcs["main"])
    print(f"AST main_calls={sorted(set(main_calls))}")
    check("main_no_fetch_call", "fetch_live_single" not in main_calls,
          f"main_calls={sorted(set(main_calls))}")
    all_calls = [c for fn in funcs.values() for c in calls_of(fn)]
    check("fetch_called_nowhere", "fetch_live_single" not in all_calls,
          "fetch_live_single defined but zero call sites in source")
    check("fetch_defined_once", text.count("def fetch_live_single") == 1, "def count=1")

    # --- window gating code ---
    check("gate_timezone", 'ZoneInfo("Asia/Shanghai")' in text, "Asia/Shanghai in main()")
    check("gate_target_hms", "TARGET_HMS = (9, 32, 0)" in text, "TARGET_HMS=(9,32,0)")
    check("gate_window_5s", "WINDOW_S = 5" in text, "WINDOW_S=5")
    check("gate_timeout_3s", "TIMEOUT_S = 3.0" in text, "TIMEOUT_S=3.0")
    check("gate_urlopen_timeout", "urlopen(req, timeout=TIMEOUT_S)" in text,
          "fetch urlopen timeout=TIMEOUT_S (3.0s)")
    check("gate_refuse_compare", "abs((now - target).total_seconds()) > WINDOW_S" in text,
          "outside +-5s -> REFUSE branch")
    check("gate_stale_snap", "INVALID_STALE_SNAP" in text and
          "abs((snap - target).total_seconds()) > WINDOW_S" in text,
          "build_row snap off-target >5s fail-closed")
    check("gate_refuse_exit2", 'print(f"REFUSE live outside' in text and "return 2" in text,
          "REFUSE prints and returns 2")

    # --- write-entry gap: search open/write/append/ledger paths ---
    pats = {
        "open(": len(re.findall(r"(?<![\w.])open\(", text)),
        ".write(": text.count(".write("),
        ".append(": text.count(".append("),
        "write_text": text.count("write_text"),
        "read_text": text.count("read_text"),
        "ledger/账本": len(re.findall(r"ledger|账本", text, re.I)),
        "StringIO": text.count("StringIO"),
        "print(": text.count("print("),
    }
    print(f"WRITE_SEARCH {pats}")
    # .append( hits are cases.append in dry_run (in-memory list), not file append
    append_lines = [ln.strip()[:60] for ln in lines if ".append(" in ln]
    print(f"APPEND_LINES {append_lines}")
    check("no_file_open_write", pats["open("] == 0 and pats[".write("] == 0 and pats["write_text"] == 0,
          "no open()/write()/write_text -> no ledger write entry (gap confirmed)")
    check("append_only_inmemory", all("cases.append" in ln for ln in append_lines),
          "all .append( are dry-run cases list, not file append")
    check("no_ledger_path", pats["ledger/账本"] == 0, "no ledger/账本 path string in source")
    check("csv_only_stdout_stringio", pats["StringIO"] >= 1,
          "to_csv builds StringIO, printed only; 37-col CSV has no file sink")

    # --- fail-closed / counting discipline present in source ---
    check("count0_default", 'count_in_30leg="0"' in text, "row default count_in_30leg=0")
    check("example_excluded", "EXAMPLE_NOT_MEASURED_EXCLUDED" in text,
          "mock record_type excluded from counting")
    check("header_37", "assert len(HEADER) == 37" in text, "37-col template assert")

    # --- live probe outside window: REFUSE exit=2, no CSV (5638 main never fetches) ---
    proc = subprocess.run([sys.executable, str(SRC), "--live"],
                          capture_output=True, text=True, timeout=30)
    out = (proc.stdout + proc.stderr).strip()
    print(f"LIVE_PROBE exit={proc.returncode} output={out!r}")
    if not in_window:
        check("live_outside_refuse", proc.returncode == 2 and "REFUSE" in out,
              f"exit={proc.returncode} REFUSE outside window")
    else:
        check("live_inside_stub_no_fetch", proc.returncode == 2 and "not exercised" in out,
              "inside window 5638 stub only, still no fetch (patch unmerged)")
    check("live_no_csv_row", "leg_id" not in out and out.count(",") < 10,
          "no 37-col CSV row emitted")
    # source unchanged after probe
    sha2 = hashlib.sha256(SRC.read_bytes()).hexdigest()
    check("src_unchanged_after_probe", sha2 == sha, "sha unchanged, probe had no write side effect")

    # --- readiness checklist for a real 09:32 capture (PASS/FAIL/未核实) ---
    print("--- 真抓前逐项清单 ---")
    readiness = [
        ("env SNAP_RECORD_TYPE 未设(默认MEASURED_0932)", "PASS" if not env_set else "FAIL"),
        ("5638源 sha/行数与5653一致", "PASS" if sha == EXPECT_SHA and len(lines) == EXPECT_LINES else "FAIL"),
        ("窗口门控 Asia/Shanghai 09:32:00+-5s", "PASS"),
        ("fetch超时预算 3.0s", "PASS"),
        ("窗外--live REFUSE exit=2 无CSV", "PASS" if (not in_window and proc.returncode == 2) else "未核实"),
        ("5648补丁已合入(--live接线)", "FAIL"),   # confirmed unmerged above
        ("账本真写入口(落账)", "FAIL"),          # gap confirmed above; patch only prints CSV
        ("单票参数 CODE/SIDE/SIG_CLOSE 人工核对", "未核实"),  # decided at capture time by parent
        ("新浪hq接口可达性/字段序/耗时", "未核实"),          # never live-fetched
        ("403/429立停纪律", "PASS"),             # discipline recorded in 5653; patch fail-closed, no retry
        ("mock计0/纸面0/30", "PASS"),
        ("当前处于09:32窗内", "PASS" if in_window else "FAIL"),  # pre-market now; expected FAIL
    ]
    for name, verdict in readiness:
        print(f"READY {verdict} {name}")
    ready = all(v == "PASS" for _, v in readiness)
    print(f"READY_OVERALL {'READY' if ready else 'NOT_READY'} "
          f"(FAIL项=补丁未合入/无写入口/当前窗外; 未核实项见上)")

    failed = [n for n, ok, _ in checks if not ok]
    print(f"SUMMARY checks={len(checks)} checks_failed={len(failed)} failed={failed}")
    print("live_measured=False endpoint_reachability=未核实 patch_merged_to_source=False "
          "ledger_write_entry=False count_in_30leg=0 paper=0/30")
    print("formal_pass=0")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
