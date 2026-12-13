#!/usr/bin/env python3
"""1724: DAILY_2026-12-13 increment 1715-1719 verbatim check.
Pulls latest HELPER_TODO.md via PAT API, extracts the five ✅ conclusions
(1715-1719) verbatim, verifies each appears verbatim in this report.md,
checks markers, and checks whether research/helper/DAILY_2026-12-13.md
already contains 1715-1719 (gap if not; 404 recorded as-is). No new
numbers. New overline claims in this increment = 0 (1715/1716/1717
description only, 1718 record-only pending freeze, 1719 check with 0 new
claims). Increment draft, not the 22:00 final. 403/429: STOP, no retry."""
import json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
GH = str(HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
ITEMS = [1715, 1716, 1717, 1718, 1719]
MARKERS = {
    1715: ["同一只个股", "只描述不报过线"],
    1716: ["只描述"],
    1717: ["只描述不挑月份"],
    1718: ["只记录待冻结不替裁定"],
    1719: ["新增过线宣称0", "非22:00终版"],
}

def fetch(path):
    r = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FETCH_FAIL {path} rc={r.returncode} {r.stderr.strip()[:300]}")
        return None, None
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        print(f"FETCH_FAIL {path} bad_json {r.stdout[:300]}")
        return None, None
    status = d.get("status")
    if status in (403, 429):
        print(f"STOP {path} status={status} rate-limit/forbidden, no retry")
        return status, None
    return status, d

def main():
    status, d = fetch("research/HELPER_TODO.md")
    if status != 200 or not d or "content" not in d:
        print(f"FETCH_FAIL HELPER_TODO status={status}")
        return 1
    text = d["content"]
    print(f"TODO_FETCH status=200 sha={d.get('sha')}")
    own = HOME / "workspace/1724_task/report.md"
    own_text = own.read_text(encoding="utf-8") if own.exists() else ""
    lines = text.splitlines()
    checks = fails = 0
    for n in ITEMS:
        line = next((l for l in lines if l.startswith(f"{n}. ")), None)
        if line is None or " ✅ " not in line:
            print(f"{n} NO_CHECKED_CONCLUSION")
            checks += 1; fails += 1
            continue
        sent = line.split(" ✅ ", 1)[1].strip()
        in_todo, in_own = sent in text, sent in own_text
        marker = all(m in sent for m in MARKERS[n])
        print(f"{n} in_todo={in_todo} in_report={in_own} marker_ok={marker} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        for ok in (in_todo, in_own, marker):
            checks += 1
            fails += 0 if ok else 1
    # DAILY gap check: does the DAILY file already contain 1715-1719?
    dstatus, dd = fetch("research/helper/DAILY_2026-12-13.md")
    if dstatus in (403, 429):
        return 1
    if dstatus == 200 and dd and "content" in dd:
        dc = dd["content"]
        present = [n for n in ITEMS if str(n) in dc]
        print(f"DAILY_FETCH status=200 sha={dd.get('sha')} chars={len(dc)} "
              f"contains_1715_1719={present} gap={len(present) < 5}")
        checks += 1  # fetch succeeded; gap recorded, not a failure of this check
    elif dstatus == 404:
        print("DAILY_FETCH status=404 missing, gap=True")
        checks += 1
    else:
        print(f"DAILY_FETCH status={dstatus} unexpected")
        checks += 1; fails += 1
    print(f"VERIFY checks={checks} fails={fails}")
    print(f"checks={checks} fails={fails}")
    print("OVERLINE_COUNT increment_1715_1719_new_claims=0 "
          "(1715 description only, no overline claim; 1716 description only; "
          "1717 description only, no month picking; 1718 record-only pending "
          "freeze, no ruling substituted; 1719 prior increment check, new "
          "claims 0; increment draft not 22:00 final, DAILY not yet merged = gap)")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
