# 2287 2282复核人轮换判据：更换后须重新复核否则作废维持fail-closed（只判据不下单）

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
| 结论一句 | 同一复核人全程完成全部步骤、或更换后接替者完整重跑全部步骤才ENABLE_GATE_PASS（判据层）；更换未重核/只接部分/复核人缺失/同缺一律作废fail-closed NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`cd ~/workspace/2287_task && python3 run.py > output.txt 2>&1`

## 判据定义

- 必备复核步骤（合成口径）：`scope,data,code,result,signoff`；记录按时间顺序列每段复核人及其完成步骤。
- 启用条件（判据层）：同一复核人全程完成（可分段，并集覆盖全部步骤，`same_reviewer_full`），或复核人更换后末位接替者单独完整重跑全部步骤（`successor_full_rerun`，多次更换以末位接替者为准）→ `ENABLE_GATE_PASS`。这只是复核轮换门通过，不等于策略过线、不授权下单；正式过线0。
- 作废维持NO_GO+STOP条件：更换后接替者未完整重跑——只接剩余部分（与前任拼凑并集不算）、完全未重核、重跑缺任一步（`successor_not_full_rerun`+`missing_steps:<步骤>`）；复核人缺失——无记录、空、纯空白、`None`，含双方同缺（同缺不算一致，`missing:reviewer`）；同一复核人未完成全部步骤（`incomplete_steps:<步骤>`）；必备步骤清单缺失（`missing:required_steps`）。一律列明原因，不做部分放行。
- 处置：作废后须由接替者从头完整重跑全部步骤并补齐复核人记录，重新判定才可启用；不得沿用前任部分结论、不得改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | same_reviewer_full | ENABLE_GATE_PASS | same_reviewer_full |
| CHECK2 | same_reviewer_split_segments | ENABLE_GATE_PASS | same_reviewer_full |
| CHECK3 | change_successor_full_rerun | ENABLE_GATE_PASS | successor_full_rerun |
| CHECK4 | change_successor_partial_only_rest | NO_GO+STOP | successor_not_full_rerun,missing_steps:code,data,scope |
| CHECK5 | change_successor_no_rerun | NO_GO+STOP | successor_not_full_rerun,missing_steps:code,data,result,scope,signoff |
| CHECK6 | change_successor_missing_one_step | NO_GO+STOP | successor_not_full_rerun,missing_steps:signoff |
| CHECK7 | reviewer_missing_blank | NO_GO+STOP | missing:reviewer |
| CHECK8 | reviewer_missing_no_history | NO_GO+STOP | missing:reviewer |
| CHECK9 | both_reviewers_missing_same_gap | NO_GO+STOP | missing:reviewer |
| CHECK10 | same_reviewer_incomplete | NO_GO+STOP | incomplete_steps:signoff |
| CHECK11 | double_change_final_full_rerun | ENABLE_GATE_PASS | successor_full_rerun |
| CHECK12 | double_change_final_partial | NO_GO+STOP | successor_not_full_rerun,missing_steps:code,data,result,scope |
| CHECK13 | required_steps_missing | NO_GO+STOP | missing:required_steps |
| CHECK14 | successor_full_but_reviewer_missing | NO_GO+STOP | missing:reviewer |

汇总（output.txt原样）：`CHECKS 14/14 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，未对2282的真实复核人轮换记录作核实（真实记录未核实）；真实启用须以实际复核人/步骤记录套用本判据。
- 复核人身份真实性（是否本人操作、是否独立于原作者）不在本项范围，未核实；记录缺失即按作废处置。
- 非回测，无收益数字；不报过线候选，正式过线0。
