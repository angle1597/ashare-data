# 2300 2295再核验人独立性判据：再核验人=别名登记人/冻结人冲突处置，冲突再核验作废维持NO_GO+STOP，只判据不下单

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
| 结论一句 | 再核验人须异于别名登记人与冻结人，冲突再核验作废维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2300_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`reverifier`（再核验人）、`alias_registrant`（别名登记人）、`freezer`（冻结人）、`identity_reverified`（身份再核验通过，承2295）。
- 启用（判据层）：再核验人非空且异于登记人、冻结人，且再核验通过→`ENABLE_GATE_PASS`，仅判据层，正式过线0。
- 维持NO_GO+STOP：再核验人=登记人或=冻结人、任一身份缺失、再核验未通过——冲突作废，不自我核验。
- 处置：换独立再核验人完整重核后另行判定；不得改判据、不得追认冲突核验。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | independent_pass | ENABLE_GATE_PASS | independent_reverifier_passed |
| CHECK2 | is_registrant | NO_GO+STOP | conflict:reverifier_is_registrant |
| CHECK3 | is_freezer | NO_GO+STOP | conflict:reverifier_is_freezer |
| CHECK4 | is_both | NO_GO+STOP | conflict:reverifier_is_registrant |
| CHECK5 | missing_reverifier | NO_GO+STOP | missing:reverifier |
| CHECK6 | missing_registrant | NO_GO+STOP | missing:alias_registrant |
| CHECK7 | missing_freezer | NO_GO+STOP | missing:freezer |
| CHECK8 | failed_check | NO_GO+STOP | identity_reverification_failed |
| CHECK9 | independent_pass2 | ENABLE_GATE_PASS | independent_reverifier_passed |
| CHECK10 | none_reverifier | NO_GO+STOP | missing:reverifier |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
