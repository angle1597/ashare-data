# 1486 冷门Q1老段双峰 depth IQR 间隙最近邻登记（只登记不升级）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本 | rows 28（seed,age,lag,depth），源自 1481 run.py；快簇 lag≤61 n=6，慢簇 lag≥166 n=22；种子非独立（同一年末） |
| 区间 | 不适用：本项为已登记 rows 的间隙最近邻描述统计，无新回测区间；原始区间未核实 |
| 宇宙/ST | 不适用：沿用上游冷门Q1老段口径，本项未重筛；point-in-time isST 未核实 |
| 入场/离场 | 不适用：无交易模拟，仅 depth 间隙两侧最近样本与 age 对照 |
| 三档成本 | 不适用：无收益计算，0.5%/0.7%/1% 均未核实 |
| 终值中位/p10/p90 | 不适用：无终值；depth IQR 快 [-0.0621,-0.0535] / 慢 [-0.0993,-0.0754]（1481），间隙区间 (-0.0754,-0.0621) 宽 0.0133 |
| 回撤 | 不适用：无净值曲线 |
| 两段（2021–23 / 2024–26） | 不适用：rows 无分段收益 |
| 逐年 | 不适用：同上 |
| 周 t | 不适用：无周收益序列 |
| 对照及差 t | 对照为间隙两侧最近样本的 age 差；差 t 不适用（描述统计，无独立样本推断） |
| 滚动 OOS | 不适用：无模型拟合 |
| 结论一句 | IQR 间隙 (-0.0754,-0.0621) 内实际落有 5 个样本（快 2、慢 3），跨簇最近对 depth 仅差 0.0006——间隙是分位带边缘而非样本空带，只登记不升级、无过线。 |

## 方法

- 簇、间隙边缘（快 q25=-0.0621、慢 q75=-0.0754，四舍五入至 4 位）继承 1481，脚本复算一致；未做任何搜索/调参。
- 快簇 depth 最小 3 个、慢簇 depth 最大 3 个逐个列 seed/age/lag/depth 及到间隙、到两边缘距离；另列每条边缘两侧最近实际样本（全 28 条）。
- 间隙内样本：严格满足 -0.0754 < depth < -0.0621 者，逐个列簇归属。
- 跨簇最近邻：全部 6×22 对 |depth 差| 取最小 3 对，并对照 age 差。

## 结果（数字原样复制 output.txt）

```
N1486 total=28 fast_le61=6 slow_ge166=22
GAP1486 interval=(-0.0754,-0.0621) width=0.0133 recomputed_fast_q25=-0.0621 recomputed_slow_q75=-0.0754
NEAR1486 fast_smallest cluster=fast seed=12 age=202 lag=57 depth=-0.0713 dist_to_gap=0.0000 dist_to_lo_edge=0.0041 dist_to_hi_edge=0.0092
NEAR1486 fast_smallest cluster=fast seed=24 age=218 lag=60 depth=-0.0622 dist_to_gap=0.0000 dist_to_lo_edge=0.0132 dist_to_hi_edge=0.0001
NEAR1486 fast_smallest cluster=fast seed=18 age=202 lag=60 depth=-0.0618 dist_to_gap=0.0003 dist_to_lo_edge=0.0136 dist_to_hi_edge=0.0003
NEAR1486 slow_largest cluster=slow seed=22 age=205 lag=182 depth=-0.0459 dist_to_gap=0.0162 dist_to_lo_edge=0.0295 dist_to_hi_edge=0.0162
NEAR1486 slow_largest cluster=slow seed=25 age=199 lag=182 depth=-0.0481 dist_to_gap=0.0140 dist_to_lo_edge=0.0273 dist_to_hi_edge=0.0140
NEAR1486 slow_largest cluster=slow seed=7 age=203 lag=182 depth=-0.0592 dist_to_gap=0.0029 dist_to_lo_edge=0.0162 dist_to_hi_edge=0.0029
EDGE1486 lo_edge=-0.0754 below cluster=slow seed=19 age=202 lag=206 depth=-0.0792 dist_to_gap=0.0038 dist_to_lo_edge=0.0038 dist_to_hi_edge=0.0171
EDGE1486 lo_edge=-0.0754 above cluster=slow seed=8 age=203 lag=166 depth=-0.0741 dist_to_gap=0.0000 dist_to_lo_edge=0.0013 dist_to_hi_edge=0.0120
EDGE1486 lo_edge age_diff_above_minus_below=+1 depth_span_across_edge=0.0051
EDGE1486 hi_edge=-0.0621 below cluster=fast seed=24 age=218 lag=60 depth=-0.0622 dist_to_gap=0.0000 dist_to_lo_edge=0.0132 dist_to_hi_edge=0.0001
EDGE1486 hi_edge=-0.0621 above cluster=fast seed=18 age=202 lag=60 depth=-0.0618 dist_to_gap=0.0003 dist_to_lo_edge=0.0136 dist_to_hi_edge=0.0003
EDGE1486 hi_edge age_diff_above_minus_below=-16 depth_span_across_edge=0.0004
INSIDE1486 n_inside=5 n_fast_inside=2 n_slow_inside=3 share_of_all=0.1786
INSIDE1486 cluster=slow seed=8 age=203 lag=166 depth=-0.0741 dist_to_gap=0.0000 dist_to_lo_edge=0.0013 dist_to_hi_edge=0.0120
INSIDE1486 cluster=fast seed=12 age=202 lag=57 depth=-0.0713 dist_to_gap=0.0000 dist_to_lo_edge=0.0041 dist_to_hi_edge=0.0092
INSIDE1486 cluster=slow seed=3 age=205 lag=181 depth=-0.0651 dist_to_gap=0.0000 dist_to_lo_edge=0.0103 dist_to_hi_edge=0.0030
INSIDE1486 cluster=slow seed=11 age=199 lag=182 depth=-0.0639 dist_to_gap=0.0000 dist_to_lo_edge=0.0115 dist_to_hi_edge=0.0018
INSIDE1486 cluster=fast seed=24 age=218 lag=60 depth=-0.0622 dist_to_gap=0.0000 dist_to_lo_edge=0.0132 dist_to_hi_edge=0.0001
PAIR1486 rank=1 depth_dist=0.0006 fast_seed=28 fast_age=205 fast_lag=60 fast_depth=-0.0598 slow_seed=7 slow_age=203 slow_lag=182 slow_depth=-0.0592 age_diff_slow_minus_fast=-2
PAIR1486 rank=2 depth_dist=0.0017 fast_seed=24 fast_age=218 fast_lag=60 fast_depth=-0.0622 slow_seed=11 slow_age=199 slow_lag=182 slow_depth=-0.0639 age_diff_slow_minus_fast=-19
PAIR1486 rank=3 depth_dist=0.0021 fast_seed=18 fast_age=202 fast_lag=60 fast_depth=-0.0618 slow_seed=11 slow_age=199 slow_lag=182 slow_depth=-0.0639 age_diff_slow_minus_fast=-3
NOTE1486 seeds not independent (same year-end, n_fast=6); gap nearest-neighbour registry only, no upgrade, no pass.
TRIALS1486 parameter_sets_tried=1 (gap/clusters inherited from 1481, no search)
```

## 解读（登记级）

- 间隙非空带：5/28（0.1786）样本落在间隙内——慢 seed8 (-0.0741)、快 seed12 (-0.0713)、慢 seed3 (-0.0651)、慢 seed11 (-0.0639)、快 seed24 (-0.0622)；即快簇 2/6、慢簇 3/22 的实际 depth 位于两 IQR 带之间，IQR 零重叠不等于样本分离。
- 边缘最近：下边缘 -0.0754 两侧为慢 seed19 (-0.0792，距 0.0038，age 202) 与慢 seed8 (-0.0741，距 0.0013，age 203)，age 差 +1；上边缘 -0.0621 两侧为快 seed24 (-0.0622，距 0.0001，age 218) 与快 seed18 (-0.0618，距 0.0003，age 202)，age 差 -16，跨边缘 depth 跨度仅 0.0004。
- 快最小侧前二（seed12、seed24）与慢最大侧第三（seed7，-0.0592，距间隙上边缘 0.0029）均已越过对侧边缘方向，尾部交叠与 1481 的 p10–p90/min–max 重叠一致。
- 跨簇最近对：快 seed28 (age 205, lag 60, depth -0.0598) 与慢 seed7 (age 203, lag 182, depth -0.0592)，depth 差 0.0006、age 差 -2；次近 0.0017（seed24/seed11，age 差 -19）、0.0021（seed18/seed11，age 差 -3）。最近样本 age 基本同带，age 不解释间隙位置。
- 局限：n_fast=6、种子同年末非独立，间隙边缘由极少数样本决定；本项不做推断、不升级、不构成过线候选。

## 复跑

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-loop-20261213-0957/out/1486_task && python3 run.py
```

## 试验计数

parameter_sets_tried=1（簇与间隙定义全部继承 1481，无搜索、无调参）。
