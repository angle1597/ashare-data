# 1502 12-14三账待批清单字段缺失检出边界干跑

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成记录159（合法基线16+必填字段逐一缺失120+时序错序8+未批先改15），待批4项 | 不适用（离线合成干跑，无行情区间） | 不适用（pick/paper/audit三账批复清单，非股票宇宙，ST/退市不适用） | 不适用（无入场离场，pick_n=0） | 不适用（无交易，orders=0） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 1497 validate原样复用为对照：基线误报0/16、缺失检出120/120、错序8/8、未批先改11/15漏检4（差值t不适用） | 不适用（无样本外，12-14实日志未核实） | 缺失与错序全检出、零误报，但pending单带effective_from等4例漏检，批复未生效、无过线 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-1027-1213/out/1502_task/run.py`（自包含离线合成，输出即 output.txt；real_fetch=0）

## 来源与口径

- 输入：1497 三件（report.md / run.py / output.txt）。`ITEMS`、公共/分decision必填字段、`validate`、合法记录构造**原样继承、逻辑未改**——本轮只测检出边界，漏检只报告不打补丁，`rules_adopted=0 approvals_applied=0 real_fetch=0`。
- 只干跑不实抓：未抓 12-14 实日志，真实批复状态**未核实**；adopt_conditional 记录仍只是演练形状，不生效、不改规则。
- 试验计数：`trials=159`（基线16+缺失120+错序8+未批先改15），新参数0，无参数搜索、无选股、无下单。

## 逐类结果（数字原样复制 output.txt）

### 1. 合法基线误报：0/16

`baseline=16 baseline_false_positives=0`。构成：1497 合法记录6（reject2+pending2+adopt_conditional演练2）+ 字典键序整体逆序6（字段书写顺序不影响校验，逐条 violations=-）+ 边界合法时序4（B02/B04 各：effective_from 恰等于 decided_at 放行、evidence_completed_at 恰早于 decided_at 1秒放行）。即时序判据为严格 `evidence_completed_at < decided_at ≤ effective_from`，等号只在后一端合法。

### 2. 每必填字段逐一缺失：120/120 检出

`missing_field_slots=60 missing_trials=120 missing_detected=120`。60 个字段位 = 6 份合法记录 ×（公共必填5 + 各 decision 额外必填 + adopt 专属 manifest_anchor_ref/sentinel_shape_ref）：reject 每份9、pending 每份7、adopt 每份14。每位测两种缺失形态——空字符串与键删除——结果逐位一致，全部检出。代表性代码：item_id 缺失报 `unknown_item`（不报 missing_item_id，提前返回）；decision 缺失报 `missing_decision,unknown_decision`；semantic/recommendation/alternative/missing_evidence_conclusion 缺失均双报 missing_* 加一致性代码；其余报单个 `missing_<field>`。

### 3. 时序错序：8/8 检出

`timing_cases=8 timing_detected=8`。覆盖：decided_at 早于 evidence_completed_at 1秒/30分钟、两者相等、effective_from 早于 decided_at 1秒/等于 evidence 时刻/早于两者、decided 与 effective 两值互换、evidence_completed_at 晚于 effective_from。检出代码只有两个：`decided_before_evidence_completed` 与 `effective_before_decision`，与基线边界（等号位置）互为镜像、无灰区。

### 4. 未批先改：11/15 检出，漏检4

`unapproved_cases=15 unapproved_detected=11 unapproved_leaked=4`。

检出11：pending 带 rule_change（B02/B04 及带双字段、结论改 assume_adopt 叠加）、decision 写字面 `pending`/空/键删除却带 rule_change 或 effective_from（`unknown_decision`，decision 缺失另加 `missing_decision`）、reject 带 rule_change 或单带 effective_from、不采纳项改标 adopt_conditional 或 pending_evidence（`decision_inconsistent_with_recommendation`）。

漏检4（output.txt 标 `LEAK_no_violation`，原样复制）：

- `U03_B02_pending_carries_effective_from_only`、`U04_B04_pending_carries_effective_from_only`：pending 记录只带 effective_from、不带 rule_change 时放行——1497 validate 对 pending 只禁 rule_change，未禁 effective_from（reject 则两者都禁，U10 已检出）。这是最实的一处边界缺口：生效时刻可先于批复写进待批记录而不报警。
- `U11_B02_pending_prefilled_approver_decided_at`：pending 预填 approver+decided_at 放行，校验不禁待批记录带批复人/批复时刻。
- `U12_B04_pending_prefilled_adopt_fields_no_rule_no_effective`：pending 预填 evidence_ref/effective_scope/rollback_condition/evidence_completed_at/sentinel_shape_ref（不带 rule_change/effective_from）放行。

建议补丁（本轮未实施，待批）：pending 分支与 reject 对齐，禁带 effective_from；并禁带 approver/decided_at 及 adopt 专属字段，或至少对「pending 带任一 adopt 字段」报警。补丁本身属规则变更，须走批复，不在本干跑内生效。

## 汇总（原样复制 output.txt）

`SUMMARY1502 baseline=16 baseline_false_positives=0 missing_field_slots=60 missing_trials=120 missing_detected=120 timing_cases=8 timing_detected=8 unapproved_cases=15 unapproved_detected=11 unapproved_leaked=4 leaks=U03_B02_pending_carries_effective_from_only,U04_B04_pending_carries_effective_from_only,U11_B02_pending_prefilled_approver_decided_at,U12_B04_pending_prefilled_adopt_fields_no_rule_no_effective trials=159 new_params=0 rules_adopted=0 approvals_applied=0 real_fetch=0 pick_n=0 orders=0`

## 结论

检出边界摸清：必填字段缺失（空值/删键两形态）与时序错序全检出、合法基线零误报；未批先改的唯一实质缺口在 pending 分支——单带 effective_from、预填 approver/decided_at 或 adopt 字段共4例漏检，补丁建议已列但未实施。12-14 实日志未核实、批复未生效、规则未改。无过线候选。
