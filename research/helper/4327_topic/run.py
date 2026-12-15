#!/usr/bin/env python3
"""4327 DAILY_2026-12-15汇总: 统计TODO今日打勾与4301-4326结论, 生成DAILY文件。"""
import pathlib, re
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-1517/HELPER_TODO.md"
lines = todo.read_text().splitlines()
today = [l for l in lines if "✅ 2026-12-15" in l]
batch = [l for l in lines if re.match(r"^43(0[1-9]|1[0-9]|2[0-6])\.", l) and "✅" in l]
unchecked = [l for l in lines if re.match(r"^\d+\.", l) and "✅" not in l]
print(f"today_checked={len(today)} batch4301_4326_checked={len(batch)} unchecked={len(unchecked)}")
for l in unchecked: print("UNCHECKED", l[:120])
daily = ["# DAILY_2026-12-15", "",
 f"- 今日打勾 {len(today)} 项；本轮4301-4326共 {len(batch)} 项已推 research/helper/ 并打勾（4327为本汇总）。",
 "- 过线候选：无新单票过线。4324 Q1周度组合五线+奇偶两半各5/5 formal_pass=1，但571只组合因子非单票、不报单票过线；62/548纸面0/30，62五门0/5 HOLD。",
 "- 当日第一优先：16:30增量后重跑62五门；12-16评分板首采09:00-09:25；premLT20首日扫描；isST缺口关闭。",
 "", "## 4301-4326结论"]
for l in batch:
    m = re.search(r"✅.*", l); daily.append(f"- {l.split('.')[0]}. {m.group(0) if m else ''}")
out = pathlib.Path(__file__).parent/"DAILY_2026-12-15.md"
out.write_text("\n".join(daily)+"\n"); print("wrote", out, len(daily))
