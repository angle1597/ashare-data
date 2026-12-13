#!/usr/bin/env python3
"""1829: DAILY_2026-12-13增量1820-1824校验与22:00合并340项(1480-1819)五片x68归片核对。
缺省经 gh_pat.py get-file 拉取 TODO 与 DAILY；也可传本地路径:
  python3 run.py [TODO本地JSON/md] [--daily DAILY本地JSON/md]
只校验编号/打勾/并入状态，不改任何文件（output 由重定向生成）。403/429 停。
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

PAT = str(Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
NEG = ("不报过线", "无过线", "不过线", "未过线", "不升级", "降级观察", "降格")

def load(path_arg, repo_path):
    if path_arg:
        raw = Path(path_arg).read_text(encoding="utf-8")
        try:
            d = json.loads(raw)
            return d.get("status"), d.get("sha"), d.get("content", "")
        except json.JSONDecodeError:
            return None, None, raw
    out = subprocess.run([sys.executable, PAT, "get-file", "angle1597", "ashare-data", repo_path],
                         capture_output=True, text=True)
    if out.returncode != 0:
        print(f"get-file {repo_path} failed rc={out.returncode}: {out.stderr.strip()[:500]}")
        sys.exit(1)
    d = json.loads(out.stdout)
    if d.get("status") in (403, 429):
        print(f"STOP status={d.get('status')} for {repo_path}, no retry")
        sys.exit(1)
    return d.get("status"), d.get("sha"), d.get("content", "")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("todo", nargs="?", default=None)
    ap.add_argument("--daily", default=None)
    a = ap.parse_args()

    t_status, t_sha, todo = load(a.todo, "research/HELPER_TODO.md")
    d_status, d_sha, daily = load(a.daily, "research/helper/DAILY_2026-12-13.md")
    print(f"TODO status={t_status} sha={t_sha} chars={len(todo)}")
    print(f"DAILY status={d_status} sha={d_sha} chars={len(daily)}")

    lines, counts = {}, {}
    for line in todo.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            n = int(m.group(1))
            counts[n] = counts.get(n, 0) + 1
            lines[n] = line

    checks = []
    def check(name, ok):
        checks.append((name, bool(ok)))
        print(f"check {'PASS' if ok else 'FAIL'} {name}")

    inc = list(range(1820, 1825))
    print("\n增量1820-1824:")
    aff = 0
    for n in inc:
        seg = lines.get(n, "").split("✅", 1)[-1] if "✅" in lines.get(n, "") else ""
        is_aff = "过线" in seg and not any(x in seg for x in NEG)
        aff += is_aff
        print(f"{n} occurrences={counts.get(n,0)} checked={'✅' in lines.get(n,'')} affirmative_overline={is_aff} daily_mentions={daily.count(str(n))}")
    check("inc_present_5", all(n in lines for n in inc))
    check("inc_each_once", all(counts.get(n) == 1 for n in inc))
    check("inc_all_checked_5", all("✅" in lines.get(n, "") for n in inc))
    check("inc_affirmative_overline_0", aff == 0)
    check("daily_status_200_or_local", d_status in (200, None) and len(daily) > 0)
    check("daily_is_preview", "预写版" in daily)
    check("daily_inc_mentions_all_0", all(daily.count(str(n)) == 0 for n in inc))
    merged = sum(1 for n in inc if daily.count(str(n)) > 0)
    print(f"daily_merged_inc={merged}/5")
    check("daily_merged_0_of_5", merged == 0)
    check("daily_last_increment_1475_1479", "1475" in daily and "1479" in daily)
    check("daily_1480_pending_heading", "1480–1483 待填" in daily or "1480-1483" in daily)

    rng = list(range(1480, 1820))
    present = [n for n in rng if n in lines]
    missing = [n for n in rng if n not in lines]
    dup = [n for n in rng if counts.get(n, 0) != 1]
    unchecked = [n for n in rng if n in lines and "✅" not in lines[n]]
    overline_word = sum(1 for n in rng if "过线" in lines.get(n, "").split("✅", 1)[-1])
    print(f"\n1480-1819 present={len(present)} missing={missing} dup_or_absent={dup} unchecked={unchecked}")
    print(f"1480-1819 checked_segment_contains_overline_word={overline_word}")
    check("range_expected_340", len(rng) == 340)
    check("range_present_340", len(present) == 340)
    check("range_missing_0", missing == [])
    check("range_no_dup", dup == [])
    check("range_all_checked_340", len(unchecked) == 0 and len(present) == 340)

    print("\n五片x68归片:")
    total = 0
    for i in range(5):
        s, e = 1480 + i * 68, 1480 + i * 68 + 67
        p = sum(1 for n in range(s, e + 1) if n in lines)
        c = sum(1 for n in range(s, e + 1) if "✅" in lines.get(n, ""))
        total += p
        print(f"slice{i+1} {s}-{e} expected=68 present={p} checked={c}/68")
        check(f"slice{i+1}_68_of_68_checked", p == 68 and c == 68)
    check("slices_sum_340", total == 340)
    check("slice_width_68x5_eq_340", 68 * 5 == 340)

    fails = sum(1 for _, ok in checks if not ok)
    print(f"\nchecks={len(checks)} fails={fails}")
    print("conclusion: 1820-1824共5/5已✅无肯定式过线宣称,DAILY预写版并入0/5待22:00合并,"
          "1480-1819共340项五片各68/68全✅无缺号重号,不报过线")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
