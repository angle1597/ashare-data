#!/usr/bin/env python3
"""2755 DAILY夜间二更材料: 解析/tmp/HELPER_TODO.md统计今日✅/尾部编号/正式过线表述. 无新回测."""
import json, re
from pathlib import Path

TODO = Path("/tmp/HELPER_TODO.md")
OUT = Path(__file__).with_name("output.txt")
RES = Path(__file__).with_name("results.json")
text = TODO.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()

item_re = re.compile(r"^(\d+)\.\s")
items = {}  # num -> line (last occurrence wins; report dup count)
dups = 0
for ln in lines:
    m = item_re.match(ln)
    if m:
        n = int(m.group(1))
        if n in items: dups += 1
        items[n] = ln

def checked(n): return "✅" in items.get(n, "")
def checked_today(n): return "✅ 2026-12-14" in items.get(n, "")

nums = sorted(items)
tail = nums[-1] if nums else None
today_all = [n for n in nums if checked_today(n)]
today_le2750 = [n for n in today_all if n <= 2750]
today_le2740 = [n for n in today_all if n <= 2740]
today_2741_2750 = [n for n in today_all if 2741 <= n <= 2750]
unchecked_le2750 = [n for n in nums if n <= 2750 and not checked(n)]
unchecked_2741_2750 = [n for n in range(2741, 2751) if n in items and not checked(n)]
missing_2741_2750 = [n for n in range(2741, 2751) if n not in items]
total_checked = [n for n in nums if checked(n)]

# 正式过线表述: 2741-2750结论段(✅后)中 formal_pass / 正式过线 / 报过线候选
concl = {}
formal = {}
for n in range(2741, 2751):
    ln = items.get(n, "")
    c = ln.split("✅", 1)[1].strip() if "✅" in ln else ""
    concl[n] = c
    formal[n] = {
        "formal_pass_0": "formal_pass=0" in c,
        "formal_pass_nonzero": bool(re.search(r"formal_pass=[1-9]", c)),
        "正式过线0": "正式过线0" in c,
        "报过线候选": "报过线候选" in c,
        "不报正式过线": "不报正式过线" in c,
        "降级观察": "降级观察" in c,
    }
any_pass_claim = any(v["formal_pass_nonzero"] or v["报过线候选"] for v in formal.values())
formal_pass = 0 if not any_pass_claim else "未核实(存在过线表述,须人工核)"

res = {
    "item": 2755, "date": "2026-12-14", "source": str(TODO),
    "numbered_items": len(nums), "dup_number_lines": dups,
    "tail_number": tail,
    "today_checked_all": len(today_all),
    "today_checked_le2750": len(today_le2750),
    "today_checked_le2740": len(today_le2740),
    "today_checked_2741_2750": len(today_2741_2750),
    "today_range_le2750": [min(today_le2750), max(today_le2750)] if today_le2750 else None,
    "total_checked": len(total_checked),
    "unchecked_le2750": unchecked_le2750,
    "unchecked_2741_2750": unchecked_2741_2750,
    "missing_2741_2750": missing_2741_2750,
    "formal_pass": formal_pass,
    "formal_expressions_2741_2750": {str(k): v for k, v in formal.items()},
    "conclusions_2741_2750": {str(k): v for k, v in concl.items()},
    "new_backtest": False, "trials": 0,
}
RES.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

o = []
o.append("2755 DAILY_2026-12-14夜间二更材料 解析统计 (无新回测, trials=0)")
o.append(f"source={TODO} numbered_items={len(nums)} dup_number_lines={dups} tail_number={tail}")
o.append(f"today_checked_all(✅ 2026-12-14)={len(today_all)}")
o.append(f"today_checked_le2740={len(today_le2740)} today_checked_2741_2750={len(today_2741_2750)} today_checked_le2750={len(today_le2750)}")
o.append(f"today_range_le2750={res['today_range_le2750']} total_checked={len(total_checked)}")
o.append(f"unchecked_le2750={unchecked_le2750} (count={len(unchecked_le2750)})")
o.append(f"unchecked_2741_2750={unchecked_2741_2750} missing_2741_2750={missing_2741_2750}")
o.append(f"formal_pass={formal_pass} any_pass_claim_2741_2750={any_pass_claim}")
for n in range(2741, 2751):
    o.append(f"{n} formal={formal[n]}")
    o.append(f"{n} conclusion: {concl[n]}")
OUT.write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
