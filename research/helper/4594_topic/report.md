# 4594 每日top20赢家共性增量（续4589）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| top20/1日 | 2026-12-01至12-15（10交易日） | 主板3191行，价≥3后2918，isST段缺失未核实 | 事后对照，不入场 | 未核实/未核实/未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | H1-H4样本外可判定0/4 | top1 000721 +80.62%、门槛+32.42%，只观察不追涨，formal_pass=0 |

可复跑命令：`python research/helper/4594_topic/run.py`

最新日12-15 top20与上批一致（top1 000721 +80.62%，rank20门槛+32.42%，中位+43.20%）；同日一致性不算验证，trials_added=0。

## output.txt（原样）

```
latest_date=2026-12-15 base_date_10td_ago=2026-12-01 trading_days_total=729
funnel universe_rows_latest=3191 joined=3190 price_ge3=2918 top20=20
rank1 code=000721 close=9.97 ret10=+0.8062 isST=nan
rank2 code=002268 close=23.3 ret10=+0.7479 isST=nan
rank3 code=603370 close=36.58 ret10=+0.6258 isST=nan
rank4 code=002086 close=6.68 ret10=+0.5718 isST=nan
rank5 code=603112 close=23.4 ret10=+0.5405 isST=nan
rank6 code=000555 close=13.95 ret10=+0.5097 isST=nan
rank7 code=603080 close=27.58 ret10=+0.4860 isST=nan
rank8 code=002467 close=6.15 ret10=+0.4748 isST=nan
rank9 code=000888 close=15.92 ret10=+0.4741 isST=nan
rank10 code=603880 close=8.7 ret10=+0.4404 isST=nan
rank11 code=600797 close=9.14 ret10=+0.4237 isST=nan
rank12 code=002017 close=15.67 ret10=+0.3722 isST=nan
rank13 code=600356 close=11.98 ret10=+0.3660 isST=nan
rank14 code=603915 close=18.65 ret10=+0.3613 isST=nan
rank15 code=600719 close=7.46 ret10=+0.3514 isST=nan
rank16 code=600933 close=17.59 ret10=+0.3500 isST=nan
rank17 code=003013 close=24.59 ret10=+0.3364 isST=nan
rank18 code=600171 close=25.54 ret10=+0.3281 isST=nan
rank19 code=603191 close=13.45 ret10=+0.3251 isST=nan
rank20 code=603357 close=6.29 ret10=+0.3242 isST=nan
top1_ret10=+0.8062 top20_median_ret10=+0.4320 threshold_rank20=+0.3242
hypotheses_H1_H4=同日一致性不算验证 oos_judgeable=0/4 trials_added=0 verdict=OBSERVE_ONLY formal_pass=0
```
