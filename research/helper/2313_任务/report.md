# 2313 2308复核结论撤回判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 7 例） |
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
| 结论一句 | 独立复核结论未撤回（或撤回后已有新独立复核结论且在判定前）且其余门齐备才启用，撤回后冻结不启用维持NO_GO+STOP，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 复核结论未撤回，或撤回后新独立复核结论已在判定前出具；
2. 复核人异于冻结人与记录人；
3. 容差理由已记录；
4. 容差事前冻结；

结论撤回且无新独立复核结论时冻结不启用（REVIEW_WITHDRAWN_NO_GO_STOP），不沿用被撤回结论；新结论须由异于冻结人/记录人的复核人判定前出具。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 7 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 7/7 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0717-1214/2313_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 7/7 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
