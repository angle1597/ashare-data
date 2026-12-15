#!/usr/bin/env python3
"""4322 帮手全部在途项自检: parse HELPER_TODO snapshot, list un-done numbered items.

Done marker = '✅' followed by a date (YYYY-MM-DD). A bare ✅ inside a title
(e.g. 4322 '未✅项') is NOT a completion mark.
Categories (pre-fixed by task brief): old-blocked / waiting-paper-period / in-flight.
Blocking reason = inline 【...】 annotation quoted verbatim; if none, the
judgement condition stated in the item text itself is quoted.
No repo push, no strategy judgement. formal_pass=0.
"""
import re
from collections import Counter
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1517/HELPER_TODO.md"

OLD_BLOCKED = {3, 5, 17, 39, 41, 51}
WAITING_PAPER = {92, 94, 96, 99, 100}
# everything else un-done = in-flight this batch (4321/4322 at snapshot time)

# Expected completion: condition only, taken from the item's own text;
# no calendar date is invented where the line gives none (marked 未核实).
EXPECTED = {
    3: "HF全量分片流式/数据到位后;行内未给完成日期,未核实(97项截止2026-12-31见下)",
    5: "北向待Actions季度快照重试后;行内未给完成日期,未核实",
    17: "北向数据到位后重测;行内未给完成日期,未核实",
    39: "补正文爬取后重测;行内未给完成日期,未核实",
    41: "补正文解析后只测首版重测;行内未给完成日期,未核实",
    51: "北向数据到位后;季度版候选过薄,完成日期未核实",
    92: "2026-12-14起新信号满50笔后一次性判定",
    94: "纸面期同标准复判后(纸面期未开始)",
    96: "12-14起真实9:25快照满20个交易日后一次性判定",
    99: "纸面3个月期满后判定(12-14起)",
    100: "12-17前更新周报,其后每月结算",
    4321: "本批在途并行项;预计完成时刻未核实",
    4322: "本项自检,本轮交付即完成(快照时尚未打勾)",
}

NUM_RE = re.compile(r"^\s*(\d+)\.\s(.*)$")
DONE_RE = re.compile(r"✅\s*\d{4}-\d{2}-\d{2}")
BRACKET_RE = re.compile(r"【([^】]*)】")


def category(n):
    if n in OLD_BLOCKED:
        return "旧阻塞"
    if n in WAITING_PAPER:
        return "待纸面期"
    return "在途"


def title_of(body):
    return re.split(r"[：。]", body, maxsplit=1)[0].strip()


def reason_of(n, body):
    m = BRACKET_RE.search(body)
    if m and any(k in m.group(1) for k in ("未打勾", "卡点", "半判定")):
        return "行内标注:【" + m.group(1).strip() + "】"
    if m:  # bracket is only a definition pointer (e.g. 100), quote condition too
        cond = BRACKET_RE.sub("", body).split("交付")[0].strip()
        return "行内标注:【" + m.group(1).strip() + "】;判定条件(原文):" + cond
    if n in WAITING_PAPER:
        cond = body.split("交付")[0].strip()
        return "无【】标注;判定条件即阻塞原因(原文):" + cond
    return "无行内阻塞标注;本批在途,快照时尚未打勾"


def main():
    lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    rows = []
    for lineno, line in enumerate(lines, 1):
        m = NUM_RE.match(line)
        if m:
            rows.append((int(m.group(1)), lineno, m.group(2).strip()))
    done = [r for r in rows if DONE_RE.search(r[2])]
    undone = [r for r in rows if not DONE_RE.search(r[2])]
    bare_check = [r[0] for r in rows if "✅" in r[2] and not DONE_RE.search(r[2])]
    dup = sorted(n for n, c in Counter(r[0] for r in rows).items() if c > 1)
    cat_count = Counter(category(n) for n, _, _ in undone)

    print("4322 帮手全部在途项自检")
    print(f"source={SRC}")
    print(f"snapshot_lines={len(lines)}")
    print(f"numbered_lines={len(rows)} unique_numbers={len({r[0] for r in rows})} duplicate_numbers={dup}")
    print(f"done_check_date={len(done)} undone={len(undone)}")
    print(f"bare_check_not_done={bare_check} (title contains ✅ but no ✅+date completion mark)")
    print(f"funnel_check: done+undone={len(done)+len(undone)} == numbered_lines={len(rows)} -> {len(done)+len(undone)==len(rows)}")
    for cat in ("旧阻塞", "待纸面期", "在途"):
        nums = [n for n, _, _ in undone if category(n) == cat]
        print(f"category {cat}: count={cat_count[cat]} numbers={nums}")
    print(f"category_sum={sum(cat_count.values())} == undone={len(undone)} -> {sum(cat_count.values())==len(undone)}")

    # cross-reference: item 97 deadline for old data-blocked lines
    for n, lineno, body in rows:
        if n == 97 and DONE_RE.search(body):
            m = DONE_RE.search(body)
            print(f"xref_97_line={lineno} excerpt={body[m.start():m.start()+120]}")
            break

    print()
    print("undone_items:")
    for n, lineno, body in undone:
        print(f"- {n} | {category(n)} | line={lineno} | {title_of(body)}")
        print(f"  reason: {reason_of(n, body)}")
        print(f"  expected: {EXPECTED.get(n, '未核实')}")
    print()
    print("formal_pass=0")


if __name__ == "__main__":
    main()
