# 2308 2303复核人独立性判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 11 例） |
| 区间 | N/A |
| 宇宙/ST/退市 | N/A |
| 入场/离场 | N/A（只判据，不下单） |
| 成本（0/0.5%/1% 三列） | N/A / N/A / N/A |
| 终值中位/p10/p90 | N/A / N/A / N/A |
| 最大回撤 | N/A |
| 两段 | N/A |
| 逐年 | N/A |
| 按周 t | N/A |
| 对照组差值 t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 容差理由复核人须异于冻结人与记录人、且理由已记录+事前冻结+独立复核完成才启用，任一重合冲突复核作废维持 NO_GO+STOP，正式过线 0。 |

## 判据

启用（`ENABLED_INDEPENDENT_REVIEW`）须同时满足，缺一即 fail-closed 维持 `NO_GO+STOP`：

1. 复核人 ≠ 冻结人（容差冻结人）；
2. 复核人 ≠ 记录人（容差理由记录人）；
3. 容差理由已记录；
4. 容差事前冻结（非事后补冻）；
5. 独立复核已完成；
6. 三方身份非空（身份缺失无法确立独立性）。

冲突处置：复核人=冻结人或复核人=记录人（任一重合，含三方同人）→ 该次复核作废（`CONFLICT_VOID_NO_GO_STOP`），不因理由齐备/事前冻结/复核已完成而追认，维持 NO_GO+STOP；须换异于冻结人与记录人的复核人重新独立复核后才可再判。冻结人=记录人本身不构成冲突，只要复核人异于该人且其余条件齐备。只判据，不下单、不动真钱。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合法启用 2 例：三方全异+理由+事前冻结+复核完成；冻结人=记录人、复核人异于二者+其余齐备 → 均 `enabled=True`。
- 冲突作废 4 例：复核人=冻结人、复核人=记录人、三方同人、冲突且理由缺失 → 均 `enabled=False verdict=CONFLICT_VOID_NO_GO_STOP`。
- 非冲突缺件 5 例：理由未记录、未事前冻结、复核未完成、三件全缺、复核人身份缺失 → 均 `enabled=False` 且 verdict 以 `NO_GO_STOP` 结尾。
- 合计：`CHECKS 11/11 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0707/2308_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 11/11 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛。
