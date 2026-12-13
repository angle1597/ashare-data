# 2310 2305声明撤回判据（SYNTHETIC）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | N/A（非回测，SYNTHETIC 合成用例 9 例） |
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
| 结论一句 | 独立性声明未撤回、更正后已重新声明且重新核验、三方分离且声明不晚于再核验才启用，撤回后本轮作废维持NO_GO+STOP，正式过线 0。 |

## 判据

启用须同时满足，缺一即 fail-closed：

1. 声明时点≤再核验时点；
2. 三方分离（再核验人异于登记人与冻结人）；
3. 身份再核验通过；
4. 声明未撤回；
5. 更正（如有）后已重新声明并重新核验；

声明撤回即本轮作废（WITHDRAWN_VOID_NO_GO_STOP），不因其余条件齐备追认；更正未重新声明/未重新核验同样作废。须新声明+重新核验后下一轮再判。只判据，不下单。

## 合成验证（SYNTHETIC，数字复制 output.txt）

- 合成用例 9 例，逐例预期与判定见 output.txt。
- 合计：`CHECKS 9/9 PASS`，`FORMAL_PASS_CANDIDATES 0`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0717-1214/2310_任务 && python3 run.py | tee output.txt
```

预期末两行：`CHECKS 9/9 PASS` / `FORMAL_PASS_CANDIDATES 0`。本项非回测、无市场数据、无策略过线判定，不涉及五线/分半报告门槛；真实证据未核实，按未齐处理。
