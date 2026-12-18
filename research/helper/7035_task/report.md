# HELPER 7035：fetch-daily完成收口复查

- fetch-daily仍queued未完成,6712/6725不收口daily_bs未核实,formal_pass=0
- 可复跑命令：python research/helper/7035_task/run.py

## 证据
- run 50338218005 status=queued conclusion=null created_at=2026-12-18T16:27:52Z (PAT get-run, 2026-12-19 02:47 CST前后实查)
- 未completed+success,不核daily_bs资产,不打勾6712/6725,不判失败,不手动触发

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（实查） | 2026-12-19 | 主板，isST缺口见7038 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | fetch-daily仍queued未完成,6712/6725不收口daily_bs未核实,formal_pass=0 |
