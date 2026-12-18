# 6550_task crawl-auction今日零运行触发诊断

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 最近5次workflow runs+工作流文件（非交易样本） | 实查2026-12-18 10:38-10:45北京 | 竞价采集链路，无isST口径 | 应为北京09:30主跑/16:30补跑 | 未跑收益 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | cron时区无误、昨日schedule延迟约6-7小时，今日零运行系平台调度延迟/丢弃相容、原因未核实，只诊断不改工作流 |

可复跑命令: `python3 run.py`（经 gh_pat.py 只读拉工作流文件与最近 runs，403/429立停）

## 判定

机制：96项积累依赖逐日竞价快照追加（6545：资产仍1/20、今日crawl-auction运行0次）。

- 配置无误：`crawl-auction.yml` schedule 为 UTC `30 1 * * 1-5`（北京09:30周一至周五）与 `30 8 * * 1-5`（北京16:30补跑，upsert去重），另有 workflow_dispatch 与 concurrency 组（cancel-in-progress=false）。2026-12-18为周五，主跑时点已过约1小时。
- 延迟证据：昨日 crawl-auction 运行 created_at=2026-12-17T15:19:09Z（北京23:19），相对16:30补跑时点延迟6h49m且结论failure；同日 auction-0930 created_at=07:29:40Z（北京15:29），相对09:30时点延迟5h59m。两条独立工作流同日均小时级延迟，指向平台 schedule 排队/丢弃而非本仓 cron 写错；平台侧确切原因未核实，不下定论。
- 今日状态：最近5次 runs 最新仍为昨日 crawl-ann（2026-12-17T16:59:26Z），今日任何工作流运行0次。按昨日延迟量级，今日09:30主跑可能午后才出现，也可能被丢弃，未核实。
- 最小修复清单（本项只诊断、不改工作流、不手动触发）：①外部定时在北京09:32/16:32以 workflow_dispatch 触发（去重+并发组防重），schedule 降为兜底；②分钟改33分避峰仅次要缓解，解决不了小时级延迟；③每日16:45后核对当日 run 与资产 dates，未变厚告警留痕；④与6540 fetch静默抹历史修复同批落地，否则触发越勤风险越大。

formal_pass=0。

## output.txt

```
checked_at_beijing=2026-12-18 10:38-10:45
workflow=crawl-auction schedule_cron_utc=["30 1 * * 1-5","30 8 * * 1-5"] beijing=["09:30 Mon-Fri","16:30 Mon-Fri"]
workflow_dispatch_available=True concurrency_group=crawl-auction cancel_in_progress=false
today=2026-12-18 Friday runs_today_in_latest5=0 latest_run_overall=crawl-ann 2026-12-17T16:59:26Z
yesterday_crawl_auction id=50086698531 created_at=2026-12-17T15:19:09Z beijing=23:19 schedule_16:30_beijing delay_vs_08:30Z=6h49m conclusion=failure
yesterday_auction_0930 id=50001184346 created_at=2026-12-17T07:29:40Z beijing=15:29 schedule_09:30_beijing delay_vs_01:30Z=5h59m conclusion=success
diagnosis=cron表达式与时区换算无误(UTC 01:30=北京09:30);昨日两条同刻/同日schedule均延迟约6-7小时才创建,今日09:30主跑至10:38未出现与平台schedule延迟/丢弃相容,平台侧原因未核实
fix_minimal=[1.不依赖GitHub schedule准点:外部定时(本地cron)在北京09:32/16:32用workflow_dispatch触发crawl-auction(upsert去重+concurrency组防重),schedule保留作兜底;2.避开整点/半点高峰分钟改33分仅为次要缓解不能解决小时级延迟;3.每日16:45后核对当日run created_at与资产dates,无run或dates未变厚即告警留痕;4.6540 fetch静默抹历史修复与触发修复同批做,否则触发越勤抹历史风险越大]
action=diagnose_only_no_workflow_change_no_dispatch
formal_pass=0
```
