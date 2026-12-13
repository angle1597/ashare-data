#!/usr/bin/env python3
"""1469 DAILY_2026-12-13 increment thirteen: merge 1460-1464 conclusions into
the prewrite DAILY copy (still prewrite, not final). Conclusions condensed
from each item's report.md 结论一句 (1460-1464_task, helper-0907-1213);
1465-1468 pending (parallel this round, conclusions not in hand, none
prewritten); formal pass count still 0. No new backtest, no new parameters,
paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]
Default target: DAILY_2026-12-13.md beside this script; if absent, seeded
from ../../helper-0907-1213/1464_task/DAILY_2026-12-13.md (source untouched).
Idempotent: if section marker present, only verifies."""
import os, shutil, sys

LINES = {
1460: "2026-12-13 低位两档笔数缺口与净贡献方向不一致:[0.10,0.20)档6年差全负(逐年和-18.32笔)但净收益和全期+0.3556(n=18、均值+0.0198、contrib_to_mean+0.0014),贡献集中2024年+0.1471与2022年+0.1467(各约41%)、最大缺口年2026年(-5.32笔)贡献仅+0.0887;<0.10档全期仅2笔净和-0.1415、lt020聚合净和+0.2141,只描述不设过滤无过线(1460_task)。",
1461: "2026-12-13 冷门Q1 2021-25年末段150/150最终恢复,但新旧与再等是年份簇:合并距峰中位25.5日、再等中位38.0日,距峰≤20日新段75/150再等中位27.0日且20/75仍等>60日,距峰>120日老段43/150再等中位181.0日且0/43在20日内恢复,2023年末最老最久(203.0日/181.5日)、2025年末中龄却最快(34.0日/4.0日);事后点名选择偏差未校正,只登记不升级无正式过线候选、无过线(1461_task)。",
1462: "2026-12-13 合成迟到处置7步全过(steps_ok=7/7、hist_ok=1)、截止快照by_deadline=17/late3_unfilled=3、迟到3笔09:29:31到齐后by_deadline=False/approx_s=271.0并入序第18-20位、标注25/25行全程恒定、14/14变异全抓;迟到原因src_lag_s/freshness恒未核实、不晋升不删行,只干跑不实抓无过线(1462_task)。",
1463: "2026-12-13 接受恐慌每段各去带符号最大1/2笔后两段差仅由-0.1217收窄到-0.1126/-0.0988(绝对值缩小0.0747/0.1877),去头部后前段仍+0.0415、后段仍-0.0573,塌陷不是前段一两笔极肥尾巴单独造成,纯事后描述不可交易无过线候选(1463_task)。",
1464: "2026-12-13 1455-1459共5/5并入DAILY预写版均无过线、正式过线仍0、校验12/12,1460-1463列待填,22:00终版待填项更新4条,无过线候选(1464_task)。",
}
PENDING = {
1465: "1465. 本轮并行在做，结论未出，未核实，不编造。",
1466: "1466. 本轮并行在做，结论未出，未核实，不编造。",
1467: "1467. 本轮并行在做，结论未出，未核实，不编造。",
1468: "1468. 本轮并行在做，结论未出，未核实，不编造。",
}
MARK = "## 1460–1464 增量（1469 并入，仍预写版）"

def section():
    s = [MARK, "",
         "1460–1464 共 5/5 项已并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论据各 report.md 结论一句缩写，数字原样：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 1465–1468 待填（进行中，下一增量并入）", ""]
    s += [f"- **{k} 待填（进行中，下一增量并入）**：{v}" for k, v in PENDING.items()]
    s += ["", "### 22:00 终版待填项（1469 更新）", "",
      "1. 1465–1469 及当日后续项结论并入：1465–1468 本轮并行在做、结论未出，1469 为本增量十三（1460–1464 共5/5已并入）；下一增量须并入 1465–1468 结论，终版前未完成者只列进行中/待填，不预写结论，正式过线计数随结果复核（1460–1464 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓就绪（1462 迟到处置干跑7步全过、变异14/14全抓、by_deadline=17/late=3，但src_lag_s/freshness恒未核实、不晋升不删行、只干跑不实抓；1457 src_ts/src_lag_s/freshness三账恒未核实）、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1432 三账实填顺序已冻结、竞价未就绪全标未核实禁替代，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)

here = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "DAILY_2026-12-13.md")
if not os.path.exists(path):
    seed = os.path.join(here, "..", "..", "helper-0907-1213", "1464_task", "DAILY_2026-12-13.md")
    if os.path.exists(seed):
        shutil.copyfile(seed, path)
        print("SEED1469 copied_from=helper-0907-1213/1464_task/DAILY_2026-12-13.md source_untouched=1")
    else:
        print("DAILY1469 file=missing merged=0/5 formal_pass=0 unverified")
        sys.exit(1)
txt = open(path, encoding="utf-8").read()
print(f"FUNNEL1469 daily_chars_before={len(txt)} items_to_merge=5 pending_items=4 formal_pass=0")
if MARK in txt:
    print("MERGE1469 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w", encoding="utf-8").write(txt)
    print("MERGE1469 already_present=0 appended=1")
sec = txt.split(MARK, 1)[1] if MARK in txt else ""
checks = []
for k, v in LINES.items():
    ok = f"**{k}**" in sec and v in sec and "无过线" in sec
    checks.append(ok)
    print(f"ITEM1469 {k} merged={int(ok)}")
pending_items = []
for k in PENDING:
    ok = f"**{k} 待填（进行中，下一增量并入）**" in sec
    pending_items.append(ok)
    print(f"ITEM1469 {k} pending={int(ok)}")
zero = "正式过线候选仍为 0" in sec
pending = "22:00 终版待填项（1469 更新）" in sec
n_pending_lines = sum(1 for ln in sec.splitlines() if ln[:2] in ("1.", "2.", "3.", "4."))
print(f"PENDING1469 section={int(pending)} pending_lines={n_pending_lines} formal_pass_zero_stated={int(zero)}")
total = sum(checks) + sum(pending_items) + int(zero) + int(pending) + int(n_pending_lines == 4)
print(f"SUMMARY1469 merged={sum(checks)}/5 pending_items={sum(pending_items)}/4 pending={int(pending)} formal_pass=0 checks={total}/12 daily_chars_after={len(txt)}")
print("NOTE1469 prewrite only, 1465-1468 pending next increment, 22:00 final pending; formal pass still 0, no passing candidate")
assert total == 12
print("DONE1469 trials=0 new_params=0")
