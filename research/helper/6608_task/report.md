# 6608_task 冲突合并VALID结果行格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:28 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合并结果行五字段冻结合成8/8仅VALID计入统计INVALID排除不一致项必填 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 合并结果行五字段冻结合成8/8仅VALID计入统计INVALID排除不一致项必填，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=VALID|got=VALID
case2|expect=INVALID|got=INVALID
case3|expect=INVALID_ROW|got=INVALID_ROW
case4|expect=INVALID_ROW|got=INVALID_ROW
case5|expect=INVALID_ROW|got=INVALID_ROW
case6|expect=VALID|got=VALID
case7|expect=INVALID|got=INVALID
case8|expect=INVALID_FIELDS|got=INVALID_FIELDS
synthetic=8/8 result_fields=date,code,lines,conclusion,inconsistencies merge_counted_valid_only=2 invalid_excluded=1
formal_pass=0
```
