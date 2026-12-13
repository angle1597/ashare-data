# 2296 2291归一迁移重跑判据：迁移重跑覆盖范围/旧结果引用处置，引用旧基准维持fail-closed，只判据不下单

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例9个，标注SYNTHETIC；CHECKS 9/9 PASS，数字复制output.txt） |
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
| 结论一句 | 归一迁移须重跑覆盖全部字段且不引用旧基准/旧结果、版本一致才启用，引用旧基准维持fail-closed；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2296_任务/run.py > output.txt 2>&1`

## 判据定义

必记字段（任一为False/缺失/未核实即不启用）：
- `migration_rerun_complete`：迁移重跑完整完成。
- `rerun_covers_all_fields`：重跑覆盖全部归一字段。
- `no_old_baseline_reference`：不引用旧基准。
- `no_old_result_reference`：不引用旧结果。
- `version_consistent`：归一版本与新基准一致。
- 启用（判据层）：全部字段为True → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP/fail-closed：任一字段False、缺失或未核实（None）一律维持，不事后追认、不改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_pass | ENABLE_GATE_PASS | all_gates_pass |
| CHECK2 | fail_migration_rerun_complete | NO_GO+STOP | fail:migration_rerun_complete |
| CHECK3 | fail_rerun_covers_all_fields | NO_GO+STOP | fail:rerun_covers_all_fields |
| CHECK4 | fail_no_old_baseline_reference | NO_GO+STOP | fail:no_old_baseline_reference |
| CHECK5 | fail_no_old_result_reference | NO_GO+STOP | fail:no_old_result_reference |
| CHECK6 | fail_version_consistent | NO_GO+STOP | fail:version_consistent |
| CHECK7 | missing_migration_rerun_complete | NO_GO+STOP | missing_or_unverified:migration_rerun_complete |
| CHECK8 | unverified_version_consistent | NO_GO+STOP | missing_or_unverified:version_consistent |
| CHECK9 | all_fail | NO_GO+STOP | fail:migration_rerun_complete;fail:rerun_covers_all_fields;fail:no_old_baseline_reference;fail:no_old_result_reference;fail:version_consistent |

汇总（output.txt原样）：`CHECKS 9/9 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
