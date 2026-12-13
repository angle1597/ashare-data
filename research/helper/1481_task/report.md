# 1481 冷门Q1老段双峰 depth/age 分位带重叠登记（只登记不升级）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本 | rows 28（seed,age,lag,depth_censor），源自 1476 run.py（原 1471 BIMROW）；快簇 lag≤61 n=6，慢簇 lag≥166 n=22；种子非独立（同一年末） |
| 区间 | 不适用：本项为已登记 rows 的分位带重叠描述统计，无新回测区间；原始区间未核实 |
| 宇宙/ST | 不适用：沿用上游冷门Q1老段口径，本项未重筛；point-in-time isST 未核实 |
| 入场/离场 | 不适用：无交易模拟，仅 depth/age 分位带重叠 |
| 三档成本 | 不适用：无收益计算，0.5%/0.7%/1% 均未核实 |
| 终值中位/p10/p90 | 不适用：无终值；depth 中位 快 -0.0608 / 慢 -0.0858，age 中位 快 203.5000 / 慢 204.0000 |
| 回撤 | 不适用：无净值曲线 |
| 两段（2021–23 / 2024–26） | 不适用：rows 无分段收益 |
| 逐年 | 不适用：同上 |
| 周 t | 不适用：无周收益序列 |
| 对照及差 t | 对照为 age 分位带（同簇同带宽定义）；差 t 不适用（描述统计，无独立样本推断） |
| 滚动 OOS | 不适用：无模型拟合 |
| 结论一句 | depth 的 IQR 带快/慢零重叠（间隙 0.0133），而 age 的 IQR 带慢簇完全落在快簇内——双峰分离在 depth 上、age 上不分离，只登记不升级。 |

## 方法

- 簇定义与分位算法（线性插值）沿用 1476，未做任何搜索/调参。
- 带：IQR [q25,q75]、p10–p90、min–max。重叠长度 = max(0, min(hi)−max(lo))；并集长度 = max(hi)−min(lo)；另算重叠占快带宽、占慢带宽、占并集比。
- 二维矩形重叠面积 = depth 重叠长度 × age 重叠长度（同带宽定义）。

## 结果（数字原样复制 output.txt）

```
N1481 total=28 fast_le61=6 slow_ge166=22
OV1481 depth IQR fast=[-0.0621,-0.0535] w_fast=0.0086 slow=[-0.0993,-0.0754] w_slow=0.0239 overlap_len=0.0000 ov_over_fast=0.0000 ov_over_slow=0.0000 union_len=0.0458 ov_over_union=0.0000 gap=0.0133
OV1481 depth p10p90 fast=[-0.0668,-0.0464] w_fast=0.0204 slow=[-0.1034,-0.0597] w_slow=0.0437 overlap_len=0.0071 ov_over_fast=0.3471 ov_over_slow=0.1619 union_len=0.0570 ov_over_union=0.1241 gap=0.0000
OV1481 depth minmax fast=[-0.0713,-0.0413] w_fast=0.0300 slow=[-0.1440,-0.0459] w_slow=0.0981 overlap_len=0.0254 ov_over_fast=0.8467 ov_over_slow=0.2589 union_len=0.1027 ov_over_union=0.2473 gap=0.0000
MED1481 depth fast_med=-0.0608 slow_med=-0.0858 med_diff_slow_minus_fast=-0.0250
OV1481 age IQR fast=[202.0000,214.7500] w_fast=12.7500 slow=[202.0000,205.0000] w_slow=3.0000 overlap_len=3.0000 ov_over_fast=0.2353 ov_over_slow=1.0000 union_len=12.7500 ov_over_union=0.2353 gap=0.0000
OV1481 age p10p90 fast=[202.0000,218.5000] w_fast=16.5000 slow=[199.1000,205.0000] w_slow=5.9000 overlap_len=3.0000 ov_over_fast=0.1818 ov_over_slow=0.5085 union_len=19.4000 ov_over_union=0.1546 gap=0.0000
OV1481 age minmax fast=[202.0000,219.0000] w_fast=17.0000 slow=[199.0000,219.0000] w_slow=20.0000 overlap_len=17.0000 ov_over_fast=1.0000 ov_over_slow=0.8500 union_len=20.0000 ov_over_union=0.8500 gap=0.0000
MED1481 age fast_med=203.5000 slow_med=204.0000 med_diff_slow_minus_fast=+0.5000
AREA1481 IQR rect_overlap_area=0.000000 area_fast=0.109650 area_slow=0.071850 ov_over_fast=0.0000 ov_over_slow=0.0000 ov_over_union=0.0000
AREA1481 p10p90 rect_overlap_area=0.021240 area_fast=0.336600 area_slow=0.257948 ov_over_fast=0.0631 ov_over_slow=0.0823 ov_over_union=0.0370
AREA1481 minmax rect_overlap_area=0.431800 area_fast=0.510000 area_slow=1.962000 ov_over_fast=0.8467 ov_over_slow=0.2201 ov_over_union=0.2116
NOTE1481 seeds not independent (same year-end, n_fast=6); overlap registry only, no upgrade, no pass.
TRIALS1481 parameter_sets_tried=1 (fixed clusters/bands inherited from 1476, no search)
```

## 解读（登记级）

- depth：IQR 零重叠、间隙 0.0133（约为快簇 IQR 宽 0.0086 的 1.5 倍）；放宽到 p10–p90 才出现重叠 0.0071（占快带 0.3471、占并集 0.1241）；min–max 重叠 0.0254（占快带 0.8467）——核心带分离、尾部交叠。
- age 对照：IQR 慢带 [202,205] 完全含于快带 [202,214.75]（重叠占慢带 1.0000、占并集 0.2353）；中位差仅 +0.5000。age 不构成双峰分离维度，快簇 age 带宽大主要由 n=6 中 218/219 两点拉宽。
- 二维 IQR 矩形重叠面积 0.000000，完全由 depth 零重叠决定。
- 局限：n_fast=6、种子同年末非独立，分位带本身噪声大；本项不做推断、不升级、不构成过线候选。

## 复跑

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0947-1213/out/1481_task && python3 run.py
```

## 试验计数

parameter_sets_tried=1（簇与带宽定义全部继承 1476，无搜索、无调参）。
