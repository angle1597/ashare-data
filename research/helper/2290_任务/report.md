# 2290 2285别名登记生效判据：别名登记时点晚于冻结时点处置，晚登记不追认维持NO_GO+STOP，只判据不下单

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
| 结论一句 | 别名须在冻结时点前登记才生效，晚登记不追认、维持NO_GO+STOP，须重新冻结后才可再判；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2290_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`alias_registered_at`（别名登记时点）、`frozen_at`（冻结时点）、`alias_matches_identity`（别名指向已核实身份）。时点为可比较的同一口径字符串/数值，不做格式归一化猜测，缺失按未登记处置。
- 启用（判据层）：登记时点 ≤ 冻结时点且指向已核实身份 → `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP：登记晚于冻结（晚登记不追认）、登记/冻结时点任一缺失、别名指向未核实或异人——一律维持，不以事后补登记追认冻结时状态。
- 处置：晚登记须等下一次重新冻结（冻结时点晚于登记）并重新核验身份后另行判定；不得回填登记时点、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | registered_before_freeze | ENABLE_GATE_PASS | alias_registered_before_or_at_freeze |
| CHECK2 | registered_at_freeze | ENABLE_GATE_PASS | alias_registered_before_or_at_freeze |
| CHECK3 | registered_after_freeze | NO_GO+STOP | alias_registered_after_freeze_no_retroactive |
| CHECK4 | registered_missing | NO_GO+STOP | missing:alias_registered_at |
| CHECK5 | frozen_missing | NO_GO+STOP | missing:frozen_at |
| CHECK6 | registered_none | NO_GO+STOP | missing:alias_registered_at |
| CHECK7 | identity_unverified | NO_GO+STOP | alias_identity_unverified |
| CHECK8 | late_and_unverified | NO_GO+STOP | alias_identity_unverified |
| CHECK9 | both_missing | NO_GO+STOP | missing:alias_registered_at |
| CHECK10 | refrozen_after_registration | ENABLE_GATE_PASS | alias_registered_before_or_at_freeze |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
