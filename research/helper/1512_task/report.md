# 1512 12-14三账pending补丁实施前置清单干跑

| 项 | 值 |
|---|---|
| 样本数 | 合成清单干跑：10字段条目 + 实施10步 + 回滚10步 + 误报监控计数器40个（10字段×4）+ 作用域合成例80例（每字段命中2+空/删4+非pending携带2）+ 完整性负例30例；非行情样本 |
| 区间 | 不适用（合成干跑，无行情区间）；12-14真实日志未核实，未实抓 |
| 宇宙/ST口径 | 不适用（无股票宇宙）；条目B02/B04沿用1507 |
| 入场/离场 | 不适用（无交易、无选股，pick_n=0、orders=0） |
| 成本（0.5%/0.7%/1%三列） | 不适用 / 不适用 / 不适用（无交易） |
| 终值中位/p10/p90 | 不适用 / 不适用 / 不适用 |
| 最大回撤 | 不适用 |
| 两段（2021-23 / 2024-26） | 不适用 / 不适用 |
| 逐年 | 不适用 |
| 按周t | 不适用 |
| 对照组及差值t | 对照=实施前状态（原validate，仅rule_change隔离2/20检出，沿用1507 ISOLATION行）：干跑实施后隔离检出20/20、误报0；全回滚后回到2/20；差值+18例检出、误报差0；t不适用（确定性清单干跑，非抽样收益） |
| 滚动样本外 | 不适用（无参数拟合，new_params=0；负例30例为清单完整性外推检查） |
| 结论一句 | 1507补丁10字段实施前置清单干跑全过：实施10/10步、回滚10/10步、监控计数器40/40齐全且误报0、完整性负例30/30被拦，只干跑未实施、无过线候选。 |

可复跑命令：`python3 run.py`（同目录，输出应与 output.txt 一致）

## 做法与口径对应

- 依据：PAT API 拉 `research/helper/1507_task/report.md`（sha `ef93b63f173fd2eb5e6fc67076733f275f023b58`）与 `research/helper/1507_task/output.txt`（sha `ee427e032c61ba749ae7cbe70fc8733d0ec41366`）；10字段以1507 `CHECK1507` 行为准原样继承：`effective_from`、`approver`、`decided_at`、`evidence_ref`、`effective_scope`、`rule_change`、`rollback_condition`、`evidence_completed_at`、`manifest_anchor_ref`、`sentinel_shape_ref`，未新增、未改名。字段角色（U03/U04、U11、U12打包、B02 adopt专属、rule_change原已查）沿用1507 report。
- 实施顺序（干跑演练，非已实施）：第1步 `effective_from`（U03/U04直接漏检）→第2-3步 `approver`/`decided_at`（U11）→第4-8步 `evidence_ref`/`evidence_completed_at`/`effective_scope`/`rollback_condition`/`sentinel_shape_ref`（U12打包）→第9步 `manifest_anchor_ref`→第10步 `rule_change`（原validate已查，补丁条目只作保留核对，不新增检出）。每步动作=把该字段加入pending禁带元组，验证=B02/B04 pending单独携带该字段2/2检出且空/删误报0、非pending携带误报0。
- 前置门（沿用1507数字，未重测）：实施前须快照原validate、记录基线误报、确认作用域仅 `decision=="pending_evidence"`、确认回滚责任人；中止条件=任一误报>0、隔离检出低于该步预期、监控计数器缺失。1507门值：baseline=16、baseline_fp_patched=0、unapproved_detected_patched=15/15、leak4_detected_patched=4、isolation_detected_patched=20、empty_absent_fp_patched=0。
- 回滚（干跑演练）：按实施逆序逐字段移出禁带元组；除 `rule_change` 外每移出1字段重开该字段隔离2例（原validate不查），`rule_change` 移出不重开（原validate仍查，reopened_cases=0）；全回滚后隔离检出回到2/20，与实施前一致。
- 误报监控字段：每字段4个计数器，名称由字段名机械派生、仅为干跑提议、非既有字段——`hits_pending_must_not_carry_<field>`、`fp_pending_empty_or_absent_<field>`、`fp_nonpending_carries_<field>`、`alert_fp_gt0_<field>`；告警条件为任一误报计数>0（沿用1507误报0口径，new_params=0）。
- 完整性负例：逐字段在副本上分别删实施动作、删回滚动作、删1个监控计数器，共30例，完整性检查须全部拦下。
- 边界未核实：真实12-14三账日志未实抓（real_fetch=0），字段真实形态、实施位置与时机未核实；本项 implemented=0、production_touched=0，不改任何生产文件。

## 结果（数字原样复制自 output.txt）

```
SUMMARY1512 fields=10 impl_steps=10 impl_ok=10 rollback_steps=10 rollback_ok=10 monitoring_counters=40 monitoring_unique=40 scope_cases=80 hits=20 fp_empty_absent=0 fp_nonpending=0 alerts=0 isolation_start=2 isolation_full=20 isolation_after_full_rollback=2 omission_trials=30 omission_detected=30 new_params=0 real_fetch=0 implemented=0 production_touched=0 approvals_applied=0 rules_adopted=0 pick_n=0 orders=0
```

关键步（原样复制自 output.txt）：

```
IMPL1512 step=0 active=0 isolation_detected=2/20 note=original_covers_rule_change_only
IMPL1512 step=9 add=manifest_anchor_ref active=9 isolation_detected=20/20 field_hits=2/2 fp_empty_absent=0/4 fp_nonpending=0/2 step_ok=1
IMPL1512 step=10 add=rule_change active=10 isolation_detected=20/20 field_hits=2/2 fp_empty_absent=0/4 fp_nonpending=0/2 step_ok=1
ROLLBACK1512 remove=rule_change active=9 isolation_detected=20/20 reopened_cases=0 note=original_still_covers step_ok=1
ROLLBACK1512 remove=effective_from active=0 isolation_detected=2/20 reopened_cases=2 note=leak_reopens_until_reapplied step_ok=1
NEG1512 omission_trials=30 omission_detected=30 kinds=impl_action,rollback_action,monitoring_counter
```

- 实施：第9步后隔离检出已达20/20（原validate本就覆盖 `rule_change` 的2例），第10步为保留核对、不新增检出，清单不得把这2例记为补丁新增收益。
- 回滚：10/10步检出数与预期一致；中途回滚任一非 `rule_change` 字段即重开其2例漏检，实施时须整批生效、不可长期停在中间态（干跑结论，未实施）。
- 监控：40个计数器名称唯一；合成作用域80例中命中20、空/删误报0、非pending误报0、告警0。
- 负例：30/30缺项被完整性检查拦下，清单缺实施/回滚/监控任一类都会暴露，不会静默通过。

无过线候选（实施前置清单干跑，非选股策略）。
