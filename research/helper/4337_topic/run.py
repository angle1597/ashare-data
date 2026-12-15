#!/usr/bin/env python3
"""4337 DAILY_2026-12-15汇总: 统计TODO今日打勾与4333-4336结论, 生成DAILY文件。"""
import pathlib, re
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-1547-1215/HELPER_TODO.md"
lines = todo.read_text().splitlines()
today = [l for l in lines if re.match(r"^\d+\.", l) and "✅ 2026-12-15" in l]
batch = [l for l in lines if re.match(r"^43(33|34|35|36)\.", l) and "✅ 2026" in l]
unchecked = [l for l in lines if re.match(r"^\d+\.", l) and "✅ 2026" not in l]
print(f"today_checked={len(today)} batch4333_4336_checked={len(batch)} unchecked_numbered={len(unchecked)}")
for l in unchecked: print("UNCHECKED", l[:120])
daily = ["# DAILY_2026-12-15", "",
 f"- 今日打勾 {len(today)} 项；本轮4333-4336共4项已推 research/helper/ 并打勾（4337为本汇总）。",
 "- 过线候选：无新单票过线。4334/4335为Q1剔高换手Q5组合子段/滑点判定formal_pass=0（4329组合formal_pass=1非单票in-sample，2026子段净0.9094为负）；62/548纸面0/30，62五门0/5 HOLD。",
 "- 当日第一优先：16:30增量后重跑62五门；12-16评分板首采09:00-09:25；premLT20首日扫描；isST缺口关闭。",
 "", "## 4333-4336结论"]
for l in batch:
    m = re.search(r"✅.*", l); daily.append(f"- {l.split('.')[0]}. {m.group(0) if m else ''}")
out = pathlib.Path(__file__).parent/"DAILY_2026-12-15.md"
out.write_text("\n".join(daily)+"\n"); print("wrote", out, len(daily))
