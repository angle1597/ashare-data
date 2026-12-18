# 6605_task 96项历史被抹STOP告警行格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:28 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | STOP告警行五字段冻结合成8/8缺12-17触发STOP顺延拒绝未到16:45不实查 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- STOP告警行五字段冻结合成8/8缺12-17触发STOP顺延拒绝未到16:45不实查，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK|got=OK
case2|expect=STOP|got=STOP
case3|expect=REJECT_DEFER|got=REJECT_DEFER
case4|expect=INVALID_MISSING|got=INVALID_MISSING
case5|expect=INVALID_REF|got=INVALID_REF
case6|expect=INVALID_DISPOSITION|got=INVALID_DISPOSITION
case7|expect=OK|got=OK
case8|expect=STOP|got=STOP
synthetic=8/8 stop_alert_fields=line,dates,missing,disposition,review_ref defer_rejected=1 not_yet_1645_no_live_check=1
formal_pass=0
```
