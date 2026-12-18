# HELPER 7076

- 分片8完成/2运行/0排队与7071无变化剩shard8/9,延迟标注维持未判卡死,formal_pass=0
- 可复跑命令：python research/helper/7076_task/run.py

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（数据链复查，非回测） | 2026-12-19 04:07 CST复查 | 主板本地日线，point-in-time isST缺口见output | 无入场/离场 | 不适用/不适用/不适用 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 分片8完成/2运行/0排队与7071无变化剩shard8/9,延迟标注维持未判卡死,formal_pass=0 |

## 证据（output.txt原样）
```
run_id=50338218005 shards_completed_success=8 in_progress=2 queued=0 total=10
baseline_7071=8/2/0 delta_completed=0 running=shard(8),shard(9)
shard8_started=2026-12-18T19:01:36Z shard9_started=2026-12-18T19:16:33Z formal_pass=0
```
- 来源：PAT API get-run/run-jobs 50338218005（7075/7076）；本地 data-3y 日线全量扫描2329189行（7077/7078）；竞价 parquet 本地存在但日期未核实，不编造。
- 无新过线候选；未跑策略回测，五线/分半不适用；不动真钱、不下单。
