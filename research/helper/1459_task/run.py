#!/usr/bin/env python3
"""1459 DAILY_2026-12-13 increment eleven: merge 1450-1454 conclusions into
the prewrite DAILY copy (still prewrite, not final). Conclusions quoted
verbatim from HELPER_TODO check lines; 1455-1458 pending (no conclusion
prewritten); formal pass count still 0. No new backtest, no new parameters,
paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]
Default target: DAILY_2026-12-13.md beside this script; if absent, seeded
from ../../helper-0847-1213/1454_task/DAILY_2026-12-13.md (source untouched).
Idempotent: if section marker present, only verifies."""
import os, shutil, sys

LINES = {
1450: "2026-12-13 08:52 rp60低位两档富集比六年无一年>1(<0.20聚合逐年0.3083/0.4131/0/0.2724/0/0.7118,2026最高仍<1实测14 vs期望19.67;≥0.40全期1.2858),只描述不设过滤无过线(1450_task)。",
1451: "2026-12-13 08:52 冷门Q1全期回撤-0.1781为长下降短恢复跨年累积(下降中位348日/恢复38.5日),恐慌Q3-0.3071为2024年初急跌急恢复(25/8日)但浅年恢复拖113-152日,只登记不升级无过线(1451_task)。",
1452: "2026-12-13 08:52 三账25行并入13个fetch字段齐全(eps23/maskA20/W4 22字段)、8条并入规则冻结,空表+两合成场景ok变异20/20,src三字段恒未核实real_fetch=0,只预检不实抓无过线(1452_task)。",
1453: "2026-12-13 08:52 接受恐慌塌陷-0.1217(+0.0998→-0.0219@0.5%)主因2021/22极肥贡献消失(合计约八成)+2026负贡献-0.0295,前段最大两笔占段均值约68%,事后小样本不可交易无过线(1453_task)。",
1454: "2026-12-13 08:52 1445-1449共5/5并入DAILY预写版正式过线仍0校验12/12,1450-1453列待填,22:00终版待填更新4条(1454_task)。",
}
PENDING = {
1455: "1455. W4窄带富集比期望差逐年登记：rp60五档实测-期望笔数差逐年构成与1450对照，只描述不设过滤。结论未出，未核实，不编造。",
1456: "1456. 冷门Q1与恐慌Q3未恢复回撤普查登记：两格年内/全期未恢复段种子占比与距峰构成，只登记不升级。结论未出，未核实，不编造。",
1457: "1457. 12-14三账fetch字段实填干跑：按1452并入规则合成fetch_ts回填顺序与标注一致性演练，只干跑不实抓。结论未出，未核实，不编造。",
1458: "1458. 接受恐慌头部集中度逐年登记：逐年最大1/2笔贡献占比与1453塌陷构成对照，事后描述不可交易。结论未出，未核实，不编造。",
}
MARK = "## 1450–1454 增量（1459 并入，仍预写版）"

def section():
    s = [MARK, "",
         "1450–1454 共 5/5 项已打勾并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论原样引用 HELPER_TODO 打勾行，不改写：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 1455–1458 待填（进行中，下一增量并入）", ""]
    s += [f"- **{k} 待填（进行中，下一增量并入）**：{v}" for k, v in PENDING.items()]
    s += ["", "### 22:00 终版待填项（1459 更新）", "",
      "1. 1455–1459 及当日后续项结论并入：1455–1458 本轮并行在做、结论未出，1459 为本增量十一（1450–1454 共5/5已并入）；下一增量须并入 1455–1458 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1450–1454 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1452 三账25行并入13个fetch字段齐全、8条并入规则冻结、src三字段恒未核实real_fetch=0，只预检不实抓）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)

here = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "DAILY_2026-12-13.md")
if not os.path.exists(path):
    seed = os.path.join(here, "..", "..", "helper-0847-1213", "1454_task", "DAILY_2026-12-13.md")
    if os.path.exists(seed):
        shutil.copyfile(seed, path)
        print("SEED1459 copied_from=helper-0847-1213/1454_task/DAILY_2026-12-13.md source_untouched=1")
    else:
        print("DAILY1459 file=missing merged=0/5 formal_pass=0 unverified")
        sys.exit(1)
txt = open(path, encoding="utf-8").read()
print(f"FUNNEL1459 daily_chars_before={len(txt)} items_to_merge=5 pending_items=4 formal_pass=0")
if MARK in txt:
    print("MERGE1459 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w", encoding="utf-8").write(txt)
    print("MERGE1459 already_present=0 appended=1")
sec = txt.split(MARK, 1)[1] if MARK in txt else ""
checks = []
for k, v in LINES.items():
    ok = f"**{k}**" in sec and v in sec and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1459 {k} merged={int(ok)}")
pending_items = []
for k in PENDING:
    ok = f"**{k} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1459 {k} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1459 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1459 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1459 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12 daily_chars_after={len(txt)}")
print("NOTE1459 prewrite only, 1455-1458 pending next increment, 22:00 final pending; formal pass still 0, no passing candidate")
assert total == 12
print("DONE1459 trials=0 new_params=0")
