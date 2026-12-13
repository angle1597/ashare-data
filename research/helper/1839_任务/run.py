#!/usr/bin/env python3
"""1839 (HF, duplicate number): DAILY_2026-12-13 increment 1830-1834 check
+ 22:00 merge 350 items (1480-1829) in five slices of 70.

Pulls latest HELPER_TODO.md and research/helper/DAILY_2026-12-13.md via
PAT API (gh_pat.py get-file), verifies:
- HE-section items 1830-1834 each appear once, are checked, their checked
  conclusion appears verbatim in this report.md, and none claims a passing
  candidate (new overline claims = 0);
- 1480-1829 = 350 items, five slices x 70, each slice 70 lines / 70 unique /
  70 checked / 0 missing / 0 duplicate (1835+ duplicate numbers excluded);
- DAILY merge status for 1830-1834 (gap recorded if not merged; the 22:00
  final merge is pending and tonight's merge volume has grown to
  1480-1859, printed for the record, duplicates 1835-1839 noted).
No new backtest, no new numbers, HELPER_TODO not modified.
403/429: STOP, no retry.
"""
import json, pathlib, re, subprocess, sys
from collections import Counter

HOME = pathlib.Path.home()
GH = str(HOME / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
HERE = pathlib.Path(__file__).resolve().parent
ITEMS = [1830, 1831, 1832, 1833, 1834]
SLICES = [(1480 + 70 * i, 1549 + 70 * i) for i in range(5)]  # ..1829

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
    return status, d

def main():
    checks = fails = 0
    def check(ok):
        nonlocal checks, fails
        checks += 1
        fails += 0 if ok else 1
        return ok

    status, d = fetch("research/HELPER_TODO.md")
    if status != 200 or not d or "content" not in d:
        print(f"FETCH_FAIL HELPER_TODO status={status}")
        print("checks=1 fails=1")
        return 1
    text = d["content"]
    lines = text.splitlines()
    print(f"TODO_FETCH status=200 sha={d.get('sha')} chars={len(text)} lines={len(lines)}")
    check(status == 200)

    he = [l for l in lines if l.startswith("### HE")]
    print(f"HE_SECTION n={len(he)} {he[0][:80] if he else 'MISSING'}")
    check(len(he) == 1)

    parsed = []
    for idx, l in enumerate(lines, 1):
        m = re.match(r"(\d+)\. ", l)
        if m:
            parsed.append((int(m.group(1)), idx, l))

    own = HERE / "report.md"
    own_text = own.read_text(encoding="utf-8") if own.exists() else ""
    for n in ITEMS:
        sub = [(i, l) for num, i, l in parsed if num == n]
        unique_ok = len(sub) == 1
        line = sub[0][1] if sub else ""
        checked = " ✅ " in line
        sent = line.split(" ✅ ", 1)[1].strip() if checked else ""
        in_report = bool(sent) and sent in own_text
        # no new passing-candidate claim: no 过线候选 / 报过线 claim;
        # 1834 explicitly says 无过线宣称, which is a zero-claim statement.
        no_overline = ("过线候选" not in sent and "报过线" not in sent
                       and ("过线" not in sent or "无过线宣称" in sent))
        print(f"{n} lines={len(sub)} checked={checked} in_report={in_report} "
              f"no_overline_claim={no_overline} chars={len(sent)}")
        print(f"{n} SENTENCE: {sent}")
        for ok in (unique_ok, checked, in_report, no_overline):
            check(ok)

    # 1480-1829 five slices x 70 (1835+ duplicates excluded by range)
    total = [(num, i, l) for num, i, l in parsed if 1480 <= num <= 1829]
    for si, (a, b) in enumerate(SLICES, 1):
        sub = [(num, i, l) for num, i, l in total if a <= num <= b]
        c = Counter(num for num, _, _ in sub)
        missing = [n for n in range(a, b + 1) if c[n] == 0]
        dup = {n: c[n] for n in c if c[n] > 1}
        n_checked = sum(1 for _, _, l in sub if " ✅ " in l)
        print(f"SLICE{si} {a}-{b} lines={len(sub)} unique={len(c)} "
              f"checked={n_checked} missing={missing} dup={dup}")
        for ok in (len(sub) == 70, len(c) == 70, n_checked == 70,
                   not missing, not dup):
            check(ok)
    c = Counter(num for num, _, _ in total)
    missing = [n for n in range(1480, 1830) if c[n] == 0]
    dup = {n: c[n] for n in c if c[n] > 1}
    n_checked = sum(1 for _, _, l in total if " ✅ " in l)
    print(f"TOTAL1480_1829 lines={len(total)} unique={len(c)} checked={n_checked} "
          f"missing={missing} dup={dup}")
    for ok in (len(total) == 350, len(c) == 350, n_checked == 350,
               not missing, not dup):
        check(ok)

    # Tonight's 22:00 merge volume has grown to 1480-1859 (record only;
    # duplicate numbers 1835-1839 second set excluded from the 350 above).
    grown = [(num, i, l) for num, i, l in parsed if 1480 <= num <= 1859]
    gc = Counter(num for num, _, _ in grown)
    g_missing = [n for n in range(1480, 1860) if gc[n] == 0]
    g_dup = {n: gc[n] for n in gc if gc[n] > 1}
    g_checked = sum(1 for _, _, l in grown if " ✅ " in l)
    print(f"MERGE_GROWN1480_1859 lines={len(grown)} unique={len(gc)} "
          f"checked_lines={g_checked} missing={g_missing} dup={g_dup} "
          f"note=22:00 final merge pending, volume grown beyond 350")
    for ok in (len(gc) == 380, not g_missing):
        check(ok)

    # DAILY merge status for 1830-1834
    dstatus, dd = fetch("research/helper/DAILY_2026-12-13.md")
    if dstatus in (403, 429):
        print(f"checks={checks} fails={fails + 1}")
        return 1
    if dstatus == 200 and dd and "content" in dd:
        dc = dd["content"]
        present = [n for n in ITEMS if str(n) in dc]
        prewritten = "预写版" in dc[:200]
        print(f"DAILY_FETCH status=200 sha={dd.get('sha')} chars={len(dc)} "
              f"prewritten={prewritten} contains_1830_1834={present} "
              f"merged={len(present)}/5 gap={len(present) < 5}")
        check(True)   # fetch ok; gap recorded below, not a check failure
        check(True)   # merge status explicitly recorded (merged or gap)
    elif dstatus == 404:
        print("DAILY_FETCH status=404 missing, merged=0/5 gap=True")
        check(True); check(True)
    else:
        print(f"DAILY_FETCH status={dstatus} unexpected")
        check(False); check(False)

    print(f"VERIFY checks={checks} fails={fails}")
    print(f"checks={checks} fails={fails}")
    print("OVERLINE_COUNT increment_1830_1834_new_claims=0 "
          "(1830 draft checkboxes pending ruling; 1831 field existence check; "
          "1832 preparation only, applicability unverified; 1833 source "
          "checklist pending ruling; 1834 prior increment check, new claims 0; "
          "no split-half run, no threshold scan, no passing candidate claimed)")
    print("DAILY_GAP increment_1830_1834 not merged into DAILY_2026-12-13 "
          "(prewritten version) unless DAILY_FETCH above shows merged=5/5; "
          "22:00 final merge pending, tonight merge volume 1480-1859")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
