#!/usr/bin/env python3
"""1454 DAILY_2026-12-13 increment ten: merge 1445-1449 conclusions into
the prewrite DAILY copy (still prewrite, not final). Conclusions quoted
verbatim from HELPER_TODO check lines; 1450-1453 pending (no conclusion
prewritten); formal pass count still 0. No new backtest, no new parameters,
paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]
Default target: DAILY_2026-12-13.md beside this script; if absent, seeded
from ../../helper-0837-1213/1449_task/DAILY_2026-12-13.md (source untouched).
Idempotent: if section marker present, only verifies."""
import os, shutil, sys

LINES = {
1445: "2026-12-13 08:42 窄带255笔rp60<0.20占比2026跳至0.1505(14/93)但相对S2池仍低位欠代表(富集比约0.71),只描述不设过滤无过线(1445_task)。",
1446: "2026-12-13 08:42 冷门Q1/恐慌Q3逐年皆6/6正与1441一致,冷门更稳恐慌更离散,事后点名选择偏差未校正外部股本未核实,只登记不升级无正式过线(1446_task)。",
1447: "2026-12-13 08:42 fetch_ts格式13字段+标注8条冻结,src_ts/src_lag恒未核实approx须带标签,合成校验变异19/19全抓,只冻结不实抓无过线(1447_task)。",
1448: "2026-12-13 08:42 被挡恐慌两段差反号主因接受侧均值塌陷(贡献0.8293)非冷门占用(两段占用几乎相同),事后描述不可交易无过线(1448_task)。",
1449: "2026-12-13 08:42 1440–1444共5/5并入DAILY预写版正式过线仍0校验12/12,1445–1448列待填,22:00终版待填更新4条(1449_task)。",
}
PENDING = {
1450: "1450. W4窄带低位富集比逐年登记：rp60五档富集比逐年构成与1445池对照，只描述不设过滤。结论未出，未核实，不编造。",
1451: "1451. 冷门Q1与恐慌Q3回撤时点对照登记：两格全期/年内回撤起止与恢复时长构成，只登记不升级。结论未出，未核实，不编造。",
1452: "1452. 12-14三账fetch_ts字段并入预检：按1447冻结口径核三账空表fetch字段齐全性与标注一致性，只预检不实抓。结论未出，未核实，不编造。",
1453: "1453. 接受恐慌均值塌陷年份构成登记：1448接受侧两段均值差的逐年笔数/净均值构成，事后描述不可交易。结论未出，未核实，不编造。",
}
MARK = "## 1445–1449 增量（1454 并入，仍预写版）"

def section():
    s = [MARK, "",
         "1445–1449 共 5/5 项已打勾并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论原样引用 HELPER_TODO 打勾行，不改写：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 1450–1453 待填（进行中，下一增量并入）", ""]
    s += [f"- **{k} 待填（进行中，下一增量并入）**：{v}" for k, v in PENDING.items()]
    s += ["", "### 22:00 终版待填项（1454 更新）", "",
      "1. 1450–1454 及当日后续项结论并入：1450–1453 本轮并行在做、结论未出，1454 为本增量十（1445–1449 共5/5已并入）；下一增量须并入 1450–1453 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1445–1449 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1447 fetch_ts格式13字段+标注8条已冻结、src_ts/src_lag恒未核实approx须带标签，只冻结不实抓）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)

here = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "DAILY_2026-12-13.md")
if not os.path.exists(path):
    seed = os.path.join(here, "..", "..", "helper-0837-1213", "1449_task", "DAILY_2026-12-13.md")
    if os.path.exists(seed):
        shutil.copyfile(seed, path)
        print("SEED1454 copied_from=helper-0837-1213/1449_task/DAILY_2026-12-13.md source_untouched=1")
    else:
        print("DAILY1454 file=missing merged=0/5 formal_pass=0 unverified")
        sys.exit(1)
txt = open(path, encoding="utf-8").read()
print(f"FUNNEL1454 daily_chars_before={len(txt)} items_to_merge=5 pending_items=4 formal_pass=0")
if MARK in txt:
    print("MERGE1454 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w", encoding="utf-8").write(txt)
    print("MERGE1454 already_present=0 appended=1")
sec = txt.split(MARK, 1)[1] if MARK in txt else ""
checks = []
for k, v in LINES.items():
    ok = f"**{k}**" in sec and v in sec and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1454 {k} merged={int(ok)}")
pending_items = []
for k in PENDING:
    ok = f"**{k} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1454 {k} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1454 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1454 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1454 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12 daily_chars_after={len(txt)}")
print("NOTE1454 prewrite only, 1450-1453 pending next increment, 22:00 final pending; formal pass still 0, no passing candidate")
assert total == 12
print("DONE1454 trials=0 new_params=0")
