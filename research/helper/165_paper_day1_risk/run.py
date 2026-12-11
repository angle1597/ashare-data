#!/usr/bin/env python3
"""165: 12-14 paper day1 risk refresh. Read-only PAT get-file only.
No dispatch, no rerun, no workflow change, no backtest. 403/429 -> stop."""
import json, os, re, subprocess, sys
from pathlib import Path

HELPER = os.environ.get("GH_PAT_HELPER", str(Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"))
FILES = [
    "research/HELPER_TODO.md",
    "research/helper/146_auction_failure/report.md",
    "research/helper/153_auction_day1_checklist/report.md",
    "research/helper/160_dryrun_schedule/report.md",
]
KEYS = ["48721798911", "recs=0", "WARN no auction rows, series only",
        "SystemExit", "auc_202612.parquet", "aucseries_202612.parquet",
        "56710", "1195438", "2026-12-10T19:08:30Z", "未核实",
        "09:25", "09:30", "16:30", "Actions", "启用", "B03"]

def get(path):
    r = subprocess.run([sys.executable, HELPER, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"FAIL rc={r.returncode} {path} stderr={r.stderr.strip()[:300]}"); sys.exit(1)
    d = json.loads(r.stdout)
    st = d.get("status")
    print(f"FILE {path} status={st} sha={d.get('sha')} chars={len(d.get('content',''))}")
    if st in (403, 429):
        print(f"STOP status={st} rate/forbidden, no retry"); sys.exit(2)
    if st != 200:
        print(f"STOP unexpected status={st}"); sys.exit(1)
    return d.get("content", "")

def main():
    texts = {p: get(p) for p in FILES}
    todo = texts[FILES[0]]
    for n in (146, 153, 160, 165):
        for line in todo.splitlines():
            if re.match(rf"^{n}\.\s", line.strip()):
                print(f"TODO{n} checked={'✅' in line} line={line.strip()}")
                break
        else:
            print(f"TODO{n} NOT_FOUND")
    for p in FILES[1:]:
        t = texts[p]
        print(f"KEYS {p} " + " ".join(f"{k}={t.count(k)}" for k in KEYS))
        # conclusion line
        for line in t.splitlines():
            if "无过线候选" in line:
                print(f"CONCLUSION {p} {line.strip()[:240]}")
                break
    print("ENABLED_CHECK helper_has_no_actions_enabled_query=per_153_report; status=未核实")
    print("RECS0_RULE success+WARN+series_only=预期内非失败; failure+step5+SystemExit=双空; failure_non_step5=非recs0异常 (153 table)")
    print("DONE ok=4/4")

if __name__ == "__main__":
    main()
