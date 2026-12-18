#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:02 PAT get-run/list-runs/run-jobs与本地日线/评分榜核查取得后固化；本脚本复算判定，不再发请求。
runs=[("crawl-ann",50338993323,"completed","success"),("fetch-daily",50338218005,"queued",None)]
shards={"completed_success":2,"in_progress":4,"queued":4}
lines=["HELPER 7011 fetch-daily queued与同仓运行对照",f"runs={runs}",f"fetch_daily_shards={shards} total={sum(shards.values())}","判定=单工作流分片排队非全仓排队 原因未核实 6712/6725维持延迟不判卡死 不取消不手动触发 formal_pass=0"]
assert sum(shards.values())==10 and runs[0][2]=="completed"
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
