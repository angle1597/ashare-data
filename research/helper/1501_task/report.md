# 1501 冷门Q1老段间隙内外age重叠系数登记

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28（间隙内5、带外23=快上4慢下16慢上3快下0） | depth间隙(-0.0754,-0.0621)；快lag<=61、慢lag>=166 | 不适用：仅登记既有28行(seed,age,lag,depth)，无股票宇宙筛选 | 不适用：无交易、无入场离场 | 不适用：无交易，不计成本 | 不适用：无终值序列 | 不适用：无净值序列 | 不适用：非收益分段检验，仅间隙内外age范围重叠构成 | 不适用：同一年末seed样本，无逐年序列 | 不适用：无周收益 | 不适用：带外三组仅作age范围重叠对照，不做差值t检验 | 不适用：无策略、无样本外检验 | 间隙内age范围[199,218]与带外三组重叠系数0.9412/1.0000/1.0000、Jaccard 0.8000/0.9500/0.3158，age范围几乎被带外覆盖，只登记不升级、无过线。 |

可复跑命令：`python3 run.py > output.txt`（在本目录执行，自包含离线）

## 输入与口径

- 输入：1496 三份（`run.py`/`report.md`/`output.txt`）；28 行 `rows (seed,age,lag,depth)`、间隙 depth ∈ (-0.0754,-0.0621)、快 lag<=61 / 慢 lag>=166 及带外快上/慢下/慢上分组定义原样继承，未改数值，无未核实项。
- 范围长度 = max−min（连续跨度）；交集长度 = 两范围交集的 max−min（无交集记0）；并集长度 = 两范围并集跨度 max−min；Jaccard = 交集长度/并集长度；重叠系数 = 交集长度/两范围中较小者长度。落入比例按闭区间 [min,max] 逐样本计数。
- seed非独立样本（同一年末，n_fast=6、间隙内n=5），只登记不升级、无过线，不作显著性推断。
- 试验计数：parameter_sets_tried=1，新参数0（rows/间隙/分组继承1496，无参数搜索）。

## 间隙内5样本age范围

- ages=[199, 202, 203, 205, 218]，age_range=[199,218]，range_len=19；seeds_by_age=[(199, 11), (202, 12), (203, 8), (205, 3), (218, 24)]（(age,seed)）。

## 逐组重叠构成：间隙内 [199,218]（长19） vs 带外三组

| 组 | n | ages | 范围 | 范围长 | 交集 | 交长 | 并集 | 并长 | Jaccard | 重叠系数（交/较小长） |
|---|---:|---|---|---:|---|---:|---|---:|---|---|
| 快上 outside_fast_above | 4 | [202, 202, 205, 219] | [202,219] | 17 | [202,218] | 16 | [199,219] | 20 | 16/20=0.8000 | 16/17=0.9412 |
| 慢下 outside_slow_below | 16 | [199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218, 219] | [199,219] | 20 | [199,218] | 19 | [199,219] | 20 | 19/20=0.9500 | 19/19=1.0000 |
| 慢上 outside_slow_above | 3 | [199, 203, 205] | [199,205] | 6 | [199,205] | 6 | [199,218] | 19 | 6/19=0.3158 | 6/6=1.0000 |

| 组 | 间隙内落入该组范围 | 间隙内在外 (age,seed) | 反向：该组落入间隙内范围[199,218] | 该组在外 (age,seed) |
|---|---|---|---|---|
| 快上 outside_fast_above | 4/5=0.8000，ages_in=[202, 203, 205, 218] | [(199, 11)] | 3/4=0.7500，ages_in=[202, 202, 205] | [(219, 1)] |
| 慢下 outside_slow_below | 5/5=1.0000，ages_in=[199, 202, 203, 205, 218] | [] | 15/16=0.9375，ages_in=[199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218] | [(219, 13)] |
| 慢上 outside_slow_above | 4/5=0.8000，ages_in=[199, 202, 203, 205] | [(218, 24)] | 3/3=1.0000，ages_in=[199, 203, 205] | [] |

读法（只登记）：与慢下比，间隙内范围[199,218]被慢下[199,219]全覆盖，重叠系数1.0000、Jaccard 0.9500，间隙内5/5落入、反向15/16落入（仅seed13 age219在外）；与快上比，交集[202,218]长16，重叠系数0.9412、Jaccard 0.8000，双方各一个端点样本在外（间隙内seed11 age199、快上seed1 age219）；与慢上比，慢上范围[199,205]长6全在间隙内范围内，重叠系数1.0000但Jaccard仅0.3158（慢上范围窄、间隙内有seed24 age218拉长并集），间隙内4/5落入、反向3/3落入。重叠系数高主要由范围包含关系驱动，不构成age区分间隙内外的证据，不升级为筛选条件。

## 结论

间隙内age范围[199,218]（长19）与带外快上/慢下/慢上的交长16/19/6、并长20/20/19、Jaccard 0.8000/0.9500/0.3158、重叠系数0.9412/1.0000/1.0000；间隙内落入各组比例0.8000/1.0000/0.8000，反向落入比例0.7500/0.9375/1.0000。只登记不升级、无过线；seed非独立样本；新参数0。

## output.txt 原样

```text
N1501 total=28 n_inside=5 n_outside=23 gap=(-0.0754,-0.0621) source=1496_rows
INSIDE1501 n=5 ages=[199, 202, 203, 205, 218] age_range=[199,218] range_len=19 seeds_by_age=[(199, 11), (202, 12), (203, 8), (205, 3), (218, 24)]
GROUP1501 outside_fast_above n=4 ages=[202, 202, 205, 219] age_range=[202,219] range_len=17
OVERLAP1501 vs=outside_fast_above inter_range=[202,218] inter_len=16 union_range=[199,219] union_len=20 jaccard=16/20=0.8000 overlap_coef=16/17=0.9412
FALLIN1501 vs=outside_fast_above inside_in_group_range=4/5=0.8000 inside_ages_in=[202, 203, 205, 218] inside_out_age_seed=[(199, 11)] group_in_inside_range=3/4=0.7500 group_ages_in=[202, 202, 205] group_out_age_seed=[(219, 1)]
GROUP1501 outside_slow_below n=16 ages=[199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218, 219] age_range=[199,219] range_len=20
OVERLAP1501 vs=outside_slow_below inter_range=[199,218] inter_len=19 union_range=[199,219] union_len=20 jaccard=19/20=0.9500 overlap_coef=19/19=1.0000
FALLIN1501 vs=outside_slow_below inside_in_group_range=5/5=1.0000 inside_ages_in=[199, 202, 203, 205, 218] inside_out_age_seed=[] group_in_inside_range=15/16=0.9375 group_ages_in=[199, 200, 202, 202, 202, 203, 203, 205, 205, 205, 205, 205, 205, 205, 218] group_out_age_seed=[(219, 13)]
GROUP1501 outside_slow_above n=3 ages=[199, 203, 205] age_range=[199,205] range_len=6
OVERLAP1501 vs=outside_slow_above inter_range=[199,205] inter_len=6 union_range=[199,218] union_len=19 jaccard=6/19=0.3158 overlap_coef=6/6=1.0000
FALLIN1501 vs=outside_slow_above inside_in_group_range=4/5=0.8000 inside_ages_in=[199, 202, 203, 205] inside_out_age_seed=[(218, 24)] group_in_inside_range=3/3=1.0000 group_ages_in=[199, 203, 205] group_out_age_seed=[]
NOTE1501 seeds not independent (same year-end, n_fast=6, n_inside=5); range length=max-min continuous span; overlap registry only, no upgrade, no pass.
TRIALS1501 parameter_sets_tried=1 new_parameters=0 (rows/gap/groups inherited from 1496, no search)
```
