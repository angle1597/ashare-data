#!/usr/bin/env python3
"""1664: DAILY_2026-12-13 increment 1655-1659 verbatim check.
Pulls latest HELPER_TODO.md via PAT API, extracts the five ✅ conclusions
(1655-1659) verbatim, verifies each appears verbatim in this report.md,
and checks the overline-claim / downgrade markers. No new numbers computed.
1656 (real-fee split-half candidate with downgrade label) is counted
separately. 403/429: print and stop (no retry)."""
import json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
ITEMS = [1655, 1656, 1657, 1658, 1659]
# markers that must be present in the extracted ✅ conclusions
MARKERS = {
    1655: ["未分半不报过线"],
    1656: ["按292门槛可称过线候选", "滑点未含", "降格标注可引用仍flat0.5%版"],
    1657: ["同一62族一个过线候选非三条独立策略"],
    1658: ["补不齐只记录"],
    1659: ["新增过线宣称0", "增量稿非22:00终版"],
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
    own = HOME / "workspace/1664_task/report.md"
    own_text = own.read_text(encoding="utf-8") if own.exists() else ""
    lines = text.splitlines()
    ok = 0
    for n in ITEMS:
        line = next((l for l in lines if l.startswith(f"{n}. ")), None)
        if line is None or " ✅ " not in line:
            print(f"{n} NO_CHECKED_CONCLUSION")
            continue
        sent = line.split(" ✅ ", 1)[1].strip()
        in_todo, in_own = sent in text, sent in own_text
        marker = all(m in sent for m in MARKERS[n])
        print(f"{n} in_todo={in_todo} in_1664_report={in_own} marker_ok={marker} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        ok += bool(in_todo and in_own and marker)
    print(f"VERIFY {ok}/5")
    print("OVERLINE_COUNT increment_1655_1659_new_claims=1_single_listed "
          "(1656 real-fee+lot split-half both halves 5/5, may be called "
          "overline candidate per 292 gate, WITH downgrade label: slippage "
          "not included, even half crossing 2 from removing slippage buffer, "
          "citable version remains flat0.5%; same 62 family, not a new "
          "independent strategy; 1655 un-split-half no claim; 1657 grades "
          "1636/1645/1646 as one existing 62-family candidate, adds none; "
          "1658 data checklist record-only; 1659 prior increment new=0)")
    return 0 if ok == 5 else 1

if __name__ == "__main__":
    sys.exit(main())
