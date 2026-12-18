# 6617_task 评分榜对账INVALID处置合成演练

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:47 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 评分榜对账INVALID只留痕合成8/8单边多出trigger不一致补登记回填拒绝不采集 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 评分榜对账INVALID只留痕合成8/8单边多出trigger不一致补登记回填拒绝不采集，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK_TRACE|got=OK_TRACE
case2|expect=OK_NEW_ROW|got=OK_NEW_ROW
case3|expect=REJECT_INCONSISTENT|got=REJECT_INCONSISTENT
case4|expect=REJECT_BACKFILL|got=REJECT_BACKFILL
case5|expect=REJECT_BACKFILL|got=REJECT_BACKFILL
case6|expect=REJECT_REJUDGE|got=REJECT_REJUDGE
case7|expect=REJECT_NO_COLLECT|got=REJECT_NO_COLLECT
case8|expect=REJECT_UNKNOWN|got=REJECT_UNKNOWN
synthetic=8/8 invalid_trace_only=1 backfill_register=REJECT no_collect=1
formal_pass=0
```
