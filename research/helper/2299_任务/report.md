# 2299 2294重冻结时点截止判据：重冻结晚于08:30截止处置，逾期本轮不启用维持未落地NO_GO+STOP，只判据不改代码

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
| 结论一句 | 重冻结须在08:30截止前完成且全链重跑完整才启用，逾期本轮不启用维持未落地NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2299_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`refrozen_at`（重冻结时点 HH:MM）、`deadline`（截止，冻结为08:30）、`full_chain_rerun`（全链重跑完整，承2294）。
- 启用（判据层）：重冻结时点≤08:30且全链重跑完整→`ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持未落地NO_GO+STOP：重冻结晚于08:30、时点缺失/格式不可判、全链重跑不完整——逾期不追认、不顺延截止。
- 处置：逾期本轮作废，下一轮重新冻结判定；不得改截止、不得以接近截止为由放宽。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | before_deadline | ENABLE_GATE_PASS | refrozen_by_deadline_full_chain |
| CHECK2 | at_deadline | ENABLE_GATE_PASS | refrozen_by_deadline_full_chain |
| CHECK3 | after_deadline | NO_GO+STOP | refrozen_after_deadline_0830 |
| CHECK4 | late_evening | NO_GO+STOP | refrozen_after_deadline_0830 |
| CHECK5 | missing | NO_GO+STOP | missing:refrozen_at |
| CHECK6 | none | NO_GO+STOP | missing:refrozen_at |
| CHECK7 | bad_format | NO_GO+STOP | invalid:refrozen_at_format |
| CHECK8 | incomplete_before | NO_GO+STOP | full_chain_rerun_incomplete |
| CHECK9 | incomplete_after | NO_GO+STOP | full_chain_rerun_incomplete |
| CHECK10 | early | ENABLE_GATE_PASS | refrozen_by_deadline_full_chain |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
