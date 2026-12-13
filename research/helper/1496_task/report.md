# 1496 冷门Q1老段间隙内外age对照登记

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28（间隙内5、带外23=快上4慢下16慢上3快下0） | depth间隙(-0.0754,-0.0621)；快lag<=61、慢lag>=166 | 不适用：仅登记既有28行(seed,age,lag,depth)，无股票宇宙筛选 | 不适用：无交易、无入场离场 | 不适用：无交易，不计成本 | 不适用：无终值序列 | 不适用：无净值序列 | 不适用：非收益分段检验，仅间隙内外age对照 | 不适用：同一年末seed样本，无逐年序列 | 不适用：无周收益 | 不适用：带外三组仅作age构成对照，不做差值t检验 | 不适用：无策略、无样本外检验 | 间隙内age中位203.0与带外三组203.5/205.0/203.0几乎重合、范围全重叠，age不能区分间隙内外，只登记不升级、无过线。 |

可复跑命令：`python3 run.py > output.txt`（在本目录执行，自包含离线）

## 输入与口径

- 输入：1491 三份（`1491_report.md`、`1491_run.py`、`1491_output.txt`）；逐样本 age 在 `1491_run.py` 的 28 行 `rows (seed,age,lag,depth)` 中齐全，原样复制进本项 `run.py` 并注明来源1491，未改数值，无未核实项。
- 间隙 depth ∈ (-0.0754,-0.0621) 为间隙内；带外按簇×间隙下/上分快上/慢下/慢上/快下四格（快下0，继承1491）。
- 中位为样本中位数；Q1/Q3/IQR 为线性插值四分位（小样本仅登记，不作推断）。
- seed非独立样本（同一年末，n_fast=6、间隙内n=5），只登记不升级、无过线，不作显著性推断。
- 试验计数：parameter_sets_tried=1，新参数0（间隙/簇/分组继承1491，无参数搜索）。

## 间隙内5样本age（逐样本，按depth升序）

| 簇 | seed | age | lag | depth |
|---|---:|---:|---:|---:|
| slow | 8 | 203 | 166 | -0.0741 |
| fast | 12 | 202 | 57 | -0.0713 |
| slow | 3 | 205 | 181 | -0.0651 |
| slow | 11 | 199 | 182 | -0.0639 |
| fast | 24 | 218 | 60 | -0.0622 |

## age对照：间隙内 vs 带外三组

| 组 | n | age中位 | age范围[min,max] | Q1 | Q3 | IQR | age升序 |
|---|---:|---:|---|---:|---:|---:|---|
| inside_all（间隙内） | 5 | 203.0 | [199,218] | 202.00 | 205.00 | 3.00 | [199, 202, 203, 205, 218] |
| inside_fast | 2 | 210.0 | [202,218] | 206.00 | 214.00 | 8.00 | [202, 218] |
| inside_slow | 3 | 203.0 | [199,205] | 201.00 | 204.00 | 3.00 | [199, 203, 205] |
| outside_fast_above（快上） | 4 | 203.5 | [202,219] | 202.00 | 208.50 | 6.50 | [202, 202, 205, 219] |
| outside_slow_below（慢下） | 16 | 205.0 | [199,219] | 202.00 | 205.00 | 3.00 | [199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218, 219] |
| outside_slow_above（慢上） | 3 | 203.0 | [199,205] | 201.00 | 204.00 | 3.00 | [199, 203, 205] |
| outside_fast_below（快下） | 0 | NA | NA | NA | NA | NA | NA |
| outside_all（带外全体） | 23 | 205.0 | [199,219] | 202.00 | 205.00 | 3.00 | [199, 199, 200, 202, 202, 202, 202, 202, 203, 203, 203, 205, 205, 205, 205, 205, 205, 205, 205, 205, 218, 219, 219] |

## 间隙内age落入各组范围/IQR的比例

| 对照组 | 落入该组age范围 | 落入该组IQR | 中位差（间隙内−该组） |
|---|---|---|---:|
| 快上 outside_fast_above | 4/5=0.8000 | 3/5=0.6000 | -0.5 |
| 慢下 outside_slow_below | 5/5=1.0000 | 3/5=0.6000 | -2.0 |
| 慢上 outside_slow_above | 4/5=0.8000 | 2/5=0.4000 | +0.0 |
| 带外全体 outside_all | 5/5=1.0000 | 3/5=0.6000 | -2.0 |

读法（只登记）：间隙内age中位203.0，带外快上203.5、慢下205.0、慢上203.0，中位差仅-0.5/-2.0/+0.0；间隙内5个age全部落在慢下与带外全体的范围[199,219]内，4/5落在快上[202,219]与慢上[199,205]内（唯一例外分别是age199与age218）；间隙内慢3个age[199,203,205]与带外慢上3个逐值相同。age分布在间隙内外几乎同形，不能区分间隙内外，不升级为筛选条件。

## 结论

间隙内5样本age中位203.0、范围[199,218]，与带外快上（203.5，[202,219]）、慢下（205.0，[199,219]）、慢上（203.0，[199,205]）全面重叠，落入各组范围比例0.8000–1.0000；age不能区分间隙内外。只登记不升级、无过线；seed非独立样本；新参数0。

## output.txt 原样

```text
N1496 total=28 n_inside=5 n_outside=23 gap=(-0.0754,-0.0621) source=1491_rows
INSIDE1496 cluster=slow seed=8 age=203 lag=166 depth=-0.0741
INSIDE1496 cluster=fast seed=12 age=202 lag=57 depth=-0.0713
INSIDE1496 cluster=slow seed=3 age=205 lag=181 depth=-0.0651
INSIDE1496 cluster=slow seed=11 age=199 lag=182 depth=-0.0639
INSIDE1496 cluster=fast seed=24 age=218 lag=60 depth=-0.0622
AGE1496 inside_all n=5 age_med=203.0 age_range=[199,218] age_q1=202.00 age_q3=205.00 age_iqr=3.00 ages=[199, 202, 203, 205, 218]
AGE1496 inside_fast n=2 age_med=210.0 age_range=[202,218] age_q1=206.00 age_q3=214.00 age_iqr=8.00 ages=[202, 218]
AGE1496 inside_slow n=3 age_med=203.0 age_range=[199,205] age_q1=201.00 age_q3=204.00 age_iqr=3.00 ages=[199, 203, 205]
AGE1496 outside_fast_above n=4 age_med=203.5 age_range=[202,219] age_q1=202.00 age_q3=208.50 age_iqr=6.50 ages=[202, 202, 205, 219]
AGE1496 outside_slow_below n=16 age_med=205.0 age_range=[199,219] age_q1=202.00 age_q3=205.00 age_iqr=3.00 ages=[199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218, 219]
AGE1496 outside_slow_above n=3 age_med=203.0 age_range=[199,205] age_q1=201.00 age_q3=204.00 age_iqr=3.00 ages=[199, 203, 205]
AGE1496 outside_fast_below n=0 age_med=NA age_range=NA age_q1=NA age_q3=NA age_iqr=NA ages=NA
AGE1496 outside_all n=23 age_med=205.0 age_range=[199,219] age_q1=202.00 age_q3=205.00 age_iqr=3.00 ages=[199, 199, 200, 202, 202, 202, 202, 202, 203, 203, 203, 205, 205, 205, 205, 205, 205, 205, 205, 218, 219, 219]
OVERLAP1496 vs=outside_fast_above inside_age_in_range=4/5=0.8000 inside_age_in_iqr=3/5=0.6000 med_diff_inside_minus_group=-0.5
OVERLAP1496 vs=outside_slow_below inside_age_in_range=5/5=1.0000 inside_age_in_iqr=3/5=0.6000 med_diff_inside_minus_group=-2.0
OVERLAP1496 vs=outside_slow_above inside_age_in_range=4/5=0.8000 inside_age_in_iqr=2/5=0.4000 med_diff_inside_minus_group=+0.0
OVERLAP1496 vs=outside_all inside_age_in_range=5/5=1.0000 inside_age_in_iqr=3/5=0.6000 med_diff_inside_minus_group=-2.0
NOTE1496 seeds not independent (same year-end, n_fast=6, n_inside=5); age registry only, no upgrade, no pass; age does not separate inside/outside (see medians/ranges above).
TRIALS1496 parameter_sets_tried=1 new_parameters=0 (gap/clusters/groups inherited from 1491, no search)
```
