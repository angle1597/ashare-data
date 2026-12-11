#!/usr/bin/env python3
"""147: 00_index increment check #2 for helper dirs 141-145.

Existence via PAT helper get-file on each dir's report.md, plus
research/helper/00_index.md and research/HELPER_TODO.md.
No backtest. Non-200/404 or unparsable -> 未核实, never guessed.
403/429: stop and record.
Rerun: python3 research/helper/147_index_increment2/check.py
(needs local PAT helper at ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py)
"""
import json, re, subprocess, sys
from pathlib import Path

HELPER = str(Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"
DIRS = {
    141: "141_summary3_final",
    142: "142_index_increment",
    143: "143_dead_ends_appendix_fix",
    144: "144_workflow_check",
    145: "145_weekly1_update",
}

def get_file(path):
    try:
        r = subprocess.run([sys.executable, HELPER, "get-file", OWNER, REPO, path],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        return None, f"未核实 (helper exception: {e})"
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, f"未核实 (helper output unparsable, exit={r.returncode})"
    return d, None

def main():
    print("147_index_increment2 check")
    print(f"repo={OWNER}/{REPO}")
    todo, err = get_file("research/HELPER_TODO.md")
    if err or not todo or todo.get("status") != 200:
        st = None if not todo else todo.get("status")
        print(f"HELPER_TODO.md status={st} {err or ''} 未核实")
        if st in (403, 429):
            print(f"STOP status={st} 403/429 stop and record, no further requests")
            return 0
    else:
        todo_content = todo.get("content", "")
        print(f"HELPER_TODO.md status=200 sha={todo.get('sha')} bytes_utf8={len(todo_content.encode())}")
        for line in todo_content.splitlines():
            s = line.strip()
            if s.startswith("147."):
                print(f"TODO147: {s}")
            if s.startswith("142."):
                print(f"TODO142_ref: {s}")
    idx, err = get_file("research/helper/00_index.md")
    idx_content = ""
    if err or not idx or idx.get("status") != 200:
        st = None if not idx else idx.get("status")
        print(f"00_index.md status={st} {err or ''} 未核实")
        if st in (403, 429):
            print(f"STOP status={st} 403/429 stop and record, no further requests")
            return 0
    else:
        idx_content = idx.get("content", "")
        print(f"00_index.md status=200 sha={idx.get('sha')} bytes_utf8={len(idx_content.encode())}")
        m = re.search(r"research/helper/ 下共\s*(\d+)\s*个条目", idx_content)
        print(f"index_helper_count_line={m.group(1) if m else '未核实'}")
        m2 = re.search(r"\|\s*HELPER_TODO\.md\s*\|\s*(\d+)\s*\|", idx_content)
        print(f"index_HELPER_TODO_bytes_row={m2.group(1) if m2 else '未核实'}")
        print(f"index_scope_helper_not_listed={'各编号目录即对应工单交付，不在此重复列' in idx_content}")
    present = missing = unknown = mentioned = 0
    for num, dirname in DIRS.items():
        path = f"research/helper/{dirname}/report.md"
        d, err = get_file(path)
        status = None if not d else d.get("status")
        if status in (403, 429):
            print(f"{num} {dirname}/report.md status={status} verdict=未核实 STOP 403/429 stop and record")
            unknown += 1
            break
        if err or status not in (200, 404):
            verdict = "未核实"; unknown += 1
        elif status == 200:
            verdict = "存在"; present += 1
        else:
            verdict = "缺失(404)"; missing += 1
        in_index = dirname in idx_content if idx_content else None
        if in_index:
            mentioned += 1
        blen = len(d.get("content", "").encode()) if d and status == 200 else "未核实"
        print(f"{num} {dirname}/report.md status={status} verdict={verdict} "
              f"bytes_utf8={blen} sha={d.get('sha') if d else None} "
              f"dirname_in_00_index={in_index} {err or ''}".rstrip())
    print(f"summary present={present}/5 missing={missing}/5 unknown={unknown}/5 "
          f"dirname_mentioned_in_index={mentioned}/5")
    print("note: 00_index by its own scope does not list helper numbered dirs; "
          "absence of dirname is by-design, staleness is in its helper count line. "
          "Current helper total cannot be derived from these 5 get-file checks alone: 未核实.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
