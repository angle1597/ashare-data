#!/usr/bin/env python3
# 只读实查结果由2026-12-19 01:48 PAT get-run与本地核查取得后固化；本脚本复算判定，不再发请求。
gap={"isST":25526,"amount":25526,"turnover":25526}; latest="2026-12-18"
hold=any(v>0 for v in gap.values())
lines=["HELPER 7008 62/548/632纸面HOLD门复查",f"latest={latest} gap_1209_1218={gap}",f"paper_HOLD={hold} 0/30 不回填 formal_pass=0"]
assert hold
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
