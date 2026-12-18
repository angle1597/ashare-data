# HELPER 7011：fetch-daily queued与同仓运行对照

- 同仓crawl-ann已completed success而fetch-daily仍queued，其10个shard为2完成/4运行/4排队，属单工作流分片排队非全仓排队，原因未核实，6712/6725标注维持延迟不判卡死，formal_pass=0
- 可复跑命令：python research/helper/7011_task/run.py

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（实查） | 2026-12-19 | 主板，isST缺口见7013 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 同仓crawl-ann已completed success而fetch-daily仍queued，其10个shard为2完成/4运行/4排队，属单工作流分片排队非全仓排队，原因未核实，6712/6725标注维持延迟不判卡死，formal_pass=0 |
