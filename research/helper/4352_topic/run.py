#!/usr/bin/env python3
"""4352 DAILY_2026-12-15汇总: 统计TODO今日打勾与4348-4351结论, 生成DAILY文件。
TODO本地副本为本轮打勾4348-4352并续写4353-4357后状态。"""
import pathlib, re
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-1617-1215/HELPER_TODO_updated.md"
lines = todo.read_text().splitlines()
today = [l for l in lines if re.match(r"^\d+\.", l) and "✅ 2026-12-15" in l]
batch = [l for l in lines if re.match(r"^43(48|49|50|51)\.", l) and "✅ 2026" in l]
unchecked = [l for l in lines if re.match(r"^\d+\.", l) and "✅ 2026" not in l]
print(f"today_checked_incl_4352={len(today)} batch4348_4351_checked={len(batch)} unchecked_numbered={len(unchecked)}")
for l in unchecked: print("UNCHECKED", l[:120])
daily = ["# DAILY_2026-12-15", "",
 f"- 今日打勾 {len(today)} 项（含本汇总4352）；本轮4348-4351共4项已推 research/helper/ 并打勾。",
 "- 过线候选：无新单票过线。4349近两年容量复核formal_pass=0（1亿档>1%占2.30%、>2%为0，组合非单票in-sample）；62/548纸面0/30，62五门0/5 HOLD（4348 PRE_1630）。",
 "- 当日第一优先：16:30增量落地后重跑62五门（4353）；12-16评分板首采09:00-09:25；premLT20首日扫描；isST缺口关闭。",
 "", "## 4348-4351结论"]
for l in batch:
    m = re.search(r"✅.*", l); daily.append(f"- {l.split('.')[0]}. {m.group(0) if m else ''}")
out = pathlib.Path(__file__).parent/"DAILY_2026-12-15.md"
out.write_text("\n".join(daily)+"\n"); print("wrote", out, len(daily))
print("formal_pass=0")
