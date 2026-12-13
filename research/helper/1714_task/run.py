#!/usr/bin/env python3
"""1714 DAILY增量1705-1709校验: 只读 src/ 下 PAT get-file 快照与本目录 report.md。"""
import pathlib, re, sys
BASE=pathlib.Path(__file__).resolve().parent; SRC=BASE/"src"
CONCL={1705: '2026-12-13 15:59 三月以0.4036卖出日占卖出xlog负合计0.6870,卖出日ewlog单日-0.0047反比其余四月-0.0060更不负,集中来自slog相对等权落差(xlog单日-0.0198 vs -0.0061),事后选月只描述不报过线(1705_task)。', 1706: '2026-12-13 15:59 236只股共348串,串长≥3的121串占股·日0.6267,565间隔中0.8018相邻大日连续、断开回来112个自然日间隔中位13.0,行业未核实只描述(1706_task)。', 1707: '2026-12-13 15:59 gate开差+15.17pp中构成项+16.56pp(109.18%)、格内项-1.39pp,差主要落在右尾月持仓权重92.16% vs 67.44%,只描述不报过线(1707_task)。', 1708: '2026-12-13 15:59 1703四码对1681字段部分落点2、无落点2,缺口7条逐条列明checks11/11,来源未核实只记录不判定就绪(1708_task)。', 1709: '2026-12-13 15:59 增量1700-1704校验5/5(checks88 fails0),新增过线宣称0,DAILY未并入记缺口,非22:00终版(1709_task)。'}
TOKENS={1705: ['0.4036', '0.6870', '-0.0047', '-0.0060', '-0.0198', '-0.0061', '只描述', '不报过线', '事后'], 1706: ['236', '348', '121', '0.6267', '565', '0.8018', '112', '13.0', '行业未核实', '只描述'], 1707: ['15.17pp', '16.56pp', '109.18%', '-1.39pp', '92.16%', '67.44%', '只描述', '不报过线'], 1708: ['部分落点', '无落点', '缺口逐条', '只记录', '未核实', '不判定就绪'], 1709: ['checks88', 'fails0', '新增过线宣称0', '尚未并入', '非22:00终版']}
checks=0; fails=0
def ck(name,ok,detail=""):
    global checks,fails; checks+=1
    if not ok: fails+=1
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
todo=(SRC/"research_HELPER_TODO.md.md").read_text()
daily=(SRC/"research_helper_DAILY_2026-12-13.md.md").read_text()
report=(BASE/"report.md").read_text()
overline=0
for n in range(1705,1710):
    lines=[l for l in todo.splitlines() if l.startswith(f"{n}. ")]
    ck(f"todo_line_unique_{n}",len(lines)==1,f"count={len(lines)}")
    ck(f"todo_checked_{n}",bool(lines) and "✅ 2026-12-13 15:59" in lines[0])
    ck(f"conclusion_verbatim_todo_{n}",bool(lines) and CONCL[n] in lines[0])
    ck(f"conclusion_verbatim_report_{n}",CONCL[n] in report)
    rep=(SRC/f"research_helper_{n}_task_report.md.md").read_text()
    ck(f"src_report_nonempty_{n}",len(rep)>1000,f"chars={len(rep)}")
    for t in TOKENS[n]:
        ck(f"token_in_src_report_{n}_{t}",t in rep)
    # 肯定式过线宣称: 先剔除否定/零宣称表述再扫
    s=CONCL[n]
    for neg in ["不报过线","新增过线宣称0","无过线","不判定就绪"]:
        s=s.replace(neg,"")
    claim=("过线" in s)
    overline+=int(claim)
    ck(f"no_affirmative_overline_{n}",not claim)
# 1708 checks11/11 仅见TODO打勾行,源report正文未载(位置差,非数字矛盾)
rep1708=(SRC/"research_helper_1708_task_report.md.md").read_text()
ck("note_1708_checks11_in_todo_only","checks11/11" in CONCL[1708] and "11/11" not in rep1708)
ck("daily_exists_prewrite","预写版，22:00 前终版更新" in daily)
ck("daily_formal_overline_zero","正式过线候选：0" in daily)
ck("daily_lines_459",len(daily.splitlines())==459,f"lines={len(daily.splitlines())}")
for n in range(1705,1710):
    ck(f"daily_not_yet_contains_{n}",daily.count(str(n))==0,f"count={daily.count(str(n))}")
ck("report_non_final_label","非22:00终版" in report)
ck("report_overline_zero_listed","新增过线宣称0项" in report)
ck("report_p2_table","P2固定表" in report and "未核实" in report)
print(f"OVERLINE_CLAIM_COUNT {overline}")
print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
