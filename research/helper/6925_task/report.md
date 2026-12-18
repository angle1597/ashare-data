# 6925 fetch-daily中间复查

结论：今日fetch-daily仍未出现于最新5条,记延迟不判失败不手动触发6712/6725不打勾,formal_pass=0（6925_task）

只读 PAT list-runs（最新5条）实查：今日（2026-12-18）fetch-daily 仍未出现；最新一条 crawl-auction 2026-12-18T15:14:50Z completed/failure（非 fetch-daily，失败原因未核实），其后 crawl-zt 2026-12-18T14:30:04Z completed/success。记延迟，不判失败，不手动触发；6712/6725 不打勾。无403/429。

数据源：本地主板日线（2026-12-18 行 3190，isST 缺失 3190）/ PAT list-runs。描述性实查，未立信号，不下单，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST口径 | 入场/离场 | 成本 | 终值 | 回撤 | 两段 | 逐年 | 周t | 对照 | 滚动OOS | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔交易 | 2026-12-18 | 主板3190,isST缺失3190 | 无交易 | 不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 无 | 未跑 | 今日fetch-daily仍未出现于最新5条,记延迟不判失败不手动触发6712/6725不打勾,formal_pass=0（6925_task） |

可复跑命令：python research/helper/6925_task/run.py
