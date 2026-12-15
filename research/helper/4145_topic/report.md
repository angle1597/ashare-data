# 4145 isST快照台账续追加并核连续计数（无新快照、台账零变化、连续0/20）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 快照3191行/3191只（4138既有，本轮新抓0）；台账rows_total=7、appended=0；无交易笔数/独立周数，trials=0 | 2026-12-15单日续核 | 主板3191只；名称含大写「ST」name_has_ST=139、否则3052（名称口径，非baostock isST认定）；calendar=unverified、baostock_compare=pending，等价性未核实未启用；非PIT不回填 | N/A（无入场/离场，不进槽不下单） | N/A | N/A | N/A | N/A | N/A | N/A | N/A（无收益对照） | N/A（信号未启用） | 无新快照不重复爬取，台账状态未核实/零变化（7行全pending、连续0/20、配额0/3、未解锁），formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4145_topic && python3 run.py > output.txt`（只读本地4138快照/台账，network_requests=0；数字从output.txt复制）

- 漏斗：`FUNNEL local_snapshot_candidates=8 latest=4138_task/snapshot_2026-12-15_4138.csv new_snapshot_after_4138=0`（`*_task`范围）；无新快照则不追加同日证据行，避免与4138重复计数。
- 快照复核：`SNAPSHOT_4138 rows=3191 covered=3191/3191 coverage=1.0000 name_has_ST1=139 name_has_ST0=3052 duplicate_symbol=0 internal_recompute_mismatch=0 sha256=ff59354cf7ef4d05e0f1daa5c75594f470b07f50d916e6cdd4ec27114b22160f`。
- 台账：`LEDGER rows_total=7 dates=['2026-12-15'] verdicts={'pending_no_increment_no_unlock_no_clear': 7}`；`calendar=['unverified'] baostock_compare=['pending'] name_has_ST=['139'] consecutive_after=['0'] quota_total=['0'] unlocked=['0']`。
- 连续计数重算：`CONSECUTIVE_RECOUNT pass_verified_days=0 consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0`；同日7行只记evidence不重复计数，pending不增不清。
- 追加决定：`APPEND_DECISION appended_4145_rows=0 ledger_rows_before=7 ledger_rows_after=7 zero_change=1 status=台账状态未核实_零变化`；`SUMMARY covered=3191/3191 name_has_ST1=139 ledger_rows_total=7 appended=0 consecutive=0/20 quota_total=0/3 unlocked=0 network_requests=0 triggered_403_429=0 formal_pass=0`。
- 边界：当日截面非PIT、不回填历史；名称含ST与baostock isST等价性未核实，不得作正式isST源/解除fail-closed/启用信号；只写本地、不推仓库、不下单。

formal_pass=0
