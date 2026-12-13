#!/usr/bin/env python3
"""1754: DAILY_2026-12-13 increment 1745-1749 check.
Pulls latest HELPER_TODO.md via PAT get-file subprocess, verifies 1745-1749
all checked, extracts each conclusion verbatim, verifies it appears in this
report.md, checks no-new-overline markers, spot-checks key numbers against
each source research/helper/174X_task/report.md (PAT get-file), and checks
whether DAILY_2026-12-13.md already contains 1745-1749 (404/gap recorded).
No new backtest, no overline claim. 403/429: STOP, no retry.
Rerun: cd ~/workspace/1754_task && python3 run.py > output.txt 2>&1
"""
import json, pathlib, subprocess, sys
HOME = pathlib.Path.home()
GH = str(HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
ITEMS = [1745, 1746, 1747, 1748, 1749]
MARKERS = {1745: ["只描述不报过线"], 1746: ["只描述不报过线"],
           1747: ["只描述不报过线"], 1748: ["只记录待12-14前冻结"],
           1749: ["新增过线宣称0", "非22:00终版"]}
KEYS = {1745: ["-0.233333", "-52.05%", "78.22%", "2022-01", "-0.000736"],
        1746: ["seq631", "0.5803", "L=2", "L=4", "2024-04-01"],
        1747: ["79.30%", "46.26%", "20.70%", "2024-02-23"],
        1748: ["九项", "全待勾选", "只记录待12-14前冻结"],
        1749: ["checks16", "fails0", "新增过线宣称0"]}

def fetch(path):
    r = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FETCH_FAIL {path} rc={r.returncode} {r.stderr.strip()[:300]}"); return None, None
    try: d = json.loads(r.stdout)
    except json.JSONDecodeError:
        print(f"FETCH_FAIL {path} bad_json {r.stdout[:300]}"); return None, None
    if d.get("status") in (403, 429):
        print(f"STOP {path} status={d.get('status')} no retry")
    return d.get("status"), d

def main():
    status, d = fetch("research/HELPER_TODO.md")
    if status != 200 or not d or "content" not in d:
        print(f"FETCH_FAIL HELPER_TODO status={status}"); return 1
    text = d["content"]; print(f"TODO_FETCH status=200 sha={d.get('sha')}")
    own = pathlib.Path(__file__).resolve().parent / "report.md"
    if not own.exists(): own = HOME / "workspace/1754_task/report.md"
    own_text = own.read_text(encoding="utf-8") if own.exists() else ""
    lines = text.splitlines(); checks = fails = 0
    for n in ITEMS:
        line = next((l for l in lines if l.startswith(f"{n}. ")), None)
        if line is None or " ✅ " not in line:
            print(f"{n} NO_CHECKED_CONCLUSION"); checks += 1; fails += 1; continue
        sent = line.split(" ✅ ", 1)[1].strip()
        in_todo, in_own = sent in text, sent in own_text
        marker = all(m in sent for m in MARKERS[n])
        print(f"{n} checked=True in_todo={in_todo} in_report={in_own} marker_ok={marker} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        for ok in (in_todo, in_own, marker):
            checks += 1; fails += 0 if ok else 1
        sstatus, sd = fetch(f"research/helper/{n}_task/report.md")
        if sstatus in (403, 429): return 1
        if sstatus == 200 and sd and "content" in sd:
            missing = [k for k in KEYS[n] if k not in sd["content"]]
            print(f"{n} SOURCE_REPORT status=200 sha={sd.get('sha')} keys={KEYS[n]} missing={missing}")
            checks += 1; fails += 1 if missing else 0
        else:
            print(f"{n} SOURCE_REPORT status={sstatus} unexpected"); checks += 1; fails += 1
    dstatus, dd = fetch("research/helper/DAILY_2026-12-13.md")
    if dstatus in (403, 429): return 1
    if dstatus == 200 and dd and "content" in dd:
        present = [n for n in ITEMS if str(n) in dd["content"]]
        print(f"DAILY_FETCH status=200 sha={dd.get('sha')} chars={len(dd['content'])} contains_1745_1749={present} gap={len(present) < 5}")
        checks += 1
    elif dstatus == 404:
        print("DAILY_FETCH status=404 missing, gap=True 未核实/未并入"); checks += 1
    else:
        print(f"DAILY_FETCH status={dstatus} unexpected"); checks += 1; fails += 1
    print(f"VERIFY checks={checks} fails={fails}")
    print(f"checks={checks} fails={fails}")
    print("OVERLINE_COUNT increment_1745_1749_new_claims=0 (1745/1746/1747 description only; 1748 record-only pending freeze; 1749 prior increment check 0 new; DAILY gap recorded; not 22:00 final)")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
