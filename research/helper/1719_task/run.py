#!/usr/bin/env python3
"""1719 DAILY增量1710-1714校验: 只读 src/ 下 PAT get-file 快照与本目录 report.md。"""
import pathlib, sys
BASE=pathlib.Path(__file__).resolve().parent; SRC=BASE/"src"
CONCL={1710: '2026-12-13 16:06 三月卖出池化90笔xlog单日-0.0198=个股项-0.0234(份额1.1778,个股当日收益均值-0.0228/负占0.7667)+等权项+0.0047(抵消)+残差-0.0012,最差9笔全2022-04占xlog总和0.3260,只描述不报过线(1710_task)。', 1711: '2026-12-13 16:06 L≥3的121串/502只·日所在大日n均值37.90/中位31低于L<3的41.82/35,串内首/中/末121/260/121且首位n均值43.42>末位31.21,只描述不报过线(1711_task)。', 1712: '2026-12-13 16:06 空仓gate开(top10 6.25% vs其余11.30%,1万)75.87%集中2021年、99.71%为gate开但无候选,top10的30个实为1日历日×30种子,-5.05pp差中年份构成-4.05pp,只描述不报过线(1712_task)。', 1713: '2026-12-13 16:06 缺口7条字段定义已列,公共承接status/missing_reason/substitute_used/upstream_ref承接四码,缺口4替代源与1703恒false通则冲突明标待冻结,checks10/10,只记录待12-14前冻结不判定就绪(1713_task)。', 1714: '2026-12-13 16:06 增量1705-1709校验5/5(checks80 fails0),新增过线宣称0,DAILY仍预写版1705-1709未并入记缺口,非22:00终版(1714_task)。'}
TOKENS={1710: ['90笔', '-0.0198', '-0.0234', '1.1778', '-0.0228', '0.7667', '+0.0047', '-0.0012', '0.3260', '只描述', '不报过线'], 1711: ['121串', '502', '37.90', '41.82', '121/260/121', '43.42', '31.21', '只描述', '不报过线'], 1712: ['6.25%', '11.30%', '75.87%', '99.71%', '只描述', '不报过线'], 1713: ['缺口7条', 'status', 'missing_reason', 'substitute_used', 'upstream_ref', '只记录', '不判定就绪'], 1714: ['checks80', 'fails0', '新增过线宣称0', '尚未并入', '非22:00终版']}
checks=0; fails=0
def ck(name,ok,detail=""):
    global checks,fails; checks+=1
    if not ok: fails+=1
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
todo=(SRC/"research_HELPER_TODO.md.md").read_text()
daily=(SRC/"research_helper_DAILY_2026-12-13.md.md").read_text()
report=(BASE/"report.md").read_text()
overline=0
for n in range(1710,1715):
    lines=[l for l in todo.splitlines() if l.startswith(f"{n}. ")]
    ck(f"todo_line_unique_{n}",len(lines)==1,f"count={len(lines)}")
    ck(f"todo_checked_{n}",bool(lines) and "✅ 2026-12-13 16:06" in lines[0])
    ck(f"conclusion_verbatim_todo_{n}",bool(lines) and CONCL[n] in lines[0])
    ck(f"conclusion_verbatim_report_{n}",CONCL[n] in report)
    rep=(SRC/f"research_helper_{n}_task_report.md.md").read_text()
    ck(f"src_report_nonempty_{n}",len(rep)>1000,f"chars={len(rep)}")
    for t in TOKENS[n]:
        ck(f"token_in_src_report_{n}_{t}",t in rep)
    s=CONCL[n]
    for neg in ["不报过线","新增过线宣称0","无过线","不判定就绪"]:
        s=s.replace(neg,"")
    claim=("过线" in s)
    overline+=int(claim)
    ck(f"no_affirmative_overline_{n}",not claim)
# 位置/字形差如实记: 1712源report用Unicode减号−5.05pp/−4.05pp,TODO用ASCII -;1713源report写checks 10/10(带空格),TODO写checks10/10
rep1712=(SRC/"research_helper_1712_task_report.md.md").read_text()
ck("note_1712_unicode_minus_in_src","−5.05pp" in rep1712 and "−4.05pp" in rep1712 and "-5.05pp" in CONCL[1712])
rep1713=(SRC/"research_helper_1713_task_report.md.md").read_text()
ck("note_1713_checks_space_in_src","checks 10/10" in rep1713 and "checks10/10" in CONCL[1713])
ck("daily_exists_prewrite","预写版，22:00 前终版更新" in daily)
ck("daily_formal_overline_zero","正式过线候选：0" in daily)
ck("daily_lines_459",len(daily.splitlines())==459,f"lines={len(daily.splitlines())}")
for n in range(1710,1715):
    ck(f"daily_not_yet_contains_{n}",daily.count(str(n))==0,f"count={daily.count(str(n))}")
ck("report_non_final_label","非22:00终版" in report)
ck("report_overline_zero_listed","新增过线宣称0项" in report)
ck("report_p2_table","P2固定表" in report and "未核实" in report)
print(f"OVERLINE_CLAIM_COUNT {overline}")
print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
