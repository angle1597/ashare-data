# 2323 2318新结论与旧结论差异留痕判据（SYNTHETIC）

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
| 结论一句 | 新旧结论差异须逐项留痕（字段/旧值/新值/理由）且新复核人独立、判定前出具才启用，差异未留痕或留痕不全维持NO_GO+STOP，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 新旧结论每一处实际差异逐项留痕，每项含字段、旧值、新值、理由四要素，旧值/新值与实际差异一致，无遗漏、无重复、无多余字段；
2. 新复核人独立：异于原复核人、冻结人与记录人；
3. 留痕与新结论判定前出具。

差异未留痕（DIFF_UNTRACED_NO_GO_STOP）或留痕不全（DIFF_TRACE_INCOMPLETE_NO_GO_STOP：缺字段/旧值/新值/理由、部分覆盖、值不匹配、多余字段）一律维持 NO_GO+STOP，不采信新结论。无实际差异时留痕为空集视为齐全，但仍须满足第 2、3 条。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 11 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 11/11 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1214/2323_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 11/11 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
