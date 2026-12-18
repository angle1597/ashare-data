# HELPER 6973：96项第3日执行清单冻结

- 96项第3日三步清单冻结,缺开盘资产HOLD不计日收盘段单列,合成4/4,行数阈值具体值未核实不新设。
- formal_pass=0，无新过线候选，不打扰用户。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
open_rows=None close=False -> HOLD_missing_open_asset count=2/20
open_rows=100 close=True -> counted=True close_listed_separately=True count=3/20
open_rows=100 close=False -> counted=True close_listed_separately=False count=3/20
open_rows=0 close=True -> counted=False close_listed_separately=True count=2/20
steps=open_threshold>close_separate>count_update synthetic=4/4 formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/21 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
