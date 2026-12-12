#!/usr/bin/env python3
"""1424 DAILY增量四校验：1415-1419并入、1420-1423待填、正式过线0。只读同目录DAILY。"""
import pathlib, re, sys
here = pathlib.Path(__file__).resolve().parent
daily = (here / "DAILY_2026-12-13.md").read_text(encoding="utf-8")
checks = []
def chk(name, ok, detail=""):
    checks.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
# 增量四节存在且在其后含编号
idx = daily.find("## 1415–1419 增量（1424 并入")
chk("increment_section", idx >= 0)
tail = daily[idx:] if idx >= 0 else ""
for n in range(1415, 1420):
    chk(f"has_{n}", bool(re.search(rf"\*\*{n}\*\*：2026-12-13 07:55 ", tail)))
chk("count_5of5", "1415–1419 共 5/5" in tail)
for n in range(1420, 1424):
    chk(f"pending_{n}", f"**{n} 待填（进行中，22:00终版前并入）**" in tail)
chk("pending_no_conclusion", tail.count("结论未出，未核实，不编造") >= 4, f"count={tail.count('结论未出，未核实，不编造')}")
chk("formal_zero", "正式过线候选仍为 0" in tail and "正式过线仍为 0" in tail)
chk("todo_1424_update", "### 22:00 终版待填项（1424 更新）" in tail)
chk("todo_1420_1424", "1420–1424 本批结论并入" in tail)
chk("paper_day1_1214", "12-14 纸面首日" in tail)
chk("still_draft", "仍预写版" in tail and "未更新前不得当终版引用" in tail)
# 1415-1419结论关键词原样（防改写抽查）
for kw in ["空账24行(冷门maskA4+W4预候选20)", "隐含股本CV中位0.004692", "2026年93笔净均值-0.0049",
           "组合回撤-0.1997", "1393-1414共22/22"]:
    chk(f"verbatim_{kw[:12]}", kw in tail)
print(f"daily_chars={len(daily)} daily_lines={daily.count(chr(10))}")
print(f"checks={sum(checks)}/{len(checks)} fails={len(checks)-sum(checks)}")
print("formal_pass_candidates=0")
sys.exit(0 if all(checks) else 1)
