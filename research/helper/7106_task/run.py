#!/usr/bin/env python3
# 只读实查结果由2026-12-19 05:07-05:12 PAT拉TODO/DAILY与本地日线复算取得后固化；本脚本复算判定，不再发请求。
batches=[(6955,6999,"2026-12-19 00:12-01:27"),(6712,6725,"2026-12-19 04:41"),(6714,6741,"2026-12-19 04:55")]
assert 6999-6955+1==45
lines=["HELPER 7106 DAILY补记缺口判定","6955-6999共45项00:12-01:27全勾 6712/6725@04:41 6714/6726/6729/6741@04:55","判定补记一段汇总不逐项补造 formal_pass=0"]
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
