# 4518 62扩槽断点逐种子分布审计（续4512：8/12/16槽30种子各自t_alpha=1.96成本断点）

机制一句：4512中位曲线断点扩槽右移0.505%→0.638%/0.632%，但中位曲线非可交易路径；逐种子同法（每种子四档成本t_alpha分段线性插值）看右移是种子间一致还是中位聚合假象，样本内敏感性不采纳，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）；每槽30种子×四档成本逐种子回归，周收益302周；闭仓腿中位8槽911/12槽1238/16槽1484；断点有限值8槽26/30（4种子<0.25%删失）/12槽30/30/16槽30/30，无新规则搜索 | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0、价≥3；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除），K槽等权随机抽取、单槽权重1/K、空槽现金收益0，爆发日raw>20弃权、已持同票剔除，其余冻结；成本=每腿往返扣减（离场槽资本×(毛因子−cost)） | 终值8槽3.5975/2.7307/1.5725、12槽3.4749/2.6968/1.6280、16槽3.0992/2.4702/1.5782（0.75%档2.0724/2.0946/1.9728）；中位曲线t_alpha 8槽2.58/1.97/0.79、12槽2.93/2.31/1.05、16槽2.88/2.27/1.08；逐种子t中位扣0.5% 1.85/2.11/2.25 | 扣0.5%终值中位8槽2.7307（p10 2.1614/p90 3.7849，assert复现4512）/12槽2.6968（2.2134/3.2807）/16槽2.4702（2.2692/2.8005） | 扣0.5%中位8槽-0.2797/12槽-0.2436/16槽-0.2289；扣1% -0.3617/-0.3201/-0.3047 | 扣0.5%终值段1/段2：8槽1.5217/1.7811、12槽1.5616/1.6258、16槽1.4779/1.6639；alpha年化段1（t）8槽0.1036(1.13)/12槽0.1169(1.46)/16槽0.1019(1.35)，段2 0.1843(1.61)/0.1736(1.76)/0.1632(1.81) | 扣0.5%年因子2021~2026：8槽1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；12槽1.1175/1.2614/1.1113/1.0705/1.6145/0.9489；16槽1.1222/1.2286/1.0696/1.0871/1.5217/1.0192（四档全列见output） | 中位曲线周t扣0.5% 8槽1.819/12槽2.078/16槽2.049，扣1% 0.818/1.020/1.044（302周，描述性）；周t=1.96断点成本0.431%/0.555%/0.544% | 对照=4512规范PIT主板等权同档成本（毛1.3380/0.5%档1.2434 assert复现）；同期随机=候选内30种子随机选股分布（扣0.5%逐种子alpha年化中位0.1446/0.1466/0.1330，t_alpha>1.96种子占比0.367/0.567/0.967）；周超额差值t扣0.5% 1.713/1.821/1.662 | 不适用（同一样本逐种子敏感性，无真样本外，滚动样本外未核实） | 逐种子断点中位（删失界）8槽0.455%/12槽0.571%/16槽0.623%，右移方向多数种子一致但非全一致（同种子配对12槽>8槽20/30=0.667、16槽25/30=0.833），且主要靠左尾消失与分布压缩（sd 0.157→0.137→0.081、p10 0.250→0.421→0.512）而非上尾抬升（p90 0.733→0.725→0.731），样本内敏感性不采纳、冻结8槽不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2047-1215/4518_topic && python3 run.py > output.txt`（已实跑exit=0；只读本地18w-work面板）

对账（4512）：REPLICA_OK三行——基准毛1.3380/0.5%档1.2434；8槽0.5%终值2.7307、alpha年化0.1444、t_alpha=1.97，12/16槽终值2.6968/2.4702；中位曲线断点0.505%/0.638%/0.632%。脚本assert全部复现，无不符。

## 逐种子断点分布（t_alpha=1.96，四档分段线性插值，同4512法；全数字见output.txt）

| 槽数 | 有限/删失 | 中位（删失界/有限值） | p10（删失界） | p90（删失界） | min/max（有限值） | mean/sd（有限值） | 断点>0.5%占比 | 中位曲线断点（4512） |
|---|---|---|---|---|---|---|---|---|
| 8槽（冻结） | 26/30，4种子<0.25% | 0.455% / 0.480% | 0.250% | 0.733% | 0.276% / 0.785% | 0.504% / 0.157 | 11/30=0.367 | 0.505% |
| 12槽 | 30/30 | 0.571% / 0.571% | 0.421% | 0.725% | 0.385% / 0.900% | 0.577% / 0.137 | 17/30=0.567 | 0.638% |
| 16槽 | 30/30 | 0.623% / 0.623% | 0.512% | 0.731% | 0.499% / 0.767% | 0.624% / 0.081 | 29/30=0.967 | 0.632% |

删失界=低于0.25%种子按0.250%计入分位数（真实断点<0.250%，故8槽p10为上界、真实更低）；无种子断点>1%，三槽30/30种子t_alpha随成本单调递减，插值无非单调歧义。断点>0.5%占比与扣0.5% t>1.96占比逐槽相等（0.367/0.567/0.967，脚本check行），口径自洽。

同种子配对（种子序号配对；注意不同K下抽股路径不同，配对仅为rng序号对齐，非同票对照）：

| 配对 | 断点>8槽 | 断点<8槽 | 有限配对差中位 | 差p10/p90 | 差min/max |
|---|---|---|---|---|---|
| 12槽 vs 8槽 | 20/30=0.667 | 10/30=0.333 | +0.086pp（26对） | -0.257 / +0.282pp | -0.372 / +0.384pp |
| 16槽 vs 8槽 | 25/30=0.833 | 5/30=0.167 | +0.143pp（26对） | -0.135 / +0.307pp | -0.277 / +0.433pp |

## 判定

1. **右移在种子间是多数一致、不是全一致**：12槽配对仅20/30右移、10/30反而左移，差p10为-0.257pp；16槽25/30右移、5/30左移。4512中位曲线右移+0.133/+0.127pp不是纯聚合假象（逐种子中位差+0.086/+0.143pp同向），但12槽有三分之一种子不支持「扩槽更耐成本」，不能表述为稳健一致。
2. **右移的形状是左尾截断+压缩，不是整体平移**：p10从0.250%（上界）→0.421%→0.512%大幅抬升、sd 0.157→0.137→0.081收窄、8槽4个<0.25%坏种子在扩槽后消失（min 0.276%→0.385%→0.499%）；但p90基本不动（0.733%→0.725%→0.731%），好种子断点没有变高。这与4512机制一致：分散+闲置现金压缩残差波动与种子间离散，抬的是下限不是上限——等价于部分资金放现金的机械结果，非alpha变强（扣0.5% alpha年化0.1444→0.1461/0.1329、终值2.7307→2.6968/2.4702仍降，见4512）。
3. **逐种子中位低于中位曲线断点**：8槽0.455%（删失界）vs中位曲线0.505%、12槽0.571% vs 0.638%、16槽0.623% vs 0.632%——中位曲线聚合本身把断点读数抬高约0.01~0.07pp，单一种子（真实可交易路径）面对的典型断点比4512标题数字更低，8槽典型种子断点已在0.5%基线之下（>0.5%仅11/30）。
4. **结论**：断点右移方向在种子间多数成立（16槽较一致、12槽弱一致），但来源仍是波动/离散压缩与左尾消失，alpha与终值未改善；样本内敏感性不采纳，冻结8槽不变，formal_pass=0，本项不涉及过线候选报告。

## 未核实与边界

- 同一样本逐种子敏感性：全部数字样本内，未核实样本外；不换槽数/成本档重扫、不扫阈值救活。种子仅30个，分位数（尤其p10/p90）抽样误差未核实。
- 断点为四档（0.25/0.5/0.75/1%）分段线性插值，非逐成本重模拟；8槽4种子断点<0.25%只记删失不外推，删失界分位数为近似（p10真实值<0.250%未核实）。
- 配对为rng种子序号对齐，不同K抽股集合不同，配对差含抽股路径差异，不可读作同组合扩槽的因果差。
- OLS t未做自相关/异方差修正，显著性未核实；爆发日变体样本内启发、无真样本外，alpha水平可能高估，断点随之乐观。成本模型每腿固定往返扣减，真实滑点/封单排队/精确复权未核实；基准成本月度单向换手近似，与候选每腿扣减口径不对称。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 cells=12 (K=8/12/16 x cost 0.25/0.5/0.75/1%; cross audit, no new rule search)
WINDOW 2021-01-04..2026-11-30 days=1431 entry_days=1430 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
BENCH_FUNNEL elig_stockdays=4093668 per_day_mean=2860.7 min=2571 max=2996
BENCH_TURNOVER total_oneway=14.6553 months=71 method=monthly_oneway_4473
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0075 term=1.1986 dd=-0.3153 seg1=1.1371 seg2=1.0541
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29
WEEKS n_nav=303 n_ret=302 first_end=2021-01-08 last_end=2026-11-30 per_year=y2021:51 y2022:50 y2023:50 y2024:51 y2025:53 y2026:47
CELL K=8 cost=0.0025 term=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1=1.7476 seg2=2.0519 week_t=2.327 excess_t=2.263 legs_med=911 occ_rate_med=0.7984 y2021=1.2443 y2022=1.2546 y2023=1.1531 y2024=1.1812 y2025=1.7703 y2026=0.9718
REG K=8 cost=0.0025 FULL n=302 alpha_ann52=0.1874 t_alpha=2.58 beta=0.7075 corr=0.6434 R2=0.4140 resid_vol_wk=0.0243 SEG1 alpha_ann52=0.1465 t_alpha=1.60 beta=0.7296 SEG2 alpha_ann52=0.2271 t_alpha=2.00 beta=0.6981 seed_alpha_med=0.1875 seed_t_med=2.43 frac_seeds_t_gt1.96=0.867
CELL K=8 cost=0.0050 term=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1=1.5217 seg2=1.7811 week_t=1.819 excess_t=1.713 legs_med=911 occ_rate_med=0.7984 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REG K=8 cost=0.0050 FULL n=302 alpha_ann52=0.1444 t_alpha=1.97 beta=0.7060 corr=0.6398 R2=0.4093 resid_vol_wk=0.0245 SEG1 alpha_ann52=0.1036 t_alpha=1.13 beta=0.7261 SEG2 alpha_ann52=0.1843 t_alpha=1.61 beta=0.6974 seed_alpha_med=0.1446 seed_t_med=1.85 frac_seeds_t_gt1.96=0.367
CELL K=8 cost=0.0075 term=2.0724 p10=1.6309 p90=2.8604 dd_med=-0.3201 seg1=1.3248 seg2=1.5461 week_t=1.314 excess_t=1.170 legs_med=911 occ_rate_med=0.7984 y2021=1.1543 y2022=1.1271 y2023=1.0428 y2024=1.0858 y2025=1.5851 y2026=0.8890
REG K=8 cost=0.0075 FULL n=302 alpha_ann52=0.1015 t_alpha=1.37 beta=0.7034 corr=0.6351 R2=0.4034 resid_vol_wk=0.0247 SEG1 alpha_ann52=0.0607 t_alpha=0.66 beta=0.7216 SEG2 alpha_ann52=0.1415 t_alpha=1.22 beta=0.6957 seed_alpha_med=0.1016 seed_t_med=1.32 frac_seeds_t_gt1.96=0.100
CELL K=8 cost=0.0100 term=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1=1.1533 seg2=1.3421 week_t=0.818 excess_t=0.641 legs_med=911 occ_rate_med=0.7984 y2021=1.1121 y2022=1.0682 y2023=0.9917 y2024=1.0416 y2025=1.4998 y2026=0.8501
REG K=8 cost=0.0100 FULL n=302 alpha_ann52=0.0585 t_alpha=0.79 beta=0.6985 corr=0.6323 R2=0.3999 resid_vol_wk=0.0247 SEG1 alpha_ann52=0.0176 t_alpha=0.19 beta=0.7187 SEG2 alpha_ann52=0.0986 t_alpha=0.85 beta=0.6899 seed_alpha_med=0.0585 seed_t_med=0.74 frac_seeds_t_gt1.96=0.000
CELL K=12 cost=0.0025 term=3.4749 p10=2.8553 p90=4.2298 dd_med=-0.2254 seg1=1.7691 seg2=1.8463 week_t=2.605 excess_t=2.347 legs_med=1238 occ_rate_med=0.7230 y2021=1.1552 y2022=1.3240 y2023=1.1619 y2024=1.1118 y2025=1.7099 y2026=0.9846
REG K=12 cost=0.0025 FULL n=302 alpha_ann52=0.1858 t_alpha=2.93 beta=0.6126 corr=0.6409 R2=0.4108 resid_vol_wk=0.0212 SEG1 alpha_ann52=0.1555 t_alpha=1.93 beta=0.6539 SEG2 alpha_ann52=0.2141 t_alpha=2.18 beta=0.5945 seed_alpha_med=0.1863 seed_t_med=2.67 frac_seeds_t_gt1.96=1.000
CELL K=12 cost=0.0050 term=2.6968 p10=2.2134 p90=3.2807 dd_med=-0.2436 seg1=1.5616 seg2=1.6258 week_t=2.078 excess_t=1.821 legs_med=1238 occ_rate_med=0.7230 y2021=1.1175 y2022=1.2614 y2023=1.1113 y2024=1.0705 y2025=1.6145 y2026=0.9489
REG K=12 cost=0.0050 FULL n=302 alpha_ann52=0.1461 t_alpha=2.31 beta=0.6101 corr=0.6395 R2=0.4089 resid_vol_wk=0.0212 SEG1 alpha_ann52=0.1169 t_alpha=1.46 beta=0.6484 SEG2 alpha_ann52=0.1736 t_alpha=1.76 beta=0.5933 seed_alpha_med=0.1466 seed_t_med=2.11 frac_seeds_t_gt1.96=0.567
CELL K=12 cost=0.0075 term=2.0946 p10=1.7179 p90=2.5451 dd_med=-0.2777 seg1=1.3819 seg2=1.4326 week_t=1.546 excess_t=1.298 legs_med=1238 occ_rate_med=0.7230 y2021=1.0809 y2022=1.2017 y2023=1.0636 y2024=1.0309 y2025=1.5278 y2026=0.9149
REG K=12 cost=0.0075 FULL n=302 alpha_ann52=0.1065 t_alpha=1.68 beta=0.6091 corr=0.6378 R2=0.4068 resid_vol_wk=0.0212 SEG1 alpha_ann52=0.0791 t_alpha=0.99 beta=0.6434 SEG2 alpha_ann52=0.1324 t_alpha=1.34 beta=0.5941 seed_alpha_med=0.1070 seed_t_med=1.57 frac_seeds_t_gt1.96=0.067
CELL K=12 cost=0.0100 term=1.6280 p10=1.3342 p90=1.9748 dd_med=-0.3201 seg1=1.2228 seg2=1.2632 week_t=1.020 excess_t=0.780 legs_med=1238 occ_rate_med=0.7230 y2021=1.0456 y2022=1.1447 y2023=1.0172 y2024=0.9929 y2025=1.4529 y2026=0.8808
REG K=12 cost=0.0100 FULL n=302 alpha_ann52=0.0670 t_alpha=1.05 beta=0.6074 corr=0.6368 R2=0.4056 resid_vol_wk=0.0212 SEG1 alpha_ann52=0.0411 t_alpha=0.51 beta=0.6430 SEG2 alpha_ann52=0.0916 t_alpha=0.93 beta=0.5917 seed_alpha_med=0.0674 seed_t_med=1.00 frac_seeds_t_gt1.96=0.000
CELL K=16 cost=0.0025 term=3.0992 p10=2.8497 p90=3.5691 dd_med=-0.2124 seg1=1.6578 seg2=1.8585 week_t=2.559 excess_t=2.139 legs_med=1484 occ_rate_med=0.6495 y2021=1.1553 y2022=1.2857 y2023=1.1147 y2024=1.1245 y2025=1.5952 y2026=1.0519
REG K=16 cost=0.0025 FULL n=302 alpha_ann52=0.1682 t_alpha=2.88 beta=0.5680 corr=0.6427 R2=0.4131 resid_vol_wk=0.0195 SEG1 alpha_ann52=0.1376 t_alpha=1.83 beta=0.5814 SEG2 alpha_ann52=0.1981 t_alpha=2.20 beta=0.5623 seed_alpha_med=0.1685 seed_t_med=2.84 frac_seeds_t_gt1.96=1.000
CELL K=16 cost=0.0050 term=2.4702 p10=2.2692 p90=2.8005 dd_med=-0.2289 seg1=1.4779 seg2=1.6639 week_t=2.049 excess_t=1.662 legs_med=1484 occ_rate_med=0.6495 y2021=1.1222 y2022=1.2286 y2023=1.0696 y2024=1.0871 y2025=1.5217 y2026=1.0192
REG K=16 cost=0.0050 FULL n=302 alpha_ann52=0.1329 t_alpha=2.27 beta=0.5650 corr=0.6405 R2=0.4103 resid_vol_wk=0.0195 SEG1 alpha_ann52=0.1019 t_alpha=1.35 beta=0.5783 SEG2 alpha_ann52=0.1632 t_alpha=1.81 beta=0.5594 seed_alpha_med=0.1330 seed_t_med=2.25 frac_seeds_t_gt1.96=0.967
CELL K=16 cost=0.0075 term=1.9728 p10=1.8108 p90=2.2401 dd_med=-0.2627 seg1=1.3182 seg2=1.4888 week_t=1.548 excess_t=1.193 legs_med=1484 occ_rate_med=0.6495 y2021=1.0900 y2022=1.1741 y2023=1.0268 y2024=1.0513 y2025=1.4512 y2026=0.9856
REG K=16 cost=0.0075 FULL n=302 alpha_ann52=0.0979 t_alpha=1.68 beta=0.5597 corr=0.6385 R2=0.4076 resid_vol_wk=0.0195 SEG1 alpha_ann52=0.0664 t_alpha=0.88 beta=0.5741 SEG2 alpha_ann52=0.1288 t_alpha=1.44 beta=0.5535 seed_alpha_med=0.0980 seed_t_med=1.66 frac_seeds_t_gt1.96=0.067
CELL K=16 cost=0.0100 term=1.5782 p10=1.4464 p90=1.7781 dd_med=-0.3047 seg1=1.1762 seg2=1.3319 week_t=1.044 excess_t=0.728 legs_med=1484 occ_rate_med=0.6495 y2021=1.0588 y2022=1.1221 y2023=0.9859 y2024=1.0162 y2025=1.3874 y2026=0.9534
REG K=16 cost=0.0100 FULL n=302 alpha_ann52=0.0632 t_alpha=1.08 beta=0.5535 corr=0.6347 R2=0.4029 resid_vol_wk=0.0195 SEG1 alpha_ann52=0.0310 t_alpha=0.41 beta=0.5683 SEG2 alpha_ann52=0.0948 t_alpha=1.06 beta=0.5472 seed_alpha_med=0.0632 seed_t_med=1.06 frac_seeds_t_gt1.96=0.000
REPLICA_OK K8 cost05 term=2.7307 alpha_ann=0.1444 t_alpha=1.97 (4509) | K12 cost05 term=2.6968 K16 cost05 term=2.4702 (4507)
CROSS term_rows_K_cols_cost025_05_075_10: K8=3.5975 2.7307 2.0724 1.5725 | K12=3.4749 2.6968 2.0946 1.6280 | K16=3.0992 2.4702 1.9728 1.5782
CROSS t_alpha_rows_K_cols_cost025_05_075_10: K8=2.58 1.97 1.37 0.79 | K12=2.93 2.31 1.68 1.05 | K16=2.88 2.27 1.68 1.08
CROSS alpha_ann_rows_K_cols_cost025_05_075_10: K8=0.1874 0.1444 0.1015 0.0585 | K12=0.1858 0.1461 0.1065 0.0670 | K16=0.1682 0.1329 0.0979 0.0632
CROSS beta_rows_K_cols_cost025_05_075_10: K8=0.7075 0.7060 0.7034 0.6985 | K12=0.6126 0.6101 0.6091 0.6074 | K16=0.5680 0.5650 0.5597 0.5535
RATIO cost=0.0025 term_K12_over_K8=0.9659 term_K16_over_K8=0.8615 t_alpha_K12_minus_K8=+0.356 t_alpha_K16_minus_K8=+0.300
RATIO cost=0.0050 term_K12_over_K8=0.9876 term_K16_over_K8=0.9046 t_alpha_K12_minus_K8=+0.335 t_alpha_K16_minus_K8=+0.299
RATIO cost=0.0075 term_K12_over_K8=1.0107 term_K16_over_K8=0.9520 t_alpha_K12_minus_K8=+0.303 t_alpha_K16_minus_K8=+0.307
RATIO cost=0.0100 term_K12_over_K8=1.0353 term_K16_over_K8=1.0036 t_alpha_K12_minus_K8=+0.263 t_alpha_K16_minus_K8=+0.294
DECAY K=8 alpha_ann per_+0.25pp_cost_steps=-0.0429 -0.0429 -0.0429 total_0.25_to_1.0=-0.1288
DECAY K=8 t_alpha per_+0.25pp_cost_steps=-0.6062 -0.5989 -0.5820 total_0.25_to_1.0=-1.7871
DECAY K=8 week_t per_+0.25pp_cost_steps=-0.5082 -0.5049 -0.4962 total_0.25_to_1.0=-1.5093
DECAY K=8 log_term per_+0.25pp_cost_steps=-0.2757 -0.2759 -0.2760 total_0.25_to_1.0=-0.8276
BREAKPOINT K=8 t_alpha=1.96 interp_cost=0.0051 (0.505% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=8 t_alpha=1.0 interp_cost=0.0091 (0.910% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=8 week_t=1.96 interp_cost=0.0043 (0.431% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=8 week_t=1.0 interp_cost=0.0091 (0.908% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=8 excess_t=1.96 interp_cost=0.0039 (0.388% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=8 excess_t=1.0 interp_cost=0.0083 (0.830% round-trip) [piecewise-linear between tiers, descriptive]
EXTRAP K=8 alpha_ann=0 linear4pt cost=0.0134 (1.341%) slope_per_1pp_cost=-0.1718 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=8 alpha_seg1=0 linear4pt cost=0.0110 (1.103%) slope_per_1pp_cost=-0.1719 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=8 alpha_seg2=0 linear4pt cost=0.0158 (1.576%) slope_per_1pp_cost=-0.1713 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=8 log_term=0 linear4pt cost=0.0141 (1.410%) slope_per_1pp_cost=-1.1034 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
SENS K=8 alpha_ann slope_per_+0.1pp_roundtrip=-0.0172 beta_range=0.7075..0.6985 legs_med=911 occ_rate_med=0.7984
DECAY K=12 alpha_ann per_+0.25pp_cost_steps=-0.0397 -0.0396 -0.0395 total_0.25_to_1.0=-0.1188
DECAY K=12 t_alpha per_+0.25pp_cost_steps=-0.6267 -0.6307 -0.6218 total_0.25_to_1.0=-1.8793
DECAY K=12 week_t per_+0.25pp_cost_steps=-0.5273 -0.5314 -0.5262 total_0.25_to_1.0=-1.5850
DECAY K=12 log_term per_+0.25pp_cost_steps=-0.2535 -0.2527 -0.2520 total_0.25_to_1.0=-0.7582
BREAKPOINT K=12 t_alpha=1.96 interp_cost=0.0064 (0.638% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=12 t_alpha=1.0 interp_cost=nan (nan% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=12 week_t=1.96 interp_cost=0.0056 (0.555% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=12 week_t=1.0 interp_cost=nan (nan% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=12 excess_t=1.96 interp_cost=0.0043 (0.434% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=12 excess_t=1.0 interp_cost=0.0089 (0.894% round-trip) [piecewise-linear between tiers, descriptive]
EXTRAP K=12 alpha_ann=0 linear4pt cost=0.0142 (1.423%) slope_per_1pp_cost=-0.1584 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=12 alpha_seg1=0 linear4pt cost=0.0127 (1.269%) slope_per_1pp_cost=-0.1524 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=12 alpha_seg2=0 linear4pt cost=0.0156 (1.560%) slope_per_1pp_cost=-0.1636 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=12 log_term=0 linear4pt cost=0.0148 (1.482%) slope_per_1pp_cost=-1.0110 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
SENS K=12 alpha_ann slope_per_+0.1pp_roundtrip=-0.0158 beta_range=0.6126..0.6074 legs_med=1238 occ_rate_med=0.7230
DECAY K=16 alpha_ann per_+0.25pp_cost_steps=-0.0353 -0.0350 -0.0347 total_0.25_to_1.0=-0.1050
DECAY K=16 t_alpha per_+0.25pp_cost_steps=-0.6066 -0.5916 -0.5950 total_0.25_to_1.0=-1.7932
DECAY K=16 week_t per_+0.25pp_cost_steps=-0.5100 -0.5004 -0.5037 total_0.25_to_1.0=-1.5140
DECAY K=16 log_term per_+0.25pp_cost_steps=-0.2268 -0.2248 -0.2232 total_0.25_to_1.0=-0.6749
BREAKPOINT K=16 t_alpha=1.96 interp_cost=0.0063 (0.632% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=16 t_alpha=1.0 interp_cost=nan (nan% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=16 week_t=1.96 interp_cost=0.0054 (0.544% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=16 week_t=1.0 interp_cost=nan (nan% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=16 excess_t=1.96 interp_cost=0.0034 (0.344% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT K=16 excess_t=1.0 interp_cost=0.0085 (0.854% round-trip) [piecewise-linear between tiers, descriptive]
EXTRAP K=16 alpha_ann=0 linear4pt cost=0.0145 (1.450%) slope_per_1pp_cost=-0.1400 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=16 alpha_seg1=0 linear4pt cost=0.0122 (1.217%) slope_per_1pp_cost=-0.1422 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=16 alpha_seg2=0 linear4pt cost=0.0169 (1.687%) slope_per_1pp_cost=-0.1377 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP K=16 log_term=0 linear4pt cost=0.0151 (1.506%) slope_per_1pp_cost=-0.8998 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
SENS K=16 alpha_ann slope_per_+0.1pp_roundtrip=-0.0140 beta_range=0.5680..0.5535 legs_med=1484 occ_rate_med=0.6495
BP_SHIFT t_alpha=1.96 K8=0.505% K12=0.638% K16=0.632% K12_minus_K8_pp=+0.133 K16_minus_K8_pp=+0.127
BP_SHIFT week_t=1.96 K8=0.431% K12=0.555% K16=0.544% K12_minus_K8_pp=+0.125 K16_minus_K8_pp=+0.114
BP_SHIFT alpha_ann=0.0 K8=1.341% K12=1.423% K16=1.450% K12_minus_K8_pp=+0.082 K16_minus_K8_pp=+0.109
BP_SHIFT log_term=0.0 K8=1.410% K12=1.482% K16=1.506% K12_minus_K8_pp=+0.071 K16_minus_K8_pp=+0.096
REPLICA_OK median_curve_bp_t196 K8=0.505% K12=0.638% K16=0.632% (4512 0.505/0.638/0.632) K8_term05=2.7307
SEEDBP K=8 n_seeds=30 n_finite=26 n_below_0.25pct=4 n_above_1pct=0 n_nonmono_nan=0 monotone_decr_seeds=30/30
SEEDBP K=8 bp_pct finite_only median=0.480 p10=0.298 p90=0.744 min=0.276 max=0.785 mean=0.504 sd=0.157
SEEDBP K=8 bp_pct censored_at_bounds(below=0.250,above=1.000) median=0.455 p10=0.250 p90=0.733 [bound approx, below-seeds true bp<0.250]
SEEDBP K=8 frac_bp_gt_0.5pct=11/30=0.367 (check t@0.5pct>1.96 frac=0.367) median_curve_bp_pct=0.505
SEEDBP K=8 bp_pct_list=<0.250 0.622 0.757 0.474 0.431 0.403 0.423 0.505 0.401 0.523 0.276 <0.250 0.673 0.428 0.280 0.731 <0.250 <0.250 0.565 0.488 0.486 0.475 0.313 0.526 0.283 0.330 0.773 0.785 0.707 0.437
SEEDBP K=8 t_at_costs_median=2.43 1.85 1.32 0.74 t_p10=1.89 1.32 0.76 0.20 t_p90=3.05 2.48 1.92 1.41
SEEDBP K=12 n_seeds=30 n_finite=30 n_below_0.25pct=0 n_above_1pct=0 n_nonmono_nan=0 monotone_decr_seeds=30/30
SEEDBP K=12 bp_pct finite_only median=0.571 p10=0.421 p90=0.725 min=0.385 max=0.900 mean=0.577 sd=0.137
SEEDBP K=12 bp_pct censored_at_bounds(below=0.250,above=1.000) median=0.571 p10=0.421 p90=0.725 [bound approx, below-seeds true bp<0.250]
SEEDBP K=12 frac_bp_gt_0.5pct=17/30=0.567 (check t@0.5pct>1.96 frac=0.567) median_curve_bp_pct=0.638
SEEDBP K=12 bp_pct_list=0.646 0.716 0.385 0.537 0.634 0.402 0.639 0.474 0.741 0.464 0.492 0.615 0.443 0.651 0.504 0.605 0.437 0.900 0.644 0.868 0.488 0.671 0.697 0.500 0.440 0.497 0.723 0.413 0.422 0.650
SEEDBP K=12 t_at_costs_median=2.67 2.11 1.57 1.00 t_p10=2.39 1.75 1.13 0.53 t_p90=3.01 2.44 1.91 1.38
SEEDBP K=16 n_seeds=30 n_finite=30 n_below_0.25pct=0 n_above_1pct=0 n_nonmono_nan=0 monotone_decr_seeds=30/30
SEEDBP K=16 bp_pct finite_only median=0.623 p10=0.512 p90=0.731 min=0.499 max=0.767 mean=0.624 sd=0.081
SEEDBP K=16 bp_pct censored_at_bounds(below=0.250,above=1.000) median=0.623 p10=0.512 p90=0.731 [bound approx, below-seeds true bp<0.250]
SEEDBP K=16 frac_bp_gt_0.5pct=29/30=0.967 (check t@0.5pct>1.96 frac=0.967) median_curve_bp_pct=0.632
SEEDBP K=16 bp_pct_list=0.659 0.730 0.593 0.767 0.723 0.581 0.753 0.510 0.585 0.529 0.709 0.682 0.543 0.512 0.515 0.633 0.613 0.594 0.714 0.669 0.606 0.632 0.599 0.663 0.558 0.651 0.633 0.507 0.746 0.499
SEEDBP K=16 t_at_costs_median=2.84 2.25 1.66 1.06 t_p10=2.59 1.99 1.40 0.80 t_p90=3.09 2.50 1.92 1.33
PAIRED K12_vs_K8 same_seed bp_gt=20/30=0.667 bp_lt=10/30=0.333 bp_eq=0 indeterminate=0 finite_pairs=26 diff_pp median=+0.086 p10=-0.257 p90=+0.282 min=-0.372 max=+0.384 frac_diff_gt0_finite=0.615
PAIRED K16_vs_K8 same_seed bp_gt=25/30=0.833 bp_lt=5/30=0.167 bp_eq=0 indeterminate=0 finite_pairs=26 diff_pp median=+0.143 p10=-0.135 p90=+0.307 min=-0.277 max=+0.433 frac_diff_gt0_finite=0.808
NOTE per-seed bp = 4512 piecewise-linear interp on each seed 4-tier t_alpha (vs same-tier bench); censored below/above not extrapolated; finite-only stats labelled
NOTE cost in engine = per-leg round-trip deduction at exit (gross_factor-cost); bench cost = monthly one-way turnover x same rate (matched tiers, approx)
NOTE median curve not tradable; per-seed seed_alpha/seed_t alongside; OLS t descriptive (autocorr/non-normal/in-sample rule, burst-day variant in-sample-inspired)
NOTE breakpoints are interpolation/extrapolation of 4 simulated tiers per K, not new simulations; in-sample sensitivity only, 12/16 not adopted, frozen 8-slot unchanged
formal_pass=0 (per-seed breakpoint distribution audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)
```

formal_pass=0
