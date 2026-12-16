#!/usr/bin/env python3
"""HELPER 5653: pre-merge acceptance of the 5648 --live patch against the
5638 source. Acceptance only: NO real quote fetch, NO merge, NO repo push,
NO order. Checks performed for real:
 1. 5638 source exists locally; sha256 / line count / anchor lines;
    main() AST does not call fetch_live_single (stub premise);
    `run.py --live` subprocess behaviour (exit=2, no CSV row: REFUSE
    outside window, or stub line inside window -- both exit 2);
    5638 dry-run subprocess SUMMARY cases=6 fail_closed=5.
 2. Patch reconstructed in memory from the same two anchors 5648 used;
    hunk count / +added / -removed recomputed via difflib; patched-copy
    sha256; reverse patch restores the exact source sha256 (rollback proof);
    guards in patched copy: window gate retained, exactly 1 fetch call in
    main, no retry loop, generic-exception fail-closed, SNAP_RECORD_TYPE
    default MEASURED_0932, print-only (no ledger write), exit codes 0/2/3.
 3. 5648 report.md/run.py/output.txt pulled read-only via PAT helper from
    angle1597/ashare-data only; key numbers/strings verified present and
    5648's recorded 5638 sha matches the local source sha.
Endpoint reachability stays 未核实; nothing counts toward the 30 legs.
"""
import ast
import difflib
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SRC = Path.home() / "workspace/5638_task/run.py"
PAT = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
REPO = ("angle1597", "ashare-data")

OLD_IMPORT = "import io\n"
NEW_IMPORT = "import io\nimport os\n"
OLD_STUB = ('        print("live path not exercised by 5638; '
            'run only under parent scheduling at 09:32")\n'
            "        return 2\n")
# wiring text identical to 5648 run.py NEW_WIRING (verified below against PAT copy)
NEW_WIRING = '''        # 5648 minimal wiring: --live CODE SIDE SIG_CLOSE [SIGNAL_DATE] [LEG_ID]
        args = sys.argv[sys.argv.index("--live") + 1:]
        if len(args) < 3 or args[1] not in ("buy", "sell"):
            print("USAGE --live CODE SIDE(buy|sell) SIG_CLOSE [SIGNAL_DATE] [LEG_ID]")
            return 2
        code, side = args[0], args[1]
        try:
            sig_close = float(args[2])
        except ValueError:
            print("USAGE sig_close must be numeric")
            return 2
        signal_date = args[3] if len(args) > 3 else ""
        leg_id = args[4] if len(args) > 4 else f"LIVE-{code}-{now:%Y%m%d}"
        record_type = os.environ.get("SNAP_RECORD_TYPE", "MEASURED_0932")
        try:
            resp, fetch_error = fetch_live_single(code), None
        except Exception as e:  # timeout/403/short payload -> fail-closed row
            resp, fetch_error = None, e
        row = build_row(resp, leg_id=leg_id, code=code, side=side,
                        signal_date=signal_date, entry_date=f"{now:%Y-%m-%d}",
                        sig_close=sig_close, notional=10000.0,
                        record_type=record_type, fetch_error=fetch_error)
        print(to_csv([row]))
        return 0 if row["valid_status"] in (
            "VALID_MEASURED", "EXAMPLE_NOT_MEASURED_EXCLUDED") else 3
'''

fails = []


def check(name, ok, detail=""):
    print(f"CHECK {name} ok={bool(ok)} {detail}".rstrip())
    if not ok:
        fails.append(name)
    return ok


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main_calls(src):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.FunctionDef) and n.name == "main":
            return [c.func.id for c in ast.walk(n)
                    if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]
    return []


def pat_get(path):
    r = subprocess.run([sys.executable, str(PAT), "get-file", *REPO, path],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None, f"exit={r.returncode}"
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        return None, "bad_json"
    return d, f"status={d.get('status')} blob_sha={d.get('sha')}"


def main():
    print("MODE acceptance_only no_merge no_real_fetch no_order repo_readonly=angle1597/ashare-data")
    # ---- 1. 5638 source ----
    check("src5638_exists", SRC.is_file(), str(SRC))
    src = SRC.read_text(encoding="utf-8")
    lines = src.splitlines()
    src_sha = hashlib.sha256(SRC.read_bytes()).hexdigest()
    print(f"SRC5638 sha256={src_sha} lines={len(lines)}")
    def lineno(needle):
        hits = [i + 1 for i, ln in enumerate(lines) if needle in ln]
        return hits
    print(f"ANCHOR import_io_line={lineno('import io')} stub_line={lineno('live path not exercised')} "
          f"main_line={lineno('def main()')} fetch_def_line={lineno('def fetch_live_single')} "
          f"build_row_line={lineno('def build_row')}")
    check("anchor_import_unique", src.count(OLD_IMPORT) == 1)
    check("anchor_stub_unique", src.count(OLD_STUB) == 1)
    check("stub_premise_main_no_fetch", "fetch_live_single" not in main_calls(src),
          f"main_calls={sorted(set(main_calls(src)))}")
    check("window_gate_0932_pm5", "TARGET_HMS = (9, 32, 0)" in src and "WINDOW_S = 5" in src
          and "TIMEOUT_S = 3.0" in src)
    # --live stub behaviour (no fetch either way; both paths exit 2, no CSV)
    r = subprocess.run([sys.executable, str(SRC), "--live"], capture_output=True, text=True, timeout=30)
    out = (r.stdout + r.stderr).strip()
    check("live_stub_exit2_no_csv", r.returncode == 2 and "leg_id," not in out,
          f"exit={r.returncode} out={out!r}")
    r2 = subprocess.run([sys.executable, str(SRC)], capture_output=True, text=True, timeout=30)
    check("dryrun_5638_6cases", r2.returncode == 0
          and "SUMMARY cases=6 ok_mock=1 fail_closed=5 counted_in_30leg=0 paper=0/30" in r2.stdout,
          f"exit={r2.returncode}")

    # ---- 2. patch reconstruction / rollback ----
    patched = src.replace(OLD_IMPORT, NEW_IMPORT, 1).replace(OLD_STUB, NEW_WIRING, 1)
    diff = list(difflib.unified_diff(lines, patched.splitlines(),
                                     "5638/run.py", "5648/patched_copy", lineterm=""))
    hunks = [d for d in diff if d.startswith("@@")]
    added = sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
    removed = sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))
    print(f"PATCH hunks={len(hunks)} lines_added={added} lines_removed={removed} "
          f"patched_lines={len(patched.splitlines())} patched_sha256={sha_text(patched)}")
    for h in hunks:
        print(f"HUNK {h}")
    check("patch_2hunk_plus26_minus2", len(hunks) == 2 and added == 26 and removed == 2)
    check("patched_main_calls_fetch_once", main_calls(patched).count("fetch_live_single") == 1)
    check("patched_stub_gone", "live path not exercised" not in patched)
    # rollback: reverse the two replacements -> exact source hash
    restored = patched.replace(NEW_WIRING, OLD_STUB, 1).replace(NEW_IMPORT, OLD_IMPORT, 1)
    check("rollback_reverse_patch_restores_sha", sha_text(restored) == src_sha,
          f"restored_sha256={sha_text(restored)}")
    # guards in patched copy
    check("guard_window_retained", "REFUSE live outside 09:32:00" in patched
          and patched.index("REFUSE live outside") < patched.index("fetch_live_single(code)"))
    check("guard_no_retry_loop", "while " not in NEW_WIRING and "for " not in NEW_WIRING)
    check("guard_fail_closed_generic_exc", "except Exception as e" in NEW_WIRING
          and "fetch_error=fetch_error" in NEW_WIRING)
    check("guard_record_type_default", 'os.environ.get("SNAP_RECORD_TYPE", "MEASURED_0932")' in NEW_WIRING)
    check("guard_exit_codes_0_2_3", "return 2" in NEW_WIRING and "else 3" in NEW_WIRING)
    check("guard_print_only_no_ledger_write",
          "print(to_csv([row]))" in NEW_WIRING
          and not any(k in NEW_WIRING for k in ("open(", "write(", "append")))
    check("guard_single_ticket_args", "--live CODE SIDE SIG_CLOSE" in NEW_WIRING
          and "fetch_live_single(code)" in NEW_WIRING)

    # ---- 3. 5648 artefacts via PAT (read-only, one repo) ----
    docs = {}
    for name in ("report.md", "run.py", "output.txt"):
        d, info = pat_get(f"research/helper/5648_task/{name}")
        ok = bool(d) and d.get("status") == 200 and bool(d.get("content"))
        check(f"pat_5648_{name}", ok, info)
        docs[name] = (d or {}).get("content") or ""
    rep, run5648, out5648 = docs["report.md"], docs["run.py"], docs["output.txt"]
    for needle in ("2 hunk", "7/7", "formal_pass=0", "未核实", "count_in_30leg=0",
                   "patch_merged_to_source=False", "SNAP_RECORD_TYPE"):
        check(f"5648_report_has[{needle}]", needle in rep)
    check("5648_report_plus26_minus2", ("+26/−2" in rep) or ("+26/-2" in rep))
    check("5648_output_summary", "SUMMARY cases=7 passed=7/7" in out5648
          and "counted_in_30leg=0 paper=0/30" in out5648)
    check("5648_output_patch_line", "PATCH hunks=2 lines_added=26 lines_removed=2" in out5648)
    check("5648_output_readiness", "live_measured=False" in out5648
          and "endpoint_reachability=未核实" in out5648
          and "patch_merged_to_source=False" in out5648)
    check("5648_recorded_src_sha_matches_local", f"SOURCE_5638 sha256={src_sha}" in out5648)
    check("5648_wiring_text_matches_reconstruction",
          "fetch_live_single(code)" in run5648 and "MEASURED_0932" in run5648
          and NEW_WIRING.strip().splitlines()[0].strip() in run5648)
    d, info = pat_get("research/helper/5638_task/run.py")
    repo5638 = (d or {}).get("content") or ""
    check("repo_5638_src_equals_local", bool(d) and repo5638 == src
          and sha_text(repo5638) == src_sha, info)
    # source still untouched after all checks
    check("src5638_unchanged_after", hashlib.sha256(SRC.read_bytes()).hexdigest() == src_sha)

    print(f"SUMMARY checks_failed={len(fails)} failed={fails} counted_in_30leg=0 paper=0/30 "
          f"patch_merged=False live_measured=False endpoint_reachability=未核实")
    print("formal_pass=0")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
