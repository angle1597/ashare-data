# 6820_task fetch-daily中间复查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 见output | 2026-12-18 | 主板落盘3190只;isST缺失;名称/真实封板未核实 | 描述性实查不下单 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 今日fetch-daily仍未出现最新2026-12-17T16:49:39Z success,6712/6725不打勾21:00的6745不变 |

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
status=200 list_runs_top5=auction-0930/crawl-auction/crawl-ann/fetch-daily/crawl-auction
fetch_daily_latest_created=2026-12-17T16:49:39Z conclusion=success run_id=50105841889
fetch_daily_today_2026-12-18=absent_in_top5
note delay_not_failure no_manual_trigger formal_pass=0
```

## 判定
- 今日fetch-daily仍未出现最新2026-12-17T16:49:39Z success,6712/6725不打勾21:00的6745不变。
- 描述性/状态实查,未验策略收益、未立过滤/信号;formal_pass=0,无过线候选,不打扰用户选股。62/548/632纸面HOLD 0/30,isST缺口未解封。
