# 2292 2287复核接替交接判据：接替交接清单缺项处置，缺项重跑作废维持fail-closed，只判据不下单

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
| 结论一句 | 复核接替须交接清单全项齐备且接替人完整重跑，缺任一项重跑作废维持fail-closed NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2292_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记交接清单四项：`scope`（复核范围）、`evidence`（证据清单）、`open_issues`（未决问题）、`prior_conclusion`（前任结论及依据）；另记 `successor_full_rerun`（接替人完整重跑）。
- 启用（判据层）：清单四项全齐且接替人完整重跑 → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单；无接替（同一复核人全程）不适用本项，仍须2287判据。
- 维持fail-closed NO_GO+STOP：清单缺任一项（含空/空白/None）、接替人未完整重跑只看结论签字——重跑作废，不以口头交接替代清单、不做部分放行。
- 处置：补齐清单后接替人从头完整重跑再判；不得改判据、不得沿用前任未交接部分的结论。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | complete_and_rerun | ENABLE_GATE_PASS | handover_complete_full_rerun |
| CHECK2 | complete_no_rerun | NO_GO+STOP | successor_no_full_rerun |
| CHECK3 | missing_scope | NO_GO+STOP | missing:scope |
| CHECK4 | missing_evidence | NO_GO+STOP | missing:evidence |
| CHECK5 | missing_open_issues | NO_GO+STOP | missing:open_issues |
| CHECK6 | missing_prior_conclusion | NO_GO+STOP | missing:prior_conclusion |
| CHECK7 | empty_checklist | NO_GO+STOP | missing:scope,evidence,open_issues,prior_conclusion |
| CHECK8 | blank_evidence | NO_GO+STOP | missing:evidence |
| CHECK9 | none_scope | NO_GO+STOP | missing:scope |
| CHECK10 | missing_and_no_rerun | NO_GO+STOP | missing:evidence |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
