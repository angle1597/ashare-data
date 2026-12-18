# 6613_task 冲突合并统计行格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 12:38 | 不适用（守卫合成） | 不适用 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 合并统计行四字段冻结合成8/8valid_n等于计入集合INVALID不得入集合不跑收益 |

可复跑命令: `python3 run.py`（只打印合成校验，不实查/不采集/不跑收益）

- 合并统计行四字段冻结合成8/8valid_n等于计入集合INVALID不得入集合不跑收益，formal_pass=0。无新过线候选；62/548/632 纸面 HOLD 0/30。

## output.txt

```
case1|expect=OK|got=OK
case2|expect=INVALID_VALID_N|got=INVALID_VALID_N
case3|expect=INVALID_INCLUDED|got=INVALID_INCLUDED
case4|expect=INVALID_INVALID_N|got=INVALID_INVALID_N
case5|expect=INVALID_VALID_N|got=INVALID_VALID_N
case6|expect=INVALID_DUP_CODE|got=INVALID_DUP_CODE
case7|expect=INVALID_FIELDS|got=INVALID_FIELDS
case8|expect=INVALID_INCLUDED_SET|got=INVALID_INCLUDED_SET
synthetic=8/8 stats_fields=date,valid_n,invalid_n,included_codes valid_n_equals_included=1 invalid_excluded=1 no_return_run=1
formal_pass=0
```
