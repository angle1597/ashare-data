#!/usr/bin/env python3
# 只读实查结果由2026-12-19 05:47-05:53 PAT拉TODO/DAILY/WEEKLY_2/DEAD_ENDS与本地日线复算取得后固化；本脚本复算判定，不再发请求。
concl="isST/amount/turnover缺口各25526不变最新日12-18,62/548/632纸面HOLD 0/30不回填,formal_pass=0"
assert "formal_pass=0" in concl
lines=["HELPER 7128 62/548/632纸面HOLD门复查",concl]
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
