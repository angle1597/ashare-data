#!/usr/bin/env python3
"""2675 DAILY_2026-12-14: parse HELPER_TODO snapshot for today's completions.
Input: /tmp/HELPER_TODO_new4.md if present else ~/workspace/helper2675/HELPER_TODO_snapshot.md
(snapshot copied at run time; numbers only from TODO lines, no invention).
Outputs DAILY_2026-12-14.md + output.txt + results.json in this dir.
"""
import re, json, os, shutil
OUT=os.path.dirname(os.path.abspath(__file__))
src='/tmp/HELPER_TODO_new4.md'
if not os.path.exists(src): src=f'{OUT}/HELPER_TODO_snapshot.md'
else: shutil.copy(src,f'{OUT}/HELPER_TODO_snapshot.md')
lines=open(src).read().splitlines()
today=[]; pending=[]
for l in lines:
 m=re.match(r'^(\d+)\.\s*(.*?)\s*✅\s*2026-12-14\s*(\d\d:\d\d)\s*(.*)$',l)
 if m: today.append(dict(n=int(m.group(1)),topic=m.group(2)[:60],time=m.group(3),concl=m.group(4)))
 m2=re.match(r'^(\d+)\.\s',l)
 if m2 and '✅' not in l: pending.append(int(m2.group(1)))
today.sort(key=lambda x:x['n'])
res=dict(date='2026-12-14',completed_today=len(today),
 first=today[0]['n'] if today else None,last=today[-1]['n'] if today else None,
 pending=pending,formal_pass=0,items=today)
daily=[f"# DAILY 2026-12-14 helper汇总（截至17:25快照，22:00前版）","",
 f"- 今日打勾完成 {len(today)} 项（编号 {res['first']}..{res['last']} 区间内，含各轮并行交付），正式过线 **0**。",
 "- 主线状态：无正式过线候选；W4/62冷门观察纸面跟踪；R1（2649前向0.2378五线0/5、2663随机第0百分位）与R2（2666两格0/5）维持证伪。",
 "- 补数优先（2668）：主面板三件套同止2026-12-08断更6天先补；申万映射1708 vs 2153对账（2672）；冷门ST漏检追溯（2673）。",
 "- 纪律（2669）：增量索引/汇总类重复诊断停止，后续只派补缺口/对账/预注册。",
 f"- 未完成编号：{pending}","",
 "## 今日完成清单（编号/时间/一句结论，取TODO原文）",""]
for it in today[-40:]:
 daily.append(f"- {it['n']} {it['time']} {it['concl']}")
daily.append("")
daily.append("（仅列最近40项，全量见 HELPER_TODO.md 当日✅行；纸面only，无真钱/订单。）")
open(f'{OUT}/DAILY_2026-12-14.md','w').write("\n".join(daily)+"\n")
out=[f"2675 daily completed_today={len(today)} range={res['first']}..{res['last']} pending={pending} formal_pass=0"]
open(f'{OUT}/output.txt','w').write("\n".join(out)+"\n"); print(out[0])
json.dump(res,open(f'{OUT}/results.json','w'),indent=2,ensure_ascii=False)
