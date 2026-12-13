# 2285 2280身份标识变更判据：冻结后标识变更/别名处置，变更作废维持NO_GO+STOP（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例14个，标注SYNTHETIC；checks 14/14 PASS，数字复制output.txt） |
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
| 结论一句 | 冻结标识与现标识精确一致才启用（判据层ENABLE_GATE_PASS）；冻结后标识变更、别名未登记、缺失、同缺或空白一律作废并维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`cd ~/workspace/2285_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 必记字段：`frozen_id`（冻结时身份标识）、`current_id`（现身份标识）；现标识为别名时另记 `current_is_alias` 与 `alias_registered`（别名是否已登记）。
- 启用条件（判据层）：`frozen_id` 与 `current_id` 均有记录、非空白，且精确一致（大小写敏感、不去首尾空白比对、不以别名替代）→ `ENABLE_GATE_PASS`。这只是身份一致性门通过，不等于策略过线、不授权下单；正式过线0。
- 作废并维持NO_GO+STOP条件：标识变更（`identifier_changed`，含大小写不同、后缀增减、首尾空白填充等非精确一致）；别名未登记或登记状态不明（`alias_unregistered`）；别名即使已登记但与冻结标识不精确一致（`alias_not_exact`，须重新冻结，不得直接启用）；任一标识缺失/空字符串/纯空白/`None`（`missing:<字段>`）；双方同缺/同空白（`both_missing`，同缺不算一致）。列明全部原因，不做部分放行。
- 处置：变更/别名/缺失时原冻结作废，维持NO_GO+STOP；如需继续，须以新标识重新冻结并重新核对，不得改判据、不得以别名映射追认旧冻结。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | exact_match | ENABLE_GATE_PASS | exact_match |
| CHECK2 | id_changed | NO_GO+STOP | identifier_changed |
| CHECK3 | alias_unregistered | NO_GO+STOP | identifier_changed,alias_unregistered |
| CHECK4 | alias_registered_not_exact | NO_GO+STOP | identifier_changed,alias_not_exact |
| CHECK5 | alias_registration_unknown | NO_GO+STOP | identifier_changed,alias_unregistered |
| CHECK6 | frozen_missing | NO_GO+STOP | missing:frozen_id |
| CHECK7 | current_missing | NO_GO+STOP | missing:current_id |
| CHECK8 | both_missing | NO_GO+STOP | both_missing |
| CHECK9 | frozen_blank | NO_GO+STOP | missing:frozen_id |
| CHECK10 | current_blank_whitespace | NO_GO+STOP | missing:current_id |
| CHECK11 | both_blank | NO_GO+STOP | both_missing |
| CHECK12 | case_difference | NO_GO+STOP | identifier_changed |
| CHECK13 | suffix_change | NO_GO+STOP | identifier_changed |
| CHECK14 | padded_not_exact | NO_GO+STOP | identifier_changed |

汇总（output.txt原样）：`CHECKS 14/14 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2280的真实身份标识记录作核实（真实记录未核实）；真实启用须以冻结与现标识的实际记录套用本判据。
- 别名登记簿的构成与登记时点不在本项范围，未核实；登记状态不明按未登记处置，已登记别名亦不替代精确一致。
- 非回测，无收益数字；不报过线候选，正式过线0。
