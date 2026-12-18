# 6533_task 评分榜排除清单逐日积累账本首建

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本3行（在册2版+缺版1行） | 2026-12-16版~2026-12-18版 | 全榜，主板口径600/601/603/605/000/001/002/003；<60主板含ST名（12-16 *ST美丽000010、12-18 *ST宝馨002514）排除保留、买入侧ST过滤另行 | 不适用（只报构成）；落行时点=版次日约09:00榜更新后 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 积累账本首建落3行（12-16/12-18在册、12-17缺版不回填），五拒绝守卫副本全生效 |

可复跑命令: python research/helper/6533_task/run.py

## 账本（scoreboard_ledger.csv，只报构成，不跑收益；评分只排除不作买入信号）
机制：低分首板排除清单逐日近乎全换（6528：12-16→12-18 <60主板重叠仅1/26）、不可跨日沿用，须逐日留痕；本项首建积累账本，此后每版一行 append-only 追加。

| 版次日期 | T日 | 行数 | <60 | <60主板 | 与上一在册版重叠 | 状态 |
|---|---|---|---|---|---|---|
| 2026-12-16 | 2026-12-15 | 42 | 28 | 26 | 不适用（首版） | 在册 |
| 2026-12-17 | 未核实（留空） | — | — | — | — | 缺版 |
| 2026-12-18 | 2026-12-17 | 50 | 42 | 36 | 1（600376首开股份；新增35、退出25，间隔一版） | 在册 |

- 数据源同6528：12-16版=仓库 research/helper/4647_topic/output.txt（T=2026-12-15、42行）；12-18版=本地 score-board-20261218.md（2026-12-18 09:08–09:09采集、T=2026-12-17、50行）；12-17版缺版不补采不回填，计数留空不编。行数/<60/<60主板/重叠均由 run.py 内嵌两版全榜代码清单现算，与6523/6528已核数字一致。
- 守卫同6522（日期级 append-only），副本上测五拒绝全生效：重放12-18、同日改12-16、回填缺版日12-17、未来日12-21（以12-18为今日）、决策时点前落行（版次日约09:00榜更新前）；合法下一版（12-21、时点后）可 append 且旧字节为新文件精确前缀。真账本未被测试触碰。
- 首建写保护：run.py 若发现已有 scoreboard_ledger.csv 与首建内容不同则拒绝覆盖，后续逐日追加必须走 guard()、无原地编辑路径；重跑输出一致（已验）。
- 样本仅2版在册，不足估留存/迁移率，只报构成；formal_pass=0。

## output.txt
```
ledger_written=scoreboard_ledger.csv rows=3 (2 on-file + 1 missing)
ledger_row=2026-12-16,2026-12-15,42,28,26,,在册,首版在册;无上一在册版,重叠不适用
ledger_row=2026-12-17,,,,,,缺版,本地无此版,不补采不回填;T日/计数未核实留空
ledger_row=2026-12-18,2026-12-17,50,42,36,1,在册,重叠600376首开股份;新增35退出25(对12-16版,间隔一版)
edition_1216 rows=42 lt60=28 lt60_mainboard=26
edition_1218 rows=50 lt60=42 lt60_mainboard=36
edition_1217=missing_no_backfill
overlap_vs_prev_onfile=1 code=600376 new=35 exited=25
replay_existing_1218 REJECT duplicate_date(replay/same-day-edit)
same_day_edit_1216 REJECT duplicate_date(replay/same-day-edit)
backfill_missing_1217 REJECT missing_day_backfill(no-backfill)
future_date_1221 REJECT future_date
before_decision_time_1221 REJECT before_decision_time(edition-day ~09:00 board update)
valid_next_1221 ACCEPT append
prefix_property= True old_bytes= 364 new_bytes= 412
note=guard tested on copy only; ledger file untouched by tests; daily appends must pass guard(), no in-place edit path
use=exclusion_only_never_buy_signal returns_not_run
formal_pass=0
```
