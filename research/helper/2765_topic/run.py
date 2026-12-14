#!/usr/bin/env python3
"""2765 DAILY_2026-12-14夜间四更: 计数口径同2760(行含✅且含2026-12-14), ED批结论摘自各report/handoff, formal_pass=0."""
import json, os, re
OUT=os.path.dirname(os.path.abspath(__file__))
todo=open(os.path.join(OUT,"..","HELPER_TODO.md")).read().splitlines()
today=[l for l in todo if "✅" in l and "2026-12-14" in l]
# 本批5项打勾后计数: 当前TODO尚未含2761-2765勾, 故+5
count_after=len(today)+5
concl={
 "2761":"rp60三分位低1.4993(4/5,奇2/5偶1/5)/中0.9472(0/5)/高2.6008(5/5,奇4/5偶5/5),收益集中高层事后分层降级观察formal_pass=0",
 "2762":"收益91.27%在入场日日内段(a1和1.8006),隔夜段仅8.73%(a2和0.1722),假想单段终值日内2.3697/隔夜0.8355不可交易,formal_pass=0",
 "2763":"前20日涨幅三分位低1.7071/中1.7502/高1.1631(五线5/5,5/5,1/5),奇偶无一两半同过,formal_pass=0",
 "2764":"同日冲突17/70天,合并成交中盘占30.52%挤出14笔,但合并终值3.7996>中盘2.5830代价回撤-33.38%,formal_pass=0",
 "2765":"DAILY夜间四更正式过线0,fail-closed维持纸面0/30,明日isST延段第一",
}
prev=open(os.path.join(OUT,"DAILY_prev.md")).read().rstrip()
daily=prev+f"""

## 夜间四更（2765 汇总，ED节2761-2765）
- 今日打勾数：{count_after} 项（✅ 且日期含 2026-12-14 口径同2760，含本批5项；打勾前732）
- 最大编号：2765
- 正式过线：0（formal_pass=0）
"""+"\n".join(f"- {k}：{v}。" for k,v in concl.items())+"""
- 中盘维持降级观察：rp60高层/日内段集中均为事后诊断，不改冻结规则、不报候选。
- fail-closed 维持，纸面 0/30；明日优先 isST 延段补数与纸面首日信号可得性。
"""
open(os.path.join(OUT,"DAILY_2026-12-14.md"),"w").write(daily)
report=f"""# 2765 DAILY_2026-12-14夜间四更

结论先行：今日打勾{count_after}项（含本批）、正式过线0，中盘降级观察、fail-closed维持纸面0/30，明日isST延段第一。

## P2固定表
| 项 | 内容 |
|---|---|
| 样本数 | 今日打勾{count_after}项（行含✅且含2026-12-14，口径同2760；本批2761-2765） |
| 区间 | 2026-12-14 |
| 宇宙与ST/退市口径 | 汇总项无新回测；中盘口径同2742，未核实项见各批report |
| 入场/离场时点 | 无新信号，纸面0/30 |
| 成本三档 | 无新回测（各批0.25/0.5/1%见其report） |
| 终值中位/p10/p90 | 无新终值；中盘复现2.5830（2761-2764各复现） |
| 最大回撤 | 无新值（中盘-28.01%、合并-33.38%见2764） |
| 两段/逐年/按周t/对照组/滚动样本外 | 汇总项不适用，见2761-2764 |
| 五线 | 本批无一报过线，formal_pass=0 |
| 试验数 | 本批4诊断+1汇总，不扫阈值不换分半；累计未核实 |
| 结论一句 | 今日打勾{count_after}项正式过线0，fail-closed维持，明日纸面/isST优先。 |
| 可复跑命令 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2017-1214/2765_topic && python3 run.py > output.txt 2>&1` |

## ED批一句结论
"""+"\n".join(f"- {k}：{v}。" for k,v in concl.items())+"""

## 未核实与边界
- 打勾数为行计数口径，非独立策略数；累计试验数未核实。
- 纸面only，不动真钱、不下单；未过线只写文件。
"""
open(os.path.join(OUT,"report.md"),"w").write(report)
res=dict(task="2765 DAILY夜间四更",formal_pass=0,today_checked_after_batch=count_after,
 today_checked_before_batch=len(today),max_no=2765,conclusions=concl)
json.dump(res,open(os.path.join(OUT,"results.json"),"w"),indent=2,ensure_ascii=False)
print(f"today_before={len(today)} today_after={count_after} max_no=2765 formal_pass=0")
for k,v in concl.items(): print(k,v)
print("DONE")
