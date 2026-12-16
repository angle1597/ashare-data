# 5633 守卫接入 09:32 追加流程实证：5628 append_with_guard() 接到 5611 账本追加路径，副本顺序干跑，源账本不动

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 账本守卫接入实证项，不新增回测样本。顺序干跑 steps=6，passed=6/6（accept=1、reject=5，异常 4 类：09:32 前提前写/重复/回填/未来日）；源账本 `~/workspace/5611_task/paper_ledger.csv` 数据行 7（候选行 1＋缺口 HOLD 行 6，沿 5611/5628），纸面 0/30 HOLD 未变 |
| 区间 | 账本日期 2026-12-08..2026-12-16（max_date=2026-12-16）；干跑模拟当日 2026-12-17 09:32（Asia/Shanghai），另含 09:31 提前写一步，非真实提前写入源账本 |
| 宇宙与 ST/退市口径 | 沿 5611/5628：主板、PIT isST、含退市；2026-12-09 起 isST/amount 缺口本项未复核 data-3y、状态未核实，故当日行按 HOLD_isST_amount缺口、代码/名称/入场价留空、计入纸面计数 0 |
| 入场与离场时点 | 沿 5611/62：信号日次日收盘买、持 10 日。本项不产生入场/离场，只验接入后的追加路径：5611 原路径以键（日期,代码,状态）判重后直接 writerow，接入后每日追加只经 `daily_append()->append_with_guard()`，REJECT 不写一字节 |
| 成本 0.25%/0.5%/1% | n/a（账本守卫接入实证，不跑回测、不产生收益数字） |
| 终值中位 p10 p90 | n/a（同上；纸面计数 0/30，无可计终值） |
| 最大回撤 | n/a（同上） |
| 两段 2021–23/2024–26 | n/a（账本仅 2026-12-08..16，无两段样本） |
| 逐年 | n/a（账本仅 2026 年 7 行） |
| 按周等权 t | n/a（无收益序列） |
| 对照组及差值 t | n/a（无对照组收益序列；仅有旧键逻辑对照：缺口日填码行 old_5611_key would_append=True，守卫 REJECT） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 HOLD 0/30） |
| 结论一句 | 5628 的 append_with_guard() 已接入 5611 追加路径并副本顺序干跑 6/6：09:32 当日 HOLD 行 ACCEPT（7->8、旧字节精确前缀），09:31 提前写/重复当日/回填缺口日填码/未来日/过去日均 REJECT 且副本字节不变，源账本 sha256 干跑前后不变，formal_pass=0 不报过线 |

可复跑命令：`cd ~/workspace/5633_task && python3 run.py > output.txt`（exit=0，复跑 output 逐字一致已验；源账本路径默认 `~/workspace/5611_task/paper_ledger.csv`，可用 `--ledger/--today` 覆盖；全部步骤只在临时副本上干跑）。

formal_pass=0（账本守卫接入实证，不涉及过线候选，不跑五线/分半）。

## 接入方式与顺序干跑明细（数字原样出自 output.txt）

接入点：`run.py` 中 `daily_append(copy_path, new_row, at_time)` 为 5611 每日 09:32 追加的守卫版入口，内部只调 5628 原样 `append_with_guard()`（guard 只判日期与时点、不看代码/状态）；5611 旧键（日期,代码,状态）只保留作对照 `old_5611_key_would_append()`，不再单独把关——实测缺口日 2026-12-09 填码 sz001234 行旧键 would_append=True（拦不住），守卫 REJECT。

0. **09:32 前提前写**（新鲜副本）：new_date=2026-12-17、sim_time=09:31 → verdict=REJECT（today_before_0932_not_due），appended=0，副本 7->7、copy_sha_unchanged=True、step_ok=True。
1. **09:32 追加当日 HOLD 行**（主副本）：new_date=2026-12-17、sim_time=09:32、状态 HOLD_isST_amount缺口、代码留空 → verdict=ACCEPT（append_today_at_or_after_0932），appended=1，副本 7->8、prefix_ok=True、step_ok=True。
2. **重复当日重放**：new_date=2026-12-17 同行再追加 → verdict=REJECT（date_already_in_ledger_no_backfill_no_rewrite），appended=0，副本 8->8、copy_sha_unchanged=True、step_ok=True。
3. **回填缺口日填码**：new_date=2026-12-09、代码 sz001234、入场价 19.96 → verdict=REJECT（date_already_in_ledger_no_backfill_no_rewrite），appended=0，副本 8->8、copy_sha_unchanged=True、step_ok=True。
4. **提前写未来日**：new_date=2026-12-18 → verdict=REJECT（future_date_early_write_forbidden），appended=0，副本 8->8、copy_sha_unchanged=True、step_ok=True。
5. **回填过去日**：new_date=2026-12-07 → verdict=REJECT（past_date_backfill_forbidden），appended=0，副本 8->8、copy_sha_unchanged=True、step_ok=True。

- **主副本终态**：final_data_rows=8，末行日期 2026-12-17、状态 HOLD_isST_amount缺口、代码留空、计入纸面计数 0。
- **汇总**：SUMMARY steps=6 passed=6/6 accept=1 reject=5 anomaly_kinds=4(before_0932,duplicate,backfill,future)。
- **源账本未动**：SOURCE_LEDGER_UNTOUCHED equal=True，sha_before=sha_after=`119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c`（bytes=1201、data_rows=7，matches_5611_5628=True）；本项只交付本地三文件，未推仓库、未改 HELPER_TODO、未动真钱/未下单。

## 09:32 实跑检查清单

1. 核源账本 sha256 与 max_date < 当日（当日已在账本则停，不重复追加）。
2. 核时钟 ≥09:32（Asia/Shanghai）；未到点不写，等到点再跑。
3. 核 isST/amount 缺口状态：未核实/未解则当日行写 HOLD_isST_amount缺口，代码/名称/入场价留空，计入纸面计数 0；缺口已解的证据须先落文件再改行内容，不凭口头。
4. 只经 `daily_append()->append_with_guard()` 追加当日一行，禁止绕过守卫直接 writerow、禁止用 5611 旧键单独把关。
5. ACCEPT 后核：数据行数恰 +1、旧字节为精确前缀、新行日期=当日/状态/计入计数与预期一致。
6. REJECT 时：不写、不重试改日期/改代码绕过、不回填，记录 reason 并停当日追加。
7. 核源账本 sha 变化仅因当日一行，纸面计数仍 0/30（缺口未解时）。
8. 留 output 日志（判定/reason/行数/sha 前后）后再推仓库；本项干跑未推。

## 判读

5628 证明守卫本身判得对，本项证明它接进 5611 追加路径后顺序语义也对：同一主副本上先 ACCEPT 当日行、随后四类异常行全部 REJECT 且字节零改动，09:31 提前写亦被拒。09:32 实跑按上清单执行即可，唯一未核实项是 isST/amount 缺口是否已解（本项未复核 data-3y），未解前当日行只能是 HOLD。formal_pass=0。
