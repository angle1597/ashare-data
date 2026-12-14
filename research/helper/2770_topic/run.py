#!/usr/bin/env python3
"""2770 DAILY_2026-12-14夜间五更材料: 解析本地HELPER_TODO副本统计今日✅/正式过线表述. 无新回测.
口径双记: (a)沿2765链式口径 737(至2765)+5=742(本批2766-2770完成后投影);
(b)本地副本实测唯一编号口径. 两者差额如实打印, 不调和、不编.
2766-2769结论本地副本未含(副本尾号2765), 记本批进行中未核实.
"""
import json, re
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-20261214-2027/HELPER_TODO.md"
OUT = Path(__file__).with_name("output.txt")
RES = Path(__file__).with_name("results.json")
text = TODO.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()

item_re = re.compile(r"^(\d+)\.\s")
items, dups = {}, 0
for ln in lines:
    m = item_re.match(ln)
    if m:
        n = int(m.group(1))
        if n in items:
            dups += 1
        items[n] = ln

def checked(n): return "✅" in items.get(n, "")
def checked_today(n): return "✅ 2026-12-14" in items.get(n, "")

nums = sorted(items)
tail = nums[-1] if nums else None
today = [n for n in nums if checked_today(n)]
caps = {c: len([n for n in today if n <= c]) for c in (2740, 2750, 2755, 2760, 2765)}
unchecked_le2765 = [n for n in nums if n <= 2765 and not checked(n)]
total_checked = [n for n in nums if checked(n)]
raw_today_lines = sum("✅ 2026-12-14" in ln for ln in lines)
raw_checked_lines = sum("✅" in ln for ln in lines)

# 沿2765链式口径(父级给定): 至2765为737, 本批2766-2770完成后+5=742
claimed_le2765, claimed_after_batch = 737, 742
measured_le2765 = caps[2765]
measured_after_batch = measured_le2765 + 5  # 投影, 非已打勾
gap = claimed_le2765 - measured_le2765

# 2751-2765正式过线表述核 + 结论原文
concl, formal = {}, {}
for n in range(2751, 2766):
    ln = items.get(n, "")
    c = ln.split("✅", 1)[1].strip() if "✅" in ln else ""
    concl[n] = c
    formal[n] = {
        "formal_pass_0": "formal_pass=0" in c,
        "formal_pass_nonzero": bool(re.search(r"formal_pass=[1-9]", c)),
        "正式过线0": "正式过线0" in c,
        "报过线候选": "报过线候选" in c,
        "降级观察": "降级观察" in c,
    }
any_pass_claim = any(v["formal_pass_nonzero"] or v["报过线候选"] for v in formal.values())
formal_pass = 0 if not any_pass_claim else "未核实(存在过线表述,须人工核)"
batch_2766_2769 = {n: ("本批进行中未核实" if n not in items or not checked(n) else concl.get(n, "")) for n in range(2766, 2770)}

res = {
    "item": 2770, "date": "2026-12-14", "source": str(TODO),
    "numbered_items_unique": len(nums), "dup_number_lines": dups, "tail_number": tail,
    "today_checked_measured_unique": len(today),
    "today_checked_by_cap": {str(k): v for k, v in caps.items()},
    "today_range": [min(today), max(today)] if today else None,
    "raw_today_lines": raw_today_lines, "raw_checked_lines": raw_checked_lines,
    "total_checked_unique": len(total_checked),
    "unchecked_le2765": unchecked_le2765,
    "claimed_along_2765_le2765": claimed_le2765,
    "claimed_along_2765_after_2766_2770": claimed_after_batch,
    "measured_after_2766_2770_projection": measured_after_batch,
    "gap_claimed_minus_measured": gap,
    "formal_pass": formal_pass,
    "any_pass_claim_2751_2765": any_pass_claim,
    "formal_expressions_2751_2765": {str(k): v for k, v in formal.items()},
    "conclusions_2751_2765": {str(k): v for k, v in concl.items()},
    "batch_2766_2769": {str(k): v for k, v in batch_2766_2769.items()},
    "paper": "0/30", "fail_closed": True,
    "new_backtest": False, "trials": 0,
}
RES.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

o = []
o.append("2770 DAILY_2026-12-14夜间五更材料 解析统计 (无新回测, trials=0)")
o.append(f"source={TODO}")
o.append(f"numbered_items_unique={len(nums)} dup_number_lines={dups} tail_number={tail}")
o.append(f"today_checked_measured_unique(✅ 2026-12-14)={len(today)} today_range={res['today_range']}")
o.append(f"today_checked_by_cap={caps}")
o.append(f"raw_today_lines={raw_today_lines} raw_checked_lines={raw_checked_lines} total_checked_unique={len(total_checked)}")
o.append(f"unchecked_le2765={unchecked_le2765} (count={len(unchecked_le2765)})")
o.append(f"claimed_along_2765: le2765={claimed_le2765} after_2766_2770={claimed_after_batch} (链式投影口径)")
o.append(f"measured: le2765={measured_le2765} after_2766_2770_projection={measured_after_batch} gap_claimed_minus_measured={gap}")
o.append(f"formal_pass={formal_pass} any_pass_claim_2751_2765={any_pass_claim}")
o.append("paper=0/30 fail_closed=True (沿2743/2749/2765, 本项无新纸面信号核)")
for n in range(2751, 2766):
    o.append(f"{n} formal={formal[n]}")
    o.append(f"{n} conclusion: {concl[n]}")
for n in range(2766, 2770):
    o.append(f"{n} conclusion: {batch_2766_2769[n]}")
OUT.write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
