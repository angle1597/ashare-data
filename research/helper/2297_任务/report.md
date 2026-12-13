# 2297 2292交接清单版本判据：交接清单模板版本不一致处置，不一致维持fail-closed，只判据不下单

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
| 结论一句 | 交接清单模板版本须与冻结版本精确一致、条目齐备且版本已记录才启用，不一致维持fail-closed；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2297_任务/run.py > output.txt 2>&1`

## 判据定义

必记字段（任一为False/缺失/未核实即不启用）：
- `template_version_matches_frozen`：模板版本与冻结版本精确一致。
- `all_items_present`：清单条目齐备无缺项。
- `version_recorded`：模板版本已记录可核。
- `no_mixed_template`：未混用其他版本模板条目。
- 启用（判据层）：全部字段为True → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP/fail-closed：任一字段False、缺失或未核实（None）一律维持，不事后追认、不改判据救活。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_pass | ENABLE_GATE_PASS | all_gates_pass |
| CHECK2 | fail_template_version_matches_frozen | NO_GO+STOP | fail:template_version_matches_frozen |
| CHECK3 | fail_all_items_present | NO_GO+STOP | fail:all_items_present |
| CHECK4 | fail_version_recorded | NO_GO+STOP | fail:version_recorded |
| CHECK5 | fail_no_mixed_template | NO_GO+STOP | fail:no_mixed_template |
| CHECK6 | missing_template_version_matches_frozen | NO_GO+STOP | missing_or_unverified:template_version_matches_frozen |
| CHECK7 | unverified_no_mixed_template | NO_GO+STOP | missing_or_unverified:no_mixed_template |
| CHECK8 | all_fail | NO_GO+STOP | fail:template_version_matches_frozen;fail:all_items_present;fail:version_recorded;fail:no_mixed_template |

汇总（output.txt原样）：`CHECKS 8/8 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
