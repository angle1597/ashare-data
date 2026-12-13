# 2306 2301覆盖清单变更判据（SYNTHETIC）

| 项目 | 值 |
|---|---|
| 样本数 | SYNTHETIC 合成用例 10（非回测） |
| 区间 | N/A（非回测） |
| 宇宙/ST/退市 | N/A（非回测；合成必填字段含 `isST`、`delisted_flag`） |
| 入场/离场 | N/A（只判据，不下单） |
| 成本（0.1%/0.5%/1%三列） | N/A / N/A / N/A |
| 终值中位/p10/p90 | N/A / N/A / N/A |
| 最大回撤 | N/A |
| 两段 | N/A |
| 逐年 | N/A |
| 按周 t | N/A |
| 对照组差值 t | N/A |
| 滚动样本外 | N/A |
| 正式过线 | 0 |
| 结论一句 | 覆盖清单须事前冻结、冻结后无增删、覆盖全部字段且不引用旧基准才启用，冻结后任一增/删字段即变更作废并维持 fail-closed。 |

## 判据

启用（`enabled=True`）当且仅当四条同时成立：

1. 清单事前冻结（`frozen_before_use=True`）；
2. 冻结后无增删（当前字段集与冻结字段集完全相等）；
3. 覆盖全部必填字段（合成必填：`close, code, date, delisted_flag, isST`）；
4. 不引用旧基准（`references_old_baseline=False`）。

处置：

- 冻结后增字段、删字段、或等量替换（增+删）：`voided=True, enabled=False`，变更作废、维持 fail-closed；即使增字段后才补齐覆盖、或删的是非必填字段、或同时引用旧基准，也不例外，不以事后补丁救活，须重新事前冻结新清单再判。
- 未事前冻结 / 覆盖不全 / 引用旧基准：`enabled=False`（未作废标记 `voided=False`），同样 fail-closed。
- 本项只判据，不下单、不动真钱；非回测，无策略过线含义。

## 合成用例结果（复制 output.txt）

```text
2306 coverage-manifest change criterion SYNTHETIC
required_fields=['close', 'code', 'date', 'delisted_flag', 'isST']
PASS valid_frozen_no_change_full_no_old enabled=True voided=False reason=frozen_no_change_full_coverage_no_old_baseline
PASS add_field_after_freeze_void enabled=False voided=True reason=change_after_freeze_void added=['turnover'] deleted=[]
PASS delete_field_after_freeze_void enabled=False voided=True reason=change_after_freeze_void added=[] deleted=['amount']
PASS delete_required_after_freeze_void enabled=False voided=True reason=change_after_freeze_void added=[] deleted=['isST']
PASS add_to_complete_coverage_still_void enabled=False voided=True reason=change_after_freeze_void added=['delisted_flag'] deleted=[]
PASS swap_same_size_after_freeze_void enabled=False voided=True reason=change_after_freeze_void added=['turnover'] deleted=['amount']
PASS not_frozen_before_use_fail_closed enabled=False voided=False reason=not_frozen_before_use
PASS incomplete_coverage_fail_closed enabled=False voided=False reason=incomplete_coverage missing=['isST']
PASS references_old_baseline_fail_closed enabled=False voided=False reason=references_old_baseline
PASS add_and_old_baseline_still_void enabled=False voided=True reason=change_after_freeze_void added=['turnover'] deleted=[]
CHECKS 10/10 PASS
FORMAL_PASS_CANDIDATES 0
```

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0707/2306_任务 && python3 run.py | tee output.txt
```
