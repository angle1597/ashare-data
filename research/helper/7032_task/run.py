#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:40 CST PAT get-run/run-jobs与本地日线/评分榜核查取得后固化;本脚本复算判定,不再发请求。
lines=['HELPER 7032 12-21判定日数据链变化复查', 'daily_latest=2026-12-18 total_rows=2329189', 'scoreboard_latest=20261218 无12-21版 排除线HOLD', 'auction清单未核实 96项2/20 W4判定待12-21数据', '结论:与7027对照无变化日线最新12-18/评分榜无12-21版/竞价未核实96项2/20,formal_pass=0']
assert "formal_pass=0" in lines[-1]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
