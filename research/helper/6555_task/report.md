# 6555_task crawl-auction今日延迟运行出现与资产变厚复查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 最近5次workflow runs（total_count=45）+Release资产1个（非交易样本） | 实查2026-12-18 10:50北京 | 竞价采集链路，无isST口径 | 应为北京09:30主跑/16:30补跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 今日crawl-auction运行0次（09:30后已等1h20m，仍在昨日5h59m-6h49m延迟量级内，未到不手动触发）、资产元数据未变厚（size_delta=0、updated未变，仍1/20基线） |

可复跑命令: `python3 run.py`（经 gh_pat.py 只读拉最近 runs 与 Release 元数据，403/429立停；不手动触发、不改 workflow）

## 判定

机制：96项积累依赖逐日竞价快照追加；按6550延迟量级复查今日 schedule 是否已出现、created_at 延迟多少、aucseries dates 是否变厚，未出现只报未到不手动触发。

- 今日运行未出现：最近5次 runs 与6545/6550逐条相同，total_count仍45，最新为 crawl-ann created_at=2026-12-17T16:59:26Z（北京12-18 00:59，昨日schedule延迟至今日凌晨）；今日 crawl-auction 运行0次，今日09:30北京之后新建运行0次，故无今日 created_at 可算延迟。实查时距09:30主跑时点1h20m，小于昨日延迟量级（auction-0930 5h59m、crawl-auction 6h49m，6550），与平台 schedule 延迟相容、是否被丢弃未核实；若按昨日量级，今日主跑可能约15:30-16:20北京才出现（推算，未核实）。list-runs 只返回最新5个，更早运行未核实，但今日新运行若存在必在最新5个之内。
- 资产未变厚（元数据口径）：`aucseries_202612.parquet` 唯一一份，size=1,190,430B（size_delta=0）、created_at=2026-12-17T15:24:10Z、updated_at=2026-12-17T15:24:11Z 均与6545基线相同，download_count=2（6545时1，仅下载计数变化）。内容 dates 本轮未下载资产本体、未核实；6545基线 dates={2026-12-17}、积累1/20，无新发布则变厚无从发生。get-release 返回资产1000条，截断与否未核实（同6545）。
- 动作：只报未到，不手动触发 workflow、不改 workflow；下一复查点为今日午后（约15:30后）或16:30补跑后，同口径看 run 是否出现及资产 size/updated/dates 是否变厚。

formal_pass=0。

## output.txt

```
checked_at_beijing=2026-12-18 10:50:45
runs_status=200 runs_total_count=45 runs_returned=5
run name=crawl-ann id=50107888961 event=schedule status=completed conclusion=success created_at=2026-12-17T16:59:26Z
run name=fetch-daily id=50105841889 event=schedule status=completed conclusion=success created_at=2026-12-17T16:49:39Z
run name=crawl-auction id=50086698531 event=schedule status=completed conclusion=failure created_at=2026-12-17T15:19:09Z
run name=crawl-zt id=50079400920 event=schedule status=completed conclusion=success created_at=2026-12-17T14:44:54Z
run name=auction-0930 id=50001184346 event=schedule status=completed conclusion=success created_at=2026-12-17T07:29:40Z
today_2026-12-18_beijing_date_runs_in_latest5=2 (均为昨日schedule延迟至今日凌晨:crawl-ann/fetch-daily)
today_crawl_auction_runs_in_latest5=0 runs_created_after_today_09:30_beijing=0
yesterday_delay_baseline_6550=auction-0930:5h59m crawl-auction:6h49m
today_09:30_main_run_not_yet_appeared_elapsed=1:20:45.798443 within_yesterday_delay_magnitude=True verdict=not_yet_arrived_do_not_dispatch
release_tag=auction status=200 assets_returned=1000
target_asset_count=1
asset name=aucseries_202612.parquet size=1190430 created_at=2026-12-17T15:24:10Z updated_at=2026-12-17T15:24:11Z download_count=2
size_delta_vs_6545=0 updated_changed=False
thickened_metadata=False
content_dates=未核实(本轮只查元数据,未下载资产本体;6545基线dates={2026-12-17} 1/20)
action=check_only_no_dispatch_no_workflow_change
formal_pass=0
```
