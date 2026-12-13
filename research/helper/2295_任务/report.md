# 2295 2290别名重新冻结判据：晚登记别名在新冻结后身份再核验处置，未再核验维持NO_GO+STOP，只判据不下单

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
| 结论一句 | 晚登记别名须在新冻结前登记且冻结后身份再核验、唯一标识相符才启用，未再核验维持NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2295_任务/run.py > output.txt 2>&1`

## 判据定义

必记字段（任一为False/缺失/未核实即不启用）：
- `alias_registered_before_new_freeze`：别名登记早于新冻结时点。
- `identity_reverified_after_freeze`：新冻结后身份已再核验。
- `unique_id_matches`：唯一标识与冻结名单相符。
- `reverifier_independent`：再核验人异于登记人。
- 启用（判据层）：全部字段为True → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP/fail-closed：任一字段False、缺失或未核实（None）一律维持，不事后追认、不改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_pass | ENABLE_GATE_PASS | all_gates_pass |
| CHECK2 | fail_alias_registered_before_new_freeze | NO_GO+STOP | fail:alias_registered_before_new_freeze |
| CHECK3 | fail_identity_reverified_after_freeze | NO_GO+STOP | fail:identity_reverified_after_freeze |
| CHECK4 | fail_unique_id_matches | NO_GO+STOP | fail:unique_id_matches |
| CHECK5 | fail_reverifier_independent | NO_GO+STOP | fail:reverifier_independent |
| CHECK6 | missing_alias_registered_before_new_freeze | NO_GO+STOP | missing_or_unverified:alias_registered_before_new_freeze |
| CHECK7 | unverified_reverifier_independent | NO_GO+STOP | missing_or_unverified:reverifier_independent |
| CHECK8 | all_fail | NO_GO+STOP | fail:alias_registered_before_new_freeze;fail:identity_reverified_after_freeze;fail:unique_id_matches;fail:reverifier_independent |

汇总（output.txt原样）：`CHECKS 8/8 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
