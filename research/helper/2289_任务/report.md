# 2289 2284追溯根节点变更判据：根节点认定后变更/替换处置，变更作废维持未落地NO_GO+STOP，只判据不改代码

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例10个，标注SYNTHETIC；CHECKS 10/10 PASS，数字复制output.txt） |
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
| 结论一句 | 追溯根节点认定后不得变更/替换，根不变且认定已核实才启用，任一变更作废维持未落地NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2289_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`root_id`（认定根节点）、`root_verified`（根认定已核实）、`root_changed`（认定后是否变更/替换）、`change_approved_refrozen`（变更后是否重新冻结并重跑全链）。
- 启用（判据层）：根已核实、未变更 → `ENABLE_GATE_PASS`；或变更后已重新冻结且全链重跑核实 → 同样仅判据层通过，不等于策略过线、不授权下单，正式过线0。
- 维持未落地NO_GO+STOP：根未核实、根缺失/空白、认定后变更但未重新冻结重跑、变更理由未记录——一律作废原认定，不做部分放行、不以新根「更合理」追认旧链。
- 处置：变更即作废，须以新根重新冻结、重跑完整追溯链并重新核实后另行判定；不得改判据、不得沿用旧链结论。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | unchanged_verified | ENABLE_GATE_PASS | root_unchanged_verified |
| CHECK2 | changed_no_refreeze | NO_GO+STOP | root_changed_without_refreeze |
| CHECK3 | changed_refrozen | ENABLE_GATE_PASS | root_changed_refrozen_rerun_verified |
| CHECK4 | root_unverified | NO_GO+STOP | root_unverified |
| CHECK5 | root_missing | NO_GO+STOP | missing:root_id |
| CHECK6 | root_none | NO_GO+STOP | missing:root_id |
| CHECK7 | root_blank | NO_GO+STOP | missing:root_id |
| CHECK8 | unverified_and_changed | NO_GO+STOP | root_unverified |
| CHECK9 | changed_refrozen_but_unverified | NO_GO+STOP | root_unverified |
| CHECK10 | unchanged_verified_no_refreeze_needed | ENABLE_GATE_PASS | root_unchanged_verified |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
