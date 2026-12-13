# 2257 2252 B1-B8独立证据互斥判据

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
| 结论一句 | B1-B8同一证据复用于多项不计独立，复用涉及项全部降级缺位、任一缺位维持fail-closed，当前真实证据未核实按缺位、不下单。 |

可复跑命令：python research/helper/2257_任务/run.py

判据：B1-B8 每项须有证据且证据标识两两互斥（28 对逐对判）；同一证据复用于多项时不计独立，复用涉及的全部项降级缺位（不按先后保留第一项，因无法证明它独立支持哪一项）；证据缺失或未核实同样缺位；任一缺位维持 fail-closed。全独立也仅为可重新判定，不是自动 GO。枚举覆盖全独立、一证复用两项、一证全覆盖、两对复用、一证复用三项、复用叠加缺失、仅缺失、全缺位未核实。

## 输出（原样）
```
pairs_checked 28
all_independent violating_pairs 0 ALL_INDEPENDENT_REJUDGE_NOT_AUTO_GO
one_reused_by_two violating_pairs 1 FAIL_CLOSED_MISSING:B1,B2
one_covers_all violating_pairs 28 FAIL_CLOSED_MISSING:B1,B2,B3,B4,B5,B6,B7,B8
two_reused_pairs violating_pairs 2 FAIL_CLOSED_MISSING:B1,B2,B3,B4
one_reused_by_three violating_pairs 3 FAIL_CLOSED_MISSING:B1,B2,B3
reuse_plus_missing violating_pairs 1 FAIL_CLOSED_MISSING:B1,B2,B8
missing_only violating_pairs 0 FAIL_CLOSED_MISSING:B8
all_missing_unverified violating_pairs 0 FAIL_CLOSED_MISSING:B1,B2,B3,B4,B5,B6,B7,B8
checks 27 / 27
conclusion: B1-B8同一证据复用于多项不计独立，复用涉及项全部降级缺位、任一缺位维持fail-closed，当前真实证据未核实按缺位、不下单。
```
说明：真实证据当前未核实，一律按缺位 fail-closed；只判据，不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
