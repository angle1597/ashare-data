# 2305 2300独立性声明时点判据（SYNTHETIC，只判据不下单）

| P2固定表项 | 值 |
|---|---|
| 样本数 | SYNTHETIC 合成用例 13（非回测样本） |
| 区间 | N/A（合成时点 2026-12-14T08:00:00–08:30:00，仅用例构造） |
| 宇宙 / ST / 退市 | N/A（非回测，无股票宇宙） |
| 入场 / 离场 | N/A（只判据不下单） |
| 成本（0 / 0.5% / 1% 三列） | N/A / N/A / N/A |
| 终值中位 / p10 / p90 | N/A / N/A / N/A |
| 最大回撤 | N/A |
| 两段 | N/A |
| 逐年 | N/A |
| 按周 t | N/A |
| 对照组差值 t | N/A |
| 滚动样本外 | N/A |
| 结论一句 | 独立性声明须 ≤ 再核验时点、再核验人异于登记人与冻结人、身份再核验通过才启用；晚声明不追认、维持 NO_GO+STOP，正式过线 0。 |

## 判据

同一再核验轮次内三条件全满足才 `ENABLE_CRITERION_ONLY`：

1. 独立性声明存在且声明时点 ≤ 再核验时点（等于时点可）；
2. 再核验人异于别名登记人且异于冻结人（承 2300 独立性）；
3. 身份再核验通过（明确为 True，未知/未过均不启用）。

处置：

- 声明晚于再核验时点（哪怕只晚 1 秒、哪怕独立性与身份核验都过）：该轮不追认，维持 `NO_GO+STOP`；
- 声明/再核验时点缺失或不可解析、身份字段缺失：fail-closed，维持 `NO_GO+STOP`；
- 再核验人 = 登记人或 = 冻结人：冲突作废，维持 `NO_GO+STOP`；
- 晚声明后另起新一轮再核验（新再核验时点 ≥ 声明时点且其余条件满足）：新轮可重新判定启用，但不改写旧轮的 `NO_GO+STOP`。

只判据，不下单、不动真钱；本项不涉及策略过线，无五线/分半判定。

## 合成验证结果（数字复制 output.txt）

- `CHECKS 13/13 PASS`
- `FORMAL_PASS_CANDIDATES 0`
- 关键用例：`on_time_independent_pass` 与 `declaration_equals_reverify_time` 为 `ENABLE_CRITERION_ONLY`；`late_declaration_1s`、`late_declaration_despite_pass_and_independent`、缺声明、缺/坏时点、再核验人等于登记人/冻结人、身份核验失败/未知、缺再核验人均为 `NO_GO+STOP`；`late_then_new_round` 为 round1 `NO_GO+STOP` / round2 `ENABLE_CRITERION_ONLY`。

完整逐例输出见同目录 `output.txt`。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0707/2305_任务 && python3 run.py | tee output.txt
```
