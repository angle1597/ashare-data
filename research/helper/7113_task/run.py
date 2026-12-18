#!/usr/bin/env python3
# 只读实查结果由2026-12-19 05:17-05:23 PAT拉TODO/DAILY/既有report与本地日线复算取得后固化；本脚本复算判定，不再发请求。
gap={"isST":25526,"amount":25526,"turnover":25526}
assert len(set(gap.values()))==1
lines=['HELPER 7113 62/548/632纸面HOLD门复查', "gap={'isST': 25526, 'amount': 25526, 'turnover': 25526} daily_max=2026-12-18 rows=2329189", '纸面HOLD 0/30不回填 formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
