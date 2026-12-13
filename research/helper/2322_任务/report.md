# 2322 2317消解理由复核判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 8 例） |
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
| 结论一句 | 冲突消解理由须留痕并经异于提交人/批准人的独立复核人在判定前复核通过、消解后一一对应无冲突才启用，未复核或复核冲突维持 fail-closed，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 消解理由留痕（可追溯到具体冲突与处置依据）；
2. 已独立复核，复核人异于提交人与批准人；
3. 复核在判定前完成；
4. 复核结论同意消解；
5. 消解后一一对应、无残留冲突。

未复核（UNREVIEWED_NO_GO_STOP）、复核人冲突（REVIEWER_CONFLICT_NO_GO_STOP）、复核不同意或消解后仍有冲突，一律维持 fail-closed，不启用。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 8 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 8/8 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1214/2322_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 8/8 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
