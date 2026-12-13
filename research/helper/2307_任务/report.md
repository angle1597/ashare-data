# 2307 2302迁移条目映射判据：旧条目到新模板映射缺项处置

| P2 固定项 | 值 |
|---|---|
| 样本数 | SYNTHETIC 合成用例：旧条目 5 项、新模板 6 项、判据检查 12 项（非回测样本） |
| 区间 | N/A（非回测，SYNTHETIC） |
| 宇宙/ST/退市 | N/A（非回测，SYNTHETIC；不涉及股票宇宙、ST、退市） |
| 入场/离场 | N/A（非回测，只判据不下单） |
| 成本三列 | N/A / N/A / N/A（非回测，无交易成本） |
| 终值中位/p10/p90 | N/A / N/A / N/A（非回测） |
| 最大回撤 | N/A（非回测） |
| 两段 | N/A（非回测） |
| 逐年 | N/A（非回测） |
| 按周 t | N/A（非回测） |
| 对照组差值 t | N/A（非回测） |
| 滚动样本外 | N/A（非回测） |
| 结论一句 | 旧条目逐项映射+新模板齐备才启用，缺映射/多余未映射一律 fail-closed 维持不启用，只判据不下单，正式过线 0。 |

- 类型标注：SYNTHETIC 合成用例验证，非回测、非真实数据。
- 正式过线：0（`FORMAL_PASS_CANDIDATES 0`，复制自 output.txt）
- 检查结果：`CHECKS 12/12 PASS`（复制自 output.txt）

## 判据

1. **旧条目逐项有新模板映射**：每个旧条目必须在 mapping 中有且仅有一个目标；缺一项即列入 `unmapped_old`。
2. **新模板条目齐备**：新模板每个字段须被旧条目映射覆盖，或显式标注为新模板新增（如合成例 `audit_tag: NEW_TEMPLATE_ADDED`）；未覆盖列入 `uncovered_new`。
3. **已迁移才启用**：仅当 1+2 全满足且无下述异常时 `enabled=True`；空映射、部分迁移（合成例 4/5）均不启用，不部分放行。
4. **缺映射维持 fail-closed**：缺映射、多余未映射键（不在旧条目中的 mapping 键）、映射目标不在新模板、多对一冲突、新增标注不合法、空旧条目/空新模板——任一出现，整体 `enabled=False`，维持不启用。
5. **只判据不下单**：判据函数只输出 `enabled/reasons/unmapped_old/uncovered_new/extra_mapping_keys/duplicate_targets`，无订单字段、不调用交易接口。

## 合成用例（SYNTHETIC，数字复制自 output.txt）

- 旧条目：`['old_signal', 'old_entry', 'old_exit', 'old_cost', 'old_risk']`（5 项）
- 新模板：`['signal', 'entry_rule', 'exit_rule', 'cost_model', 'risk_gate', 'audit_tag']`（6 项，`audit_tag` 为显式新增）
- 完整映射：`case_complete enabled=True`
- 缺一项：`case_missing_one enabled=False unmapped_old=['old_risk'] uncovered_new=['risk_gate']`
- 多余未映射键：`case_extra_key enabled=False extra=['old_ghost'] dup=['signal']`
- 新模板未齐备：`case_new_uncovered enabled=False uncovered_new=['audit_tag']`
- 目标不合法：`case_invalid_target enabled=False`（`risk_gate_v9` 不在新模板，`risk_gate` 未齐备）
- 多对一冲突：`case_duplicate_target enabled=False dup=['entry_rule'] uncovered=['exit_rule']`
- 空映射：`case_empty_mapping enabled=False`，5 项旧条目全部未映射
- 部分迁移 4/5：`case_partial_4of5 enabled=False unmapped_old=['old_risk']`

全部 12 项检查 PASS，见 output.txt 原文。

## 处置口径（缺项时怎么办）

- 缺映射/多余未映射：不猜测补齐、不自动对齐、不降级放行；记录缺项清单，维持 fail-closed，待映射补齐并复跑判据全过后才启用。
- 新模板新增字段：必须显式标注新增来源；未标注即按未齐备处置，不默认可选。
- 多对一合并：未显式声明合并规则时按冲突处置，不默认合并。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0707/2307_任务 && python3 run.py | tee output.txt
```

预期末行：`CHECKS 12/12 PASS` 与 `FORMAL_PASS_CANDIDATES 0`。

## 边界

只判据不下单、不动真钱；未推送仓库、未改 HELPER_TODO；合成用例不构成策略过线证据，正式过线 0。
