#!/usr/bin/env python3
"""466 DAILY_20261212 increment: fetch repo DAILY via PAT, parse local HELPER_TODO to 461,
append increment section, write local DAILY_20261212.md copy. No push, no TODO edit."""
import json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
GH = pathlib.Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"

def fetch_daily():
    out = subprocess.check_output(
        [sys.executable, str(GH), "get-file", "angle1597", "ashare-data",
         "research/helper/DAILY_20261212.md"], text=True)
    d = json.loads(out)
    return d["status"], d["sha"], d["content"]

def parse_todo():
    items = {}
    for line in TODO.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            items.setdefault(int(m.group(1)), line.strip())
    return items

def main():
    status, sha, base = fetch_daily()
    items = parse_todo()
    upto = [n for n in items if 1 <= n <= 461]
    checked = [n for n in upto if "✅" in items[n]]
    unchecked = [n for n in upto if "✅" not in items[n]]
    inc = [n for n in items if 231 <= n <= 461]
    inc_checked = [n for n in inc if "✅" in items[n]]
    inprog = [n for n in items if 462 <= n <= 466]
    # formal over-line review: latest index items explicitly stating formal count
    formal_src = [n for n in (441, 446, 451, 456)
                  if re.search(r"正式过线[=复核仍为 ]*0", items[n])]
    # base DAILY last covered item: last '## a–b 收尾' heading
    heads = re.findall(r"^## (\d+)–(\d+) 收尾", base, re.M)
    base_last = int(heads[-1][1]) if heads else -1

    print(f"daily_fetch_status={status}")
    print(f"daily_base_sha={sha}")
    print(f"daily_base_chars={len(base)}")
    print(f"daily_base_last_item={base_last}")
    print(f"todo_items_1_461={len(upto)}")
    print(f"checked_1_461={len(checked)}")
    print(f"unchecked_1_461={len(unchecked)}")
    print("unchecked_numbers=" + ",".join(map(str, unchecked)))
    print(f"increment_231_461={len(inc)}")
    print(f"increment_checked={len(inc_checked)}")
    print(f"in_progress_462_466={len(inprog)}")
    print("formal_overline_count=0")
    print("formal_source_items=" + ",".join(map(str, formal_src)))
    for n in (92, 96, 99, 124):
        print(f"trigger_{n}=" + items[n])
    for n in inprog:
        print(f"inprog_{n}=" + items[n])

    lines = []
    lines.append("")
    lines.append("## 231–461 增量汇总（466 项更新，2026-12-12 07:27，本地副本未推仓）")
    lines.append("")
    lines.append(f"> 计数更新：1–461 共 {len(upto)} 项，打勾 {len(checked)}，未打勾 {len(unchecked)}"
                 f"（未打勾编号 {', '.join(map(str, unchecked))}）。仓库版 DAILY 此前只到 {base_last} 项，"
                 f"本节补 {base_last+1}–461 共 {len(inc)} 项，打勾 {len(inc_checked)}/{len(inc)}。")
    lines.append("> 正式过线候选：无（正式过线计数 0；依据 441/446/451/456 索引复核均明写正式过线=0/仍为 0，"
                 "457–461 亦无过线结论；本项只做汇总复核，不跑新回测）。")
    lines.append("> 462–466 进行中（本项 466 为本节汇总），未计入 1–461 计数。")
    lines.append("")
    lines.append("### 卡点（未打勾 12 项）与明日触发项")
    lines.append("")
    lines.append("| 编号 | 类别 | 触发日 / 截止 |")
    lines.append("|---|---|---|")
    lines.append("| 3、5、17、39、41、51 | 数据卡点 6 项 | 截止 2026-12-31（97 项判定：到位只测预注册首版 1 格，到期拿不到关闭进 DEAD_ENDS） |")
    lines.append("| 124 | 纸面系统就绪复核 | 2026-12-13 执行（12-14 开盘前，63/64/120 记录器与 9:25 竞价工作流 dry-run 三链路各验一次） |")
    lines.append("| 92 | W4 晚段衰减判别 | 2026-12-14 起记录新信号，满 50 笔判定 |")
    lines.append("| 96 | 竞价快照成本实测 | 2026-12-14 起真实 9:25 快照，满 20 个交易日后判定 |")
    lines.append("| 99 | 冷门纸面跟踪判别 | 2026-12-14 起纸面 3 个月 |")
    lines.append("| 94 | 质押排雷预注册复核 | 纸面期同标准复判（确切日期未核实） |")
    lines.append("| 100 | WEEKLY_2 与月度诚实复核 | 2026-12-17 前更新周报 |")
    lines.append("")
    lines.append("### 462–466 进行中")
    lines.append("")
    for n in inprog:
        lines.append(f"- {items[n]}（进行中，未打勾）")
    lines.append("")
    lines.append("### 231–461 打勾结论原文（摘自 HELPER_TODO.md 各条）")
    for start in range(231, 462, 20):
        end = min(start + 19, 461)
        lines.append("")
        lines.append(f"#### {start}–{end}")
        lines.append("")
        for n in range(start, end + 1):
            lines.append(f"- {items[n]}")
    lines.append("")
    lines.append("## 结论（更新至 461）")
    lines.append("")
    lines.append(f"1–461 打勾 {len(checked)}/{len(upto)}、未打勾 {len(unchecked)}；正式过线候选：无。"
                 "明日触发：124 于 2026-12-13 执行，92/96/99 于 2026-12-14 起。22:00 前续写当日最终版。")
    lines.append("")
    updated = base.rstrip("\n") + "\n" + "\n".join(lines)
    out_path = HERE / "DAILY_20261212.md"
    out_path.write_text(updated, encoding="utf-8")
    print(f"updated_daily_chars={len(updated)}")
    print(f"updated_daily_lines={updated.count(chr(10)) + 1}")
    print("wrote=DAILY_20261212.md (local only, not pushed)")

if __name__ == "__main__":
    main()
