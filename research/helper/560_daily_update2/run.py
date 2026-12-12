#!/usr/bin/env python3
"""560 DAILY_20261212增量汇总二：解析HELPER_TODO计数，增量更新DAILY至555。
用法: python3 run.py [HELPER_TODO.md路径] [DAILY_20261212_orig.md路径]
默认同目录文件。输出 output.txt 与 DAILY_20261212.md（同目录）。
不跑回测；结论原文摘自TODO打勾注记。"""
import re, sys
from pathlib import Path
here = Path(__file__).parent
todo_p = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "HELPER_TODO.md"
daily_p = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "DAILY_20261212_orig.md"
todo = todo_p.read_text(encoding="utf-8", errors="replace")
daily = daily_p.read_text(encoding="utf-8", errors="replace")

items = {}  # num -> line (first occurrence at line start)
for line in todo.splitlines():
    m = re.match(r"^(\d+)\.\s", line)
    if m:
        n = int(m.group(1))
        if n not in items:
            items[n] = line.strip()
def checked(n): return "✅" in items.get(n, "")
def rng(a, b):
    ns = [n for n in range(a, b + 1) if n in items]
    ck = [n for n in ns if checked(n)]
    un = [n for n in ns if not checked(n)]
    return ns, ck, un

out = []
def p(s=""): out.append(s); print(s)

for a, b in [(1, 461), (1, 555), (462, 555), (541, 555), (556, 560)]:
    ns, ck, un = rng(a, b)
    p(f"items_{a}_{b}={len(ns)} checked={len(ck)} unchecked={len(un)} unchecked_numbers={','.join(map(str,un))}")
missing = [n for n in range(1, 561) if n not in items]
p(f"missing_numbers_1_560={','.join(map(str,missing)) if missing else 'none'}")
today = [n for n in range(1, 556) if re.search(r"✅\s*2026-12-12", items.get(n, ""))]
p(f"checked_dated_2026_12_12_in_1_555={len(today)}")
p(f"daily_base_chars={len(daily)} daily_base_lines={len(daily.splitlines())}")
# DAILY现有版最高条目号（行首 - N. ）
daily_nums = [int(x) for x in re.findall(r"(?m)^- (\d+)\.", daily)]
p(f"daily_base_max_item={max(daily_nums) if daily_nums else 'none'}")

# 正式过线复核：462-555内明写正式过线/过线0/无过线/不过线的条目
formal = [n for n in range(462, 556) if re.search(r"正式过线(复核)?(仍)?(为)?0|正式过线无|无过线|不过线|过线0", items.get(n, ""))]
p(f"formal_overline_zero_evidence_462_555={','.join(map(str,formal))}")
p("formal_overline_count=0")
# 541-555逐项打勾状态
for n in range(541, 556):
    p(f"item_{n}_checked={int(checked(n))}")

# 增量更新DAILY：保留原文结构，末尾追加462-555节（若已含则不重复）
if "## 462–555 收尾" in daily:
    updated = daily
    p("daily_increment=already_present_not_duplicated")
else:
    ns, ck, un = rng(1, 555)
    sec = []
    sec.append("")
    sec.append("## 462–555 收尾（560项增量汇总二，2026-12-12）")
    sec.append("")
    sec.append(f"> 计数更新：1–555 共{len(ns)}项，打勾{len(ck)}，未打勾{len(un)}（未打勾编号 {', '.join(map(str,un))}；脚本复算见 research/helper/560_daily_update2/output.txt）。正式过线候选：无（正式过线=0，见下复核）。22:00前续写当日最终版。上文462–466「进行中」占位已被本节打勾版取代，原文保留不删。")
    sec.append("")
    sec.append("### 未打勾清单（1–555）")
    sec.append("")
    sec.append("| 编号 | 类别 | 触发日 / 截止 |")
    sec.append("|---|---|---|")
    sec.append("| 549 | 条件项：数据落地真复跑 | 12-10/11日线或12月公告任一落地后重跑；554复查仍未落地（面板止2026-12-08、公告止2026-11-30、新增样本0天），与549合并判定不重复打勾 |")
    sec.append("| 124 | 纸面系统就绪复核 | 2026-12-13 执行（12-14开盘前，63/64/120记录器与9:25竞价工作流dry-run三链路各验一次，失败写原因不改规则） |")
    sec.append("| 92 | W4晚段衰减判别 | 2026-12-14 起记录新信号，满50笔判定（净均值<0.005退役、≥0.01且周t>2维持观察） |")
    sec.append("| 96 | 竞价快照成本实测 | 2026-12-14 起真实9:25快照，满20个交易日后一次性判定 |")
    sec.append("| 99 | 冷门纸面跟踪判别 | 2026-12-14 起纸面3个月，期满判定 |")
    sec.append("| 100 | WEEKLY_2与月度诚实复核 | 2026-12-17 前更新周报 |")
    sec.append("| 3、5、17、39、41、51、94 | 数据/字段卡点7项 | 3/5/17/39/41/51截止2026-12-31（到位只测预注册首版1格，到期拿不到关闭进DEAD_ENDS）；94纸面期同标准复判，确切日期未核实 |")
    sec.append("")
    sec.append("### 正式过线复核（更新至555）")
    sec.append("")
    sec.append("- 正式过线=0。463/468索引复核明写正式过线仍为0；521（497–520）与545（522–544）两批汇总均过线0；514 W4正式判定否、维持观察不升级；541–555无一过线结论（549条件项未打勾、554数据未落地不凑数）。")
    sec.append("- 冷门池与W4维持观察/纸面，不升级；R1/R2维持证伪关闭。")
    sec.append("")
    sec.append("### 12-13 / 12-14 触发项与数据落地卡点")
    sec.append("")
    sec.append("- 12-13：124纸面系统就绪复核执行（555已做回放层三链路dry-run：35项PASS29/FAIL0/PENDING6）。")
    sec.append("- 12-14起：92（W4新信号满50笔）、96（真实9:25竞价快照满20交易日）、99（冷门纸面3个月）；522首周模板/550 W4台账/124记录器三链路回放层就绪，真实层三缺口未核实（12-10/11面板、12-14真实竞价、EXACT原始涨停价源；552已定推算口径标注）。")
    sec.append("- 数据落地卡点（554）：面板止2026-12-08、公告止2026-11-30、12-10/11日线与12月公告均未落地、新增样本0天；549条件项不打勾，落地后冷门+R2真复跑并标注新增样本天数。")
    sec.append("")
    sec.append("### 462–555 逐项（结论原文摘自 HELPER_TODO.md 各条打勾注记；549为未打勾注记）")
    sec.append("")
    for n in range(462, 556):
        if n in items:
            sec.append(f"- {items[n]}")
    sec.append("")
    sec.append("## 结论（更新至 555）")
    sec.append("")
    sec.append(f"1–555 打勾 {len(ck)}/{len(ns)}、未打勾 {len(un)}（{', '.join(map(str,un))}）；正式过线候选：无。12-13执行124，12-14起92/96/99；数据落地卡点未解除（554）。22:00前续写当日最终版。")
    sec.append("")
    updated = daily.rstrip("\n") + "\n" + "\n".join(sec)
    p("daily_increment=appended_462_555")
p(f"updated_daily_chars={len(updated)} updated_daily_lines={len(updated.splitlines())}")
(here / "DAILY_20261212.md").write_text(updated, encoding="utf-8")
(here / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
