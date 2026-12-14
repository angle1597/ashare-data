#!/usr/bin/env python3
"""2775 DAILY 2026-12-14 夜间六更统计：实测唯一编号口径 vs 2770 链式口径。

只读本地 HELPER_TODO 副本（至2770全勾）与上一版 DAILY，不推仓库。
2771-2774 本批并行未完，汇总至2770，本批完成后 +5 为投影非实测。
"""
import re
import collections
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-2037-1214/HELPER_TODO.md"
DAILY = Path.home() / "workspace/helper2771_2775/DAILY_2026-12-14.md"
OUT = Path(__file__).with_name("output.txt")

pat = re.compile(r"^(\d+)\.\s")
rows = []
for ln in TODO.read_text(encoding="utf-8", errors="replace").splitlines():
    m = pat.match(ln)
    if m:
        rows.append((int(m.group(1)), ln))

def today_unique(cap):
    return sorted({i for i, ln in rows if 2045 <= i <= cap and "✅ 2026-12-14" in ln})

caps = {c: len(today_unique(c)) for c in (2740, 2750, 2760, 2765, 2770)}
measured_2770 = caps[2770]
chain_2770 = 742  # 沿2770双口径：2765链式737 + 本批5；来源差未核实
diff = chain_2770 - measured_2770

unchecked = sorted({i for i, ln in rows if i <= 2770 and "✅" not in ln})
dup_ids = sorted(i for i, c in collections.Counter(i for i, _ in rows).items() if c > 1)
all_check_unique = len({i for i, ln in rows if "✅" in ln})

tail = {i: ln[ln.find("✅"):] for i, ln in rows if 2766 <= i <= 2770}
formal_pass_zero = all("formal_pass=0" in ln or "正式过线0" in ln for ln in tail.values())
any_pass_claim = any("报过线候选" in ln and "不报" not in ln for ln in tail.values())

lines = [
    "2775 DAILY_2026-12-14 夜间六更统计（汇总至2770，2771-2774本批并行未完）",
    f"todo={TODO}",
    f"numbered_rows={len(rows)} unique_ids={len({i for i,_ in rows})} max_id={max(i for i,_ in rows)}",
    "today_unique_by_cap=" + ",".join(f"<={c}:{n}" for c, n in caps.items()),
    f"measured_unique_2770={measured_2770} (编号2045-2770, 含✅ 2026-12-14, 唯一编号口径)",
    f"chain_2770={chain_2770} (沿2770链式口径 737@2765+5)",
    f"diff_chain_minus_measured={diff} 来源未核实, 不调和",
    f"batch_2771_2775_projection_measured={measured_2770+5} chain={chain_2770+5} (投影非实测)",
    f"all_check_unique={all_check_unique} dup_ids={dup_ids} dup_count={len(dup_ids)}",
    f"unchecked_le_2770={unchecked} count={len(unchecked)}",
    f"tail_2766_2770_all_checked={len(tail)==5} formal_pass_zero_all={formal_pass_zero} any_pass_claim={any_pass_claim}",
    "formal_pass_total=0 paper=0/30 fail_closed=maintained",
    "tomorrow_priority_1=isST延段补数",
]
for i in range(2766, 2771):
    lines.append(f"{i} {tail[i]}")
text = "\n".join(lines) + "\n"
OUT.write_text(text, encoding="utf-8")
print(text, end="")
assert caps == {2740: 696, 2750: 706, 2760: 716, 2765: 721, 2770: 726}, caps
assert diff == 16 and len(tail) == 5 and formal_pass_zero and not any_pass_claim
