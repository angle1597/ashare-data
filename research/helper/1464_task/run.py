#!/usr/bin/env python3
"""1464 DAILY_2026-12-13 increment twelve: merge 1455-1459 conclusions into
the prewrite DAILY copy (still prewrite, not final). Conclusions condensed
from each item's report.md 结论一句 (1455-1459_task, helper-0857-1213);
1460-1463 pending (topics/conclusions not in hand, none prewritten);
formal pass count still 0. No new backtest, no new parameters, paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]
Default target: DAILY_2026-12-13.md beside this script; if absent, seeded
from ../../helper-0857-1213/1459_task/DAILY_2026-12-13.md (source untouched).
Idempotent: if section marker present, only verifies."""
import os, shutil, sys

LINES = {
1455: "2026-12-13 rp60五档实测-期望差逐年低位负高位正:[0.10,0.20)档6年全负(逐年和-18.32)、聚合rp60<0.20六年全负(逐年和-19.92)、[0.40,0.50]档逐年和+23.68为五档最大(2022年+13.07、2026年+8.51占大部)、[0.30,0.40)档5正1负,只描述不设过滤无过线(1455_task)。",
1456: "2026-12-13 冷门Q1每个年末30/30种子截尾在未恢复段内、样本末亦30/30(距峰中位-0.0454,无>10%)但2021-25年末段最终全部恢复;恐慌Q3样本末0未恢复、年末未恢复仅2021/2024/2025三年且最终皆恢复;两格事后点名选择偏差未校正,只登记不升级无正式过线候选(1456_task)。",
1457: "2026-12-13 合成回填7步全过(steps_ok=7/7、hist_ok=1)、W4分批到齐12+5+3=20(by_deadline=17、late=3)、标注25/25行全程恒定、18/18变异全抓;src_ts/src_lag_s/freshness三账恒未核实、arrival只许W4,只干跑不实抓无过线(1457_task)。",
1458: "2026-12-13 接受侧每年仅2-5笔去重头部极集中:2021/2022年最大1笔占年均值0.5570/0.8673、最大2笔占0.7555/1.0000,2026年最大负笔占gross的0.5766,逐年均值本质是个位数尾部笔抽样,纯事后描述不可交易无过线候选(1458_task)。",
1459: "2026-12-13 1450-1454共5/5并入DAILY预写版均无过线、正式过线仍0、校验12/12,1455-1458列待填,22:00终版待填项更新4条,无过线候选(1459_task)。",
}
PENDING = {
1460: "1460. 本轮并行在做，结论未出，未核实，不编造。",
1461: "1461. 本轮并行在做，结论未出，未核实，不编造。",
1462: "1462. 本轮并行在做，结论未出，未核实，不编造。",
1463: "1463. 本轮并行在做，结论未出，未核实，不编造。",
}
MARK = "## 1455–1459 增量（1464 并入，仍预写版）"

def section():
    s = [MARK, "",
         "1455–1459 共 5/5 项已并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论据各 report.md 结论一句缩写，数字原样：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 1460–1463 待填（进行中，下一增量并入）", ""]
    s += [f"- **{k} 待填（进行中，下一增量并入）**：{v}" for k, v in PENDING.items()]
    s += ["", "### 22:00 终版待填项（1464 更新）", "",
      "1. 1460–1464 及当日后续项结论并入：1460–1463 本轮并行在做、结论未出，1464 为本增量十二（1455–1459 共5/5已并入）；下一增量须并入 1460–1463 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1455–1459 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1457 fetch字段实填干跑7步全过、变异18/18全抓，但src_ts/src_lag_s/freshness三账恒未核实、只干跑不实抓）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)

here = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "DAILY_2026-12-13.md")
if not os.path.exists(path):
    seed = os.path.join(here, "..", "..", "helper-0857-1213", "1459_task", "DAILY_2026-12-13.md")
    if os.path.exists(seed):
        shutil.copyfile(seed, path)
        print("SEED1464 copied_from=helper-0857-1213/1459_task/DAILY_2026-12-13.md source_untouched=1")
    else:
        print("DAILY1464 file=missing merged=0/5 formal_pass=0 unverified")
        sys.exit(1)
txt = open(path, encoding="utf-8").read()
print(f"FUNNEL1464 daily_chars_before={len(txt)} items_to_merge=5 pending_items=4 formal_pass=0")
if MARK in txt:
    print("MERGE1464 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w", encoding="utf-8").write(txt)
    print("MERGE1464 already_present=0 appended=1")
sec = txt.split(MARK, 1)[1] if MARK in txt else ""
checks = []
for k, v in LINES.items():
    ok = f"**{k}**" in sec and v in sec and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1464 {k} merged={int(ok)}")
pending_items = []
for k in PENDING:
    ok = f"**{k} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1464 {k} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1464 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1464 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1464 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12 daily_chars_after={len(txt)}")
print("NOTE1464 prewrite only, 1460-1463 pending next increment, 22:00 final pending; formal pass still 0, no passing candidate")
assert total == 12
print("DONE1464 trials=0 new_params=0")
