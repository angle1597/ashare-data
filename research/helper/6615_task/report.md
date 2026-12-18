# 6615_task 96项STOP登记表与告警行对账合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:47 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | STOP登记与告警逐键对账合成8/8任一单边多出INVALID未到16:45不实查 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- STOP登记与告警逐键对账合成8/8任一单边多出INVALID未到16:45不实查，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=VALID|got=VALID
case2|expect=VALID|got=VALID
case3|expect=VALID|got=VALID
case4|expect=INVALID_REG_ONLY|got=INVALID_REG_ONLY
case5|expect=INVALID_ALERT_ONLY|got=INVALID_ALERT_ONLY
case6|expect=INVALID_REG_ONLY|got=INVALID_REG_ONLY
case7|expect=INVALID_ALERT_ONLY|got=INVALID_ALERT_ONLY
case8|expect=INVALID_DUP|got=INVALID_DUP
synthetic=8/8 key=line+missing_set single_side_extra=INVALID no_live_check_before_1645=1
formal_pass=0
```
