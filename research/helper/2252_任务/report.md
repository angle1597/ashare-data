# 2252 2247监督缺位下B1-B8检测落点替代判据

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

可复跑命令：python research/helper/2252_任务/run.py

## 输出（原样）
```
evidence 0 FAIL_CLOSED_MISSING:B1,B2,B3,B4,B5,B6,B7,B8
evidence 4 FAIL_CLOSED_MISSING:B5,B6,B7,B8
evidence 8 ALL_DETECTED_REJUDGE_NOT_AUTO_GO
checks 3 / 3
conclusion: 无监督时B1-B8逐项须独立证据位，任一缺位维持fail-closed；当前证据未核实，按全缺位。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
