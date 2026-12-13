#!/usr/bin/env python3
"""1799: DAILY_2026-12-13 increment 1790-1794 check + 1485-1764 gap list.
Reads HELPER_TODO snapshot + pulled DAILY copy; prints checks/fails/gaps.
Gap caliber (stated, two tiers):
  strict = explicit bullet '**N' in DAILY.
  loose  = strict OR 'N_任务'/'N_task' dirname OR a range 'X-Y'/'X–Y'
           (3-4 digit ends, span<=400) covering N OR heading line containing N.
Bare number occurrences are NOT counted (values/dates would inflate).
No strategy claim; positive pass-claim detection per 292 gate."""
import argparse, re, sys
from pathlib import Path

def find(cands):
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    return None

def segments(nums):
    segs = []
    for n in nums:
        if segs and n == segs[-1][1] + 1:
            segs[-1][1] = n
        else:
            segs.append([n, n])
    return ",".join(f"{a}-{b}" if a != b else f"{a}" for a, b in segs) or "none"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default=None)
    ap.add_argument("--daily", default=None)
    ap.add_argument("--lo", type=int, default=1790)
    ap.add_argument("--hi", type=int, default=1794)
    ap.add_argument("--gap-lo", type=int, default=1485)
    ap.add_argument("--gap-hi", type=int, default=1764)
    a = ap.parse_args()
    here = Path(__file__).resolve().parent
    todo = find([a.todo, here.parent / "HELPER_TODO_new.md", here / "HELPER_TODO_new.md",
                 Path.home() / "workspace/goals/goal-4/hidden_files/helper-1807-1213/HELPER_TODO_new.md"])
    daily = find([a.daily, here / "DAILY_copy.md", here.parent / "DAILY_copy.md"])
    print(f"todo={todo}")
    print(f"daily={daily}")
    checks = fails = gaps = 0
    def chk(name, ok, gap=False):
        nonlocal checks, fails, gaps
        checks += 1
        if not ok:
            if gap: gaps += 1
            else: fails += 1
        print(f"CHECK {name} {'OK' if ok else ('GAP' if gap else 'FAIL')}")
    chk("todo_exists", todo is not None)
    chk("daily_exists", daily is not None, gap=True)
    if todo is None:
        print(f"checks={checks} fails={fails} gaps={gaps}"); return 1
    lines = todo.read_text(encoding="utf-8", errors="replace").splitlines()
    daily_text = daily.read_text(encoding="utf-8", errors="replace") if daily else ""
    print(f"daily_chars={len(daily_text)} daily_lines={daily_text.count(chr(10))+1 if daily_text else 0}")
    title = daily_text.splitlines()[0] if daily_text else ""
    print(f"daily_title={title}")
    print(f"daily_is_prewrite={'预写版' in title} daily_is_final={'终版' in title and '预写' not in title}")
    headings = [l for l in daily_text.splitlines() if l.startswith("## ")]
    print(f"daily_headings={len(headings)}")
    for h in headings[-6:]:
        print(f"HEADING {h}")
    neg = ["不报过线", "无过线", "无新过线", "不过线", "未过线", "不升级", "降级观察",
           "正式过线仍为 0", "正式过线仍0", "正式过线为零", "正式过线候选：0",
           "正式过线候选仍为 0", "≠过线", "不构成过线", "维持不等于过线",
           "新增过线宣称0", "过线宣称0", "过线计数", "无新过线候选"]
    def todo_line(n):
        hits = [l for l in lines if re.match(rf"^{n}\.\s", l)]
        return hits
    # --- increment 1790-1794 ---
    items = []
    for n in range(a.lo, a.hi + 1):
        hits = todo_line(n)
        chk(f"item{n}_found", len(hits) == 1)
        if not hits:
            continue
        line = hits[0]
        checked = "✅" in line
        chk(f"item{n}_checked", checked)
        m = re.search(r"✅\s*(\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2})\s*(.*)$", line)
        ts = m.group(1) if m else "未核实"
        concl = m.group(2).strip() if m else "未核实"
        dm = re.search(r"research/helper/([^\s/（(]+)/", line)
        dirname = dm.group(1) if dm else "未核实"
        chk(f"item{n}_dir", dm is not None)
        in_daily = f"**{n}" in daily_text or f"{n}_任务" in daily_text or f"{n}_task" in daily_text
        chk(f"item{n}_in_daily", in_daily, gap=True)
        stripped = concl
        for ph in neg:
            stripped = stripped.replace(ph, "")
        claim = ("过线" in stripped) or ("五线全过" in stripped)
        items.append((n, checked, ts, dirname, in_daily, claim, concl))
        print(f"ITEM {n} checked={int(checked)} ts={ts} dir={dirname} in_daily={int(in_daily)} claim={int(claim)} concl={concl}")
    n_items = len(items)
    n_checked = sum(1 for i in items if i[1])
    n_in_daily = sum(1 for i in items if i[4])
    claims = [i for i in items if i[5]]
    print(f"range={a.lo}-{a.hi} items={n_items} checked={n_checked} in_daily={n_in_daily} not_in_daily={n_items-n_in_daily}")
    print(f"new_pass_claims={len(claims)}")
    for c in claims:
        print(f"CLAIM {c[0]} concl={c[6]} split_half_evidence_in_line={'分半' in c[6]} verdict={'降级观察' if '分半' not in c[6] else '未核实'}")
    chk("all_checked", n_checked == a.hi - a.lo + 1)
    chk("claims_zero", len(claims) == 0)
    # --- gap segment 1485-1764 ---
    # range coverage from DAILY text
    covered_by_range = set()
    range_hits = []
    for m in re.finditer(r"(?<!\d)(\d{3,4})\s*[–—-]\s*(\d{3,4})(?!\d)", daily_text):
        x, y = int(m.group(1)), int(m.group(2))
        if 1000 <= x <= y <= 2999 and y - x <= 400:
            range_hits.append((x, y))
            covered_by_range.update(range(x, y + 1))
    print(f"daily_ranges_parsed={len(range_hits)} ranges={sorted(set(range_hits))}")
    heading_nums = set()
    for h in headings:
        heading_nums.update(int(x) for x in re.findall(r"(?<!\d)(\d{3,4})(?!\d)", h))
    strict_present, loose_present = [], []
    todo_checked_gap, todo_missing_gap = [], []
    for n in range(a.gap_lo, a.gap_hi + 1):
        strict = f"**{n}" in daily_text
        loose = strict or f"{n}_任务" in daily_text or f"{n}_task" in daily_text \
            or n in covered_by_range or n in heading_nums
        if strict: strict_present.append(n)
        if loose: loose_present.append(n)
        hits = todo_line(n)
        if hits and "✅" in hits[0]:
            todo_checked_gap.append(n)
        elif not hits:
            todo_missing_gap.append(n)
    total_gap = a.gap_hi - a.gap_lo + 1
    strict_missing = [n for n in range(a.gap_lo, a.gap_hi + 1) if n not in set(strict_present)]
    loose_missing = [n for n in range(a.gap_lo, a.gap_hi + 1) if n not in set(loose_present)]
    loose_only = [n for n in loose_present if n not in set(strict_present)]
    print(f"gap_range={a.gap_lo}-{a.gap_hi} total={total_gap}")
    print(f"gap_todo_checked={len(todo_checked_gap)} gap_todo_unchecked_or_missing={total_gap-len(todo_checked_gap)} gap_todo_no_line={len(todo_missing_gap)}")
    print(f"gap_strict_present={len(strict_present)} gap_strict_missing={len(strict_missing)}")
    print(f"gap_loose_present={len(loose_present)} gap_loose_missing={len(loose_missing)} gap_loose_only_no_bullet={len(loose_only)}")
    print(f"gap_strict_present_list={strict_present}")
    print(f"gap_loose_present_list={loose_present}")
    print(f"gap_loose_missing_segments={segments(loose_missing)}")
    print(f"gap_strict_missing_segments={segments(strict_missing)}")
    # checked in TODO but loose-missing in DAILY = true merge backlog
    backlog = [n for n in loose_missing if n in set(todo_checked_gap)]
    print(f"gap_backlog_checked_but_loose_missing={len(backlog)} segments={segments(backlog)}")
    bare = [n for n in range(a.gap_lo, a.gap_hi + 1)
            if re.search(rf"(?<!\d){n}(?!\d)", daily_text)]
    print(f"gap_bare_number_present_excluded={len(bare)} list={bare} (decimals/values, not item mentions)")
    chk("gap_total_280", total_gap == 280)
    chk("gap_loose_present_plus_missing", len(loose_present) + len(loose_missing) == total_gap)
    chk("gap_strict_subset_loose", set(strict_present) <= set(loose_present))
    nums = [int(x) for x in re.findall(r"\*\*(\d{3,4})[\s：:]", daily_text)]
    print(f"daily_bullet_max_item={max(nums) if nums else '未核实'} daily_bullet_count={len(nums)}")
    print(f"checks={checks} fails={fails} gaps={gaps}")
    print("verdict=校验完成;1790-1794未并入记缺口,1485-1764缺口见上,待22:00终版按序并入不得跳段;新增过线宣称见上;非终版不报过线")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
