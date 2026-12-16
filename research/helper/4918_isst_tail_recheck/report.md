# 4918 data-3y尾部isST缺口新鲜度复核（续4912）

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 全文件/0周 |
| 区间 | data-3y全段尾部 |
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
| 结论一句 | 4918尾部缺口未清：max=2026-12-15、12-09..15共15957行isST/amount/turnover全缺，62/548/632纸面HOLD 0/30，formal_pass=0 |

可复跑命令：python research/helper/4918_isst_tail_recheck/run.py

机制：isST缺失会让ST票混入候选污染纸面账，缺口未回填前fail-closed。只核覆盖不补数不测收益。

## 脚本输出

```
total_rows=2319620 n_dates=729 min=2023-12-12 max=2026-12-15
date=2026-12-04 rows=3193 miss_isST=0 miss_amount=1 miss_turnover=1
date=2026-12-07 rows=3193 miss_isST=0 miss_amount=1 miss_turnover=1
date=2026-12-08 rows=3192 miss_isST=0 miss_amount=1 miss_turnover=1
date=2026-12-09 rows=3192 miss_isST=3192 miss_amount=3192 miss_turnover=3192
date=2026-12-10 rows=3192 miss_isST=3192 miss_amount=3192 miss_turnover=3192
date=2026-12-11 rows=3191 miss_isST=3191 miss_amount=3191 miss_turnover=3191
date=2026-12-14 rows=3191 miss_isST=3191 miss_amount=3191 miss_turnover=3191
date=2026-12-15 rows=3191 miss_isST=3191 miss_amount=3191 miss_turnover=3191
gap_dates=['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15'] gap_rows=15957
paper_62_548_632=HOLD_0of30_until_backfilled formal_pass=0
```
