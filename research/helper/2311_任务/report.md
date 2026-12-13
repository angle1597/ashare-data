# 2311 2306清单变更重冻结判据（SYNTHETIC）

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
| 结论一句 | 清单变更后重新冻结、覆盖重跑完整且覆盖全部字段、不引用旧基准才启用，未重冻结或未重跑维持fail-closed，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 变更后已重新冻结（新冻结时点晚于变更时点）；
2. 覆盖重跑完整；
3. 覆盖全部字段；
4. 不引用旧基准/旧结果；
5. 重冻结后无再变更；

变更后未重新冻结或覆盖未重跑，覆盖不可判，维持 fail-closed；重冻结后再生变更须再次重冻结+重跑。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 7 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 7/7 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0717-1214/2311_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 7/7 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
