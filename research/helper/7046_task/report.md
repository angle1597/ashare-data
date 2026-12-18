| 样本数（笔数／独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权t值 | 对照组及差值t值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（数据链复查，非回测） | 2026-12-19 03:07 CST复查 | 主板本地日线，point-in-time isST缺口见output | 无入场/离场 | 不适用/不适用/不适用 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 分片5完成/4运行/1排队较7041推进1片,延迟标注维持未判卡死，formal_pass=0 |

可复跑命令：python research/helper/7046_task/run.py

## 证据（output.txt原样）
```
baseline_7041=4completed/4in_progress/2queued
now=5completed/4in_progress/1queued
shard4_completed_at=2026-12-18T19:01:28Z shard8_started_at=2026-12-18T19:01:36Z
change=+1completed formal_pass=0
```
- 来源：PAT API get-run/run-jobs 50338218005（7045/7046）；本地 data-3y 日线扫描（7047/7048）；竞价 parquet 本地存在但无 pyarrow，日期未核实，不编造。
- 无新过线候选；未跑策略回测，五线/分半不适用；不动真钱、不下单。
