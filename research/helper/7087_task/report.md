# HELPER 7087

- 与7082对照无变化日线最新12-18/评分榜无12-21版/竞价未核实96项2/20,formal_pass=0
- 可复跑命令：python research/helper/7087_task/run.py

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（数据链复查，非回测） | 2026-12-19 04:27 CST复查 | 主板本地日线，point-in-time isST缺口见output | 无入场/离场 | 不适用/不适用/不适用 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 与7082对照无变化日线最新12-18/评分榜无12-21版/竞价未核实96项2/20,formal_pass=0 |

## 证据（output.txt原样）
```
local_daily_max=2026-12-18 rows=2329189
scoreboard_20261221_local=0 scoreboard_latest_local=score-board-20261218.md
auction_parquet_local_exists=1 auction_dates=未核实 item96=2/20
change_vs_7082=0 formal_pass=0
```
- 来源：PAT API get-run/run-jobs 50338218005（7085/7086）；本地 data-3y 日线全量扫描2329189行（7087/7088）；竞价 parquet 本地存在但日期未核实，不编造。
- 无新过线候选；未跑策略回测，五线/分半不适用；不动真钱、不下单。
