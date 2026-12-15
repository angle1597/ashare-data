# 4603 公告催化窄门复核（续4593）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 新样本0 | 已分类止2026-11，12月未分类 | 主板含退市，点时isST fail-closed | 未入场 | 未核实/未核实/未核实 | 未核实（新样本） | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 无新已分类样本HOLD，formal_pass=0 |

可复跑命令：`python research/helper/4603_topic/run.py`

机制：控股权变更/业绩预增等硬催化改变估值锚、低位冷票筹码轻，资金重定价可能10日+50%；但既有46/422两格已测0/5，本轮新已分类样本0（止202611、12月raw未分类、10日窗未成熟），不新增扫参trial_count=0，HOLD。

## output.txt（原样）

```
prereg 46_ann_narrow_prereg.md exists=True bytes=2721
prereg 422_anncatalyst_lowfirst_prereg.md exists=True bytes=2164
classified_files=77 max_month=ann_classified_202611.parquet
dec_raw_exists=True bytes=473173 classified_dec=False
pyarrow_available=False
cache days=2020-09-28..2026-12-08 n_days=1500 syms=3446
bs_isST days=2020-09-28..2026-12-08 n_days=1500 syms=3446
prior46 ctrl_change terminal_median=0.0484 p10=0.0386 seg21_23=0.1431 seg24_26=0.3825
prior46 earn_up terminal_median=0.371 p10=0.2284 seg21_23=0.5123 seg24_26=0.7511
prior422 A_hold5 median=0.2633 hit10_50pct=0.0098 pass_count=0/5
new_classified_sample=0 max_month=ann_classified_202611.parquet reason=none_beyond_202611_dec_raw_unclassified
trial_count=0 verdict=HOLD formal_pass=0
```
