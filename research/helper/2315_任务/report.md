# 2315 2310撤回通知证据判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 6 例） |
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
| 结论一句 | 撤回通知须有时戳与接收人证据才计撤回生效、声明其余门齐备才启用，通知证据缺失按未核实维持NO_GO+STOP，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 声明未撤回，或撤回通知时戳+接收人证据齐备（撤回生效则本轮作废）；
2. 声明时点≤再核验时点；
3. 三方分离；
4. 身份再核验通过；

撤回主张无时戳/接收人证据时状态未核实，不得按未撤回启用，维持 NO_GO+STOP；证据齐备的撤回直接作废本轮。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 6 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 6/6 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0717-1214/2315_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 6/6 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
