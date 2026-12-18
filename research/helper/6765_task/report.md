# HELPER 6765：fetch-daily 19:07中间复查

- 机制=6745待21:00，中间复查防提前出现漏记；只读list-runs，延迟不判失败不手动触发，403/429停记。
- formal_pass=0，无新过线候选，62/548/632纸面HOLD 0/30。

## 实测 output.txt

```
HELPER 6765 fetch-daily 19:07中间复查
exit=0
status=200
auction-0930 created=2026-12-18T06:53:06Z status=completed conclusion=success id=50243565866
crawl-auction created=2026-12-18T06:52:18Z status=completed conclusion=success id=50243461402
crawl-ann created=2026-12-17T16:59:26Z status=completed conclusion=success id=50107888961
fetch-daily created=2026-12-17T16:49:39Z status=completed conclusion=success id=50105841889
crawl-auction created=2026-12-17T15:19:09Z status=completed conclusion=failure id=50086698531
fetch/daily in latest5: 1
判定: 最新运行仍为auction-0930(2026-12-18T06:53:06Z success)则fetch-daily今日未出现,6712/6725不打勾,21:00的6745不变;无403/429证据(status200)
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（实查） | 2026-12-18 | 主板落盘，isST缺失未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 见实测，formal_pass=0 |
