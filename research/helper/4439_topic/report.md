# 4439 premLT20 台账 12-16 首日扫描入账（续4434）

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4439 | premLT20台账12-16首日扫描入账（续4434）：面板≥2026-12-15才扫描，面板未更新HOLD 0行不造数 | 2026-12-15 | formal_pass=0 | 12-16首日未到，面板最大日2026-12-08未达≥2026-12-15门槛；gap_20261215.csv已落完3191行并已并入日线（日线最大日2026-12-15、与gap重叠3191/3191、close差异0）但gap无isST列、日线12-15的isST全空3191/3191、未并入面板，按原规格不放宽不计合格源，判定HOLD、入账0行、台账真实行数0，不造数 | `cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1807/4439_topic && python3 run.py > output.txt` |

## 口径/方法

- 复用 4375 规格（4168/4183 premLT20 规格）：4168_topic、4183_topic 本地不存在（脚本实测 exists=False），规格原文未核实，沿 4375 转述：12-16 首日扫描入账，源最大日须 ≥2026-12-15 否则 HOLD，ref_close=公告日含前最近有限收盘，premLT20 只作排雷排除、非买入信号，缺失标 NA/HOLD 不造数。
- 现在 2026-12-15 约18:07（Asia/Shanghai），首日未到；本轮续4434真实重跑，只做门槛实测与 HOLD 判定：面板 npz、日线 gz、gap_20261215.csv（含字段/isST/重复/与日线12-15重叠与close差异）、合并公告表首日扫描与 ref_close 回填、专用台账检索、与 4434 output.txt 的 DELTA 对照。不爬取、不联网改数据、新测收益 0 次、不改 HELPER_TODO.md、不推送（父级统一推）。
- 门槛判定不放宽：gap 落完且并入日线只满足日期与行数完整性；合格源还须冻结选源且带 point-in-time isST（AGENTS：universe 按 point-in-time isST 过滤）。gap 无 isST 列、日线 sina_kline 段（2026-12-09..2026-12-15）isST 全空、面板未更新，三者任一未解即不计合格源。

## 漏斗/结果表（复制自 output.txt）

```
4439 premLT20 ledger first-day scan/booking as_of=2026-12-15 start=2026-12-16 gate_source_max>=2026-12-15 formal_pass=0
SPEC_DIR 4168_topic exists=False report_exists=False spec_text=unverified_relayed_via_4375
SPEC_DIR 4183_topic exists=False report_exists=False spec_text=unverified_relayed_via_4375
SPEC_DIR 4375_topic exists=True report_exists=True
SOURCE_FILE panel file=cache_full5_v2.npz exists=True size=83061558 mtime_utc=2026-12-10T23:36:21Z
SOURCE_FILE daily file=ashare_mainboard_daily_20231212_20261211.csv.gz exists=True size=88038092 mtime_utc=2026-12-15T09:29:41Z
SOURCE_FILE merged file=merged_fields.csv exists=True size=443773 mtime_utc=2026-12-15T02:37:24Z
SOURCE_FILE gap20261215 file=gap_20261215.csv exists=True size=197651 mtime_utc=2026-12-15T09:26:43Z
SOURCE_FILE gap_done file=gap_20261215_done.txt exists=True size=31014 mtime_utc=2026-12-15T09:26:43Z
SOURCE_FILE gap_failures file=gap_20261215_failures.txt exists=True size=1129 mtime_utc=2026-12-15T09:20:14Z
FUNNEL panel file=cache_full5_v2.npz T=1500 N=3446 range=2020-09-28..2026-12-08
PANEL_MAX date=2026-12-08 finite_close=3192/3446 coverage=92.6291% missing=254 gap_days_to_start=8 gate_pass=False contains_2026-12-15=False
FUNNEL daily file=ashare_mainboard_daily_20231212_20261211.csv.gz total_rows=2319620 max_date=2026-12-15 fields=['date', 'code', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'amount', 'prev_close', 'isST', 'turnover', 'source'] has_isST=True
DAILY_MAX date=2026-12-15 rows=3191 valid_close=3191 missing_or_bad_close=0 gap_days_to_start=1 gate_pass=True contains_2026-12-15=True isST_counts_max_day={'': 3191} isST_blank_all_max_day=True
DAILY_RECENT days_ge_2026-12-01=11 rows_by_day={'2026-12-01': 3193, '2026-12-02': 3192, '2026-12-03': 3193, '2026-12-04': 3193, '2026-12-07': 3193, '2026-12-08': 3192, '2026-12-09': 3192, '2026-12-10': 3192, '2026-12-11': 3191, '2026-12-14': 3191, '2026-12-15': 3191}
DAILY_ISST_BY_DAY {'2026-12-01': {'0': 3053, '1': 140}, '2026-12-02': {'0': 3053, '1': 139}, '2026-12-03': {'0': 3054, '1': 139}, '2026-12-04': {'0': 3053, '1': 140}, '2026-12-07': {'0': 3053, '1': 140}, '2026-12-08': {'0': 3052, '1': 140}, '2026-12-09': {'': 3192}, '2026-12-10': {'': 3192}, '2026-12-11': {'': 3191}, '2026-12-14': {'': 3191}, '2026-12-15': {'': 3191}}
GAP_20261215 file=gap_20261215.csv rows=3191 max_date=2026-12-15 valid_close=3191 unique_symbols=3191 dup_rows=0 rows_by_day={'2026-12-15': 3191} fields=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume_shares', 'prev_close'] has_isST=False coverage_vs_daily_max_rows=100.0000% complete_vs_daily_max_rows=True crawler_done_lines=3446 crawler_failure_lines=5 overlap_vs_daily_2026-12-15=3191 gap_only_vs_daily_2026-12-15=0 daily_2026-12-15_only=0 close_diff_vs_daily_2026-12-15=0 merged_into_panel=False merged_into_daily=True counts_toward_gate=False reason=landed_and_merged_into_daily_but_no_isST_daily_isST_blank_panel_not_updated_not_frozen_chosen_source_no_relaxation
FUNNEL merged rows=2101 announce_max=2026-11-28 announce_ge_asof=0 announce_ge_start=0
REF_CLOSE_BACKFILL ok=2101 nocode=0 no_prev_close=0 total=2101 coverage=100.0000%
LEDGER_FILE dedicated_premLT20_ledger_files=0 []
LEDGER_ROWS booked_this_run=0 ledger_real_rows=0 reason=first_day_not_reached_panel_below_gate_daily_isST_blank
DELTA_VS_4434 panel_max 2026-12-08->2026-12-08 changed=False daily_max 2026-12-15->2026-12-15 changed=False announce_max 2026-11-28->2026-11-28 changed=False merged_rows 2101->2101 changed=False gap_rows 3191->3191 changed=False
VERDICT as_of=2026-12-15 start=2026-12-16 panel_max=2026-12-08 daily_max=2026-12-15 gap_max=2026-12-15 gap_rows=3191 gap_has_isST=False gate>=2026-12-15 verdict=HOLD booked_rows=0 action=HOLD_0_rows_no_fabrication_until_release_conditions_met
CHECKS {'as_of_before_start': True, 'panel_below_gate': True, 'daily_date_gate_pass': True, 'daily_isST_blank_all_max_day': True, 'gap_landed_complete_vs_daily_max': True, 'gap_no_isST': True, 'gap_merged_into_daily_not_panel': True, 'scan_first_day_zero': True, 'ref_backfill_reconciles': True, 'gap_not_counted_toward_gate': True, 'booked_zero': True} all_pass=True
RELEASE_CONDITIONS 1)date>=2026-12-16 2)chosen_source_max>=2026-12-15 3)source_switch_frozen(panel_or_daily_with_point_in_time_isST) 4)announce_scan_source_complete_for_12_16 5)rerun_4188_4193_gate_all_pass; then scan per 4168/4183, ref_close=latest finite close on/before announce_date, premLT20 exclusion-only, missing=NA/HOLD
```

## 判定读法

- 首日未到：as_of=2026-12-15 < start=2026-12-16，合并表 rows=2101、announce_max=2026-11-28、announce_ge_asof=0、announce_ge_start=0，无首日公告可扫。
- 面板未更新：面板最大日 2026-12-08（T=1500、N=3446、finite_close=3192/3446、coverage=92.6291%、missing=254、距首日 8 天、contains_2026-12-15=False），gate_pass=False，未达 ≥2026-12-15 门槛。
- 日线日期过门但 isST 缺失：日线 total_rows=2319620、最大日 2026-12-15、rows=3191、valid_close=3191、gate_pass=True（仅日期）；但 isST_counts_max_day={'': 3191}、isST_blank_all_max_day=True，且 2026-12-09..2026-12-15 每日 isST 全空（2026-12-08 及之前为 0/1 计数），point-in-time isST 过滤在该段为 no-op，不能作合格选源。DELTA_VS_4439 五项全 changed=False（panel_max/daily_max/announce_max/merged_rows/gap_rows 均未变），与4434结论一致。
- gap_20261215.csv：rows=3191、max_date=2026-12-15、valid_close=3191、unique_symbols=3191、dup_rows=0、coverage_vs_daily_max_rows=100.0000%、complete_vs_daily_max_rows=True、crawler_done_lines=3446、crawler_failure_lines=5；fields 无 isST（has_isST=False）；与日线 2026-12-15 overlap=3191、gap_only=0、daily_only=0、close_diff=0，merged_into_daily=True、merged_into_panel=False，counts_toward_gate=False。crawler_failure_lines=5 与 rows=3191 并存的原因（失败标的是否停牌/无行情）未核实，不据此造数。
- ref_close 回填 ok=2101/2101、coverage=100.0000%，口径可算；卡点是首日未到＋面板新鲜度＋isST 缺失，严禁用陈旧面板收盘或无 isST 的日线冒充合格首日源。
- 台账：专用 premLT20 台账文件 0 个，booked_rows=0，台账真实行数 0，HOLD 标 0 行、不造数。CHECKS all_pass=True（指本轮 HOLD 判定各检查成立，非策略过线）。

## 12-16 首日解除条件

1. 日期到达 2026-12-16，且选定源最大日 ≥2026-12-15。
2. 选源冻结：面板更新至 ≥2026-12-15，或日线补齐 point-in-time isST 并批准源切换（批准状态未核实）；无 isST 段不得入账。
3. 12-16 公告扫描源完整性核实（扫描源与拉取时点未核实），扫描打印漏斗。
4. 重跑门检全过后按 4168/4183 规格扫描入账；任一不过继续 HOLD 0 行、写明原因。

## 未核实

- 4168/4183 规格原文、真实交易日历、ref_close 源切换批准、12-16 公告扫描源完整性与时点、gap 失败 5 行原因、面板缺失 254 只逐只原因：未核实。
- premLT20 仍为排雷假设、非买入信号，未过线只写文件不打扰。

## 可复跑命令

`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1807/4439_topic && python3 run.py > output.txt`（只读依赖面板 npz、data-3y 日线与 gap_20261215.csv、4117 合并表、4434 output.txt 做 DELTA 对照；已实跑 exit=0）

formal_pass=0
