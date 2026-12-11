#!/usr/bin/env python3
"""169: trigger calendar refresh 3 for the 12 unchecked HELPER_TODO items.

Recounts all numbered items, confirms the unchecked set is unchanged since
155 (items 156-165 all checked, no new unchecked), and re-emits the
calendar. Dates/classification vs 155: unchanged; only added pre-check
notes from items 161/165 (daily data not landed; crawl-auction enablement
unverified before 2026-12-14 09:25).

Reads HELPER_TODO.md only; runs no backtest, retries no data source.
Classification/trigger text is transcribed from the TODO lines themselves
(items 3/5/17/39/41/51/92/94/96/99/100/124 plus deadline item 97 and
paper-ledger note item 127). Anything the TODO does not date is 未核实.
"""
import argparse
import re
import sys
from pathlib import Path

UNCHECKED = [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]

# item -> (分类, 最近触发/下一可执行, 触发条件, 截止动作, 禁重复重试)
CALENDAR = {
    3: ("数据卡点(HF分钟全量)",
        "2026-12-31截止复核(97);此前仅分片流式方案落地时",
        "全量3446只须分片流式(HF原始约35GB、数据集止于2026-08-07、单文件上限40MB);试点73只已推",
        "97:HF全量截止2026-12-31,到期拿不到关闭进DEAD_ENDS注记;到位只测预注册首版1格",
        "禁每轮重拉全量/重跑试点;无分片方案落地证据不重试"),
    5: ("数据卡点(北向回填)",
        "2026-12-31截止复核(97);此前仅Actions季度快照/源站恢复时",
        "三源已推;北向源站繁忙0行未回填,2024-08-19后仅季度披露,待Actions季度快照重试",
        "97:北向截止2026-12-31,到期关闭进DEAD_ENDS注记",
        "禁每轮探北向源站;只等季度快照或截止日"),
    17: ("数据卡点(北向日频信号)",
         "2026-12-31截止复核(97);此前仅北向日频数据到位时",
         "北向0行、源站三探针code9701服务器繁忙、Release north 404;2024-08-19后无日频、信号不可构造;季度数据能否替代日频5日信号未核实",
         "97:截止2026-12-31,到期拿不到关闭进DEAD_ENDS注记;到位只测预注册首版1格",
         "禁每轮重试探针/用季度数据硬凑日频信号"),
    39: ("数据卡点(回购三字段)",
         "2026-12-31截止复核(97);此前仅正文字段补齐时",
         "04表无回购金额/价上限/市值字段,核心两分档n=0未核实;补正文爬取后重测",
         "97:回购三字段截止2026-12-31,到期关闭进DEAD_ENDS注记;到位只测预注册首版1格",
         "禁每轮用无字段表重跑分档"),
    41: ("数据卡点(激励两字段)",
         "2026-12-31截止复核(97);此前仅正文解析补齐时",
         "行权价/考核目标字段缺失,核心分档n=0未核实;补正文解析后只测首版重测",
         "97:激励两字段截止2026-12-31,到期关闭进DEAD_ENDS注记;到位只测预注册首版1格",
         "禁每轮用无字段表重跑分档"),
    51: ("数据卡点(北向×冷门)",
         "2026-12-31截止复核(97);此前仅北向数据到位时",
         "北向仍0行code9701;季度版每季冷门候选中位仅3只结构性过薄",
         "97:北向截止2026-12-31,到期关闭进DEAD_ENDS注记;到位只测预注册首版1格",
         "禁每轮重试北向/用过薄季度版硬测"),
    92: ("未来纸面期(W4晚段衰减判别)",
         "2026-12-14起只记录新信号;满50笔判别,判别日期未核实(取决于信号频率)",
         "固定中心格(开盘带[0.96,0.97]、rp60≤0.5、持1日、扣0.5%);满50笔净均值<0.005退役、≥0.01且周t>2维持观察;两线之间动作原判别未规定(127)未核实",
         "满50笔按上判别;期间禁调参禁延迟追价",
         "禁每轮重跑历史回测/提前判别;只逐日记录"),
    94: ("未来纸面期(质押排雷半判定)",
         "纸面期开始后积累(纸面期起止日期原文未给全,未核实);期满同标准复判",
         "2018–20双腿过线但增量周t=0.476不显著、纸面期未开始未核实,不列排雷候选",
         "纸面期同标准复判:双样本外回撤不劣且终值差≥0才列排雷名单候选,否则永久不进定稿",
         "禁每轮重跑2018–20半判定;只等纸面期数据"),
    96: ("未来纸面期(竞价快照成本实测)",
         "2026-12-14起积累真实9:25快照;满20个交易日后一次性判别,具体日期未核实(交易日历未核实)",
         "满20个交易日后判冷门/W4竞价填充与滑点(5万/20万两档)",
         "不满足则成本假设上调至实测95分位重报、平衡成本<1%降级",
         "禁未满20个交易日提前判别/每轮重估成本"),
    99: ("未来纸面期(冷门纸面判别)",
         "2026-12-14起纸面3个月逐日记录;期满判别,具体到期日未核实",
         "62规则全冻结,逐日记候选数/门状态/扣0.5%净收益",
         "期满累计≤0或候选枯竭日占比≥50%则降级观察;期间禁改规则禁叠过滤",
         "禁每轮改规则/叠过滤/提前判别;只逐日记录"),
    100: ("定期截止(WEEKLY_2与月度复核)",
          "2026-12-17前更新周报;其后每月结算(每月具体日期未核实)",
          "12-17前更新周报、其后每月结算纸面收益与92–99判别进度、入账新增试验数、续写DEAD_ENDS,无过线明说无",
          "2026-12-17前交WEEKLY_2更新;月度复核按月续行",
          "禁每轮重写周报;只在12-17前定稿与月度结算时执行"),
    124: ("定时执行(纸面系统dry-run)",
          "2026-12-13执行(12-14开盘前)",
          "63/64/120记录器与9:25竞价工作流dry-run,候选生成/竞价快照/到期回填三链路各验一次",
          "2026-12-13照单验;失败写原因不改规则",
          "禁提前每轮重复dry-run;12-13一次执行,失败记录不改规则"),
}


def parse_items(text):
    items = {}
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            items.setdefault(int(m.group(1)), line.strip())
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default="research/HELPER_TODO.md")
    args = ap.parse_args()
    path = Path(args.todo)
    if not path.exists():
        print(f"TODO_NOT_FOUND {path}")
        return 1
    text = path.read_text(encoding="utf-8")
    items = parse_items(text)

    print("169_trigger_calendar3 未打勾12项触发日历刷新三(与155版对比)")
    print(f"todo={path.name}")
    print("backtest_run=none data_retry=none")

    # full recount
    print("\n[全量复算]")
    all_nums=sorted(items)
    unchecked_all=[n for n in all_nums if "✅" not in items[n]]
    print(f"items_total={len(all_nums)} max_item={max(all_nums) if all_nums else 0}")
    print(f"checked={len(all_nums)-len(unchecked_all)} unchecked={len(unchecked_all)}")
    print(f"unchecked_list={unchecked_all}")
    print(f"unchecked_matches_expected12={unchecked_all==UNCHECKED}")
    print(f"missing_in_1_to_max={[n for n in range(1,(max(all_nums)+1) if all_nums else 1) if n not in items]}")

    # since 155: 156..165 must all be checked, no new unchecked
    print("\n[155后156-165新增未打勾复核]")
    new_unchecked=[]
    for n in range(156,166):
        line=items.get(n,"")
        checked="✅" in line
        print(f"item={n} present={bool(line)} checked={checked}")
        if line and not checked:
            new_unchecked.append(n)
    print(f"range_156_165_new_unchecked={new_unchecked} count={len(new_unchecked)}")
    print(f"item_155_checked={'✅' in items.get(155,'')}")

    # the 12 items: present and without ✅
    print("\n[未打勾12项原文核对]")
    ok = True
    for n in UNCHECKED:
        line = items.get(n, "")
        unchecked = bool(line) and "✅" not in line
        ok = ok and unchecked
        print(f"item={n} present={bool(line)} unchecked={unchecked}")
        print(f"  原文: {line}")
    print(f"unchecked12_all_confirmed={ok} count={len(UNCHECKED)}")

    # deadline anchor item 97 / paper note 127 (both checked, cited only)
    for n in (97, 127):
        print(f"anchor_item={n} checked={'✅' in items.get(n, '')}")
        print(f"  原文: {items.get(n, '')}")

    print("\n[触发日历]")
    print("| 项 | 分类 | 最近触发/下一可执行 | 触发条件 | 截止动作 | 禁每轮重复重试 |")
    print("|---|---|---|---|---|---|")
    for n in UNCHECKED:
        cat, when, cond, deadline, ban = CALENDAR[n]
        print(f"| {n} | {cat} | {when} | {cond} | {deadline} | {ban} |")

    from collections import Counter
    cats = Counter(CALENDAR[n][0].split("(")[0] for n in UNCHECKED)
    print("\n[分类计数]")
    for k, v in sorted(cats.items()):
        print(f"{k}={v}")
    print("nearest_triggers=2026-12-13执行124;2026-12-14起92/96/99记录积累;2026-12-17前100;2026-12-31六项数据卡点截止(3/5/17/39/41/51);94纸面期起止未核实")
    print("conclusion=12项触发/截止仍成立,无一可立即新开回测,禁每轮重复重试卡点;无过线候选")
    print("\n[与155版对比]")
    print("vs155_unchecked_set=unchanged(3/5/17/39/41/51/92/94/96/99/100/124)")
    print("vs155_dates_and_classification=unchanged(数据卡点6截止2026-12-31;92/96/99于2026-12-14起;94纸面期起止未核实;100于2026-12-17前;124于2026-12-13执行)")
    print("vs155_new_notes=161:12-10/12-11日线未落地,62/63/120候选与回填不可更新;165:crawl-auction启用未核实须2026-12-14 09:25前确认,recs=0只存series不算失败;160:12-13 dry-run逐时日程表已冻结")
    print("vs155_change_verdict=触发日期/分类/截止动作无变化,仅新增前置核查注记")
    return 0 if ok and not new_unchecked and unchecked_all==UNCHECKED else 1


if __name__ == "__main__":
    sys.exit(main())
