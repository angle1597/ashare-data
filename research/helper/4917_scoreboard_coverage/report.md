# 4917 评分板42码在data-3y覆盖与isST缺口交叉（续4915）

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 42码/0周 |
| 区间 | 2026-12-01起本地日线 |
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
| 结论一句 | 4917评分板42码本地主板39/42在册（缺3只创业板）、12-08 isST=1共1只、12-09..15在册39只isST全缺交叉HOLD，formal_pass=0 |

可复跑命令：python research/helper/4917_scoreboard_coverage/run.py

机制：台账日后要与日线交叉验证排除效果，代码覆盖/isST缺失先核清，缺口期不造数。只计数不测收益。

## 脚本输出

```
date=2026-12-01 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-02 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-03 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-04 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-07 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-08 board_codes_present=39/42 miss_isST=0 isST1=1
date=2026-12-09 board_codes_present=39/42 miss_isST=39 isST1=0
date=2026-12-10 board_codes_present=39/42 miss_isST=39 isST1=0
date=2026-12-11 board_codes_present=39/42 miss_isST=39 isST1=0
date=2026-12-14 board_codes_present=39/42 miss_isST=39 isST1=0
date=2026-12-15 board_codes_present=39/42 miss_isST=39 isST1=0
missing_codes_2026-12-08=300278,301502,301513
note=latest fail-closed usable date 2026-12-08; 12-09..15 isST missing, board cross-check beyond 12-08 HOLD
formal_pass=0
```
