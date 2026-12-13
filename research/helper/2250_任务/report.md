# 2250 2245 C5验收人独立性判据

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

可复跑命令：python research/helper/2250_任务/run.py

## 输出（原样）
```
('A', 'B', True) ACCEPT_FOR_REJUDGE_NOT_AUTO_GO
('A', 'A', True) REJECT_CONFLICT_KEEP_NO_GO_STOP
('A', 'B', False) REJECT_NO_RECORD_KEEP_NO_GO_STOP
('', 'B', True) REJECT_NO_ACCEPTOR_KEEP_NO_GO_STOP
checks 3 / 3
conclusion: 验收人=裁决人即冲突落记不采信维持NO_GO+STOP；当前验收记录未核实，按不采信。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
