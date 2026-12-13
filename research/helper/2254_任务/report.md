# 2254 2249时戳来源三级可信度与签字采信矩阵

| 项 | 值 |
|---|---|
| 样本数（笔数／独立周数） | 判据枚举 4来源×3时刻=12格（见 output.txt）／不适用，未核实真实事件 |
| 区间 | 2026-12-14 开盘前判据（截止 08:30:00） |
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

三级可信度：L1 机器权威源 system/exchange；L2 可核签字源 signed_log；L3 未核实自述 manual_claim。采信须同时满足来源∈{L1,L2} 且时刻≤08:30:00；可信源逾期（08:30:01起）不采信；manual_claim 任何时刻（含截止前）来源未核实一律不采信、维持未落地，未知/缺失来源同此。只判据，不改代码。

可复跑命令：python research/helper/2254_任务/run.py

## 输出（原样）
```
system L1 08:29:59 ACCEPT_IN_TIME
system L1 08:30:00 ACCEPT_IN_TIME
system L1 08:30:01 REJECT_LATE_KEEP_NOT_LANDED
exchange L1 08:29:59 ACCEPT_IN_TIME
exchange L1 08:30:00 ACCEPT_IN_TIME
exchange L1 08:30:01 REJECT_LATE_KEEP_NOT_LANDED
signed_log L2 08:29:59 ACCEPT_IN_TIME
signed_log L2 08:30:00 ACCEPT_IN_TIME
signed_log L2 08:30:01 REJECT_LATE_KEEP_NOT_LANDED
manual_claim L3 08:29:59 REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED
manual_claim L3 08:30:00 REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED
manual_claim L3 08:30:01 REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED
checks 21 / 21
conclusion: system/exchange(L1)/signed_log(L2)在≤08:30:00采信、>08:30:00逾期不采信，manual_claim(L3)任何时刻来源未核实不采信维持未落地；真实证据未核实按缺位fail-closed。
```
说明：真实签字/时戳来源/证据当前未核实，一律按缺位 fail-closed，本矩阵不替代真实核验；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
