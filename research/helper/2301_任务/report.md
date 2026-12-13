# 2301 2296迁移覆盖清单冻结判据：迁移覆盖字段清单未冻结处置，未冻结覆盖不可判维持fail-closed，只判据不下单

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例8个，标注SYNTHETIC；CHECKS 8/8 PASS，数字复制output.txt） |
| 区间 | N/A（非回测） |
| 宇宙/ST/退市 | N/A（非回测） |
| 入场离场 | N/A（只判据不下单） |
| 成本0.25/0.5/1% | N/A（非回测，不编数） |
| 终值中位p10p90 | N/A |
| 最大回撤 | N/A |
| 两段2021-23/2024-26 | N/A |
| 逐年 | N/A |
| 按周t | N/A |
| 对照组差值t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 迁移覆盖字段清单须事前冻结且覆盖全部字段才启用，未冻结覆盖不可判维持fail-closed；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2301_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`coverage_list_frozen`（覆盖字段清单已冻结）、`all_fields_covered`（迁移覆盖全部字段，承2296）、`old_baseline_referenced`（引用旧基准）。
- 启用（判据层）：清单已冻结、覆盖全部字段、不引用旧基准→`ENABLE_GATE_PASS`，仅判据层，正式过线0。
- 维持fail-closed NO_GO+STOP：清单未冻结（覆盖不可判）、覆盖不全、引用旧基准——不以口头称全覆盖放行。
- 处置：先冻结覆盖清单再重跑迁移判定；不得事后补清单追认、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | frozen_full | ENABLE_GATE_PASS | coverage_list_frozen_full_no_old_ref |
| CHECK2 | unfrozen_full | NO_GO+STOP | coverage_list_unfrozen_unjudgeable_fail_closed |
| CHECK3 | unfrozen_partial | NO_GO+STOP | coverage_list_unfrozen_unjudgeable_fail_closed |
| CHECK4 | frozen_partial | NO_GO+STOP | migration_coverage_incomplete |
| CHECK5 | frozen_old_ref | NO_GO+STOP | old_baseline_referenced_fail_closed |
| CHECK6 | unfrozen_old_ref | NO_GO+STOP | coverage_list_unfrozen_unjudgeable_fail_closed |
| CHECK7 | frozen_partial_old | NO_GO+STOP | old_baseline_referenced_fail_closed |
| CHECK8 | unfrozen_all_bad | NO_GO+STOP | coverage_list_unfrozen_unjudgeable_fail_closed |

汇总（output.txt原样）：`CHECKS 8/8 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
