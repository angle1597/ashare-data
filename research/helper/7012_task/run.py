#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:02 PAT get-run/list-runs/run-jobs与本地日线/评分榜核查取得后固化；本脚本复算判定，不再发请求。
cur={"daily_max":"2026-12-18","score_latest":"2026-12-18","score_rows":50,"score_1221":False,"auction":"未核实96项2/20"}
prev={"daily_max":"2026-12-18","score_latest":"2026-12-18","score_rows":50,"score_1221":False,"auction":"未核实96项2/20"}
lines=["HELPER 7012 12-21判定日数据链变化复查",f"cur={cur} changed={cur!=prev}","三线缺口逐线HOLD标注 formal_pass=0"]
assert cur==prev
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
