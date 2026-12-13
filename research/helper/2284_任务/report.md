# 2284 2279追溯完整性证明判据：断点/根节点未核实维持未落地（只判据不改代码）

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例12个，标注SYNTHETIC；checks 12/12 PASS，数字复制output.txt） |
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
| 结论一句 | 追溯链完整（无断点）且根节点唯一并已核实、每节点已核实才启用（判据层ENABLE_GATE_PASS）；断点/根节点未核实/缺失/同缺一律维持未落地NO_GO+STOP；正式过线0，只判据不改代码不下单。 |

可复跑命令：`cd ~/workspace/2284_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 追溯链记录：节点列表，每节点 `id`、`parent`（根节点为空/`None`）、`verified`（须显式为真才算已核实；`False`/`None`/空/缺字段一律未核实）。
- 启用条件（判据层）：链非空、无重复id、恰一个根节点、根节点已核实、每节点已核实、每非根节点的parent都在链内（无断点）、无环 → `ENABLE_GATE_PASS`。这只是追溯完整性门通过，不等于策略过线、不授权下单；正式过线0。
- 维持未落地NO_GO+STOP条件：断点（`breakpoint:<节点>-><缺失parent>`）、根节点未核实（`root_unverified`）、根缺失（`root_missing`）、多根（`multiple_roots:<n>`）、任一节点未核实（`node_unverified:<id>`）、空链、重复id、环；含断点与根未核实同缺（两者原因并列，不抵消、不算一致）→ `NO_GO+STOP`，列明全部原因，不做部分放行。
- 处置：未核实维持未落地，先补齐断点节点/核实根节点认定与各节点，再整链重判；不得改判据、不得以链长或多数节点已核实抵消断点或根未核实。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | complete_root_verified | ENABLE_GATE_PASS | chain_complete_and_root_verified |
| CHECK2 | breakpoint_middle | NO_GO+STOP | breakpoint:a->ghost |
| CHECK3 | root_unverified | NO_GO+STOP | root_unverified |
| CHECK4 | root_missing_cycle_only | NO_GO+STOP | root_missing,cycle:a,cycle:b |
| CHECK5 | node_unverified_middle | NO_GO+STOP | node_unverified:a |
| CHECK6 | breakpoint_and_root_unverified | NO_GO+STOP | root_unverified,breakpoint:a->ghost |
| CHECK7 | empty_chain | NO_GO+STOP | empty_chain,root_missing |
| CHECK8 | multiple_roots | NO_GO+STOP | multiple_roots:2 |
| CHECK9 | leaf_verified_blank | NO_GO+STOP | node_unverified:a |
| CHECK10 | duplicate_id | NO_GO+STOP | duplicate_id:a |
| CHECK11 | root_verified_field_missing | NO_GO+STOP | root_unverified |
| CHECK12 | single_root_verified_only | ENABLE_GATE_PASS | chain_complete_and_root_verified |

汇总（output.txt原样）：`CHECKS 12/12 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2279的真实追溯记录作核实（真实记录未核实）；真实落地须以实际追溯链套用本判据。
- 根节点认定的核实标准（由谁认定、凭什么证据）不在本项范围，未核实；认定未核实本身即按root_unverified处置。
- 非回测，无收益数字；不报过线候选，正式过线0。
