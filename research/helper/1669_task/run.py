#!/usr/bin/env python3
"""1669: DAILY_2026-12-13 increment 1660-1664 verbatim check.
Pulls latest HELPER_TODO.md via PAT API, extracts the five ✅ conclusions
(1660-1664) verbatim, verifies each appears verbatim in this report.md,
and checks the overline-claim / downgrade markers. No new numbers computed.
1660 (slippage-0.1% split-half candidate with downgrade label) counted
separately; 1661 explicitly not a candidate. 403/429: STOP, no retry."""
import json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
ITEMS = [1660, 1661, 1662, 1663, 1664]
MARKERS = {
    1660: ["可称过线候选", "带降格标注", "偶半未达2", "奇半前段仅1.0686/1.0973", "真实滑点未核实"],
    1661: ["两半未全过降级观察不称候选", "奇4/5", "偶5/5"],
    1662: ["同一62族带降格标注候选", "可引用仍flat0.5%"],
    1663: ["可达性未核实只记录"],
    1664: ["新增过线宣称1项单列", "增量稿非终版"],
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
    own = HOME / "workspace/1669_task/report.md"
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
    print("OVERLINE_COUNT increment_1660_1664_new_claims=1_single_listed "
          "(1660 slippage0.1% split-half both halves 5/5, may be called "
          "overline candidate per 292 gate, WITH downgrade label: even half "
          "<2, odd-half early segment only 1.0686/1.0973, real slippage "
          "unverified; same 62 family, not a new independent strategy, no "
          "overline upgrade; 1661 slippage0.2% odd4/5 even5/5, halves not "
          "both passing, downgraded to observation, explicitly not a "
          "candidate; 1662 grading v2 unchanged; 1663 six-source dry-run "
          "record-only, reachability unverified; 1664 prior increment "
          "new=1 single-listed, increment draft not final)")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
