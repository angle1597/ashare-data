#!/usr/bin/env python3
"""2690 DAILY_2026-12-14 evening update. Parse local HELPER_TODO copy
(sha 0aff6e6f, fetched via PAT get-blob) + 2686-2689 conclusions from
their reports. Writes output.txt/results.json/DAILY_2026-12-14.md."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1747/HELPER_TODO.md")
lines = open(TODO, encoding="utf-8").read().splitlines()
items = []
for ln in lines:
    m = re.match(r"^(\d+)\.\s+(.*)$", ln)
    if m:
        items.append((int(m.group(1)), m.group(2)))
checked = [(n, t) for n, t in items if "✅" in t]
today = [(n, t) for n, t in checked if "✅ 2026-12-14" in t]
unchecked = [n for n, t in items if "✅" not in t]
recent = [(n, t.split("✅", 1)[1].strip()) for n, t in today if n >= 2671]
new4 = {
 2686: "仍断连76二轮补拉救回44只/54行、边际救回率0.5789未衰减，canonical全板2921/3446=0.8476、未映射525（断连30+empty253+other242），上界0.8564过不了90%门，正式过线0（2686_topic）",
 2687: "isST延段通道：baostock login被reset不可用、东财502，新浪/腾讯/巨潮只给当前状态与事件非逐日PIT，延段确有变更（603778实施其他风险警示），fail-closed整日门暂不可解除，正式过线0（2687_topic）",
 2688: "延段12766行三字段全空，15项判定锁12-08共5、OHLCV观察正式锁7、OHLCV可用2、未核实1，硬依赖isST 12项≫amount 4≫turnover 1，瓶颈是isST，正式过线0（2688_topic）",
 2689: "W4替代C格（涨停+rp60≤0.5含连板去首板）冻结预注册只跑漏斗未算收益，信号奇146/偶140、2023Q1仍0/0删首板治不了枯竭，正式过线0（2689_topic）",
}
daily = f"""# DAILY 2026-12-14 helper汇总（晚间更新，截至2690）

- 今日打勾完成 {len(today)} 项（TODO解析：编号条目{len(items)}、累计打勾{len(checked)}、未打勾{unchecked}；2686-2690本轮打勾后今日+5），正式过线 **0**。
- 主线状态：无正式过线候选；W4/62冷门观察纸面跟踪（2685纸面13只浮动扣0.5%均值+1.8852%全未到期、无新信号）；R1/R2维持证伪；2676 B格五线0/5两半0/5降级观察，2689 C格已冻结预注册未执行。
- 补数优先（2687/2688）：isST延段第一——12-09..14三字段覆盖全0，baostock沙箱login被reset、东财502，名称/公告源非逐日PIT且延段确有ST变更，fail-closed整日门不可解除，依赖isST的12项正式结论锁12-08；amount/turnover次之。
- 申万映射：canonical全板2921/3446=0.8476（2686），仍断连30只可三轮，empty253+other242结构性缺口为瓶颈，上界0.8564过不了90%门，活跃未映射273只须标UNMAPPED报界。
- 纪律：只派补缺口/对账/冻结执行，不扫阈值、不换分半、不包装诊断为策略；五线全过须代码末位奇偶两半都5/5才报过线候选。

## 2671起完成清单（取TODO✅结论原文；2686-2689为本轮报告结论）

"""
for n, c in recent:
    daily += f"- {n} {c}\n"
for n in sorted(new4):
    daily += f"- {n} {new4[n]}\n"
daily += "\n（全量见 HELPER_TODO.md 当日✅行；纸面only，无真钱/订单；数字未核实处见各report。）\n"
open(os.path.join(HERE, "DAILY_2026-12-14.md"), "w", encoding="utf-8").write(daily)
res = dict(items=len(items), checked=len(checked), today_checked=len(today),
           unchecked=unchecked, formal_pass=0, recent_from_2671=[n for n, _ in recent])
out = (f"items={len(items)} checked={len(checked)} today_checked={len(today)} "
       f"unchecked={unchecked} formal_pass=0\n"
       f"recent2671plus={[n for n,_ in recent]}\n"
       "2686 canonical 2921/3446=0.8476 unmapped525 formal_pass=0\n"
       "2687 isST fail-closed not releasable formal_pass=0\n"
       "2688 isST hard-dep 12/15 bottleneck formal_pass=0\n"
       "2689 C-grid prereg funnel odd146/even140 formal_pass=0\n")
open(os.path.join(HERE, "output.txt"), "w").write(out)
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print(out)
