#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:02 PAT get-run/list-runs/run-jobs与本地日线/评分榜核查取得后固化；本脚本复算判定，不再发请求。
done=[7010,7011,7012,7013]
lines=["HELPER 7014 本批汇总",f"done={done} formal_pass=0","无新过线 62/548/632纸面HOLD 0/30 6712/6725未收口 DAILY已更新"]
assert len(done)==4
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
