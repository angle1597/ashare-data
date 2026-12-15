# 4783 62快照canonical目录建置前权限与调度清单核对（续4778）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0交易/0周，只核本地现状 | 核对日2026-12-16；真实canonical文件0 | 主板、点时isST缺失fail-closed | 未测（只核对） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 目录未建、08:30调度与告警无痕迹，HOLD纸面0/30，formal_pass=0 |

## 为何可能10日涨50%（机制假设，未验证）
62冷门池：低位冷门非ST股关注度低、定价滞后，资金回流/题材扩散时10日累积+50%量级为待纸面验证假设；前提是09:25前点时剔ST且假阴性零容忍。若canonical目录/08:30调度/失败告警未就绪，首日即可能迟到或缺失且无人知晓，重叠日计数与纸面0/30全失效，故建置前先核权限与调度清单、只核不建。

## 结果（抄output.txt）
- canonical：`~/workspace/data-3y/name-snapshot` exists=0、is_dir=0、file_count=0；父目录 data-3y exists=1、os.access W/R/X 均=1（可写，但本项不创建）。
- 调度：`~/workspace/goals/goal-4/crons/` exists=1、entry_count=24（daily/hourly/minutely/runonce/weekly）；snapshot/name/0830文件名命中 crons=0、data-3y顶层=0；crons内容含08:30/name-snapshot/snapshot命中=0。清单内无08:30快照调度痕迹。
- 告警：alert/告警文件名命中 crons=0、data-3y顶层=0；crons内容命中=0。清单内无失败告警机制痕迹。
- checklist：dir_ready=0、0830_sched_trace=0、alert_trace=0；action=none_check_only_no_create_no_cron_change，纸面0/30。

可复跑：`python3 research/helper/4783_item/run.py`
未核实：crons目录外真实08:30 cron、已查目录外告警渠道、62机制。无过线候选，未跑分半，formal_pass=0。
