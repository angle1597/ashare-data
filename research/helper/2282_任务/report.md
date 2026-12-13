# 2282 2277新证据独立性复核人判据：复核人=淘汰判定人冲突处置

| P2固定表 | 值 |
|---|---|
| 样本数 | 合成用例12个（标注合成，非真实数据）；trials=1（单一判据零扫描）；checks=12 passed=12 failed=0 |
| 区间 | N/A（非回测，判据项；时戳为合成整数100/200等） |
| 宇宙/ST/退市 | N/A（非回测，不涉及股票宇宙） |
| 入场离场 | N/A（只判据不下单，orders=0；重新入队仅回待判队列，不等于过线/买入） |
| 成本0.25/0.5/1% | N/A（非回测） |
| 终值中位p10p90 | N/A（非回测，不编数） |
| 最大回撤 | N/A（非回测） |
| 两段2021-23/2024-26 | N/A（非回测） |
| 逐年 | N/A（非回测） |
| 按周t | N/A（非回测） |
| 对照组差值t | N/A（非回测；对照为合成期望状态） |
| 滚动样本外 | N/A（非回测；292分半门槛不适用，本项不判定策略过线） |
| 结论一句 | 复核人须≠淘汰判定人且≠证据提交人，冲突/身份未核实一律入队作废维持fail-closed，新证据+新时戳+独立复核三齐才可重新入队；合成12 checks全过，正式过线0。 |

可复跑命令：`cd ~/workspace/2282_task && python3 run.py > output.txt 2>&1`（纯合成用例，不联网、不读真实数据、不下单）

## 判据（处置顺序）

1. **身份未核实先作废**：淘汰判定人/证据提交人/复核人任一为空，或身份未验证标记 → `VOID_FAIL_CLOSED`（入队作废，维持淘汰/不入队，不因该次复核放行）。
2. **独立性冲突作废**：复核人=淘汰判定人，或复核人=证据提交人（身份归一化后比较：去首尾空白、大小写不敏感，防别名绕过）→ `VOID_FAIL_CLOSED`，维持 fail-closed；冲突复核的结论不采信，须换独立复核人重走。
3. **三齐才可重新入队**：新证据（证据ID不在淘汰时证据集内）+ 新时戳（严格晚于淘汰时戳，相等不算新）+ 独立复核通过（复核人独立、身份已核实、复核结论通过）。缺任一 → `NO_REQUEUE` 并写明缺项；三齐 → `REQUEUE_ALLOWED`，仅回待判队列，后续仍须走完整判定（含292分半门槛），本判据不产生过线结论。

## 合成用例结果（数字原样源于output.txt）

| # | 用例（合成） | 状态 | 原因 |
|---|---|---|---|
| 01 | reviewer_equals_judge | VOID_FAIL_CLOSED | reviewer_equals_judge |
| 02 | reviewer_equals_submitter | VOID_FAIL_CLOSED | reviewer_equals_submitter |
| 03 | reviewer_alias_of_judge_case_space | VOID_FAIL_CLOSED | reviewer_equals_judge |
| 04 | identity_unverified_flag | VOID_FAIL_CLOSED | identity_unverified |
| 05 | reviewer_identity_missing | VOID_FAIL_CLOSED | identity_unverified |
| 06 | judge_identity_missing | VOID_FAIL_CLOSED | identity_unverified |
| 07 | no_new_evidence_same_id | NO_REQUEUE | missing:new_evidence |
| 08 | no_new_evidence_none | NO_REQUEUE | missing:new_evidence |
| 09 | ts_not_new_equal | NO_REQUEUE | missing:new_ts |
| 10 | ts_not_new_earlier | NO_REQUEUE | missing:new_ts |
| 11 | review_not_pass | NO_REQUEUE | missing:independent_review_pass |
| 12 | all_three_independent | REQUEUE_ALLOWED | new_evidence+new_ts+independent_review |

汇总（output.txt原样）：`SUM2282 checks=12 passed=12 failed=0 void_fail_closed=6 no_requeue=5 requeue_allowed=1 formal_pass=0 orders=0`；不变式 `INVARIANT2282 conflict_or_unverified_never_requeues=1`。

## 局限

- 合成用例只验证判据逻辑，不验证真实身份系统：真实部署中身份核实来源（账号/签名/名单）未核实，别名归一化仅去空白+大小写，同人多账号等情形须靠身份系统保证，本判据不解决。
- 「新证据」只判ID不同，不判内容实质新旧；内容是否真新由独立复核人判定，复核通过标记为输入而非本判据生成。
- 本项只判据、不下单、不判定策略，正式过线0；不改HELPER_TODO（由父级汇总标记）。
