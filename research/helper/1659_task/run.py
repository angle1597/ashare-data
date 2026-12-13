#!/usr/bin/env python3
"""1659: DAILY_2026-12-13 increment 1650-1654 verbatim check.
Pulls latest HELPER_TODO.md via PAT API, extracts the five ✅ conclusions
(1650-1654) verbatim, verifies each appears verbatim in this report.md,
and checks the overline-claim / downgrade markers. No new numbers computed.
403/429: print and stop (no retry)."""
import json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
ITEMS = [1650, 1651, 1652, 1653, 1654]
# markers that must be present in the extracted ✅ conclusions
MARKERS = {
    1650: "未分半不报过线",
    1651: "无新过线",
    1652: "过线宣称4项=62族3变体+1644定级",
    1653: "不判定不生成名单",
    1654: "1645/1646达292门槛均带降格标注非两条独立策略",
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
    own = HOME / "workspace/1659_task/report.md"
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
        marker = MARKERS[n] in sent
        print(f"{n} in_todo={in_todo} in_1659_report={in_own} marker_ok={marker} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        ok += bool(in_todo and in_own and marker)
    print(f"VERIFY {ok}/5")
    print("OVERLINE_COUNT increment_1650_1654_new=0 (1650 un-split-half no claim; "
          "1651 no new overline, downgrade-observe; 1652 ledger recounts existing "
          "4 claims=62-family 3 variants+1644 grading, adds none; 1653 MOCK no "
          "judgement; 1654 recounts prior 1645/1646 meeting 292 with downgrade "
          "labels, not new, not two independent strategies)")
    return 0 if ok == 5 else 1

if __name__ == "__main__":
    sys.exit(main())
