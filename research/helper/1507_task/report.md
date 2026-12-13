# 1507 12-14三账pending漏检补丁干跑

| 项 | 值 |
|---|---|
| 样本数 | 合法基线16例 + 未批先改15例（含1502四漏检）+ 逐字段隔离20例（10字段×B02/B04）+ 空/删字段40例 + 回归（缺字段120例、时序8例）；合成记录，非行情样本 |
| 区间 | 不适用（合成干跑，无行情区间）；记录内合成时间2026-12-14/15，未核实真实日志 |
| 宇宙/ST口径 | 不适用（无股票宇宙）；条目B01/B02/B03/B04沿用1502 |
| 入场/离场 | 不适用（无交易、无选股，pick_n=0、orders=0） |
| 成本（0.5%/0.7%/1%三列） | 不适用 / 不适用 / 不适用（无交易） |
| 终值中位/p10/p90 | 不适用 / 不适用 / 不适用 |
| 最大回撤 | 不适用 |
| 两段（2021-23 / 2024-26） | 不适用 / 不适用 |
| 逐年 | 不适用 |
| 按周t | 不适用 |
| 对照组及差值t | 对照=1502原validate（未打补丁）：未批先改检出11/15、基线误报0/16；补丁版检出15/15、误报0/16；差值+4例检出、误报差0；t不适用（确定性规则干跑，非抽样收益） |
| 滚动样本外 | 不适用（无参数拟合，new_params=0；逐字段隔离20例为补丁定义外的组合外推检查） |
| 结论一句 | pending补丁变体（10个禁带字段）干跑全过：四漏检4/4检出、16合法基线误报0、未批先改11→15/15，只干跑未实施、无过线候选。 |

可复跑命令：`python3 run.py`（同目录，输出应与 output.txt 一致）

## 做法与口径对应

- 依据：PAT API 拉 `research/helper/1502_task/run.py`（sha `39997449d50a242d8d7e7ed9c8be1922ed542e38`）；`ITEMS/COMMON_REQUIRED/DECISION_REQUIRED/ALLOWED_DECISIONS/validate/valid_records/baseline_cases/timing_cases/unapproved_cases` 原样继承，原 `validate` 不改。
- 补丁变体只在本目录 `run.py` 的 `validate_patched` 干跑，不改仓库已有文件、不实施：`decision=="pending_evidence"` 的记录不得携带非空的 10 个字段——`effective_from`（U03/U04漏检）、`approver`、`decided_at`（U11漏检）、`evidence_ref`、`effective_scope`、`rollback_condition`、`evidence_completed_at`、`sentinel_shape_ref`（U12漏检）、`manifest_anchor_ref`（B02 adopt专属）、`rule_change`（1502 pending分支已查，补丁中保留求完整）。违规码 `pending_must_not_carry_<field>`。
- pending口径：1502 `DECISION_REQUIRED` 中 pending 决策只有 `pending_evidence`；字面 `decision="pending"`/空/删键（U06/U07/U08）原validate已报 `unknown_decision`，不在补丁作用域。`adopt_conditional` 预演记录（decision非pending，合法携带全部adopt字段）与 `reject` 记录不受补丁影响。
- 非空判定用真值（`rec.get(f)`），与1502原validate必填/禁带判定一致：空串/删键视为未携带（合法），非空字符串视为携带。非字符串类型（如数字0、None、列表）的真实日志形态未核实，未实抓。

## 结果（数字原样复制自 output.txt）

```
SUMMARY1507 baseline=16 baseline_fp_orig=0 baseline_fp_patched=0 unapproved_cases=15 unapproved_detected_orig=11 unapproved_detected_patched=15 leak4_cases=4 leak4_detected_patched=4 isolation_trials=20 isolation_detected_patched=20 empty_absent_trials=40 empty_absent_fp_patched=0 missing_trials=120 missing_detected_patched=120 timing_cases=8 timing_detected_patched=8 forbidden_fields=10 new_params=0 real_fetch=0 approvals_applied=0 rules_adopted=0 pick_n=0 orders=0
```

四漏检补丁后违规码（原样复制自 output.txt）：

```
UNAPPROVED1507 U03_B02_pending_carries_effective_from_only orig_detected=0 patched_detected=1 is_1502_leak=1 patched_violations=pending_must_not_carry_effective_from
UNAPPROVED1507 U04_B04_pending_carries_effective_from_only orig_detected=0 patched_detected=1 is_1502_leak=1 patched_violations=pending_must_not_carry_effective_from
UNAPPROVED1507 U11_B02_pending_prefilled_approver_decided_at orig_detected=0 patched_detected=1 is_1502_leak=1 patched_violations=pending_must_not_carry_approver,pending_must_not_carry_decided_at
UNAPPROVED1507 U12_B04_pending_prefilled_adopt_fields_no_rule_no_effective orig_detected=0 patched_detected=1 is_1502_leak=1 patched_violations=pending_must_not_carry_effective_scope,pending_must_not_carry_evidence_completed_at,pending_must_not_carry_evidence_ref,pending_must_not_carry_rollback_condition,pending_must_not_carry_sentinel_shape_ref
```

- 合法基线16例（6条合法记录+6例键序反转+4例时间边界，含B02/B04 adopt_conditional预演）补丁误报0，与原版同为0。
- 逐字段隔离：10字段逐一单独塞入B02/B04 pending记录，20/20检出，证明每个禁带字段独立生效（U12的打包检出不是靠单个字段蒙混）。
- 空/删：10字段×B02/B04×（空串/删键）40例误报0，合法pending记录预留空字段不误伤。
- 回归：缺字段120/120、时序8/8，补丁未破坏1502原有检出。
- 边界未核实：真实12-14三账日志未实抓（real_fetch=0），字段真实形态/有无额外adopt类字段未核实；补丁是否实施、实施位置由后续项决定，本项 approvals_applied=0、rules_adopted=0。

无过线候选（规则校验干跑，非选股策略）。
