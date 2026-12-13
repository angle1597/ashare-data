# 2298 2293容差冻结程序判据：容差冻结须事前记录数值与理由处置，事后补冻结不追认维持NO_GO+STOP，只判据不下单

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
| 结论一句 | 容差须事前记录数值与理由并在判定前冻结、批准独立才启用，事后补冻结不追认维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2298_任务/run.py > output.txt 2>&1`

## 判据定义

必记字段（任一为False/缺失/未核实即不启用）：
- `tolerance_value_recorded_before_snapshot`：容差数值在快照前已记录。
- `rationale_recorded`：冻结理由已记录。
- `frozen_before_judgement`：冻结时点早于本轮判定。
- `approver_independent`：冻结批准人异于判定人。
- 启用（判据层）：全部字段为True → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP/fail-closed：任一字段False、缺失或未核实（None）一律维持，不事后追认、不改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_pass | ENABLE_GATE_PASS | all_gates_pass |
| CHECK2 | fail_tolerance_value_recorded_before_snapshot | NO_GO+STOP | fail:tolerance_value_recorded_before_snapshot |
| CHECK3 | fail_rationale_recorded | NO_GO+STOP | fail:rationale_recorded |
| CHECK4 | fail_frozen_before_judgement | NO_GO+STOP | fail:frozen_before_judgement |
| CHECK5 | fail_approver_independent | NO_GO+STOP | fail:approver_independent |
| CHECK6 | missing_tolerance_value_recorded_before_snapshot | NO_GO+STOP | missing_or_unverified:tolerance_value_recorded_before_snapshot |
| CHECK7 | unverified_approver_independent | NO_GO+STOP | missing_or_unverified:approver_independent |
| CHECK8 | all_fail | NO_GO+STOP | fail:tolerance_value_recorded_before_snapshot;fail:rationale_recorded;fail:frozen_before_judgement;fail:approver_independent |

汇总（output.txt原样）：`CHECKS 8/8 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
