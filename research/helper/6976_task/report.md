# HELPER 6976：12-21三线判定结果行格式冻结

- 冻结结果行字段 line/date/state/reason：line∈{scoreboard,w4,auc96}，state∈{RUN,HOLD}。
- HOLD 必带非空 reason；RUN 的 reason 必须为空（不得带 HOLD reason）；未知 line/state 一律 INVALID 只留痕。
- 合成演练 5/5，不采集、不下单；formal_pass=0。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
{'line': 'w4', 'date': '2026-12-21', 'state': 'RUN', 'reason': ''} -> OK expected OK
{'line': 'scoreboard', 'date': '2026-12-21', 'state': 'HOLD', 'reason': 'stale_edition'} -> OK expected OK
{'line': 'auc96', 'date': '2026-12-21', 'state': 'HOLD', 'reason': ''} -> INVALID expected INVALID
{'line': 'w4', 'date': '2026-12-21', 'state': 'RUN', 'reason': 'missing_open'} -> INVALID expected INVALID
{'line': 'unknown', 'date': '2026-12-21', 'state': 'RUN', 'reason': ''} -> INVALID expected INVALID
synthetic=5/5 fields=line,date,state,reason formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/21 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
