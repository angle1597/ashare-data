# 6790_task fetch-daily中间复查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 最新5次运行 | 2026-12-17~12-18 | 只读list-runs | 无入场离场,描述性实查 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 今日18:30北京排期运行仍未出现,最新2026-12-17T16:49:39Z success,延迟不判失败不手动触发,6712/6725不打勾21:00的6745不变 |

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
status 200
auction-0930 2026-12-18T06:53:06Z completed success
crawl-auction 2026-12-18T06:52:18Z completed success
crawl-ann 2026-12-17T16:59:26Z completed success
fetch-daily 2026-12-17T16:49:39Z completed success
crawl-auction 2026-12-17T15:19:09Z completed failure
fetch_daily_latest 2026-12-17T16:49:39Z success today_1830_beijing_run_present=0
note delay_not_failure no_trigger formal_pass=0
```

## 判定
- 今日18:30北京排期运行仍未出现,最新2026-12-17T16:49:39Z success,延迟不判失败不手动触发,6712/6725不打勾21:00的6745不变。
- 描述性实查,未验收益、未立过滤/信号;formal_pass=0,无过线候选,不打扰用户选股。
