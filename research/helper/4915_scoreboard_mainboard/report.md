# 4915 评分板首采台账主板/非主板拆分（续4647/4689）

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 42行/0周 |
| 区间 | 2026-12-16盘前版 |
| 宇宙与ST/退市口径 | 主板、含退市、剔真实ST（点时isST，缺失fail-closed） |
| 入场与离场时点 | HOLD（只采集/计数，不交易） |
| 成本0.25%/0.5%/1% | HOLD/HOLD/HOLD（不测收益） |
| 终值中位p10p90 | HOLD（不测收益） |
| 最大回撤 | HOLD |
| 两段 | HOLD |
| 逐年 | HOLD |
| 按周等权t值 | HOLD |
| 对照组及差值t | HOLD |
| 滚动样本外 | HOLD |
| 结论一句 | 4915首采台账主板拆分：42行中主板39行、非主板3行，<60排除主板26行，非主板不进主板台账，formal_pass=0 |

可复跑命令：python research/helper/4915_scoreboard_mainboard/run.py

机制：主板纪律下创业板行不得混入主板排除台账，否则日后交叉计数污染。只计数不测收益，评分只作排除。

## 脚本输出

```
rows_total=42 mainboard=39 non_mainboard=3
non_mainboard_rows=华昌达300278:65.5,华阳智能301502:48,尚水智能301513:48
lt60_total=28 lt60_mainboard=26 lt60_non_mainboard=2
ge60_mainboard=13
formal_pass=0
```
