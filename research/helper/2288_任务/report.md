# 2288 2283复算输入快照判据：双人复算输入快照时点不一致处置，不一致维持NO_GO+STOP（只判据不下单）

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
| 结论一句 | 双人复算须双方输入快照时点与快照哈希均一致才启用（判据层ENABLE_GATE_PASS）；时点或哈希任一不一致/缺失/同缺/空白一律维持NO_GO+STOP并列原因；正式过线0，只判据不下单。 |

可复跑命令：`cd ~/workspace/2288_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 必记两字段：`snapshot_time`（输入快照时点）、`snapshot_hash`（输入快照哈希）。双方各一份记录，逐字段比对（去首尾空白后精确相等；时点不做时区/格式归一化，同一时刻不同写法按不一致处置，保守口径）。
- 启用条件（判据层）：两字段双方均有记录且全部一致 → `ENABLE_GATE_PASS`。这只是复算输入快照一致性门通过，不等于策略过线、不授权下单；正式过线0。本判据是2283四字段判据（env/version/input_hash/result_hash）的输入快照细化，不替代2283：实际启用仍须2283四字段与本项两字段全一致。
- 维持NO_GO+STOP条件：任一字段不一致（`mismatch:<字段>`），或任一字段未记录——含缺失、空字符串、纯空白、`None`，含双方同缺同一字段（同缺不算一致）→ `NO_GO+STOP`，并列明全部原因字段，不做部分放行、不以一字段一致抵消另一字段不一致。
- 处置：时点/哈希不一致或未记录时维持NO_GO+STOP，先对齐到同一输入快照（同一时点、同一哈希）重跑复算，重新两字段全一致才可再判；不得改判据、不得挑时点较新/较旧的那次结果启用、不得以「内容大概相同」替代哈希一致。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_consistent | ENABLE_GATE_PASS | all_consistent |
| CHECK2 | snapshot_time_mismatch | NO_GO+STOP | mismatch:snapshot_time |
| CHECK3 | snapshot_hash_mismatch | NO_GO+STOP | mismatch:snapshot_hash |
| CHECK4 | both_mismatch | NO_GO+STOP | mismatch:snapshot_time,mismatch:snapshot_hash |
| CHECK5 | snapshot_time_missing_one_side | NO_GO+STOP | missing:snapshot_time |
| CHECK6 | snapshot_hash_missing_one_side | NO_GO+STOP | missing:snapshot_hash |
| CHECK7 | snapshot_time_empty | NO_GO+STOP | missing:snapshot_time |
| CHECK8 | snapshot_hash_blank | NO_GO+STOP | missing:snapshot_hash |
| CHECK9 | snapshot_time_none | NO_GO+STOP | missing:snapshot_time |
| CHECK10 | both_missing_snapshot_time | NO_GO+STOP | missing:snapshot_time |
| CHECK11 | both_missing_snapshot_hash | NO_GO+STOP | missing:snapshot_hash |
| CHECK12 | both_missing_both_fields | NO_GO+STOP | missing:snapshot_time,missing:snapshot_hash |
| CHECK13 | time_format_diff_not_normalised | NO_GO+STOP | mismatch:snapshot_time |
| CHECK14 | surrounding_whitespace_trimmed_consistent | ENABLE_GATE_PASS | all_consistent |

汇总（output.txt原样）：`CHECKS 14/14 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2283/2278的真实复算快照记录作核实（真实记录未核实）；真实启用须以双方实际快照时点与哈希记录套用本判据。
- 快照哈希的构成（纳入哪些输入文件/字段、哈希算法）与时点口径（时区、精度）不在本项范围，未核实；口径不一致本身即按不一致处置。
- 非回测，无收益数字；不报过线候选，正式过线0。
