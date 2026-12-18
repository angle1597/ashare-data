# 6696_task 16:45后96项/STOP首查实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 资产1个（aucseries_202612.parquet，1,962,693B，365,508行）/最近5次workflow runs | 首查2026-12-18 16:47北京；资产updated 2026-12-18T06:56:32Z，内容2026-12-17+12-18两日 | Release tag `auction`；无isST字段，ST/退市口径未核实 | 16:45后首查，只报计数 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 资产变厚1/20→2/20，历史未抹，96项判定仍差18日不可排期 |

可复跑命令: `PYTHONPATH=~/workspace/.pylibs python3 run.py`（经 gh_pat.py 拉Release元数据与最近runs、公开链接下载资产只数日期/行数，403/429立停；需pandas+pyarrow）

- 今日crawl-auction已出现：id=50243461402，created 2026-12-18T06:52:18Z（北京14:52，schedule延迟），completed/success；auction-0930 id=50243565866亦success。无403/429。
- 资产变厚：size 1,190,430→1,962,693B（+772,263），dates={2026-12-17,2026-12-18}，积累2/20、差18日；12-17行数222,333不变（历史未抹，fetch静默失败未发生），12-18新增143,175行/3,182只（行数少于12-17，原因未核实，不下结论）。
- STOP判定：满20日才判，现2/20不可排期，首查不作STOP结论、不改成本假设、不改工作流。formal_pass=0，无过线候选。

## output.txt

```
release_tag=auction status=200 assets_returned=1000
target_asset_count=1
asset name=aucseries_202612.parquet size=1962693 created_at=2026-12-18T06:56:31Z updated_at=2026-12-18T06:56:32Z download_count=0
prev_6535 size=1190430 updated_at=2026-12-17T15:24:11Z dates=2026-12-17 rows=222333
size_delta=772263 updated_changed=True
runs_total_count=47 runs_returned=5
run name=auction-0930 id=50243565866 event=schedule status=completed conclusion=success created_at=2026-12-18T06:53:06Z
run name=crawl-auction id=50243461402 event=schedule status=completed conclusion=success created_at=2026-12-18T06:52:18Z
run name=crawl-ann id=50107888961 event=schedule status=completed conclusion=success created_at=2026-12-17T16:59:26Z
run name=fetch-daily id=50105841889 event=schedule status=completed conclusion=success created_at=2026-12-17T16:49:39Z
run name=crawl-auction id=50086698531 event=schedule status=completed conclusion=failure created_at=2026-12-17T15:19:09Z
today_2026-12-18_crawl_auction_runs_in_latest5=1
downloaded_bytes=1962693 size_match_metadata=True
rows=365508 dates=2026-12-17,2026-12-18 n_days=2
date=2026-12-17 rows=222333 codes=3190
date=2026-12-18 rows=143175 codes=3182
accumulated_days=2/20 short_of_20=18
thickened_1_to_2=True history_2026-12-17_present=True fetch_silent_wipe_evidence=False
verdict=thickened_to_2_days_append_ok_no_wipe
stop96_judgement=not_schedulable_until_20_days; first_check_only_no_stop_conclusion
note=only_counts_no_workflow_change; returns_not_run; cost_assumption_unchanged
formal_pass=0
```
