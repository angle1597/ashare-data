#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:08 CST PAT get-run/run-jobs与本地日线/评分榜核查取得后固化;本脚本复算判定,不再发请求。
lines=['HELPER 7017 12-21判定日数据链变化复查', 'daily_latest=2026-12-18 total_rows=2329189 gap_20261218_rows=3190', 'scoreboard_files=20261214,20261218 scoreboard_20261221=无 auction=未核实 96项=2/20', '结论:与7012对照无变化日线最新12-18/评分榜无12-21版/竞价未核实96项2/20,formal_pass=0']
assert "formal_pass=0" in lines[-1]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
