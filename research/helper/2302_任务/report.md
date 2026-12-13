# 2302 2297模板版本升级迁移判据：模板升级后旧清单作废/迁移处置，未迁移维持fail-closed，只判据不下单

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
| 结论一句 | 交接清单模板升级后旧清单作废，须按新模板迁移且条目齐备，未迁移维持fail-closed；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2302_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`list_template_version`（清单所用模板版本）、`current_template_version`（当前模板版本）、`items_complete`（条目齐备，承2297）。版本精确相等。
- 启用（判据层）：两版本一致且条目齐备→`ENABLE_GATE_PASS`，仅判据层，正式过线0。
- 维持fail-closed NO_GO+STOP：版本不一致（旧清单未迁移）、任一版本缺失、条目不齐——不沿用旧模板清单。
- 处置：按新模板重建/迁移清单并补齐条目后另行判定；不得混用版本、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | aligned_complete | ENABLE_GATE_PASS | template_aligned_items_complete |
| CHECK2 | old_template | NO_GO+STOP | template_upgraded_list_not_migrated_fail_closed |
| CHECK3 | aligned_incomplete | NO_GO+STOP | items_incomplete |
| CHECK4 | missing_list | NO_GO+STOP | missing:list_template_version |
| CHECK5 | missing_current | NO_GO+STOP | missing:current_template_version |
| CHECK6 | none_list | NO_GO+STOP | missing:list_template_version |
| CHECK7 | old_incomplete | NO_GO+STOP | template_upgraded_list_not_migrated_fail_closed |
| CHECK8 | aligned_v3 | ENABLE_GATE_PASS | template_aligned_items_complete |

汇总（output.txt原样）：`CHECKS 8/8 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
