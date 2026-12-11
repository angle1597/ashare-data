#!/usr/bin/env python3
"""177: 171-175 report.md existence + 00_index staleness check.
Usage: python3 check.py
Uses PAT helper get-file; 403/429 stops immediately. Missing -> 未核实, no guessing.
"""
import json, pathlib, subprocess, sys

HELPER = pathlib.Path("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py").expanduser()
DIRS = [
    "171_index_increment7",
    "172_summary_daily_check",
    "173_trigger_calendar4",
    "174_daily_20261212_update2",
    "175_summary5_draft",
]

def get(path):
    r = subprocess.run(
        [sys.executable, str(HELPER), "get-file", "angle1597", "ashare-data", path],
        capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"{path} status=未核实 parse_error exit={r.returncode}")
        return None
    status = d.get("status")
    if status in (403, 429):
        print(f"{path} status={status} STOP_403_429")
        sys.exit(2)
    return d

def main():
    present = 0
    for name in DIRS:
        path = f"research/helper/{name}/report.md"
        d = get(path)
        if d and d.get("status") == 200 and "content" in d:
            present += 1
            print(f"{path} status=200 chars={len(d['content'])} sha12={d.get('sha','')[:12]}")
        else:
            st = d.get("status") if d else "未核实"
            print(f"{path} status={st} chars=未核实 sha12=未核实")
    d = get("research/helper/00_index.md")
    if d and d.get("status") == 200 and "content" in d:
        c = d["content"]
        mentions = {n: c.count(n) for n in DIRS}
        covered = sum(1 for v in mentions.values() if v > 0)
        print(f"00_index status=200 chars={len(c)} sha12={d.get('sha','')[:12]}")
        print("00_index mentions=" + ",".join(f"{k}:{v}" for k, v in mentions.items()))
        print(f"00_index coverage_171_175={covered}/5 total_line_131={'共 131 个条目' in c} root_files_line_37={'共 37 个根目录文件' in c}")
    else:
        st = d.get("status") if d else "未核实"
        print(f"00_index status={st} chars=未核实 coverage_171_175=未核实 total_line_131=未核实")
    print(f"present_171_175={present}/5 exact_helper_total=未核实 formal_passing=none backtest_run=no")

if __name__ == "__main__":
    main()
