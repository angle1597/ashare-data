# 2260 2255回避名单采集动作表

| 项 | 值 |
|---|---|
| 样本数（笔数／独立周数） | 判据枚举（见 output.txt）／不适用，未核实真实事件 |
| 区间 | 2026-12-14 开盘前判据 |
| 宇宙与 ST/退市口径 | 不适用（执行判据，非回测） |
| 入场与离场时点 | 不下单 |
| 成本 0.25%/0.5%/1% | 不适用 |
| 终值中位 p10 p90 | 不适用，未核实 |
| 最大回撤 | 不适用 |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组及差值 t | 不适用 |
| 滚动样本外 | 不适用 |
| 结论一句 | 见 output.txt conclusion；正式过线 0，维持 fail-closed / NO_GO+STOP |

可复跑命令：python research/helper/2260_任务/run.py

## 输出（原样）
```
executor 名单采集人待指派 登记执行人名单 research/helper/2260_任务/evidence_executor 08:10:00
adjudicator 名单采集人待指派 登记裁决人名单 research/helper/2260_任务/evidence_adjudicator 08:10:00
collector 名单采集人待指派 登记采集人名单 research/helper/2260_任务/evidence_collector 08:10:00
acceptor 名单采集人待指派 登记验收人名单 research/helper/2260_任务/evidence_acceptor 08:20:00
0000 missing=executor,adjudicator,collector,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0001 missing=executor,adjudicator,collector KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0010 missing=executor,adjudicator,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0011 missing=executor,adjudicator KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0100 missing=executor,collector,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0101 missing=executor,collector KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0110 missing=executor,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
0111 missing=executor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1000 missing=adjudicator,collector,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1001 missing=adjudicator,collector KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1010 missing=adjudicator,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1011 missing=adjudicator KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1100 missing=collector,acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1101 missing=collector KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1110 missing=acceptor KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE
1111 missing=- CONFLICT_JUDGEABLE_NOT_AUTO_GO
('1111', False) KEEP_NO_GO_STOP_UNVERIFIED_CONFLICT_UNJUDGEABLE
checks 6 / 6
conclusion: 四名单逐项采集人/动作/落点/时刻定版,任一名单无动作或未核实则冲突不可判维持NO_GO+STOP;齐备也仅可判冲突不自动GO、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
