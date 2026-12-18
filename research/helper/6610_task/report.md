# 6610_task 96项STOP告警行登记去重守卫合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:38 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | STOP告警登记键line+missing集合合成8/8重复登记拒绝告警缺登记无效未到16:45不实查 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- STOP告警登记键line+missing集合合成8/8重复登记拒绝告警缺登记无效未到16:45不实查，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK|got=OK
case2|expect=REJECT_DUP_ALERT|got=REJECT_DUP_ALERT
case3|expect=INVALID_UNREGISTERED|got=INVALID_UNREGISTERED
case4|expect=INVALID_ORPHAN_REGISTRY|got=INVALID_ORPHAN_REGISTRY
case5|expect=REJECT_DUP_REGISTRY|got=REJECT_DUP_REGISTRY
case6|expect=OK|got=OK
case7|expect=INVALID_UNREGISTERED|got=INVALID_UNREGISTERED
case8|expect=OK|got=OK
synthetic=8/8 registry_key=line+missing_set dup_rejected=1 unregistered_invalid=1 not_yet_1645_no_live_check=1
formal_pass=0
```
