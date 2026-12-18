# 6616_task 62核对对账INVALID处置合成演练

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:47 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 62对账INVALID只留痕合成8/8次日新行合法重放回填改判手工改账拒绝未到16:40不预判 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 62对账INVALID只留痕合成8/8次日新行合法重放回填改判手工改账拒绝未到16:40不预判，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK_TRACE|got=OK_TRACE
case2|expect=OK_NEW_ROW|got=OK_NEW_ROW
case3|expect=REJECT_SAME_DAY|got=REJECT_SAME_DAY
case4|expect=REJECT_REPLAY|got=REJECT_REPLAY
case5|expect=REJECT_BACKFILL|got=REJECT_BACKFILL
case6|expect=REJECT_MANUAL|got=REJECT_MANUAL
case7|expect=REJECT_MANUAL|got=REJECT_MANUAL
case8|expect=REJECT_UNKNOWN|got=REJECT_UNKNOWN
synthetic=8/8 invalid_trace_only=1 manual_edit=REJECT no_prejudge_before_1640=1
formal_pass=0
```
