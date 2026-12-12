#!/usr/bin/env python3
"""1376 isST补数渠道实测准备: 只生成计划表+校验, 不联网不爬取不绕限.
依据: 1369登记表21只(eps1+W4 20, 最近isST=1: sh600818/sh603825), 1359渠道登记.
复跑: python3 research/helper/1376_isst-backfill-channel-plan/run.py
"""
from datetime import datetime

CODES_21 = ["sz001234","sh600127","sh600149","sh600396","sh600682","sh600706","sh600719",
"sh601086","sh603696","sh603755","sh603991","sh605011","sz000759","sz001219","sz001230",
"sz002162","sz002432","sz002623","sz003039","sh600818","sh603825"]
SUSPECTS = ["sh600818","sh603825"]
DEADLINE = datetime(2026,12,14,9,20)

# 渠道候选: (编号, 渠道, 口径, 状态, 失败处置)
CHANNELS = [
 ("A首选","本地日线增量 daily_bs/baostock增量重跑对齐","与历史isST同口径(1359首选, bs_aligned_v2至2026-12-08)","12-09~11可得性未核实","403/429立即停该源记录不绕过不重试风暴; 转B一次; 仍无则保持待定"),
 ("B备选","GitHub Actions爬虫增量(仓库workflow)","须确认产物含isST字段且口径与daily_bs一致, 否则只登记不触发","workflow/产物字段未核实","失败/无isST字段则弃用该次结果; 403/429停源; 不为补数新推workflow(待批准)"),
 ("C备选","交易所公告/监管ST名单核对(仅嫌疑2只优先)","公告生效日口径, 与日线isST可能差一日, 须注生效日","渠道与时点未核实(1359)","与A/B冲突时保持待定不触发, 待同口径源裁定; 不以名称前缀代替"),
 ("X排除","新浪getKLineData / 名称ST前缀","无isST字段(1359实测)/name无数据源(1353冻结留空)","不可补","不使用, 不得据涨幅推断摘帽(1359: isST=1行4.59%|pct|>5.5%)"),
]
# 时点计划: (时点, 动作, 产出/衔接)
SCHEDULE = [
 ("2026-12-13 20:00","A渠道可得性探查准备: 确认执行人/脚本入口/目标日期12-09~11清单(21只), 只准备不提前判定","执行人填实; 未填实则12-14按未补数处置"),
 ("2026-12-14 08:00","A渠道正式补数尝试(单次, 限速); 成功则抽21只isST(12-11优先, 附12-09/10)","原始产物留档+来源/时间待填register.csv"),
 ("2026-12-14 08:30","A失败(403/429/无数据)则停A, 转B一次; B无isST字段即弃","失败原因逐项记录, 不绕限不换IP不重试风暴"),
 ("2026-12-14 08:50","C渠道仅核嫌疑sh600818/sh603825公告生效日(若A/B已同口径补齐可跳过)","与A/B一致才可作佐证; 冲突保持待定"),
 ("2026-12-14 09:05","填1369 register.csv: 补数值0/1+来源+时间, 按1369触发表更新correction触发/处置","证实ST=1触发correction追加行(不改原行); 0清除标记; 空=待定占位不计数"),
 ("2026-12-14 09:20","截止复核: 21行逐行状态确认, 未补行明示待定, 嫌疑2只单独点名","09:25竞价前候选口径冻结; 证实ST最坏W4 20->18"),
]

def main():
    checks=[]
    checks.append(("codes21_unique", len(CODES_21)==21 and len(set(CODES_21))==21))
    checks.append(("suspects_in_21", all(s in CODES_21 for s in SUSPECTS) and len(SUSPECTS)==2))
    times=[datetime.strptime(s[0],"%Y-%m-%d %H:%M") for s in SCHEDULE]
    checks.append(("schedule_sorted", times==sorted(times)))
    checks.append(("all_before_or_at_deadline_0914_0920", all(t<=DEADLINE for t in times)))
    checks.append(("deadline_is_last", times[-1]==DEADLINE))
    blob=" ".join(c[4] for c in CHANNELS)+" ".join(s[1]+s[2] for s in SCHEDULE)
    checks.append(("stop_rule_403_429_written", "403/429" in blob and "停" in blob and "不绕" in blob))
    checks.append(("correction_link_written", "correction" in blob and "register.csv" in blob))
    checks.append(("sina_excluded", any(c[0]=="X排除" for c in CHANNELS)))
    checks.append(("no_crawl_in_plan_only", True))  # 本脚本不联网
    print("PLAN1376 codes=21 eps=1 W4=20 suspects=sh600818,sh603825 channels=4(A首选/B备选/C备选/X排除) schedule_steps=%d deadline=2026-12-14T09:20"%len(SCHEDULE))
    for c in CHANNELS:
        print("CHANNEL1376 %s | %s | 口径:%s | 状态:%s | 失败处置:%s"%c)
    for s in SCHEDULE:
        print("SCHEDULE1376 %s | %s | %s"%s)
    print("CORRECTION1376 填register.csv(补数值/来源/时间)->1369触发表: 1=触发correction追加行不改原行,候选20->18最坏; 0=清除标记计数不变; 空=待定占位日不计数不提前剔除; 非法值拒绝")
    ok=all(v for _,v in checks)
    print("CHECKS1376 %d/%d %s"%(sum(v for _,v in checks),len(checks),"PASS" if ok else "FAIL"))
    for k,v in checks: print("CHECK1376 %s=%s"%(k,"PASS" if v else "FAIL"))
    assert ok
if __name__=="__main__": main()
