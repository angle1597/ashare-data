#!/usr/bin/env python3
"""4357 DAILY汇总: 统计TODO今日打勾与4353-4356结论, 生成DAILY。TODO副本为打勾4353-4357并续写4358-4362后状态。"""
import pathlib, re
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-20261215-1627/HELPER_TODO_updated.md"
lines = todo.read_text(encoding='utf-8').splitlines()
today=[l for l in lines if re.match(r"^\d+\.",l) and "✅ 2026-12-15" in l]
batch=[l for l in lines if re.match(r"^435[3-6]\.",l) and "✅ 2026" in l]
unchecked=[l for l in lines if re.match(r"^\d+\.",l) and "✅" not in l]
print(f"today_checked_incl_4357={len(today)} batch4353_4356_checked={len(batch)} unchecked_numbered={len(unchecked)}")
for l in unchecked: print("UNCHECKED",l[:120])
daily=["# DAILY_2026-12-15","",
 f"- 今日打勾 {len(today)} 项（含本汇总4357）；本轮4353-4356共4项已推 research/helper/ 并打勾。",
 "- 过线候选：无新单票过线。4354 Q1与62月相关+0.7329、重叠60.09%同源非独立分散formal_pass=0（组合非单票in-sample）；62/548纸面0/30，62五门0/5 HOLD（4353 PRE_1630）。",
 "- 当日第一优先：16:30增量落地后重跑62五门（4358）；12-16评分板首采09:00-09:25；premLT20首日扫描；isST缺口关闭。",
 "","## 4353-4356结论"]
for l in batch:
 m=re.search(r"✅.*",l); daily.append(f"- {l.split('.')[0]}. {m.group(0) if m else ''}")
out=pathlib.Path(__file__).parent/"DAILY_2026-12-15.md"
out.write_text("\n".join(daily)+"\n",encoding='utf-8'); print("wrote",out,len(daily))
print("formal_pass=0")
