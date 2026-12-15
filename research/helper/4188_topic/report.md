# 4188 premLT20 首日前面板新鲜度复查

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4188 | premLT20首日前面板新鲜度复查：面板最大日与ref_close可用性判定，过期标HOLD不造数 | 2026-12-15 | ref_close=公告日含前最近有限收盘（4168/4178/4183冻结）；4183 C08门槛：面板须更新至≥2026-12-15否则HOLD；premLT20只排除非买入 | 面板3446只最大日2026-12-08→日线2316429行最大日2026-12-14→合并表2101篇ref回填2101/2101 | 两源均未达门槛（面板距首日8天、日线距首日2天），12-16首日当前判定HOLD，更新至≥2026-12-15并复查前不得用陈旧收盘冒充ref_close入账 | formal_pass=0 | `cd 4188_topic && python3 run.py > output.txt` |

## 方法

- 只读探查三源、不调参、不测收益（新测收益 0 次）：①冻结面板 `~/workspace/18w-work/data/cache_full5_v2.npz`（4178/4183 的 ref_close 来源）；②本地日线 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（候选更新源，切换未冻结）；③合并公告表 `~/workspace/4117_task/merged_fields.csv` 按 4178 口径回填 ref_close 核覆盖率。
- 判定门沿 4183 C08 不改：源最大日 ≥2026-12-15（首日前一日历日，真实交易日历未核实）才可用；未达标标 HOLD、缺失标 NA，不插补、不造数、不用陈旧收盘冒充公告日含前最近收盘。
- 另核两源在面板最大日的收盘逐值一致性，作为日线可否作更新源的证据（一致≠已批准切换，切换口径未核实）。

## 关键计数（复制自 output.txt）

```
FUNNEL panel file=cache_full5_v2.npz T=1500 N=3446 range=2020-09-28..2026-12-08
PANEL_DAY date=2026-12-08 finite_close=3192/3446 coverage=92.6291% missing=254
PANEL_GATE panel_max=2026-12-08 gap_days_to_start=8 fresh_enough=False verdict=HOLD
FUNNEL daily file=ashare_mainboard_daily_20231212_20261211.csv.gz total_rows=2316429 max_date=2026-12-14
DAILY_DAY date=2026-12-14 rows=3191 valid_close=3191 missing_or_bad_close=0 coverage_vs_universe3446=92.6001%
DAILY_GATE daily_max=2026-12-14 gap_days_to_start=2 fresh_enough=False verdict=HOLD
OVERLAP date=2026-12-08 both_valid=3192 exact_match=3192 match_rate=100.0000%
OVERLAP max_abs_diff=0.000000
FUNNEL merged rows=2101 announce_max=2026-11-28 gap_days_to_start=18
REF_CLOSE_BACKFILL ok=2101 nocode_in_panel=0 no_prev_close=0 total=2101 coverage=100.0000%
REF_LAG_DAYS hist={0: 1738, 1: 361, 2: 2}
VERDICT as_of=2026-12-15 panel_max=2026-12-08 daily_max=2026-12-14 gate>=2026-12-15 first_day_usable_now=False action=HOLD_until_source_updated_to_gate_and_rechecked
CHECKS {'panel_max_matches_4183_2026_12_08': True, 'ref_backfill_total_eq_merged': True, 'daily_max_ge_panel_max': True, 'verdict_consistent_with_gates': True} all_pass=True
```

## 判定读法

- 面板（冻结源）：最大日 2026-12-08，与 4183 实测一致，未更新；距 12-16 首日 8 日历日，`fresh_enough=False`。末日有限收盘 3192/3446（92.6291%），缺失 254 只为宇宙内无当日行（退市/停牌等逐只原因未核实），非字段损坏。
- 本地日线（候选源）：已增量至 2026-12-14（3191 行、valid_close 3191、缺失 0、覆盖 92.6001%），比面板新 6 天，但仍差 2026-12-15 一天收盘（as_of 12-15 盘中，该日收盘尚不存在），距首日 2 日历日，同样未达门槛。12-09~12-14 每日 rows 3191~3192、missing_or_bad_close 全 0，ref_close 字段本身无缺失问题，卡点只有新鲜度。
- 两源一致性：2026-12-08 共同有效 3192 只收盘逐值全等（match_rate=100.0000%、max_abs_diff=0.000000），日线作 ref_close 更新源在数值口径上与面板无冲突；但源切换未经规格冻结，正式入账前须先定源再复查，未核实。
- 历史 ref_close 可用性：合并表 2101 篇回填 ok=2101、nocode=0、no_prev_close=0、coverage=100.0000%，ref 滞后公告日 0 天 1738 篇 / 1 天 361 篇 / 2 天 2 篇——历史口径可算，首日风险纯粹是面板过期，不是字段覆盖。
- **结论：HOLD。** 12-16 首日入账前必须把选定源更新至 ≥2026-12-15 并重跑本脚本复查（`first_day_usable_now=True`）才可入账；在此之前 premLT20 标记不可算的行按 4168 fail-closed 标 NA/HOLD，严禁用 12-08（面板）或 12-14（日线）陈旧收盘冒充。真实台账仍 0 行，不造数。

## 未核实

- 真实交易日历、12-16 公告扫描源完整性与拉取时点、面板/日线在 12-16 前的更新计划与时点、ref_close 源切换（面板→日线）是否批准、254~255 只无当日行逐只原因：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件；判定门槛冻结 n≥60/周≥40、最后一笔 H60 走完后一次性判定（沿 4168）。

## 可复跑命令

`cd 4188_topic && python3 run.py > output.txt`（只读依赖 `~/workspace/18w-work/data/cache_full5_v2.npz`、`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`、`~/workspace/4117_task/merged_fields.csv`；确定性，已实跑 exit=0）
