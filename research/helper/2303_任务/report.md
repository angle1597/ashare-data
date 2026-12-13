# 2303 2298容差理由复核判据：容差理由未经独立复核处置，未复核冻结不启用维持NO_GO+STOP，只判据不下单

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例7个，标注SYNTHETIC；CHECKS 7/7 PASS，数字复制output.txt） |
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
| 结论一句 | 容差冻结理由须经独立复核且事前冻结才启用，未复核冻结不启用维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2303_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`tolerance_frozen_before`（容差事前冻结，承2298）、`rationale_recorded`（理由已记录）、`rationale_independently_reviewed`（理由经独立复核）。
- 启用（判据层）：三者全真→`ENABLE_GATE_PASS`，仅判据层，正式过线0，不授权下单。
- 维持NO_GO+STOP：理由未独立复核、理由未记录、事后补冻结——未复核冻结不启用，不自我复核追认。
- 处置：补独立复核后以新冻结口径判定新快照；不得对已判快照追认、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_true | ENABLE_GATE_PASS | frozen_rationale_independently_reviewed |
| CHECK2 | unreviewed | NO_GO+STOP | rationale_not_independently_reviewed |
| CHECK3 | no_rationale | NO_GO+STOP | rationale_not_recorded |
| CHECK4 | not_frozen_before | NO_GO+STOP | tolerance_not_frozen_beforehand |
| CHECK5 | none_true | NO_GO+STOP | tolerance_not_frozen_beforehand |
| CHECK6 | only_frozen | NO_GO+STOP | rationale_not_recorded |
| CHECK7 | reviewed_no_freeze | NO_GO+STOP | tolerance_not_frozen_beforehand |

汇总（output.txt原样）：`CHECKS 7/7 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
