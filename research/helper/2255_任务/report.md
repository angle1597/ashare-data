# 2255 2250验收人回避名单判据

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

可复跑命令：python research/helper/2255_任务/run.py

## 输出（原样）
```
(False, False, False) ACCEPT_FOR_REJUDGE_NOT_AUTO_GO
(False, False, True) REJECT_CONFLICT_KEEP_NO_GO_STOP
(False, True, False) REJECT_CONFLICT_KEEP_NO_GO_STOP
(False, True, True) REJECT_CONFLICT_KEEP_NO_GO_STOP
(True, False, False) REJECT_CONFLICT_KEEP_NO_GO_STOP
(True, False, True) REJECT_CONFLICT_KEEP_NO_GO_STOP
(True, True, False) REJECT_CONFLICT_KEEP_NO_GO_STOP
(True, True, True) REJECT_CONFLICT_KEEP_NO_GO_STOP
('', 'B', 'C', 'D', True) REJECT_NO_ACCEPTOR_KEEP_NO_GO_STOP
('A', 'B', 'C', 'D', False) REJECT_NO_RECORD_KEEP_NO_GO_STOP
checks 17 / 17
conclusion: 验收人与执行人/裁决人/采集人任一重合即冲突落记不采信维持NO_GO+STOP；当前验收记录未核实，按不采信，只判据不下单。
```
说明：重合组合按（执行人，裁决人，采集人）顺序以 True/False 枚举 2^3=8 种，仅三者均不与验收人重合时可进入复判（非自动 GO），任一重合即冲突落记不采信维持 NO_GO+STOP。真实签字/验收/证据当前未核实，一律按缺位 fail-closed；只判据，不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
