# 2320 2315撤回通知迟到判据（SYNTHETIC）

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
| 结论一句 | 撤回通知判定后迟到到达本轮作废、维持NO_GO+STOP不得追认启用，判定前到达且证据齐备同样作废，只有无撤回且其余门齐备才启用，正式过线 0。 |

## 判据

fail-closed，任一不满足即维持 NO_GO+STOP：

1. 撤回通知在判定前到达且时戳/接收证据齐备 → 作废，NO_GO+STOP（WITHDRAWAL_BEFORE_JUDGMENT_VOID_NO_GO_STOP）；
2. 撤回通知在判定后迟到到达 → 本轮作废，维持 NO_GO+STOP，不得追认启用（LATE_WITHDRAWAL_THIS_ROUND_VOID_NO_GO_STOP_NO_RETROACTIVE_ENABLE），须下一轮重新判定；
3. 无撤回且其余门齐备、证据齐备 → 才启用（ENABLED_NO_WITHDRAWAL_GATES_OK）；
4. 时戳或接收证据缺失、或到达时序不明 → 未核实，维持 NO_GO+STOP（EVIDENCE_UNVERIFIED_NO_GO_STOP）；
5. 无撤回但其余门缺失 → NO_GO+STOP（GATE_MISSING_NO_GO_STOP）。

只判据，不下单；迟到撤回不产生追认效力，也不因迟到而被忽略。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 8 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 8/8 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1214/2320_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 8/8 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
