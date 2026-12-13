# 2294 2289根变更重冻结判据：变更后重新冻结时点/全链重跑完整性处置，不完整维持未落地NO_GO+STOP，只判据不改代码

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
| 结论一句 | 根变更后须重新冻结且全链重跑完整、旧链结果弃用才启用，任一不完整维持未落地NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2294_任务/run.py > output.txt 2>&1`

## 判据定义

必记字段（任一为False/缺失/未核实即不启用）：
- `refrozen_after_change`：变更后已重新冻结。
- `refreeze_before_judgement`：重冻结时点早于本轮判定。
- `full_chain_rerun_complete`：全链重跑完整完成。
- `rerun_covers_all_nodes`：重跑覆盖全部节点无跳步。
- `old_chain_results_discarded`：旧链结果已弃用不引用。
- 启用（判据层）：全部字段为True → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP/fail-closed：任一字段False、缺失或未核实（None）一律维持，不事后追认、不改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_pass | ENABLE_GATE_PASS | all_gates_pass |
| CHECK2 | fail_refrozen_after_change | NO_GO+STOP | fail:refrozen_after_change |
| CHECK3 | fail_refreeze_before_judgement | NO_GO+STOP | fail:refreeze_before_judgement |
| CHECK4 | fail_full_chain_rerun_complete | NO_GO+STOP | fail:full_chain_rerun_complete |
| CHECK5 | fail_rerun_covers_all_nodes | NO_GO+STOP | fail:rerun_covers_all_nodes |
| CHECK6 | fail_old_chain_results_discarded | NO_GO+STOP | fail:old_chain_results_discarded |
| CHECK7 | missing_refrozen_after_change | NO_GO+STOP | missing_or_unverified:refrozen_after_change |
| CHECK8 | unverified_old_chain_results_discarded | NO_GO+STOP | missing_or_unverified:old_chain_results_discarded |
| CHECK9 | all_fail | NO_GO+STOP | fail:refrozen_after_change;fail:refreeze_before_judgement;fail:full_chain_rerun_complete;fail:rerun_covers_all_nodes;fail:old_chain_results_discarded |

汇总（output.txt原样）：`CHECKS 9/9 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
