# 2304 2299截止时区口径判据：08:30截止时区/时钟口径未冻结处置，未冻结维持未落地NO_GO+STOP，只判据不改代码

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例10个，标注SYNTHETIC；CHECKS 10/10 PASS，数字复制output.txt） |
| 区间 | N/A（非回测） |
| 宇宙/ST/退市 | N/A（非回测） |
| 入场离场 | N/A（只判据不改代码、不下单） |
| 成本0.25/0.5/1% | N/A（非回测，不编数） |
| 终值中位p10p90 | N/A |
| 最大回撤 | N/A |
| 两段2021-23/2024-26 | N/A |
| 逐年 | N/A |
| 按周t | N/A |
| 对照组差值t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 时区口径已冻结+时钟口径已冻结+重冻结≤08:30+全链重跑完整才启用，任一未冻结维持未落地NO_GO+STOP；正式过线0，只判据不改代码。 |

可复跑命令：`python3 research/helper/2304_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`tz_frozen`（08:30截止时区口径已冻结）、`clock_frozen`（时钟口径已冻结）、`refreeze_by_0830`（重冻结≤08:30，承2299）、`full_chain_complete`（全链重跑完整）。
- 启用（判据层）：四者全真→`ENABLE_GATE_PASS`，仅判据层，正式过线0，不授权下单、不改代码。
- 维持未落地NO_GO+STOP：时区口径未冻结、时钟口径未冻结、重冻结晚于08:30、全链重跑不完整——任一未冻结/未满足即维持未落地，不以本地时钟或默认时区推定截止。
- 处置：先冻结时区与时钟口径，再在08:30前重新冻结并完整重跑全链后以新口径判定；不得对已逾期/未冻结口径追认、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | all_true | ENABLE_GATE_PASS | tz_clock_frozen_refreeze_by_0830_full_chain_complete |
| CHECK2 | tz_unfrozen | NO_GO+STOP | timezone_basis_not_frozen |
| CHECK3 | clock_unfrozen | NO_GO+STOP | clock_basis_not_frozen |
| CHECK4 | both_unfrozen | NO_GO+STOP | timezone_basis_not_frozen |
| CHECK5 | refreeze_late | NO_GO+STOP | refreeze_after_0830_cutoff |
| CHECK6 | rerun_incomplete | NO_GO+STOP | full_chain_rerun_incomplete |
| CHECK7 | none_true | NO_GO+STOP | timezone_basis_not_frozen |
| CHECK8 | only_tz_frozen | NO_GO+STOP | clock_basis_not_frozen |
| CHECK9 | only_clock_frozen | NO_GO+STOP | timezone_basis_not_frozen |
| CHECK10 | late_and_incomplete | NO_GO+STOP | refreeze_after_0830_cutoff |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实时区/时钟冻结记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
