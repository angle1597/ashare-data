#!/usr/bin/env python3
"""2760: DAILY_2026-12-14 夜间三更材料汇总。只解析 HELPER_TODO.md，不跑新回测。"""
import json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TODO = BASE.parent / "HELPER_TODO.md"
DATE = "2026-12-14"

lines = TODO.read_text(encoding="utf-8", errors="ignore").splitlines()

def item_no(line):
    m = re.match(r"^\s*(\d+)[.、]\s", line)
    return int(m.group(1)) if m else None

today = [l for l in lines if "✅" in l and DATE in l]
today_nos = [n for n in (item_no(l) for l in today) if n is not None]
all_nos = [n for n in (item_no(l) for l in lines) if n is not None]
today_count = len(today)
max_no_today = max(today_nos) if today_nos else None
max_no_all = max(all_nos) if all_nos else None

# 正式过线：今日条目中出现“正式过线N”(N>=1)或 formal_pass=N(N>=1) 才计；否则 0
formal_positive = []
for l in today:
    for pat in (r"正式过线\s*([1-9]\d*)", r"formal_pass\s*=\s*([1-9]\d*)"):
        if re.search(pat, l):
            formal_positive.append(item_no(l))
formal_pass = len(formal_positive)

# 2751-2755 一句结论：摘取 ✅ 日期 时间 之后原文
conclusions = {}
for n in range(2751, 2756):
    hit = [l for l in lines if item_no(l) == n]
    if not hit:
        conclusions[str(n)] = "未核实（HELPER_TODO.md 中未找到该编号行）"
        continue
    m = re.search(r"✅\s*\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2}\s*(.*)$", hit[0])
    conclusions[str(n)] = m.group(1).strip() if m else "未核实（该行无✅结论）"

results = {
    "item": 2760,
    "date": DATE,
    "source": str(TODO),
    "today_checked_count": today_count,
    "today_checked_numbered_count": len(today_nos),
    "max_no_today": max_no_today,
    "max_no_all": max_no_all,
    "formal_pass": formal_pass,
    "formal_positive_items": formal_positive,
    "conclusions_2751_2755": conclusions,
    "paper_progress": "0/30",
    "fail_closed": "维持",
    "tomorrow_priority": ["纸面跟踪 0/30 推进", "isST 延段第一"],
    "new_backtest": False,
}

daily = f"""# DAILY_2026-12-14（夜间三更草稿，2760 汇总）

## 今日汇总
- 今日打勾数：{today_count} 项（✅ 且日期含 {DATE}，以 HELPER_TODO.md 为准；其中带编号条目 {len(today_nos)} 项）
- 最大编号：{max_no_all}（今日打勾最大编号 {max_no_today}）
- 正式过线：{formal_pass}（formal_pass={formal_pass}）

## 2751–2755 一句结论（摘自 HELPER_TODO.md 对应行）
"""
for n in range(2751, 2756):
    daily += f"- {n}：{conclusions[str(n)]}\n"

daily += """
## 中盘降级观察要点
- 2751 流动性三分位强度 U 形，三层无一过奇偶分半，降级观察。
- 2752 行业集中度不高，但剔最大行业后中位明显回落、奇偶分半不过门槛。
- 2753 持有期 h=2 事后最优只作诊断，不改冻结 h=1，不报候选。
- 2754 带宽高半较强但两半分半均不过，不收窄冻结带。
- 结论：中盘维持降级观察，formal_pass=0，不报正式过线。

## fail-closed 与明日纸面优先
- fail-closed 维持：证据未齐不解除、不自动落 GO、不下单（纸面 only）。
- 明日优先一：纸面跟踪推进，当前 0/30。
- 明日优先二：isST 延段第一（本项未复核数据源，细节未核实）。
- 正式过线仍为 0；未过线只写文件，不打扰用户。
"""

report = f"""# 2760 DAILY_2026-12-14 夜间三更材料（汇总，无新回测）

结论先行：今日打勾 {today_count} 项、最大编号 {max_no_all}、正式过线 {formal_pass}；中盘降级观察、fail-closed 维持，明日纸面 0/30 与 isST 延段优先。

## P2 固定表头（本项为汇总，无新回测，下列回测字段不适用）
| 字段 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | 不适用（汇总项，无新回测） |
| 区间 | {DATE} 当日 HELPER_TODO.md 打勾条目 |
| 宇宙与 ST/退市口径 | 不适用（未跑回测） |
| 入场与离场时点 | 不适用 |
| 成本 0.25%/0.5%/1% 三列 | 不适用 |
| 终值中位 p10 p90 | 不适用 |
| 最大回撤 | 不适用 |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用 |
| 滚动样本外（前 3 年定参测下一年） | 不适用 |
| 结论一句 | 今日打勾 {today_count} 项、正式过线 {formal_pass}、中盘降级观察、fail-closed 维持、明日纸面优先。 |

可复跑命令：python3 run.py（在本目录执行；解析 ../HELPER_TODO.md 并生成 DAILY_2026-12-14.md 草稿与 results.json）

## 统计口径与结果（源于脚本输出，见 output.txt / results.json）
- 今日打勾数：{today_count}（行内含 ✅ 且含 {DATE}；带编号 {len(today_nos)} 项）
- 最大编号：全文件 {max_no_all}，今日打勾最大 {max_no_today}
- 正式过线：{formal_pass}（今日条目中无「正式过线≥1」或 formal_pass≥1 记录；formal_pass={formal_pass}）

## 2751–2755 一句结论（摘自 HELPER_TODO.md 对应行）
"""
for n in range(2751, 2756):
    report += f"- {n}：{conclusions[str(n)]}\n"

report += """
## 中盘降级观察与明日优先
- 中盘（2751–2754）流动性/行业/持有期/带宽四项诊断均未过奇偶分半门槛，维持降级观察，不改冻结规则、不报候选。
- fail-closed 维持；明日纸面优先：纸面 0/30 推进，isST 延段第一。
- 未核实明示：isST 延段细节与纸面 0/30 的原始台账本项未复核（纸面 0/30 见 2755 行结论），标未核实；本项未推仓库、未改任何已有文件，DAILY 为草稿供主代理推送。
"""

(BASE / "DAILY_2026-12-14.md").write_text(daily, encoding="utf-8")
(BASE / "report.md").write_text(report, encoding="utf-8")
(BASE / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"today_checked_count={today_count}")
print(f"today_checked_numbered_count={len(today_nos)}")
print(f"max_no_today={max_no_today}")
print(f"max_no_all={max_no_all}")
print(f"formal_pass={formal_pass}")
for n in range(2751, 2756):
    print(f"{n}: {conclusions[str(n)]}")
print("paper_progress=0/30 fail_closed=维持 tomorrow=isST延段第一")
print("wrote: report.md results.json DAILY_2026-12-14.md")
