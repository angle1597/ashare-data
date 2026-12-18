# HELPER 6983：96项第3日开盘段合格判定口径冻结

- 合格三项：段标识=open、日期戳=当日交易日、行数达阈值（沿 6973 清单口径，阈值未核实前以落盘清单行数为准、缺清单即不合格）。
- 任一不符不计日只标注（segment/date/rows 三项留痕），收盘段永不计日；当前维持 2/20。
- 合成演练 5/5，不采集；formal_pass=0。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
{'segment': 'open', 'date': '2026-12-21', 'rows': 3000, 'manifest_rows': 3000} -> COUNT_DAY3 expected COUNT_DAY3
{'segment': 'close', 'date': '2026-12-21', 'rows': 3000, 'manifest_rows': 3000} -> NOT_COUNT_segment expected NOT_COUNT_segment
{'segment': 'open', 'date': '2026-12-18', 'rows': 3000, 'manifest_rows': 3000} -> NOT_COUNT_date_stamp expected NOT_COUNT_date_stamp
{'segment': 'open', 'date': '2026-12-21', 'rows': 2999, 'manifest_rows': 3000} -> NOT_COUNT_rows expected NOT_COUNT_rows
{'segment': 'open', 'date': '2026-12-21', 'rows': 3000, 'manifest_rows': None} -> NOT_COUNT_rows expected NOT_COUNT_rows
synthetic=5/5 checks=segment,date_stamp,rows_vs_manifest current_auc96=2/20 formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/22 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
