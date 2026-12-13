# 2291 2286归一版本升级判据：归一清单升级后旧基准作废/迁移处置，未迁移维持fail-closed，只判据不下单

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
| 结论一句 | 归一清单升级后旧基准作废，须迁移到新版本并重跑核实，未迁移维持fail-closed NO_GO+STOP；正式过线0，只判据不下单。 |

可复跑命令：`python3 research/helper/2291_任务/run.py > output.txt 2>&1`

## 判据定义

- 必记：`baseline_norm_version`（基准所用归一版本）、`current_norm_version`（当前归一版本）、`migrated_and_rerun`（已迁移并按新版本重跑核实）。版本精确相等才算一致，不做大小/兼容推断。
- 启用（判据层）：两版本一致 → `ENABLE_GATE_PASS`；或已升级且基准已迁移重跑核实（基准版本已更新为当前版本）→ 判据层通过，正式过线0，不授权下单。
- 维持fail-closed NO_GO+STOP：版本不一致且未迁移、任一版本缺失/空白、声称迁移但未重跑核实——旧基准作废，不以「升级只是小改」沿用旧基准。
- 处置：升级后须以新版本重建基准并重跑全部归一与核实，版本对齐后另行判定；不得改判据、不得混用两版本结果。

## 合成用例结果（数字复制output.txt，全部SYNTHETIC）

| check | 用例 | decision | reasons |
|---|---|---|---|
| CHECK1 | versions_aligned | ENABLE_GATE_PASS | norm_version_aligned |
| CHECK2 | upgraded_not_migrated | NO_GO+STOP | norm_upgraded_baseline_not_migrated_fail_closed |
| CHECK3 | upgraded_claim_migrated_baseline_stale | NO_GO+STOP | version_mismatch_migration_claim_unverified_baseline_not_updated |
| CHECK4 | migrated_baseline_updated | ENABLE_GATE_PASS | norm_version_aligned |
| CHECK5 | baseline_missing | NO_GO+STOP | missing:baseline_norm_version |
| CHECK6 | current_missing | NO_GO+STOP | missing:current_norm_version |
| CHECK7 | baseline_none | NO_GO+STOP | missing:baseline_norm_version |
| CHECK8 | both_missing | NO_GO+STOP | missing:baseline_norm_version |
| CHECK9 | downgrade_mismatch | NO_GO+STOP | norm_upgraded_baseline_not_migrated_fail_closed |
| CHECK10 | whitespace_trimmed_aligned | ENABLE_GATE_PASS | norm_version_aligned |

汇总（output.txt原样）：`CHECKS 10/10 PASS`；`FORMAL_PASS_CANDIDATES 0`。

## 局限

- 本项只定判据并以合成用例验证判据逻辑，真实记录未核实；真实启用须以实际记录套用本判据。
- 非回测，无收益数字；不报过线候选，正式过线0；不扫阈值救活、不换分半方式。
