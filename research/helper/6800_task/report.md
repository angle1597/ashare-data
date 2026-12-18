# 6800_task fetch-daily中间复查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| list-runs最新5条 | 2026-12-18 20:20 | 主板日线;isST缺失fail-closed不作过滤 | 无入场离场,描述性实查 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 今日fetch-daily仍未出现最新2026-12-17T16:49:39Z success,6712/6725不打勾21:00的6745不变 |

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
status 200
auction-0930 2026-12-18T06:53:06Z completed success
crawl-auction 2026-12-18T06:52:18Z completed success
crawl-ann 2026-12-17T16:59:26Z completed success
fetch-daily 2026-12-17T16:49:39Z completed success
crawl-auction 2026-12-17T15:19:09Z completed failure
fetch_daily_today_run= not_seen latest= 2026-12-17T16:49:39Z
note delay_not_failure no_manual_trigger 6745_2100_unchanged formal_pass=0
```

## 判定
- 今日fetch-daily仍未出现最新2026-12-17T16:49:39Z success,6712/6725不打勾21:00的6745不变。
- 描述性实查,未验策略收益、未立过滤/信号;formal_pass=0,无过线候选,不打扰用户选股。
