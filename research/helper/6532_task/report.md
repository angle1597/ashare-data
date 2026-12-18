# 6532_task 62账本今日16:40落行预检（dry-run只打印）

机制：纸面逐日留痕。按6527集成守卫（6522五拒绝＋6511当日-only）预检2026-12-18当日HOLD行将落内容与守卫判定；当前约10:00、16:40决策时点前，只dry-run不真落，16:40后真落行另行核对，12-17缺行不回填。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本7行/4项守卫检查（非交易样本） | 账本2026-12-08~16，预检2026-12-18 16:40落行 | 62纸面账本，isST/amount缺口（背景22336行未解，本项未重测）HOLD counted=0，纸面0/30 | 16:40当日append-if-absent；10:00预检时点决策未到 | 未跑（不构造交易） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 预检PASS：16:40前守卫拒绝真落、16:40模拟落HOLD空白行counted=0、重放与12-17回填均拒绝、真账本哈希未变 |

可复跑命令: python research/helper/6532_task/run.py

## 预检结论（dry-run，未写真账本）
- 真账本只读定位：`~/workspace/5611_task/paper_ledger.csv`（6527脚本同源），7行、末行2026-12-16、计入纸面计数合计0；2026-12-17不在账（缺行不回填）、2026-12-18尚未落行。
- 今日16:40将落行（与12-09~12-16缺口行同形）：`2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"`——日期2026-12-18、信号日/代码/名称/入场价全空白、是否涨停买不进=未核实、状态HOLD_isST_amount缺口、counted=0。
- 守卫判定（日期级）：①当前10:00、决策时点16:40前，落今日行 REJECT before_decision_time——真落必须等16:40，本项仅dry-run打印；②模拟16:40到点 decision_ok=True，ACCEPT append（仅内存副本8行，前缀性质True）；③落行后重放2026-12-18及重放已有2026-12-16均 REJECT duplicate_date；④回填空白日2026-12-17 REJECT backfill_past_day_not_today。
- 真账本未动证明：脚本从不以写模式打开真账本，跑前跑后sha256前16位均为119bcbc0d4b71a36（与6527一致）、unchanged=True、行数仍7。
- 遗留：16:40后真落行是否实际发生、落行内容是否与预检行一致，须16:40后另行核对（本项不预判）；isST缺口未解前62纸面维持HOLD 0/30。
- formal_pass=0。

## output.txt
```
now_shanghai 2026-12-18 10:00:24 decision_time 2026-12-18 16:40
ledger_source real_readonly hash_before 119bcbc0d4b71a36
ledger_last 2026-12-16 rows 7 counted_sum 0
date_2026-12-17_in_ledger False (缺行不回填)
date_2026-12-18_in_ledger False
would_append_row 2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
would_append_fields 日期= 2026-12-18 信号日= '' 代码= '' 名称= '' 入场价= '' 是否涨停买不进= 未核实 状态= HOLD_isST_amount缺口 计入纸面计数= 0
check1_now_before_1640 new= 2026-12-18 decision_ok= False REJECT before_decision_time
check2_simulated_at_1640 new= 2026-12-18 decision_ok= True ACCEPT append
  in_memory_copy_rows 8 prefix_property= True
check3_replay_after_append new= 2026-12-18 REJECT duplicate_date(replay/same-day-edit)
check3b_replay_existing_1216 new= 2026-12-16 REJECT duplicate_date(replay/same-day-edit)
check4_backfill_blank_1217 new= 2026-12-17 REJECT backfill_past_day_not_today(6511当日append-only)
real_ledger_hash_after 119bcbc0d4b71a36 unchanged= True
real_rows_after 7
precheck_6532 PASS 16:40前拒绝真落(仅dry-run)/16:40模拟ACCEPT落HOLD空白行counted=0/重放拒绝/12-17回填拒绝;真账本未写,16:40后真落行另行核对
formal_pass=0
```
