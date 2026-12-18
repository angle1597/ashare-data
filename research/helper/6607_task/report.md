# 6607_task 评分榜判定行登记与复核行去重合成校验

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:28 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 判定登记键date合成8/8双判定拒绝trigger与在册/缺版/403一致不采集 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 判定登记键date合成8/8双判定拒绝trigger与在册/缺版/403一致不采集，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=VALID|got=VALID
case2|expect=VALID|got=VALID
case3|expect=VALID|got=VALID
case4|expect=REJECT_DOUBLE_JUDGE|got=REJECT_DOUBLE_JUDGE
case5|expect=INVALID_TRIGGER|got=INVALID_TRIGGER
case6|expect=INVALID_TRIGGER|got=INVALID_TRIGGER
case7|expect=INVALID_TRIGGER|got=INVALID_TRIGGER
case8|expect=INVALID_TRIGGER|got=INVALID_TRIGGER
synthetic=8/8 registry_key=date double_judge_rejected=1 no_collection=1
formal_pass=0
```
