# 4193 premLT20 面板更新渠道核查

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4193 | premLT20面板更新渠道核查：4188 HOLD下12-15收盘后更新路径与解除条件演练，不造数 | 2026-12-15 | 4188冻结：面板最大日2026-12-08、日线最大日2026-12-14、ref_close回填2101/2101、门槛最大日≥2026-12-15；本项只读本地、不爬取不联网；premLT20只排除非买入 | 面板npz 12个最大日全2026-12-08→日线2316429行最大日2026-12-14→近段12766行重复0→干跑两源C1皆False | 唯一已实证更新渠道是16:30新浪增量→gap检查点→追加日线csv.gz（面板npz增量写入器未核实）；当前两源均HOLD，12-15收盘爬取追加后须四判据全过并冻结选源才解除，12-16首日此前不入账 | formal_pass=0 | `cd 4193_topic && python3 run.py > output.txt` |

## 方法

- 先读 4188 三件套；4183 本地无 `4183_topic/` 目录，其 C08 门槛（最大日≥2026-12-15）沿 4188 转述，未独立核实原文。
- 只读盘点：①`~/workspace/18w-work/data/*.npz`＋`~/workspace/18w-work/*.npz` 全部带 days 轴文件最大日；②`~/workspace/data-3y/` 文件清单、合并日线总行/最大日/2026-12-09 起逐日行数与 (date,symbol) 重复；③16:30 增量产物（gap 检查点/done/failures/manifest）与增量脚本参数；④合并公告表行数。
- HOLD 解除判据四条全过才 RELEASE：C1 最大日≥2026-12-15；C2 最大日 valid_close>0（ref_close 可得）；C3 近段重复=0；C4 漏斗对账（逐日和=近段行数且无重复）。干跑分两类：DRYRUN_REAL 用真实当前状态；DRYRUN_SIM_LOGIC_ONLY 只演练布尔逻辑，不含任何虚构行情数字。
- 不爬取、不联网、不改任何数据文件；新测收益 0 次。

## 关键计数（复制自 output.txt）

```
FUNNEL panel_npz_total=12 with_days_axis=12 frozen_panel=cache_full5_v2.npz panel_max=2026-12-08 valid_close_on_max=3192
FUNNEL daily file=ashare_mainboard_daily_20231212_20261211.csv.gz total_rows=2316429 max_date=2026-12-14
DAILY_DAY date=2026-12-09 rows=3192 valid_close=3192 missing_or_bad_close=0
DAILY_DAY date=2026-12-10 rows=3192 valid_close=3192 missing_or_bad_close=0
DAILY_DAY date=2026-12-11 rows=3191 valid_close=3191 missing_or_bad_close=0
DAILY_DAY date=2026-12-14 rows=3191 valid_close=3191 missing_or_bad_close=0
RECONCILE recent_from=2026-12-09 rows=12766 dup_date_symbol=0 sum_by_day_eq_recent=True
CRAWL_ARTIFACT file=data-3y/gap_20261214.csv exists=True lines=3192
CRAWL_ARTIFACT file=data-3y/gap_20261214_done.txt exists=True lines=3446
CRAWL_ARTIFACT file=data-3y/gap_20261214_failures.txt exists=True lines=3
INCREMENT_SCRIPT exists=True path=goals/goal/hidden_files/daily_increment_20261214.py AFTER=2026-12-11 UPTO=2026-12-14 stop_on_403_429=True checkpoint_gap_csv=True
FUNNEL merged rows=2101 announce_max=2026-11-28 ref_backfill_4188=2101/2101
DRYRUN_REAL source=panel_frozen max=2026-12-08 valid_close_on_max=3192 criteria={'C1_max_ge_gate': False, 'C2_ref_close_obtainable': True, 'C3_no_dup_recent': True, 'C4_funnel_reconciled': True} release=False verdict=HOLD
DRYRUN_REAL source=daily_candidate max=2026-12-14 valid_close_on_max=3191 criteria={'C1_max_ge_gate': False, 'C2_ref_close_obtainable': True, 'C3_no_dup_recent': True, 'C4_funnel_reconciled': True} release=False verdict=HOLD
DRYRUN_SIM_LOGIC_ONLY case=sim_all_criteria_met criteria={'C1_max_ge_gate': True, 'C2_ref_close_obtainable': True, 'C3_no_dup_recent': True, 'C4_funnel_reconciled': True} release=True verdict=RELEASE
VERDICT as_of=2026-12-15 panel_max=2026-12-08 daily_max=2026-12-14 gate>=2026-12-15 release_now=False action=HOLD_until_12_15_close_crawled_appended_and_gate_rerun_passes
CHECKS {'panel_max_eq_4188_2026_12_08': True, 'daily_max_eq_4188_2026_12_14': True, 'daily_total_eq_4188_2316429': True, 'both_sources_below_gate': True, 'sim_only_all_met_releases': True} all_pass=True
```

## 判定读法

- 面板清单：12 个 npz（cache_full5 系列、bs/turn aligned 系列、top30_panel）最大日全部 2026-12-08、gate_pass 全 False，没有任何一块面板已悄悄更新；冻结面板末日 valid_close=3192，与 4188 一致。本次盘点未发现面板 npz 的增量写入脚本（写入器未核实），即面板渠道在本地无已实证的收盘后更新路径。
- 日线渠道（唯一已实证）：`data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 2316429 行、最大日 2026-12-14；2026-12-09~14 逐日 rows 3191~3192、missing_or_bad_close 全 0、近段 12766 行 (date,symbol) 重复 0、逐日和对账 True。12-14 轮产物齐全：gap_20261214.csv 3192 行（含表头）、done 3446 只（全宇宙）、failures 3 条（manifest 记为首轮超时后已补回）；增量脚本 AFTER=2026-12-11、UPTO=2026-12-14、403/429 立停、gap 检查点断点续跑，模板可直接改 AFTER/UPTO 复用（改参执行不在本项范围）。
- 12-15 收盘后更新步骤（演练结论）：①16:30 按增量模板爬 12-15（新浪 K 线、限速、403/429 立停、gap_20261215.csv＋done＋failures 检查点）；②追加前备份 csv.gz；③新日行追加合并文件（amount/isST/turnover 接口无、留空，不冒充）；④更新 manifest 漏斗；⑤重跑 4188 与本脚本核四判据；⑥冻结选源决定（面板→日线切换未核实，须先定源）；⑦四判据全过且选源冻结后才 RELEASE 并允许 12-16 入账，任一不过继续 HOLD、缺失标 NA。
- 干跑结果：真实状态两源 C2/C3/C4 全 True、唯 C1 False，卡点只有新鲜度；逻辑演练 5 例中仅四判据全满足 RELEASE，过期/无 valid_close/有重复/漏斗破任一单独出现即 HOLD，判据无单点放行漏洞。
- **结论：HOLD 维持。** 解除路径已演练清楚且渠道实证存在（日线增量），但截至 2026-12-15 盘中 12-15 收盘尚不存在、两源最大日 2026-12-08/2026-12-14 均未达 ≥2026-12-15 门槛；今晚 16:30 爬取追加后必须重跑门检，严禁用陈旧收盘冒充 ref_close，真实台账仍 0 行、不造数。

## 未核实

- 4183 原文（本地无目录，沿 4188 转述）、真实交易日历、面板 npz 增量写入器是否存在、ref_close 源切换（面板→日线）是否批准、今日 16:30 爬取实际结果（本项未运行爬取）、12-16 公告扫描源完整性：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件；判定门槛沿 4168/4188 冻结。

## 可复跑命令

`cd 4193_topic && python3 run.py > output.txt`（只读依赖 `~/workspace/18w-work/` 下 npz、`~/workspace/data-3y/`、`~/workspace/4117_task/merged_fields.csv`、增量脚本；确定性，已实跑 exit=0）
