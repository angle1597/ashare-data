# 6545_task aucseries今日日跑后资产变厚实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 资产1个（aucseries_202612.parquet，1,190,430B，222,333行）/最近5次workflow runs | 实查2026-12-18约10:32北京（09:30日跑后）；资产updated 2026-12-17T15:24:11Z，内容仅2026-12-17单日 | Release tag `auction`；无isST字段，ST/退市口径未核实 | 不适用（采集链路实查） | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未变厚：仍1/20，今日09:30日跑尚未出现、无新发布，历史未被抹、fetch静默失败未发生（也未被检验） |

可复跑命令: `PYTHONPATH=~/workspace/.pylibs python3 run.py`（同目录产出 output.txt；经 gh_pat.py 拉 Release 元数据与最近 runs、公开链接下载资产只数日期/行数，403/429立停；需 pandas+pyarrow）

## 判定：仍1日，未变厚；无抹历史证据，今日追加路径尚未被检验

机制：96项积累依赖 aucseries 按月资产逐日追加变厚（6535：积累1/20、仅2026-12-17；6540：设计为 upsert 追加，但 fetch_asset 下载失败静默吞掉可抹历史）。本项在12-18 09:30日跑后实查资产元数据与内容日期集合，只报计数、不改工作流。

证据（2026-12-18约10:32北京实查）：

- 资产元数据与6535/6540基线逐字相同：`aucseries_202612.parquet` 唯一一份，size=1,190,430B（size_delta=0），created_at=2026-12-17T15:24:10Z、updated_at=2026-12-17T15:24:11Z 未变，download_count=1。get-release 返回资产列表1000条，截断与否未核实（同6540）。
- 内容日期集合未变：下载资产本体（字节数与元数据一致）222,333行，dates={2026-12-17} 单日、3190只，即积累仍1/20、差19日，未由1日变2日。
- 今日日跑未出现：最近5次 workflow runs 最新为2026-12-17T16:59:26Z（crawl-ann），今日（2026-12-18）crawl-auction 运行0次——09:30北京（01:30Z）主跑至实查时（约02:32Z）尚无运行记录，原因未核实（GitHub schedule 延迟/未触发均有可能，不下结论）。无新发布，故 fetch 静默失败今日未发生、历史（2026-12-17）完好，但追加路径今日也未被检验，6540的静默抹历史风险原样保留。
- 附带实查：最近一次 crawl-auction 运行 id=50086698531（2026-12-17T15:19:09Z，schedule）结论 failure，`cd crawl && python auction.py` 步15:19:39–15:24:26Z 失败；资产 updated_at 15:24:11Z 落在该步执行窗内，即发布发生在失败点之前（部分发布后才失败），与资产单日内容相容；失败原因未核实（未拉日志）。

后续观察点（只列不改）：今日16:30补跑后或明日09:30后复查同一口径——dates 是否变 {2026-12-17, 当日}（追加成功）、只剩当日（fetch静默抹历史实锤）、或仍单日旧日期（日跑持续未触发/未发布）。96项判定仍不可排期，须先看到资产真实变厚。

formal_pass=0（链路实查，不跑收益、不改成本假设、不改工作流）。

## output.txt

```
release_tag=auction status=200 assets_returned=1000
target_asset_count=1
asset name=aucseries_202612.parquet size=1190430 created_at=2026-12-17T15:24:10Z updated_at=2026-12-17T15:24:11Z download_count=1
prev_6535 size=1190430 updated_at=2026-12-17T15:24:11Z dates=2026-12-17 rows=222333
size_delta=0 updated_changed=False
runs_total_count=45 runs_returned=5
run name=crawl-ann id=50107888961 event=schedule status=completed conclusion=success created_at=2026-12-17T16:59:26Z
run name=fetch-daily id=50105841889 event=schedule status=completed conclusion=success created_at=2026-12-17T16:49:39Z
run name=crawl-auction id=50086698531 event=schedule status=completed conclusion=failure created_at=2026-12-17T15:19:09Z
run name=crawl-zt id=50079400920 event=schedule status=completed conclusion=success created_at=2026-12-17T14:44:54Z
run name=auction-0930 id=50001184346 event=schedule status=completed conclusion=success created_at=2026-12-17T07:29:40Z
today_2026-12-18_crawl_auction_runs_in_latest5=0
downloaded_bytes=1190430 size_match_metadata=True
rows=222333 dates=2026-12-17 n_days=1
date=2026-12-17 rows=222333 codes=3190
accumulated_days=1/20 short_of_20=19
thickened_1_to_2=False history_2026-12-17_present=True fetch_silent_wipe_evidence=False
verdict=still_1_day_no_new_publish_yet_no_wipe
note=only_counts_no_workflow_change; returns_not_run; cost_assumption_unchanged
formal_pass=0
```
