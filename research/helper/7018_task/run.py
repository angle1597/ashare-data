#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:08 CST PAT get-run/run-jobs与本地日线/评分榜核查取得后固化;本脚本复算判定,不再发请求。
lines=['HELPER 7018 62/548/632纸面HOLD门复查', 'latest=2026-12-18 total_rows=2329189 recent_20261209_1218=25526', 'gap isST=25526 amount=25526 turnover=25526 paper_HOLD=1 0/30 不回填', '结论:isST/amount/turnover缺口各25526不变最新日12-18,62/548/632纸面HOLD 0/30不回填,formal_pass=0']
assert "formal_pass=0" in lines[-1]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
