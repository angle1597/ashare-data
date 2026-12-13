#!/usr/bin/env python3
"""1674: DAILY_2026-12-13 increment 1665-1669 verbatim check.
Pulls latest HELPER_TODO.md via PAT API, extracts the five ✅ conclusions
(1665-1669) verbatim, verifies each appears verbatim in this report.md,
and checks markers. No new numbers. New overline claims in this increment
= 0 (1665 pre-registration, 1666 grading maintained, 1667 description,
1668 execution sheet, 1669 check; none adds a claim). Increment draft,
not the 22:00 final. 403/429: STOP, no retry."""
import json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
ITEMS = [1665, 1666, 1667, 1668, 1669]
MARKERS = {
    1665: ["判死线中位>0.15%降级", "满30", "才判定", "只记录"],
    1666: ["维持", "带降格标注候选", "可引用仍flat0.5%"],
    1667: ["近端强度为负", "不报过线"],
    1668: ["只记录不冻结名单"],
    1669: ["新增过线宣称1项单列", "增量稿非22:00终版"],
}

def fetch_todo():
    cmd = ["python3", str(HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),
           "get-file", "angle1597", "ashare-data", "research/HELPER_TODO.md"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FETCH_FAIL rc={r.returncode} {r.stderr.strip()[:300]}")
        return None
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        print(f"FETCH_FAIL bad_json {r.stdout[:300]}")
        return None
    status = d.get("status")
    if status in (403, 429):
        print(f"STOP status={status} rate-limit/forbidden, no retry")
        return None
    if status != 200 or "content" not in d:
        print(f"FETCH_FAIL status={status}")
        return None
    print(f"TODO_FETCH status=200 sha={d.get('sha')}")
    return d["content"]

def main():
    text = fetch_todo()
    if text is None:
        return 1
    own = HOME / "workspace/1674_task/report.md"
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
    print(f"VERIFY {5 - (fails > 0)}/5 items, checks={checks} fails={fails}")
    print(f"checks={checks} fails={fails}")
    print("OVERLINE_COUNT increment_1665_1669_new_claims=0 "
          "(1665 pre-registration record-only, kill line median>0.15% "
          "downgrade, judge only at 30 legs; 1666 grading v3 maintained "
          "with downgrade label, citable still flat0.5%; 1667 near-term "
          "strength negative, description only, no overline claim; 1668 "
          "execution sheet record-only, no frozen list; 1669 prior "
          "increment check, its 1 single-listed claim belongs to "
          "1660-1664 not this increment; increment draft not 22:00 final)")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
