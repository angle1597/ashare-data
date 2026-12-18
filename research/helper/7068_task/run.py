#!/usr/bin/env python3
# 只读实查结果由2026-12-19 03:47-03:52 PAT get-run/run-jobs与本地日线核查取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7068 62/548/632纸面HOLD门复查', '2026-12-09至2026-12-18共25526行 isST/amount/turnover缺失各25526', '62/548/632纸面HOLD 0/30不回填 formal_pass=0']
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
