# 4375 premLT20 台账 12-16 首日扫描入账（续4370）

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4375 | premLT20台账12-16首日扫描入账（续4370）：按4168/4183规格扫描，面板未更新则HOLD标0行不造数 | 2026-12-15 | formal_pass=0 | 12-16首日未到，面板最大日2026-12-08、日线最大日2026-12-14均未达≥2026-12-15门槛，gap_20261215.csv实跑快照2754行（覆盖86.3052%、未落完约3191行、未冻结未并入日线，不计入门槛），判定HOLD、入账0行、台账真实行数0，不造数 | `cd ~/workspace/helper-work/4375_topic && python3 run.py > output.txt` |

## 口径/方法

- 先读 4370 的 report.md/run.py/output.txt，克隆其脚本口径改到本目录实跑（编号、DELTA 对照改 4370）；4168_topic、4183_topic 本地不存在（脚本实测 exists=False），其规格原文未核实，沿 4188/4193/4258/4262/4267/4272/4277/4282/4331/4340/4345/4350/4355/4360/4365/4370 转述：ref_close=公告日含前最近有限收盘，源最大日须 ≥2026-12-15 否则 HOLD，premLT20 只排除非买入、fail-closed 标 NA/HOLD。
- 现在 2026-12-15 约17:08（Asia/Shanghai），12-16 首日未到，本项只做入账前实测与 HOLD 判定：面板 npz（`~/workspace/18w-work/data/cache_full5_v2.npz`）最大日与有限收盘、日线（`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`）最大日与近段逐日行数、增量文件（`~/workspace/data-3y/gap_20261215.csv`）当前行数/最大日/有效收盘/覆盖率/是否落完、合并公告表（`~/workspace/4117_task/merged_fields.csv`）首日扫描计数与 ref_close 回填、源文件 size/mtime、专用台账文件检索，并与 4370 output.txt 解析值做 DELTA 对照（对照不替代本轮实测）。不爬取、不联网、不改数据、新测收益 0 次、不推送仓库、不改 TODO。
- gap 口径说明：gap_20261215.csv 是增量爬取的落地文件，非冻结的 ref_close 源、尚未并入日线 gz；本轮实跑快照 rows=2754、max_date=2026-12-15、valid_close=2754、unique_symbols=2754、coverage_vs_daily_max_rows=86.3052%、complete=False（完整一日约 3191 行，4370 时 1937 行，现仍在增长、未落完），故 counts_toward_gate=False，不能用 2754 只的 12-15 收盘冒充全市场源过门；待其落完并入日线/冻结选源后再实测判定。

## 漏斗/结果表（复制自 output.txt）

```
4375 premLT20 ledger first-day scan/booking as_of=2026-12-15 start=2026-12-16 gate_source_max>=2026-12-15 formal_pass=0
SPEC_DIR 4168_topic exists=False report_exists=False spec_text=unverified_relayed_via_4188_4193_4258_4262_4267_4272_4277_4282_4331_4340_4345_4350_4355_4360_4365_4370
SPEC_DIR 4183_topic exists=False report_exists=False spec_text=unverified_relayed_via_4188_4193_4258_4262_4267_4272_4277_4282_4331_4340_4345_4350_4355_4360_4365_4370
SPEC_DIR 4188_topic exists=True report_exists=True
SPEC_DIR 4193_topic exists=True report_exists=True
SPEC_DIR 4258_topic exists=True report_exists=True
SPEC_DIR 4262_topic exists=True report_exists=True
SPEC_DIR 4267_topic exists=True report_exists=True
SPEC_DIR 4272_topic exists=True report_exists=True
SPEC_DIR 4277_topic exists=True report_exists=True
SPEC_DIR 4282_topic exists=True report_exists=True
SPEC_DIR 4331_topic exists=True report_exists=True
SPEC_DIR 4340_topic exists=True report_exists=True
SPEC_DIR 4345_topic exists=True report_exists=True
SPEC_DIR 4350_topic exists=True report_exists=True
SPEC_DIR 4355_topic exists=True report_exists=True
SPEC_DIR 4360_topic exists=True report_exists=True
SPEC_DIR 4365_topic exists=True report_exists=True
SPEC_DIR 4370_topic exists=True report_exists=True
SOURCE_FILE panel file=cache_full5_v2.npz exists=True size=83061558 mtime_utc=2026-12-10T23:36:21Z
SOURCE_FILE daily file=ashare_mainboard_daily_20231212_20261211.csv.gz exists=True size=88059587 mtime_utc=2026-12-14T09:31:54Z
SOURCE_FILE merged file=merged_fields.csv exists=True size=443773 mtime_utc=2026-12-15T02:37:24Z
SOURCE_FILE gap20261215 file=gap_20261215.csv exists=True size=169022 mtime_utc=2026-12-15T09:09:11Z
FUNNEL panel file=cache_full5_v2.npz T=1500 N=3446 range=2020-09-28..2026-12-08
PANEL_MAX date=2026-12-08 finite_close=3192/3446 coverage=92.6291% missing=254 gap_days_to_start=8 gate_pass=False
FUNNEL daily file=ashare_mainboard_daily_20231212_20261211.csv.gz total_rows=2316429 max_date=2026-12-14
DAILY_MAX date=2026-12-14 rows=3191 valid_close=3191 missing_or_bad_close=0 gap_days_to_start=2 gate_pass=False
DAILY_RECENT days_ge_2026-12-01=10 rows_by_day={'2026-12-01': 3193, '2026-12-02': 3192, '2026-12-03': 3193, '2026-12-04': 3193, '2026-12-07': 3193, '2026-12-08': 3192, '2026-12-09': 3192, '2026-12-10': 3192, '2026-12-11': 3191, '2026-12-14': 3191}
GAP_20261215 file=gap_20261215.csv rows=2754 max_date=2026-12-15 valid_close=2754 unique_symbols=2754 coverage_vs_daily_max_rows=86.3052% complete=False counts_toward_gate=False reason=incomplete_incremental_not_frozen_source_not_merged_into_daily
FUNNEL merged rows=2101 announce_max=2026-11-28 announce_ge_asof=0 announce_ge_start=0
REF_CLOSE_BACKFILL ok=2101 nocode=0 no_prev_close=0 total=2101 coverage=100.0000%
LEDGER_FILE dedicated_premLT20_ledger_files=0 []
LEDGER_ROWS booked_this_run=0 ledger_real_rows=0 reason=first_day_not_reached_and_source_gate_unmet
DELTA_VS_4370 panel_max 2026-12-08->2026-12-08 changed=False daily_max 2026-12-14->2026-12-14 changed=False announce_max 2026-11-28->2026-11-28 changed=False merged_rows 2101->2101 changed=False
VERDICT as_of=2026-12-15 start=2026-12-16 panel_max=2026-12-08 daily_max=2026-12-14 gate>=2026-12-15 verdict=HOLD booked_rows=0 action=HOLD_0_rows_no_fabrication_until_release_conditions_met
CHECKS {'as_of_before_start': True, 'both_sources_below_gate': True, 'scan_first_day_zero': True, 'ref_backfill_reconciles': True, 'gap_not_counted_toward_gate': True, 'booked_zero': True} all_pass=True
RELEASE_CONDITIONS 1)date>=2026-12-16 2)chosen_source_max>=2026-12-15 3)source_switch_frozen(panel_or_daily) 4)announce_scan_source_complete_for_12_16 5)rerun_4188_4193_gate_all_pass; then scan per 4168/4183, ref_close=latest finite close on/before announce_date, premLT20 exclusion-only, missing=NA/HOLD
```

## 判定读法

- 首日未到：as_of=2026-12-15 < start=2026-12-16，合并表 announce_ge_start=0、announce_ge_asof=0、announce_max=2026-11-28，无首日公告可扫，扫描入账在时间上不可执行。
- 面板未更新：本轮实测面板最大日 2026-12-08（T=1500、N=3446、finite_close=3192/3446、coverage=92.6291%、missing=254、距首日 8 天，文件 mtime_utc=2026-12-10T23:36:21Z）、日线最大日 2026-12-14（total_rows=2316429、rows=3191、valid_close=3191、missing_or_bad_close=0、距首日 2 天，文件 mtime_utc=2026-12-14T09:31:54Z；2026-12-01 起共 10 个交易日行、最新为 2026-12-14 的 3191 行），两源 gate_pass 均为 False，未达 ≥2026-12-15 门槛。DELTA_VS_4370 四项 changed 均为 False，即自 4370 以来冻结源状态无变化（对照值解析自 4370 output.txt，本轮数字均为脚本现测）。
- gap_20261215.csv：实跑快照 rows=2754、max_date=2026-12-15、valid_close=2754、coverage_vs_daily_max_rows=86.3052%、complete=False、counts_toward_gate=False，文件 size=169022、mtime_utc=2026-12-15T09:09:11Z；较 4370 的 1937 行在增长但仍未落完约 3191 行，不改变 HOLD 判定，重跑时该行数会随增量落完而变化（非确定性快照，须以落完后的实测为准）。
- ref_close 可用性：历史回填 ok=2101/2101、nocode=0、no_prev_close=0、coverage=100.0000%，字段口径可算；卡点是源新鲜度与完整性，严禁用 2026-12-08/2026-12-14 陈旧收盘或 2754 只 gap 片段冒充首日 ref_close。
- 台账：专用 premLT20 台账文件检索 0 个，本次入账 booked_rows=0，台账真实行数 0，HOLD 标 0 行、不造数。

## 12-16 首日执行清单与解除条件

1. 日期到达 2026-12-16，且选定源（面板或日线）最大日 ≥2026-12-15（gap_20261215 增量落完、并入日线后须实测行数/valid_close 完整性，不能只看 max_date）。
2. ref_close 选源冻结（面板→日线切换是否批准未核实，须先定源再入账）。
3. 12-16 公告扫描源完整性核实（扫描源与拉取时点未核实），扫描计数打印漏斗。
4. 重跑 4188/4193 门检四判据全过（最大日达门、valid_close>0、近段重复=0、漏斗对账），再按 4168/4183 规格扫描入账：ref_close=公告日含前最近有限收盘，premLT20 只作排除标记，缺失标 NA/HOLD 不插补。
5. 任一条件不过：继续 HOLD、入账 0 行、写明原因，不造数、不提前入账。

## 未核实

- 4168/4183 规格原文（本地无目录，沿 4188/4193/4258/4262/4267/4272/4277/4282/4331/4340/4345/4350/4355/4360/4365/4370 转述）、真实交易日历、ref_close 源切换批准、12-16 公告扫描源完整性与时点、gap_20261215 增量最终落完行数与并入时点、面板缺失 254 只逐只原因：未核实。
- premLT20 仍为排雷假设、非买入信号，未过线只写文件不打扰。

## 可复跑命令

`cd ~/workspace/helper-work/4375_topic && python3 run.py > output.txt`（只读依赖面板 npz、data-3y 日线与 gap_20261215.csv、4117 合并表、4370 output.txt 做 DELTA 对照；已实跑 exit=0，gap 行数为增量落完前的快照、重跑会变）

formal_pass=0
