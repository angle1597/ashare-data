# 6700_task aucseries 12-18行数偏少核查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 资产1个（aucseries_202612.parquet，1,962,693B，365,508行，2日） | 2026-12-17（222,333行）vs 2026-12-18（143,175行）；资产updated 2026-12-18T06:56:32Z | Release tag `auction`；无isST字段，ST/退市口径未核实 | 开盘段time≤09:25:00 vs 收盘段time>09:25:00（14:57–15:00）分段计数 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 12-18行数偏少全因收盘段为0行，开盘段反而多10,812行；96项开盘代理口径下不是残缺日，收盘段完整性未核实待补跑 |

可复跑命令: `PYTHONPATH=~/workspace/.pylibs python3 run.py`（经 gh_pat.py 拉Release元数据与最近runs、公开链接下载资产按date/code/time计数，403/429立停；需pandas+pyarrow）

## 判定：缺口100%集中在收盘段，开盘段完整且更厚

机制：积累2/20后单日行数143,175<12-17的222,333须判完整性，防残缺日计入20日。只读资产按code/时点计数对账，不改工作流。

证据（漏斗计数）：

- 总量：365,508行，dates={2026-12-17, 2026-12-18}，无空值、date+code+time重复键0。12-18比12-17少79,158行（比值0.6440）。
- 分段对账（缺口闭合）：开盘段（time≤09:25:00）12-17为132,363行/3,179只，12-18为143,175行/3,182只，多10,812行（比值1.0817）；收盘段（time>09:25:00，即14:57–15:00）12-17为89,970行/3,190只，12-18为0行/0只。79,158 = 89,970（收盘段缺口）− 10,812（开盘段盈余），账目完全闭合，无未解释残差。
- 开盘段完整性：两日开盘distinct time均为601个且集合完全相同（only17=0、only18=0）；逐分钟行数形态一致（09:24峰值12-17为24,528、12-18为26,404）；末快照（6530口径）12-18覆盖3,182只（12-17为3,179只），末时点众数同为09:24:57、max同为09:25:00；同code开盘行数差（两日都有者3,173只）中位+2、均值+3.40。code集合：两日共有3,182只，仅12-17有8只（001323,002211,002569,002988,600107,600423,600551,600753），仅12-18有0只——属个股级出入，非系统性缺票；8只缺席原因未核实。
- 收盘段缺失时点证据：资产updated_at=2026-12-18T06:56:32Z（北京14:56:32），当日crawl-auction run id=50243461402 created_at=2026-12-18T06:52:18Z（北京14:52，schedule延迟、success）——发布时点在收盘竞价14:57开始之前，收盘段当时尚不存在。最近5次runs中无此后新的crawl-auction运行（核查时点约北京16:52）；16:30补跑是否延迟未到、或到后能否经upsert追加收盘段，未核实，不下结论。

结论与计入规则：

- 96项代理口径（6530预注册：末快照≤09:25）只用开盘段，12-18开盘段完整且覆盖不低于12-17，故12-18不是残缺日，可计入20日积累（维持2/20、差18日，6696结论不变）。
- 任何需要收盘段（14:57–15:00）的用途下，12-18当前为残缺日（0行），须待补跑追加后复查dates/行数再判；补跑是否发生及追加结果未核实。
- 只报计数，不改工作流、不改成本假设、不跑收益。formal_pass=0，无过线候选。

## output.txt

```
release_tag=auction status=200 assets_returned=1000
target_asset_count=1
asset name=aucseries_202612.parquet size=1962693 created_at=2026-12-18T06:56:31Z updated_at=2026-12-18T06:56:32Z download_count=1
runs_total_count=47 runs_returned=5
run name=auction-0930 id=50243565866 event=schedule status=completed conclusion=success created_at=2026-12-18T06:53:06Z
run name=crawl-auction id=50243461402 event=schedule status=completed conclusion=success created_at=2026-12-18T06:52:18Z
run name=crawl-ann id=50107888961 event=schedule status=completed conclusion=success created_at=2026-12-17T16:59:26Z
run name=fetch-daily id=50105841889 event=schedule status=completed conclusion=success created_at=2026-12-17T16:49:39Z
run name=crawl-auction id=50086698531 event=schedule status=completed conclusion=failure created_at=2026-12-17T15:19:09Z
downloaded_bytes=1962693 size_match_metadata=True
rows=365508 cols=date,code,time,price,matched_vol,unmatched_vol,unmatched_dir
dates=2026-12-17,2026-12-18 n_days=2
nulls=date:0,code:0,time:0,price:0,matched_vol:0,unmatched_vol:0,unmatched_dir:0
dup_keys_date_code_time=0
date=2026-12-17 rows=222333 codes=3190 open_rows_le_092500=132363 open_codes=3179 close_rows_gt_092500=89970 close_codes=3190
date=2026-12-17 time_min=09:15:00 time_max=15:00:00 distinct_times=782 open_time_max=09:25:00 close_time_min=14:57:00 close_time_max=15:00:00
date=2026-12-17 rows_per_code min=3 p10=26.0 p50=56.0 p90=139.0 max=260 mean=69.70
date=2026-12-17 open_rows_per_code min=1 p10=11.0 p50=29.0 p90=85.0 max=200 mean=41.64
date=2026-12-17 hhmm_top=09:15:11931,09:16:11279,09:17:10812,09:18:11475,09:19:11169,09:20:12386,09:21:11853,09:22:12008,09:23:14913,09:24:24528,09:25:9,14:57:30512,14:58:27968,14:59:31483,15:00:7
date=2026-12-17 last_snapshot_codes=3179 last_time_mode=09:24:57 last_time_min=09:15:04 last_time_max=09:25:00 matched_vol_median=253.0 unmatched_vol_median=59.0
date=2026-12-18 rows=143175 codes=3182 open_rows_le_092500=143175 open_codes=3182 close_rows_gt_092500=0 close_codes=0
date=2026-12-18 time_min=09:15:00 time_max=09:25:00 distinct_times=601 open_time_max=09:25:00 close_time_min=NA close_time_max=NA
date=2026-12-18 rows_per_code min=1 p10=13.0 p50=33.0 p90=90.0 max=200 mean=45.00
date=2026-12-18 open_rows_per_code min=1 p10=13.0 p50=33.0 p90=90.0 max=200 mean=45.00
date=2026-12-18 hhmm_top=09:15:12360,09:16:12125,09:17:11549,09:18:12417,09:19:11678,09:20:13500,09:21:13451,09:22:13202,09:23:16470,09:24:26404,09:25:19
date=2026-12-18 last_snapshot_codes=3182 last_time_mode=09:24:57 last_time_min=09:16:48 last_time_max=09:25:00 matched_vol_median=339.5 unmatched_vol_median=73.5
diff_total_rows_18_minus_17=-79158 ratio_18_over_17=0.6440
diff_open_rows=10812 ratio_open=1.0817 diff_close_rows=-89970 ratio_close=0.0000
codes_both=3182 only_17=8 only_18=0 only_17_sample=001323,002211,002569,002988,600107,600423,600551,600753 only_18_sample=
open_codes_both=3173 open_only_17=6 open_only_18=9
open_rows_per_code_delta_both n=3173 min=-119 p10=-16.0 p50=2.0 p90=23.0 max=186 mean=3.40 share_abs_delta_le2=0.1822
open_distinct_times 17=601 18=601 both=601 only17=0 only18=0
close_distinct_times 17=181 18=0 both=0 only17=181 only18=0
gap_total=79158 gap_close=89970 gap_open=-10812 close_share_of_gap=1.1366
open_segment_intact_ge95pct_rows=True close_segment_lt50pct_of_17=True
verdict=gap_concentrated_in_close_segment_open_segment_intact
note=only_counts_no_workflow_change; returns_not_run; cause_beyond_counts_unverified
formal_pass=0
```
