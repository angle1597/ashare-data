# 2312 2307映射冲突判据（SYNTHETIC）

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
| 结论一句 | 旧条目到新模板映射须逐项一一对应且无缺项/多余才启用，一对多或多对一冲突维持fail-closed，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 每个旧条目恰映射一个新条目；
2. 每个新条目恰被一个旧条目映射；
3. 无缺映射；
4. 无多余未映射条目；

同一旧条目映射多目标或多旧条目映射同目标均为冲突（MAPPING_CONFLICT_FAIL_CLOSED），不得以任选一支追认；须消解冲突后全映射重判。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 7 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 7/7 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0717-1214/2312_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 7/7 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
