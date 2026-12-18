# 6740_task 6712/6725收口实查（18:30后）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 见output.txt | 2026-12-17~12-18 | 主板3190;isST非PIT未核实 | 观察/实查不下单 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 见output | 未跑 | 18:30后实查fetch-daily今日运行未出现(最新仍12-17T16:49Z北京12-18 00:49 success)延迟不判失败,daily_bs资产195219878B updated北京12-18 04:57未变厚,无403/429,6712/6725待晚间复查不打勾 |

可复跑命令: `python3 run.py`

## 输出
```
list-runs status 200
auction-0930 2026-12-18T06:53:06Z completed success 50243565866 schedule
crawl-auction 2026-12-18T06:52:18Z completed success 50243461402 schedule
crawl-ann 2026-12-17T16:59:26Z completed success 50107888961 schedule
fetch-daily 2026-12-17T16:49:39Z completed success 50105841889 schedule
crawl-auction 2026-12-17T15:19:09Z completed failure 50086698531 schedule
fetch-daily今日(>=2026-12-18T10:30Z)运行数 0
release data-latest updated 2026-12-17T20:57:23Z
daily_bs.parquet 195219878 2026-12-17T20:57:23Z sha256:63350721291bfbcb1fe001b78f443f82db6691e3814235a5de6a4dbd2e75efb7
meta.csv 132572 2026-12-17T20:57:16Z sha256:bcc781297dfcdd929ba68490d4b7f183753a916d88075ca988025e8b6ab1d3bf
formal_pass=0
```
formal_pass=0；无新过线候选；62/548/632纸面HOLD 0/30；不下单。上一运行延迟约6h19m（6723），今日运行未出现与延迟一致，不判失败、不手动触发；6712/6725/6714/6726/6729/6741待晚间复查后收口。
