# HELPER 6982：评分榜12-21版落盘验收口径冻结

- 验收三项：日期戳=2026-12-21、行数>0 且与落盘清单一致、<60 计数可复算（score<60 行数）。
- 任一不符（旧版日期戳/行数对不上/<60 不可复算）整版 HOLD，排除线当日不判，不借 12-18 版。
- 合成演练 4/4，不采集；formal_pass=0。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
{'date': '2026-12-21', 'rows': 50, 'manifest_rows': 50, 'lt60': 42} -> OK expected OK
{'date': '2026-12-18', 'rows': 50, 'manifest_rows': 50, 'lt60': 42} -> HOLD_stale_edition expected HOLD_stale_edition
{'date': '2026-12-21', 'rows': 49, 'manifest_rows': 50, 'lt60': 42} -> HOLD_row_mismatch expected HOLD_row_mismatch
{'date': '2026-12-21', 'rows': 50, 'manifest_rows': 50, 'lt60': None} -> HOLD_lt60_unverifiable expected HOLD_lt60_unverifiable
synthetic=4/4 checks=date_stamp,rows,lt60_recount any_fail=whole_edition_HOLD formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/22 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
