#!/usr/bin/env python3
"""6551: print the 62-ledger 16:40 writer proposal. No cron change, no ledger write."""
items=[
 ("trigger","交易日16:40 Asia/Shanghai,16:30日线爬虫后;非交易日不落行"),
 ("writer","唯一单写者跑6511 append模式(6527守卫集成版);其余只读"),
 ("row","isST未解落HOLD空白行counted=0;日期级append-if-absent;不回填"),
 ("idempotency","重放拒绝;旧字节精确前缀;打印行+哈希前后值"),
 ("failure","当日日志留痕(时刻/原因/哈希未变);次日不回填"),
 ("acceptance","6537 C1-C8全过才算落地"),
 ("rollback","停用单写者即回滚;已落行不删不改"),
]
for k,v in items: print(k,"=",v)
print("action=proposal_only_no_cron_change_no_ledger_write")
print("formal_pass=0")
