# HELPER 7085

- fetch-daily仍in_progress未完成剩1分片,6712/6725不收口daily_bs未核实,formal_pass=0
- 可复跑命令：python research/helper/7085_task/run.py

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（数据链复查，非回测） | 2026-12-19 04:27 CST复查 | 主板本地日线，point-in-time isST缺口见output | 无入场/离场 | 不适用/不适用/不适用 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | fetch-daily仍in_progress未完成剩1分片,6712/6725不收口daily_bs未核实,formal_pass=0 |

## 证据（output.txt原样）
```
run_id=50338218005 status=in_progress conclusion=None created_at=2026-12-18T16:27:52Z updated_at=2026-12-18T19:16:33Z checked=2026-12-19T04:27+08:00
completed_success_shards=9 in_progress=1 queued=0
6712_close=0 6725_close=0 daily_bs=未核实 formal_pass=0
```
- 来源：PAT API get-run/run-jobs 50338218005（7085/7086）；本地 data-3y 日线全量扫描2329189行（7087/7088）；竞价 parquet 本地存在但日期未核实，不编造。
- 无新过线候选；未跑策略回测，五线/分半不适用；不动真钱、不下单。
