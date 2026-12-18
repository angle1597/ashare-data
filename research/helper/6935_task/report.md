# 6935 fetch-daily中间复查

结论：今日fetch-daily仍未出现于最新5条,记延迟不判失败不手动触发6712/6725不打勾,formal_pass=0（6935_task）

PAT list-runs 只读实查（2026-12-18 23:30 Asia/Shanghai，status=200，total_count=49）：最新5条为 crawl-auction 2026-12-18T15:14:50Z completed/failure、crawl-zt 2026-12-18T14:30:04Z completed/success、auction-0930 2026-12-18T06:53:06Z completed/success、crawl-auction 2026-12-18T06:52:18Z completed/success、crawl-ann 2026-12-17T16:59:26Z completed/success；其中无 fetch-daily。记延迟，不判失败，不手动触发，6712/6725 不打勾。crawl-auction failure 原因未核实。

数据源：本地主板日线（2026-12-18 行 3190，isST 缺失 3190）/ PAT list-runs。描述性实查，未立信号，不下单，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST口径 | 入场/离场 | 成本 | 终值 | 回撤 | 两段 | 逐年 | 周t | 对照 | 滚动OOS | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔交易 | 2026-12-18 | 主板3190,isST缺失3190 | 无交易 | 不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 无 | 未跑 | 今日fetch-daily仍未出现于最新5条,记延迟不判失败不手动触发6712/6725不打勾,formal_pass=0（6935_task） |

可复跑：run.py；原始输出：output.txt。2026-12-18 23:32 Asia/Shanghai。
