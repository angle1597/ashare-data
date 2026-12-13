#!/usr/bin/env python3
"""1804: DAILY_2026-12-13 increment 1795-1799 check + 310-backlog merge plan arithmetic.

Mechanical text check only (no backtest). Reads a HELPER_TODO.md snapshot and a
DAILY_2026-12-13.md copy; never writes either. Presence in DAILY uses two tiers:
  strict = explicit conclusion bullet "**N**：" / "**N**:"
  loose  = strict, or "N_任务"/"N_task" dir name, or a range "X-Y"/"X–Y"
           (3-4 digit ends, span<=400) covering N, or a heading line containing N.
Placeholder bullets "**N 待填" are counted separately: a placeholder is NOT a
merged conclusion. Bare numbers are not counted (decimals would inflate).
"""
import argparse
import re
import sys

NEG_PHRASES = [
    "不报过线", "无正式过线候选", "无正式过线", "正式过线为零", "正式过线仍0",
    "正式过线仍为0", "正式过线为0", "正式过线计数0", "无过线候选", "无过线",
    "不过线", "未过线", "无新过线", "新增过线宣称0", "过线宣称0", "过线仍0",
    "过线为零", "降级观察", "不升级",
]
CHECK_RE = re.compile(r"✅\s*(\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2})\s*(.*)")


def parse_todo(text):
    items = {}
    for line in text.splitlines():
        m = re.match(r"(\d+)\.\s", line)
        if m:
            items[int(m.group(1))] = line
    return items


def conclusion(line):
    m = CHECK_RE.search(line or "")
    return (m.group(1), m.group(2)) if m else (None, "")


def pass_claims(concl):
    s = concl
    for p in sorted(NEG_PHRASES, key=len, reverse=True):
        s = s.replace(p, "")
    return s.count("过线") + s.count("五线全过")


def daily_presence(daily):
    strict = {int(n) for n in re.findall(r"\*\*(\d+)\*\*[：:]", daily)}
    placeholder = {int(n) for n in re.findall(r"\*\*(\d+) 待填", daily)}
    ranges = []
    for a, b in re.findall(r"(\d{3,4})\s*[-–]\s*(\d{3,4})", daily):
        a, b = int(a), int(b)
        if 0 <= b - a <= 400:
            ranges.append((a, b))
    headings = [l for l in daily.splitlines() if l.startswith("#")]

    def loose(n):
        if n in strict:
            return True
        if f"{n}_任务" in daily or f"{n}_task" in daily:
            return True
        if any(a <= n <= b for a, b in ranges):
            return True
        return any(re.search(rf"(?<!\d){n}(?!\d)", h) for h in headings)

    return strict, placeholder, loose


def segment(items, strict, loose, lo, hi):
    seg = list(range(lo, hi + 1))
    return {
        "lo": lo, "hi": hi, "total": len(seg),
        "todo_lines": sum(n in items for n in seg),
        "todo_checked": sum("✅" in items.get(n, "") for n in seg),
        "strict_present": sum(n in strict for n in seg),
        "loose_present": sum(loose(n) for n in seg),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", required=True, help="HELPER_TODO.md snapshot path")
    ap.add_argument("--daily", required=True, help="DAILY_2026-12-13.md copy path")
    args = ap.parse_args()

    todo_text = open(args.todo, encoding="utf-8").read()
    daily = open(args.daily, encoding="utf-8").read()
    items = parse_todo(todo_text)
    strict, placeholder, loose = daily_presence(daily)

    checks = fails = gaps = 0

    def check(name, ok, detail=""):
        nonlocal checks, fails
        checks += 1
        if not ok:
            fails += 1
        print(f"check {name}={'PASS' if ok else 'FAIL'} {detail}".rstrip())

    print(f"todo_numbered_items={len(items)} todo_max_item={max(items) if items else 0}")
    print(f"daily_chars={len(daily)} daily_lines={len(daily.splitlines())}")
    print(f"daily_is_prewrite={'预写版' in daily.splitlines()[0] if daily else False}")
    print(f"daily_conclusion_bullets={len(strict)} daily_conclusion_max={max(strict) if strict else 0}")
    print(f"daily_placeholder_bullets={len(placeholder)}")
    ph_no_concl = sorted(placeholder - strict)
    ph_with_concl = sorted(placeholder & strict)
    print(f"placeholder_without_conclusion={ph_no_concl}")
    print(f"placeholder_stale_with_conclusion_count={len(ph_with_concl)}")
    headings2 = [l for l in daily.splitlines() if l.startswith("## ")]
    print(f"daily_last_h2={headings2[-1] if headings2 else 'NONE'}")

    # --- increment 1795-1799 ---
    print("range=1795-1799")
    new_claims = 0
    for n in range(1795, 1800):
        line = items.get(n, "")
        ts, concl = conclusion(line)
        claims = pass_claims(concl)
        new_claims += claims
        in_strict, in_loose = n in strict, loose(n)
        if not in_loose:
            gaps += 1
        print(f"item {n} checked={'✅' in line} time={ts} dir_token={f'{n}_任务' in line} "
              f"in_daily_strict={in_strict} in_daily_loose={in_loose} pass_claims={claims}")
        print(f"item {n} conclusion={concl}")
        check(f"item{n}_line_exists", n in items)
        check(f"item{n}_checked_with_time", ts is not None)
        check(f"item{n}_dir_token", f"{n}_任务" in line)
    print(f"increment_checked={sum('✅' in items.get(n, '') for n in range(1795, 1800))}/5")
    print(f"increment_in_daily_loose={sum(loose(n) for n in range(1795, 1800))}/5")
    print(f"new_pass_claims={new_claims}")
    check("increment_all_checked", all("✅" in items.get(n, "") for n in range(1795, 1800)))
    check("increment_no_new_pass_claims", new_claims == 0)

    # --- backlog segments (1799 named 310 = 1485-1794) ---
    segs = {}
    for name, lo, hi in [
        ("boundary_1480_1484", 1480, 1484),
        ("gap_1485_1764", 1485, 1764),
        ("seg_1765_1789", 1765, 1789),
        ("seg_1790_1794", 1790, 1794),
        ("seg_1795_1799", 1795, 1799),
        ("named310_1485_1794", 1485, 1794),
        ("named_plus_new_1485_1799", 1485, 1799),
        ("true_backlog_1480_1799", 1480, 1799),
    ]:
        s = segment(items, strict, loose, lo, hi)
        segs[name] = s
        print(f"segment {name} total={s['total']} todo_lines={s['todo_lines']} "
              f"todo_checked={s['todo_checked']} strict_present={s['strict_present']} "
              f"loose_present={s['loose_present']}")
        check(f"{name}_all_checked", s["todo_checked"] == s["total"])
        # strict = conclusion bullet; loose can be inflated by placeholder /
        # range mentions (exactly the 1480-1484 boundary case), so the
        # merged-conclusion verdict uses strict.
        check(f"{name}_no_conclusion_bullet", s["strict_present"] == 0)

    named = segs["named310_1485_1794"]["total"]
    plus_new = segs["named_plus_new_1485_1799"]["total"]
    true_total = segs["true_backlog_1480_1799"]["total"]
    print(f"backlog_arithmetic named310={named} plus_new5={plus_new} "
          f"plus_boundary5={true_total}")
    check("backlog_arithmetic", (named, plus_new, true_total) == (310, 315, 320))
    check("placeholder_gap_is_1480_1483", ph_no_concl == [1480, 1481, 1482, 1483])
    check("daily_conclusion_max_1479", (max(strict) if strict else 0) == 1479)
    check("daily_still_prewrite", "预写版" in (daily.splitlines()[0] if daily else ""))

    # --- merge shard plan arithmetic: 5 shards x 64 = 320 (1480-1799) ---
    shards = []
    start = 1480
    for i in range(5):
        lo, hi = start + i * 64, start + (i + 1) * 64 - 1
        shards.append((lo, hi))
        print(f"shard {i + 1} range={lo}-{hi} items={hi - lo + 1} "
              f"todo_checked={sum('✅' in items.get(n, '') for n in range(lo, hi + 1))}")
    check("shards_cover_320", sum(hi - lo + 1 for lo, hi in shards) == 320
          and shards[0][0] == 1480 and shards[-1][1] == 1799)
    check("shards_contiguous", all(shards[i][1] + 1 == shards[i + 1][0] for i in range(4)))

    # token-preservation workload inside backlog (must survive merge verbatim)
    for tok in ["未核实", "降级", "过线"]:
        cnt = sum(tok in conclusion(items.get(n, ""))[1] for n in range(1480, 1800))
        print(f"backlog_conclusions_containing_{tok}={cnt}")

    print(f"checks={checks} fails={fails} gaps={gaps} "
          f"(gaps = 1795-1799 not yet merged into DAILY, not check failures)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
