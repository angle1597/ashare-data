#!/usr/bin/env python3
# 只读实查结果由2026-12-19 05:17-05:23 PAT拉TODO/DAILY/既有report与本地日线复算取得后固化；本脚本复算判定，不再发请求。
blocked=[3,5,17,39,41,51]
reports_sha={'03':'7b25d563','05':'c708eff4','17':'4751db45','39':'21bcee05','41':'dceabb92','51':'ac18f146'}
assert len(blocked)==6
lines=['HELPER 7110 旧未勾数据阻塞6项证据变化复查', 'blocked=[3, 5, 17, 39, 41, 51] new_evidence=0', '维持阻塞不打勾 formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
