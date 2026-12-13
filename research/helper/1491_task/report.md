# 1491 冷门Q1老段双峰间隙内5样本构成登记

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28（快6、慢22；间隙内5、带外23） | depth间隙(-0.0754,-0.0621)，宽0.0133；快lag<=61、慢lag>=166 | 不适用：仅登记既有28行(seed,age,lag,depth)，无股票宇宙筛选 | 不适用：无交易、无入场离场 | 不适用：无交易，不计成本 | 不适用：无终值序列 | 不适用：无净值序列 | 不适用：非收益分段检验，仅快/慢簇对照 | 不适用：同一年末seed样本，无逐年序列 | 不适用：无周收益 | 不适用：带外样本仅作构成对照，不做差值t检验 | 不适用：无策略、无样本外检验 | 间隙内5样本为快2慢3，只登记不升级、无过线。 |

可复跑命令：`python3 run.py > output.txt`（在本目录执行，自包含离线）

## 输入与口径

- 输入：`/tmp/helper1490/1486_run.py` 中28行 `rows (seed,age,lag,depth)` 原样复制进 `run.py`，未改数值。
- 间隙：depth ∈ (-0.0754,-0.0621) 为间隙内；depth <= -0.0754 为间隙下（below），depth >= -0.0621 为间隙上（above）。
- 簇：快 lag<=61 共6，慢 lag>=166 共22；28行无中间lag。
- 中位为样本中位数（偶数个取中间两数均值），范围为 [最小,最大]。
- seed非独立（同一年末，n_fast=6），本项只登记构成，不升级、无过线，不作显著性推断。
- 试验计数：parameter_sets_tried=1（间隙/簇划分继承既有口径，无参数搜索）。

## 间隙内5样本逐样本表（按depth升序）

| 簇 | seed | age | lag | depth | 距间隙下沿 | 距间隙上沿 |
|---|---:|---:|---:|---:|---:|---:|
| slow | 8 | 203 | 166 | -0.0741 | 0.0013 | 0.0120 |
| fast | 12 | 202 | 57 | -0.0713 | 0.0041 | 0.0092 |
| slow | 3 | 205 | 181 | -0.0651 | 0.0103 | 0.0030 |
| slow | 11 | 199 | 182 | -0.0639 | 0.0115 | 0.0018 |
| fast | 24 | 218 | 60 | -0.0622 | 0.0132 | 0.0001 |

间隙内汇总（笔数、lag/age/depth中位与范围）：

| 组 | n | lag中位 | lag范围 | age中位 | age范围 | depth中位 | depth范围 |
|---|---:|---:|---|---:|---|---:|---|
| inside_all | 5 | 166.0 | [57,182] | 203.0 | [199,218] | -0.0651 | [-0.0741,-0.0622] |
| inside_fast | 2 | 58.5 | [57,60] | 210.0 | [202,218] | -0.0668 | [-0.0713,-0.0622] |
| inside_slow | 3 | 181.0 | [166,182] | 203.0 | [199,205] | -0.0651 | [-0.0741,-0.0639] |

## 带外23样本对照（快/慢 × 间隙下/上）

| 组 | n | lag中位 | lag范围 | age中位 | age范围 | depth中位 | depth范围 |
|---|---:|---:|---|---:|---|---:|---|
| outside_fast_below | 0 | NA | NA | NA | NA | NA | NA |
| outside_fast_above | 4 | 60.0 | [51,61] | 203.5 | [202,219] | -0.0556 | [-0.0618,-0.0413] |
| outside_slow_below | 16 | 182.0 | [181,208] | 205.0 | [199,219] | -0.0965 | [-0.1440,-0.0792] |
| outside_slow_above | 3 | 182.0 | [182,182] | 203.0 | [199,205] | -0.0481 | [-0.0592,-0.0459] |
| outside_fast_all | 4 | 60.0 | [51,61] | 203.5 | [202,219] | -0.0556 | [-0.0618,-0.0413] |
| outside_slow_all | 19 | 182.0 | [181,208] | 205.0 | [199,219] | -0.0884 | [-0.1440,-0.0459] |
| outside_below_all | 16 | 182.0 | [181,208] | 205.0 | [199,219] | -0.0965 | [-0.1440,-0.0792] |
| outside_above_all | 7 | 61.0 | [51,182] | 203.0 | [199,219] | -0.0514 | [-0.0618,-0.0413] |
| outside_all | 23 | 182.0 | [51,208] | 205.0 | [199,219] | -0.0835 | [-0.1440,-0.0413] |

读法（只登记）：带外快样本4个全在间隙上、间隙下为0；带外慢样本19个中16个在间隙下、3个在间隙上。间隙内快样本lag中位58.5、慢样本181.0，与各自带外lag中位60.0/182.0接近；age中位间隙内快210.0、慢203.0，带外快203.5、慢205.0，样本太小不作推断。

## 间隙内占各簇比例

- 快：inside_fast=2/6=0.3333；带外 outside_fast=4/6=0.6667。
- 慢：inside_slow=3/22=0.1364；带外 outside_slow=19/22=0.8636。
- 全体：inside_all=5/28=0.1786。
- 间隙内构成：快2/5=0.4000，慢3/5=0.6000。

## 结论

间隙内5样本为快2（seed12/24）慢3（seed8/3/11），占快簇0.3333、慢簇0.1364；带外23样本为快上4、慢下16、慢上3、快下0。只登记不升级、无过线；seed非独立。

## output.txt 原样

```text
N1491 total=28 fast_lag_le61=6 slow_lag_ge166=22 gap=(-0.0754,-0.0621) width=0.0133 n_inside=5 n_outside=23
INSIDE1491 cluster=slow seed=8 age=203 lag=166 depth=-0.0741 dist_to_lo=0.0013 dist_to_hi=0.0120
INSIDE1491 cluster=fast seed=12 age=202 lag=57 depth=-0.0713 dist_to_lo=0.0041 dist_to_hi=0.0092
INSIDE1491 cluster=slow seed=3 age=205 lag=181 depth=-0.0651 dist_to_lo=0.0103 dist_to_hi=0.0030
INSIDE1491 cluster=slow seed=11 age=199 lag=182 depth=-0.0639 dist_to_lo=0.0115 dist_to_hi=0.0018
INSIDE1491 cluster=fast seed=24 age=218 lag=60 depth=-0.0622 dist_to_lo=0.0132 dist_to_hi=0.0001
SUMMARY1491 inside_all n=5 lag_med=166.0 lag_range=[57,182] age_med=203.0 age_range=[199,218] depth_med=-0.0651 depth_range=[-0.0741,-0.0622]
SUMMARY1491 inside_fast n=2 lag_med=58.5 lag_range=[57,60] age_med=210.0 age_range=[202,218] depth_med=-0.0668 depth_range=[-0.0713,-0.0622]
SUMMARY1491 inside_slow n=3 lag_med=181.0 lag_range=[166,182] age_med=203.0 age_range=[199,205] depth_med=-0.0651 depth_range=[-0.0741,-0.0639]
SUMMARY1491 outside_fast_below n=0 lag_med=NA lag_range=NA age_med=NA age_range=NA depth_med=NA depth_range=NA
SUMMARY1491 outside_fast_above n=4 lag_med=60.0 lag_range=[51,61] age_med=203.5 age_range=[202,219] depth_med=-0.0556 depth_range=[-0.0618,-0.0413]
SUMMARY1491 outside_slow_below n=16 lag_med=182.0 lag_range=[181,208] age_med=205.0 age_range=[199,219] depth_med=-0.0965 depth_range=[-0.1440,-0.0792]
SUMMARY1491 outside_slow_above n=3 lag_med=182.0 lag_range=[182,182] age_med=203.0 age_range=[199,205] depth_med=-0.0481 depth_range=[-0.0592,-0.0459]
SUMMARY1491 outside_fast_all n=4 lag_med=60.0 lag_range=[51,61] age_med=203.5 age_range=[202,219] depth_med=-0.0556 depth_range=[-0.0618,-0.0413]
SUMMARY1491 outside_slow_all n=19 lag_med=182.0 lag_range=[181,208] age_med=205.0 age_range=[199,219] depth_med=-0.0884 depth_range=[-0.1440,-0.0459]
SUMMARY1491 outside_below_all n=16 lag_med=182.0 lag_range=[181,208] age_med=205.0 age_range=[199,219] depth_med=-0.0965 depth_range=[-0.1440,-0.0792]
SUMMARY1491 outside_above_all n=7 lag_med=61.0 lag_range=[51,182] age_med=203.0 age_range=[199,219] depth_med=-0.0514 depth_range=[-0.0618,-0.0413]
SUMMARY1491 outside_all n=23 lag_med=182.0 lag_range=[51,208] age_med=205.0 age_range=[199,219] depth_med=-0.0835 depth_range=[-0.1440,-0.0413]
SHARE1491 inside_fast=2/6=0.3333 inside_slow=3/22=0.1364 inside_all=5/28=0.1786 inside_composition_fast=2/5=0.4000 inside_composition_slow=3/5=0.6000 outside_fast=4/6=0.6667 outside_slow=19/22=0.8636
NOTE1491 seeds not independent (same year-end, n_fast=6); gap-inside composition registry only, no upgrade, no pass.
TRIALS1491 parameter_sets_tried=1 (gap/clusters inherited, no search)
```
