# 1497 12-14三账裁定建议待批清单干跑

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成记录30（合法批复记录6+取证顺序演练8+变异16），待批4项 | 不适用（离线合成干跑，无行情区间） | 不适用（pick/paper/audit三账批复清单，非股票宇宙，ST/退市不适用） | 不适用（无入场离场，pick_n=0） | 不适用（无交易，orders=0） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 现行1492裁定为对照：合法记录6/6通过、变异16/16检出、取证缺失/乱序6场景结论保持未核实（差值t不适用） | 不适用（无样本外，12-14实日志未核实） | 四项批复字段与两待证取证顺序演练通过，批复未生效、规则未改、无过线 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-1017-1213/out/1497_task/run.py`（自包含离线合成，输出即 output.txt；real_fetch=0）

## 来源与口径

- 输入：1492 三件（report.md / run.py / output.txt）。1492 裁定原样继承：B01 预留seq、B03 重试落账同idem 建议不采纳；B02 轮转段、B04 哨兵seq0 待 12-14 实日志证据，未核实，`rules_adopted=0 real_fetch=0`。
- 只干跑不实抓：本轮未抓 12-14 实日志，真实写入端语义全部**未核实**；合成批复记录（含两份 adopt_conditional 演练记录）只验字段形状，`approvals_applied=0`，不生效、不改规则。
- 试验计数：`trials=30`（合法记录6+取证演练8+变异16），新参数0，无参数搜索、无选股、无下单。

## 四项批复字段清单（必填校验）

公共必填：`item_id,semantic,recommendation,decision,rationale`，且 semantic/recommendation 须与 1492 裁定一致，decision 须与 recommendation 相容（不采纳项只能 reject；待证项只能 pending_evidence 或 adopt_conditional）。

| 项 | 1492裁定 | decision | 额外必填字段 | 禁带/专属校验 |
|---|---|---|---|---|
| B01 预留seq | 不采纳 | reject | approver,decided_at,alternative,reopen_condition | 不得带 rule_change/effective_from；alternative 须为 `late_append_new_seq_ref_old(L01)` |
| B03 重试落账同idem | 不采纳 | reject | approver,decided_at,alternative,reopen_condition | 不得带 rule_change/effective_from；alternative 须为 `new_attempt_idem_ref_original(L11-style)` |
| B02 轮转段seq101起 | 待实日志 | pending_evidence（现状）/ adopt_conditional（取证后） | pending：evidence_checklist,missing_evidence_conclusion；adopt：approver,decided_at,evidence_ref,effective_scope,effective_from,rule_change,rollback_condition,evidence_completed_at | pending 不得带 rule_change 且结论须为 unverified_keep_current_rules；adopt 须另有 manifest_anchor_ref，evidence_completed_at < decided_at ≤ effective_from，effective_scope 限单账（audit_only/pick_only/paper_only） |
| B04 哨兵seq0 | 待实日志 | pending_evidence（现状）/ adopt_conditional（取证后） | 同 B02 | 同 B02；adopt 专属字段为 sentinel_shape_ref（严格单 seq0、payload=GENESIS、ref=None、prev=GENESIS、位于 seq1 前） |

## 两待证项实日志取证顺序演练

顺序不可乱：任一步缺失/失败/乱序即停，结论保持 `unverified_keep_current_rules`（未核实、现规则不动）；六步全过也只是「可进入批复决策」，不等于已采纳。

- B02：1_manifest（先取段清单，判据：清单存在且指明上段与本段）→ 2_anchor（上段尾hash vs 本段头prev_hash 相等）→ 3_head_seq（头seq=上段尾seq+1）→ 4_continuity（段内seq连续无缺无重、物理序有序）→ 5_hash_chain（自锚点起链不断）→ 6_refs（跨账ref不悬空不前指）。
- B04：1_sentinel_count（seq0恰一个）→ 2_sentinel_shape（payload=GENESIS、ref=None、prev=GENESIS）→ 3_position（紧位于seq1之前）→ 4_chain_link（seq1.prev_hash=哨兵hash）→ 5_body（除seq0外自1起连续）→ 6_no_other_seq0（其他账无不明seq0）。

演练结果（数字原样复制 output.txt）：`evidence_scenarios=8 evidence_complete=2 evidence_unverified=6`；全过2（B02/B04 合成全步通过），清单缺失、锚点不符、哨兵形态缺失、中途未完各1，乱序取证2（`out_of_order:4_continuity_expected_2_anchor`、`out_of_order:5_body_expected_2_sentinel_shape`），后6场景结论均为未核实保持现规则。

## 两不采纳项关闭条件

- B01：reject 记录字段齐全、合法替代 L01 已告知写入端、现规则 `seq_out_of_order` 保持、重开仅凭预留协议凭证（预留时刻凭证）。
- B03：reject 记录字段齐全、合法替代「新attempt idem+ref原条目」已告知写入端、现规则 `duplicate_append_idem` 保持、重开仅凭写入端确以同idem落账重试且能排除重复执行的证据。
- 本轮 `closed_in_this_run=0`：无真实批复生效，两项只是关闭条件演练，未实际关闭。

## 变异校验（数字原样复制 output.txt）

- 合法记录：`valid_records=6 valid_ok=6`（reject2+pending2+adopt_conditional演练2，逐条 violations=-、applied=0）。
- 变异16/16检出：缺 approver/decided_at、reject/pending 夹带 rule_change、alternative 写错、pending 缺清单或结论非未核实、adopt 缺 evidence_ref/manifest_anchor_ref/sentinel_shape_ref/rollback_condition、未取证先批（decided_before_evidence_completed）、生效早于批复、生效范围扩到全账、不采纳项改标 adopt、semantic 串项。
- 汇总：`SUMMARY1497 items=4 reject=2 pending=2 valid_records=6 valid_ok=6 evidence_scenarios=8 evidence_complete=2 evidence_unverified=6 mutants=16 mutants_detected=16 trials=30 new_params=0 rules_adopted=0 approvals_applied=0 real_fetch=0 pick_n=0 orders=0`

## 结论

待批清单干跑通过：四项批复字段定义与必填校验齐备，两待证项取证顺序（各6步、先取什么、判据、缺失保持未核实）演练成立，两不采纳项关闭条件明确，变异16/16检出。12-14 实日志未核实、批复未生效、规则未改。无过线候选。
