# 5628 账本日期级守卫落地实证：把 5623 guard() 写成可复跑追加脚本并副本干跑五情形，源账本不动

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 账本守卫实证项，不新增回测样本。干跑五情形（cases=5，passed=5/5，accept=1、reject=4），每情形从源账本新建临时副本；源账本 `~/workspace/5611_task/paper_ledger.csv` 数据行 7（候选行 1＋缺口 HOLD 行 6，沿 5623），纸面 0/30 HOLD 未变 |
| 区间 | 账本日期 2026-12-08..2026-12-16（max_date=2026-12-16）；核对时点 2026-12-17 05:57:14 Asia/Shanghai（Thursday），today_due=False（未到 09:32），情形 1 正常追加用模拟时钟 09:32 在副本上干跑，非真实提前写入 |
| 宇宙与 ST/退市口径 | 沿 5611/5623：主板、PIT isST、含退市；2026-12-09 起 isST/amount 缺口未解（本项未复核 data-3y，沿 5623 结论），缺口日候选/价留空、不回填，守卫正是把「不回填」从纪律变成代码 |
| 入场与离场时点 | 沿 5611/62：信号日次日收盘买、持 10 日。本项不产生入场/离场，只验追加守卫：日期已在账本→REJECT、过去日→REJECT、未来日→REJECT、当日未到 09:32→REJECT（guard 内含此支，五情形未单列）、当日且 ≥09:32→ACCEPT |
| 成本 0.25%/0.5%/1% | n/a（账本守卫实证，不跑回测、不产生收益数字） |
| 终值中位 p10 p90 | n/a（同上；纸面计数 0/30，无可计终值） |
| 最大回撤 | n/a（同上） |
| 两段 2021–23/2024–26 | n/a（账本仅 2026-12-08..16，无两段样本） |
| 逐年 | n/a（账本仅 2026 年 7 行） |
| 按周等权 t | n/a（无收益序列） |
| 对照组及差值 t | n/a（无对照组收益序列） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 HOLD 0/30） |
| 结论一句 | 5623 的日期级 guard() 已落成可复跑追加脚本，副本五情形 5/5 判定正确（正常当日追加 ACCEPT、回填过去日/重复日期/缺口日填码/未来日提前写均 REJECT 且副本字节不变），源账本 sha256 干跑前后不变，formal_pass=0 不报过线 |

可复跑命令：`cd research/helper/5628_task && python3 run.py > output.txt`（exit=0，复跑 output 逐字一致；源账本路径默认 `~/workspace/5611_task/paper_ledger.csv`，可用 `--ledger/--now` 覆盖；五情形只在临时副本上干跑）。

formal_pass=0（账本守卫实证，不涉及过线候选，不跑五线/分半）。

## 五情形明细（数字原样出自 output.txt）

守卫逻辑（run.py `guard()`，只判日期与时点、不看代码/状态，填码改状态绕不过）：日期已在账本→REJECT `date_already_in_ledger_no_backfill_no_rewrite`；过去日→REJECT `past_date_backfill_forbidden`；未来日→REJECT `future_date_early_write_forbidden`；当日未到 09:32→REJECT `today_before_0932_not_due`；当日且 ≥09:32→ACCEPT `append_today_at_or_after_0932`。`append_with_guard()` 仅 ACCEPT 时真追加一行，REJECT 不写一字节。

1. **正常追加当日行**：new_date=2026-12-17、模拟时钟 09:32、HOLD_isST_amount缺口行 → verdict=ACCEPT，副本数据行 7->8、prefix_ok=True（旧字节为精确前缀）、case_ok=True。
2. **回填过去日**：new_date=2026-12-07（不在账本的过去日）→ verdict=REJECT（past_date_backfill_forbidden），副本 7->7、copy_sha_unchanged=True、case_ok=True。
3. **重复日期**：new_date=2026-12-16 原 HOLD 行重放 → verdict=REJECT（date_already_in_ledger_no_backfill_no_rewrite），副本 7->7、copy_sha_unchanged=True、case_ok=True。
4. **改历史行填码**（5623 漏洞本体）：new_date=2026-12-09 缺口日填代码 sz001234、入场价 19.96 → verdict=REJECT（date_already_in_ledger_no_backfill_no_rewrite），副本 7->7、copy_sha_unchanged=True、case_ok=True。对比 5623 实测：5611 键（日期,代码,状态）对此 appended=1 拦不住，日期级守卫拦住。
5. **提前写未来日**：new_date=2026-12-18 → verdict=REJECT（future_date_early_write_forbidden），副本 7->7、copy_sha_unchanged=True、case_ok=True。

- **汇总**：SUMMARY cases=5 passed=5/5 accept=1 reject=4。
- **源账本未动**：SOURCE_LEDGER_UNTOUCHED equal=True，sha_before=sha_after=`119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c`（bytes=1201、data_rows=7，sha_matches_5611_report=True）；本项只交付本地三文件，未推仓库、未改 HELPER_TODO、未动真钱/未下单。

## 判读

5623 指出的唯一缺口——「缺口日不回填」只有纪律没有代码——已闭环：guard() 落地为 `append_with_guard()` 后，五种攻击/误操作里四种被 REJECT 且副本字节零改动，唯一 ACCEPT 的正常当日追加保持旧字节精确前缀（append-only 不破）。09:32 每日追加实现应直接调用此守卫，不要再用 5611 键逻辑单独把关。formal_pass=0。
