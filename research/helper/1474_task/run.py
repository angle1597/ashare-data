#!/usr/bin/env python3
"""1474 DAILY_2026-12-13 increment fourteen: merge 1465-1469 conclusions into
the prewrite DAILY copy (still prewrite, not final). Conclusions verbatim from
HELPER_TODO.md checked lines 1465-1469 (helper-0927-1213 snapshot);
1470-1473 pending (parallel this round, conclusions not in hand, none
prewritten); formal pass count still 0. No new backtest, no new parameters,
paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]
Default target: DAILY_2026-12-13.md beside this script; if absent, seeded
from ../../helper-0917-1213/1469_task/DAILY_2026-12-13.md (source untouched).
Idempotent: if section marker present, only verifies."""
import os, shutil, sys

LINES = {
1465: "2026-12-13 09:22 lt020两档逐年相抵仅2026一年(A2笔-0.1415对B12笔+0.0887,offset_ratio0.7708),2021-25年A档obs恒0,合并offset0.2830大于逐年和系跨年合并效应,只描述不设过滤无过线(1465_task)。",
1466: "2026-12-13 09:22 age>120老段43个只来自2021年末15个与2023年末28个、其余三年皆0,再等中位181日且33/43>120日,2023来源lag双峰,只登记不升级无过线(1466_task)。",
1467: "2026-12-13 09:22 迟到唯一候选干跑:deadline批为空账(pick_n=0,pool_by_deadline=17),7/7步全过变异20/20全抓,real_fetch=0无过线(1467_task)。",
1468: "2026-12-13 09:22 单侧分解:只去前段差-0.1217收窄至-0.0913/-0.0634,只去后段反扩大至-0.1430/-0.1571,两效应和=1463对称效应,事后不可交易无过线(1468_task)。",
1469: "2026-12-13 09:22 1460-1464共5/5并入DAILY预写版正式过线仍0校验12/12,1465-1468列待填,22:00终版待填更新4条(1469_task)。",
}
PENDING = {
1470: "1470. 本轮并行在做，结论未出，未核实，不编造。",
1471: "1471. 本轮并行在做，结论未出，未核实，不编造。",
1472: "1472. 本轮并行在做，结论未出，未核实，不编造。",
1473: "1473. 本轮并行在做，结论未出，未核实，不编造。",
}
MARK = "## 1465–1469 增量（1474 并入，仍预写版）"

def section():
    s = [MARK, "",
         "1465–1469 共 5/5 项已并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论原样引用 HELPER_TODO 打勾行，不改写：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 1470–1473 待填（进行中，下一增量并入）", ""]
    s += [f"- **{k} 待填（进行中，下一增量并入）**：{v}" for k, v in PENDING.items()]
    s += ["", "### 22:00 终版待填项（1474 更新）", "",
      "1. 1470–1474 及当日后续项结论并入：1470–1473 本轮并行在做、结论未出，1474 为本增量十四（1465–1469 共5/5已并入）；下一增量须并入 1470–1473 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1465–1469 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1467 迟到唯一候选干跑7/7步全过、变异20/20全抓、deadline批为空账pick_n=0/pool_by_deadline=17，但real_fetch=0、只干跑不实抓；1462 src_lag_s/freshness恒未核实）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)

here = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "DAILY_2026-12-13.md")
if not os.path.exists(path):
    seed = os.path.join(here, "..", "..", "helper-0917-1213", "1469_task", "DAILY_2026-12-13.md")
    if os.path.exists(seed):
        shutil.copyfile(seed, path)
        print("SEED1474 copied_from=helper-0917-1213/1469_task/DAILY_2026-12-13.md source_untouched=1")
    else:
        print("DAILY1474 file=missing merged=0/5 formal_pass=0 unverified")
        sys.exit(1)
txt = open(path, encoding="utf-8").read()
print(f"FUNNEL1474 daily_chars_before={len(txt)} items_to_merge=5 pending_items=4 formal_pass=0")
if MARK in txt:
    print("MERGE1474 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w", encoding="utf-8").write(txt)
    print("MERGE1474 already_present=0 appended=1")
sec = txt.split(MARK, 1)[1] if MARK in txt else ""
checks = []
for k, v in LINES.items():
    ok = f"**{k}**" in sec and v in sec and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1474 {k} merged={int(ok)}")
pending_items = []
for k in PENDING:
    ok = f"**{k} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1474 {k} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1474 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1474 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1474 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12 daily_chars_after={len(txt)}")
print("NOTE1474 prewrite only, 1470-1473 pending next increment, 22:00 final pending; formal pass still 0, no passing candidate")
assert total == 12
print("DONE1474 trials=0 new_params=0")
