# HELPER 6971：12-21三线判定日程冻结

- 三线时序冻结评分榜>W4>96第3日,任一缺数据只HOLD该线不连坐,合成4/4。
- formal_pass=0，无新过线候选，不打扰用户。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
missing=None state={'scoreboard': 'RUN', 'W4': 'RUN', 'auc96_day3': 'RUN'}
missing=scoreboard state={'scoreboard': 'HOLD', 'W4': 'RUN', 'auc96_day3': 'RUN'}
missing=W4 state={'scoreboard': 'RUN', 'W4': 'HOLD', 'auc96_day3': 'RUN'}
missing=auc96_day3 state={'scoreboard': 'RUN', 'W4': 'RUN', 'auc96_day3': 'HOLD'}
order=scoreboard>W4>auc96_day3 no_cross_hold=1 synthetic=4/4 formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/21 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
