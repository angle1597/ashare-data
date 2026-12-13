# 2293 2288快照时点容差判据：双人快照时点容差未冻结处置，未冻结容差0维持NO_GO+STOP，只判据不下单

| P2固定表 | 值 |
|---|---|
| 样本数 | N/A（非回测，合成用例12个，标注SYNTHETIC；CHECKS 12/12 PASS，数字复制output.txt） |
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
| 结论一句 | 快照时点容差未冻结时容差按0，时点差>0维持NO_GO+STOP；容差冻结后差在容差内且哈希一致才启用；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2293_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`time_diff_seconds`（双人快照时点差，秒，非负）、`tolerance_frozen_seconds`（已冻结容差，未冻结记None）、`hash_consistent`（快照哈希一致，承2288）。
- 启用（判据层）：哈希一致且（时点差=0，或容差已冻结且时点差≤冻结容差）→ `ENABLE_GATE_PASS`，仅判据层通过，正式过线0，不授权下单。
- 维持NO_GO+STOP：容差未冻结且时点差>0（未冻结容差按0）、时点差超冻结容差、哈希不一致、时点差缺失/为负——一律维持，不以「差几秒无所谓」事后放宽。
- 处置：要放宽须先冻结容差数值与理由，再以新冻结口径对新快照判定；不得对已判不一致的快照追认放宽、不得改判据。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | zero_diff_unfrozen | ENABLE_GATE_PASS | within_tolerance_hash_consistent |
| CHECK2 | diff1_unfrozen | NO_GO+STOP | time_diff_exceeds_tolerance_unfrozen_zero |
| CHECK3 | diff60_unfrozen | NO_GO+STOP | time_diff_exceeds_tolerance_unfrozen_zero |
| CHECK4 | diff_within_frozen | ENABLE_GATE_PASS | within_tolerance_hash_consistent |
| CHECK5 | diff_at_frozen_boundary | ENABLE_GATE_PASS | within_tolerance_hash_consistent |
| CHECK6 | diff_over_frozen | NO_GO+STOP | time_diff_exceeds_tolerance |
| CHECK7 | hash_mismatch_zero_diff | NO_GO+STOP | mismatch:snapshot_hash |
| CHECK8 | hash_mismatch_within_tol | NO_GO+STOP | mismatch:snapshot_hash |
| CHECK9 | diff_missing | NO_GO+STOP | missing:time_diff_seconds |
| CHECK10 | diff_negative | NO_GO+STOP | invalid:negative_time_diff |
| CHECK11 | frozen_zero_diff1 | NO_GO+STOP | time_diff_exceeds_tolerance |
| CHECK12 | frozen_zero_diff0 | ENABLE_GATE_PASS | within_tolerance_hash_consistent |

汇总（output.txt原样）：`CHECKS 12/12 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
