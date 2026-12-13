#!/usr/bin/env python3
"""1489 DAILY_2026-12-13增量十七：1480-1484并入预写版，1485-1488列待填，22:00待填更新。
幂等：源DAILY已含本增量标记则不重复追加。结论逐字取自HELPER_TODO打勾行，不改写。
离线，不推仓库。"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_DAILY = HERE / "../../../helper-0947-1213/out/1484_task/DAILY_2026-12-13.md"
TODO = HERE / "../../HELPER_TODO.md"
OUT_DAILY = HERE / "DAILY_2026-12-13.md"
MARKER = "## 1480–1484 增量（1489 并入，仍预写版）"

todo_lines = TODO.read_text(encoding="utf-8").splitlines()

def tick_conclusion(n):
    for line in todo_lines:
        if line.startswith(f"{n}.") and "✅" in line:
            return line.split("✅", 1)[1].strip()
    raise SystemExit(f"FAIL no tick line for {n}")

def pending_title(n):
    for line in todo_lines:
        if line.startswith(f"{n}."):
            assert "✅" not in line, f"{n} unexpectedly ticked"
            return line.split("。交付")[0].strip() + "。"
    raise SystemExit(f"FAIL no line for {n}")

merged = {n: tick_conclusion(n) for n in range(1480, 1485)}
pending = {n: pending_title(n) for n in range(1485, 1489)}

# 正式过线判定：5项结论均须明写无过线/正式过线仍0，且无一宣称过线候选
for n, c in merged.items():
    assert ("无过线" in c) or ("正式过线仍0" in c), (n, c)
formal_pass = 0

section_lines = [
    "",
    MARKER,
    "",
    "1480–1484 共 5/5 项已打勾并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论原样引用 HELPER_TODO 打勾行，不改写：",
    "",
]
for n in range(1480, 1485):
    section_lines.append(f"- **{n}**：{merged[n]}")
section_lines += ["", "### 1485–1488 待填（进行中，下一增量并入）", ""]
for n in range(1485, 1489):
    section_lines.append(
        f"- **{n} 待填（进行中，下一增量并入）**：{pending[n]}结论未出，未核实，不编造。")
section_lines += [
    "",
    "### 22:00 终版待填项（1489 更新）",
    "",
    "1. 1485–1489 及当日后续项结论并入：1485–1488 本轮并行在做、结论未出，1489 为本增量十七（1480–1484 共5/5已并入）；下一增量须并入 1485–1488 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1480–1484 无过线，正式过线仍为 0）。",
    "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1482 三账审计日志完整性干跑基线误报0、13类变异检出13/13，但real_fetch=0、真实日志未核实、只干跑不实抓）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
    "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
    "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。",
    "",
]
section = "\n".join(section_lines)

src = SRC_DAILY.read_text(encoding="utf-8")
already = MARKER in src
daily = src if already else src.rstrip("\n") + "\n" + section
OUT_DAILY.write_text(daily, encoding="utf-8")

checks = []
checks.append(("marker_once", daily.count(MARKER) == 1))
for n in range(1480, 1485):
    checks.append((f"merged_{n}_verbatim", merged[n] in daily))
for n in range(1485, 1489):
    checks.append((f"pending_{n}", f"**{n} 待填" in daily and pending[n] in daily))
checks.append(("formal_pass_zero_stated", "正式过线候选仍为 0" in daily))
checks.append(("final_todo_1489", "22:00 终版待填项（1489 更新）" in daily))
checks.append(("still_prewrite", "预写版" in daily.splitlines()[0]))
passed = sum(1 for _, ok in checks if ok)
for name, ok in checks:
    print(f"CHECK {name} {'ok' if ok else 'FAIL'}")
assert passed == len(checks), "check failed"
print(f"MERGE1489 already_present={int(already)} merged=5/5 pending=4 formal_pass={formal_pass} "
      f"checks={passed}/{len(checks)} daily_chars={len(daily)}")
print("NOTE1489 prewrite only, 22:00 final pending; formal passing candidates = 0, none to report.")
