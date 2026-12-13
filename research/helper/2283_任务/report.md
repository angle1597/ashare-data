# 2283 2278双人复算环境一致性判据：不一致维持NO_GO+STOP（只判据不下单）

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例11个，标注SYNTHETIC；checks 11/11 PASS，数字复制output.txt） |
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
| 结论一句 | 双人复算须环境/版本/输入哈希一致且结果哈希一致才启用（判据层ENABLE_GATE_PASS）；任一不一致或未记录一律维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`cd ~/workspace/2283_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 必记四字段：`env`（复算环境指纹）、`version`（代码/依赖版本）、`input_hash`（输入哈希）、`result_hash`（结果哈希）。双方各一份记录，逐字段比对（去首尾空白后精确相等）。
- 启用条件（判据层）：四字段双方均有记录且全部一致 → `ENABLE_GATE_PASS`。这只是复算一致性门通过，不等于策略过线、不授权下单；正式过线0。
- 维持NO_GO+STOP条件：任一字段不一致（`mismatch:<字段>`），或任一字段未记录——含缺失、空字符串、纯空白、`None`，含双方同缺同一字段（同缺不算一致）→ `NO_GO+STOP`，并列明全部原因字段，不做部分放行、不以多数一致抵消。
- 处置：不一致/未记录时维持NO_GO+STOP，先补齐记录或在一致环境/版本/输入下重跑复算，重新四字段全一致才可再判；不得改判据、不得挑一致的那次结果启用。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_consistent | ENABLE_GATE_PASS | all_consistent |
| CHECK2 | env_mismatch | NO_GO+STOP | mismatch:env |
| CHECK3 | version_mismatch | NO_GO+STOP | mismatch:version |
| CHECK4 | input_hash_mismatch | NO_GO+STOP | mismatch:input_hash |
| CHECK5 | result_hash_mismatch | NO_GO+STOP | mismatch:result_hash |
| CHECK6 | env_missing_one_side | NO_GO+STOP | missing:env |
| CHECK7 | version_missing_empty | NO_GO+STOP | missing:version |
| CHECK8 | input_hash_missing_blank | NO_GO+STOP | missing:input_hash |
| CHECK9 | result_hash_missing_one_side | NO_GO+STOP | missing:result_hash |
| CHECK10 | both_missing_result_hash | NO_GO+STOP | missing:result_hash |
| CHECK11 | multi_mismatch_env_and_result | NO_GO+STOP | mismatch:env,mismatch:result_hash |

汇总（output.txt原样）：`CHECKS 11/11 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2278的真实复算记录作核实（真实记录未核实）；真实启用须以双方实际四字段记录套用本判据。
- 环境/版本指纹的构成（纳入哪些组件）不在本项范围，未核实；指纹口径不一致本身即按不一致处置。
- 非回测，无收益数字；不报过线候选，正式过线0。
