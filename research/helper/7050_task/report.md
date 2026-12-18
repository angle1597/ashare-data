| 样本数（笔数／独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权t值 | 对照组及差值t值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（数据链复查，非回测） | 2026-12-19 03:19 CST复查 | 主板本地日线，point-in-time isST缺口见output | 无入场/离场 | 不适用/不适用/不适用 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | fetch-daily已由queued转in_progress未完成,6712/6725不收口daily_bs未核实,formal_pass=0 |

可复跑命令：python research/helper/7050_task/run.py

## 证据（output.txt原样）
```
run_id=50338218005 status=in_progress conclusion=None created_at=2026-12-18T16:27:52Z updated_at=2026-12-18T19:16:33Z checked=2026-12-19T03:19+08:00
completed_success_shards=6 in_progress=4 queued=0
6712_close=0 6725_close=0 daily_bs=未核实 formal_pass=0
```
- 来源：PAT API get-run/run-jobs 50338218005（7050/7051）；本地 data-3y 日线全量扫描2329189行（7052/7053）；竞价 parquet 本地存在但日期未核实，不编造。
- 机制/判定：7050完成才收口6712/6725，未完成记等待不判失败不手动触发；7051分片推进才改延迟标注；7052只报与7047的变化；7053缺口全覆盖才议纸面恢复。
- 无新过线候选；未跑策略回测，五线/分半不适用；不动真钱、不下单。
