# 2262 2257复用降级后补证判据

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

可复跑命令：python research/helper/2262_任务/run.py

## 输出（原样）
```
(False, False, False) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(False, False, True) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(False, True, False) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(False, True, True) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(True, False, False) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(True, False, True) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(True, True, False) KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE
(True, True, True) ITEM_RESTORED_NOT_AUTO_GO
11111111 ALL_RESTORED_REJUDGE_ONLY_NOT_AUTO_GO
11111110 KEEP_FAIL_CLOSED_ANY_MISSING
01111111 KEEP_FAIL_CLOSED_ANY_MISSING
00000000 KEEP_FAIL_CLOSED_ANY_MISSING
checks 6 / 6
conclusion: 降级项补证须时限内(本轮08:30冻结前,逾期入下一轮)+新证据独立+复核通过三门齐备才恢复该项,八项任一未齐维持fail-closed,真实补证未核实按缺位、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
