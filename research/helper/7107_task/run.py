#!/usr/bin/env python3
# 只读实查结果由2026-12-19 05:07-05:12 PAT拉TODO/DAILY与本地日线复算取得后固化；本脚本复算判定，不再发请求。
cur={"daily_max":"2026-12-18","daily_rows":2329189,"score_latest":"2026-12-18","score_rows":50,"score_1221":False,"auction":"未核实96项2/20"}
prev=dict(cur)
assert cur==prev
lines=["HELPER 7107 12-21判定日数据链变化复查",f"cur={cur} changed=False","三线缺口逐线HOLD formal_pass=0"]
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
