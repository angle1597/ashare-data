# 4523 62逐种子断点左尾种子审计（续4518：8槽断点<0.25%删失种子与低分位种子的alpha/t/终值构成）

机制一句：4518中8槽4/30种子断点<0.25%删失、p10压在删失界；按断点名次预定义分组（删失4种子、底四分位8种子、中14、顶四分位8种子，不扫阈值），拆左尾的alpha水平/SE（残差波动）/beta/腿数/占用/两段构成，并看同种子扩到12/16槽是否恢复，判定左尾是选票运气还是结构；样本内敏感性不采纳，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）；8槽30种子（12/16槽仅作同种子恢复对照）×四档成本逐种子回归，周收益302周；闭仓腿中位8槽911；左尾组=删失4种子（s0/11/16/17）与底四分位8种子（+s10/14/24/22，断点≤0.313%），无新规则搜索 | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0、价≥3；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除），K槽等权随机抽取、单槽权重1/K、空槽现金收益0，爆发日raw>20弃权、已持同票剔除，其余冻结；成本=每腿往返扣减（离场槽资本×(毛因子−cost)） | 8槽终值中位3.5975/2.7307/1.5725（0.75%档2.0724）；左尾删失组终值中位2.7376/2.0592/1.1637、底四分位2.9007/2.1826/1.2349、顶四分位4.8123/3.6533/2.1045；alpha年化中位删失0.1414/0.0966/0.0065、底四分位0.1510/0.1065/0.0172、顶四分位0.2373/0.1944/0.1085 | 扣0.5%终值中位8槽2.7307（p10 2.1614/p90 3.7849，assert复现4512/4518）；删失组2.0592[1.6762,2.1976]、底四分位2.1826[1.6762,2.2583]、中14组2.7307、顶四分位3.6533[3.0053,4.1124] | 扣0.5%中位8槽-0.2797；删失组-0.3459、底四分位-0.3206、顶四分位-0.2582（组中位） | 扣0.5%终值段1/段2中位：删失1.4108/1.4448、底四分位1.4595/1.4254、顶四分位1.5201/2.1307；alpha年化段1（t）删失0.0766(0.81)/底四分位0.0856(0.92)/顶四分位0.1017(1.09)，段2 0.1104(0.91)/0.1061(0.92)/0.2434(1.93) | 扣0.5%年因子中位2021~2026：删失1.1806/1.1780/1.0218/1.0964/1.5762/0.8262；底四分位1.1806/1.1941/1.0483/1.0894/1.4834/0.8804；顶四分位1.2134/1.2243/1.0929/1.1323/1.8526/1.0312 | 中位曲线周t扣0.5% 8槽1.819，扣1% 0.818（302周，描述性）；逐种子t_alpha中位扣0.5%删失1.24/底四分位1.36/中14组1.85/顶四分位2.42 | 对照=4512规范PIT主板等权同档成本（毛1.3380/0.5%档1.2434 assert复现）；同期随机=候选内30种子随机选股分布（扣0.5%逐种子alpha年化中位0.1446、t中位1.85，左尾组即该分布下尾）；周超额差值t扣0.5% 1.713 | 不适用（同一样本逐种子敏感性，无真样本外，滚动样本外未核实） | 左尾是选票运气不是结构：删失组alpha约为顶四分位一半（扣0.5% 0.0966 vs 0.1944）而SE几乎相等（0.0776 vs 0.0773）、残差波动/beta/腿数/占用无系统差，差距主要在段2且段1-段2 alpha相关仅+0.011，同4种子扩到12/16槽断点中位恢复至0.630%/0.636%，样本内敏感性不采纳、冻结8槽不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2057/4523_topic && python3 run.py > output.txt`（已实跑exit=0；只读本地18w-work面板）

对账（4518）：REPLICA_OK三行——基准毛1.3380/0.5%档1.2434；8槽0.5%终值2.7307、alpha年化0.1444、t_alpha=1.97，12/16槽终值2.6968/2.4702；中位曲线断点0.505%/0.638%/0.632%；8槽删失4/30、断点中位（删失界）0.455%。脚本assert全部复现，无不符。

## 左尾构成（8槽，组中位[组内min,max]；全数字见output.txt LEFT行）

分组按断点名次预定义：删失=断点<0.25%（s0/11/16/17）；底四分位=名次最低8种子（删失4+s10:0.276%/s14:0.280%/s24:0.283%/s22:0.313%）；中14；顶四分位=最高8种子（断点0.565%~0.785%）。

| 组（n） | alpha年化扣0.25/0.5/1% | t_alpha扣0.25/0.5/1% | 终值扣0.25/0.5/1% | SE(alpha)扣0.5% | beta扣0.5% | 残差波动/周扣0.5% | 腿数/占用率 | 回撤扣0.5% |
|---|---|---|---|---|---|---|---|---|
| 删失（4） | 0.1414/0.0966/0.0065 | 1.82/1.24/0.08 | 2.7376/2.0592/1.1637 | 0.0776 | 0.6798 | 0.0259 | 912/0.7999 | -0.3459 |
| 底四分位（8） | 0.1510/0.1065/0.0172 | 1.96/1.36/0.21 | 2.9007/2.1826/1.2349 | 0.0757 | 0.6798 | 0.0253 | 912/0.7991 | -0.3206 |
| 中14（14） | 0.1875/0.1446/0.0585 | 2.43/1.85/0.74 | 3.5975/2.7307/1.5725 | 0.0781 | 0.7154 | 0.0261 | 911/0.7981 | -0.2731 |
| 顶四分位（8） | 0.2373/0.1944/0.1085 | 2.99/2.42/1.39 | 4.8123/3.6533/2.1045 | 0.0773 | 0.7033 | 0.0258 | 911/0.7980 | -0.2582 |

30种子相关（断点删失界 vs 各量，扣0.5%）：alpha +0.919、t +0.972、终值 +0.919、回撤 +0.608、段2 alpha +0.849、段1 alpha +0.362；机械通道 beta +0.250、残差波动 +0.198、腿数 +0.054、占用 +0.053。alpha与残差波动相关+0.526、与beta +0.412，段1-段2 alpha相关+0.011。

同种子扩槽恢复（rng序号对齐，抽股路径不同）：删失4种子断点中位8槽<0.250%→12槽0.630%（0.646/0.615/0.437/0.900，12槽内名次21/17/5/30）→16槽0.636%（名次20/23/15/12）；扣0.5% alpha中位0.0966→0.1536→0.1399（全30种子中位0.1446→0.1466→0.1330），终值中位2.0592→2.8118→2.5786。底四分位8种子断点中位0.263%（删失界）→0.559%→0.606%，alpha中位0.1065→0.1389→0.1310。

## 判定

1. **左尾差距几乎全部在alpha分子、不在SE分母**：删失组alpha约为顶四分位一半（扣0.5% 0.0966 vs 0.1944，扣0.25% 0.1414 vs 0.2373，扣1% 0.0065 vs 0.1085），而SE四组几乎相等（0.0757~0.0781）、残差波动无差（0.0253~0.0261/周）。注：分组由断点（t的函数）定义，alpha差距本身部分同义反复；独立证据是SE/残差/beta/腿数/占用相等——左尾种子不是波动更大、暴露更低或交易更少，只是抽到的票涨得少。
2. **机械结构通道全部排除**：腿数912 vs 911、占用0.7999 vs 0.7980几乎逐值相同（相关+0.05量级）；beta删失组0.6798略低于中14组0.7154，但与断点相关仅+0.250且顶四分位0.7033居中，非单调结构解释；残差波动与断点相关为正（+0.198），方向与「高波动压低t」相反。
3. **差距集中在段2、段间不持续**：段1 alpha删失0.0766 vs 顶四分位0.1017差距小，段2为0.1104 vs 0.2434差距翻倍；逐年看主要漏在2025（年因子中位1.5762 vs 1.8526）与2026（0.8262 vs 1.0312）。30种子段1-段2 alpha相关仅+0.011——种子好坏不跨段持续，是时段性抽票运气，不是种子固有属性（种子本就只是rng序号）。
4. **扩槽后左尾种子恢复到中上**：同4个删失种子在12槽断点中位0.630%、16槽0.636%，alpha中位反超全30种子中位（12槽0.1536 vs 0.1466、16槽0.1399 vs 0.1330），s17在12槽断点0.900%为全场最高。左尾随槽数增加被分散稀释，与4518「扩槽抬左尾」同源：8槽单票权重1/8下抽票方差大，左尾是小槽数抽样噪声的必然下尾，任何单一种子（真实可交易路径）都有约13%（4/30）概率落在删失区、约27%（8/30）落在底四分位——这是冻结8槽的内在运气敞口，不是可事前识别/剔除的结构。
5. **结论**：左尾=选票运气（alpha分子、段2集中、扩槽消失），非结构；无事前可用的左尾识别信号（腿数/占用/beta/残差均不区分），不据此改规则/换槽数，样本内敏感性不采纳，冻结8槽不变，formal_pass=0，本项不涉及过线候选报告。

## 未核实与边界

- 同一样本逐种子敏感性：全部数字样本内，未核实样本外；分组为断点名次四分位（预定义），不换分组/阈值重扫。种子仅30个、删失组仅4个，组中位抽样误差未核实；相关为描述性（n=30，删失断点按0.250%界计）。
- 分组由断点定义，alpha/t/终值组间差部分同义反复；判定依赖SE/机械通道相等、段间不持续、扩槽恢复三条独立证据。
- 断点为四档（0.25/0.5/0.75/1%）分段线性插值，非逐成本重模拟；删失种子真实断点<0.250%未核实、不外推。同种子跨K为rng序号对齐、抽股集合不同，恢复含路径差异。
- OLS t未做自相关/异方差修正，显著性未核实；爆发日变体样本内启发、无真样本外，alpha水平可能高估。成本模型每腿固定往返扣减，真实滑点/封单排队/精确复权未核实；基准成本月度单向换手近似，与候选每腿扣减口径不对称。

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
LEFT groups censored_seeds=[0, 11, 16, 17] lowQ1_seeds=[0, 11, 16, 17, 10, 14, 24, 22] mid14_seeds=[25, 8, 5, 6, 13, 4, 29, 3, 21, 20, 19, 7, 9, 23] topQ4_seeds=[18, 1, 12, 28, 15, 2, 26, 27]
LEFT bp_pct_by_rank=s0:<0.250 s11:<0.250 s16:<0.250 s17:<0.250 s10:0.276 s14:0.280 s24:0.283 s22:0.313 s25:0.330 s8:0.401 s5:0.403 s6:0.423 s13:0.428 s4:0.431 s29:0.437 s3:0.474 s21:0.475 s20:0.486 s19:0.488 s7:0.505 s9:0.523 s23:0.526 s18:0.565 s1:0.622 s12:0.673 s28:0.707 s15:0.731 s2:0.757 s26:0.773 s27:0.785
LEFT K=8 cost=0.0025 group=censored n=4 alpha_ann_med=0.1414[0.1061,0.1521] t_med=1.8185[1.4284,1.8934] se_alpha_ann_med=0.0774 beta_med=0.6808[0.6719,0.7071] resid_vol_wk_med=0.0258[0.0248,0.0270] term_med=2.7376[2.2219,2.9311] dd_med=-0.3076[-0.3289,-0.2849] legs_med=912[911,914] occ_med=0.7999[0.7980,0.8005]
LEFT K=8 cost=0.0025 group=lowQ1_bottom8 n=8 alpha_ann_med=0.1510[0.1061,0.1567] t_med=1.9576[1.4284,2.1117] se_alpha_ann_med=0.0756 beta_med=0.6808[0.6604,0.7071] resid_vol_wk_med=0.0253[0.0240,0.0270] term_med=2.9007[2.2219,3.0099] dd_med=-0.2916[-0.3289,-0.2492] legs_med=912[908,915] occ_med=0.7991[0.7962,0.8009]
LEFT K=8 cost=0.0025 group=mid14 n=14 alpha_ann_med=0.1875[0.1704,0.2336] t_med=2.4256[2.1375,2.5956] se_alpha_ann_med=0.0778 beta_med=0.7167[0.6683,0.7401] resid_vol_wk_med=0.0260[0.0233,0.0353] term_med=3.5975[3.2442,4.7474] dd_med=-0.2439[-0.3007,-0.2078] legs_med=911[908,915] occ_med=0.7981[0.7959,0.8020]
LEFT K=8 cost=0.0025 group=topQ4_top8 n=8 alpha_ann_med=0.2373[0.2036,0.2616] t_med=2.9915[2.6742,3.1471] se_alpha_ann_med=0.0771 beta_med=0.7046[0.6883,0.7343] resid_vol_wk_med=0.0258[0.0254,0.0303] term_med=4.8123[3.9524,5.5476] dd_med=-0.2335[-0.2516,-0.2271] legs_med=911[908,917] occ_med=0.7980[0.7962,0.8034]
LEFT K=8 cost=0.0025 group=rest22 n=22 alpha_ann_med=0.2044[0.1704,0.2616] t_med=2.5302[2.1375,3.1471] se_alpha_ann_med=0.0771 beta_med=0.7104[0.6683,0.7401] resid_vol_wk_med=0.0258[0.0233,0.0353] term_med=3.9863[3.2442,5.5476] dd_med=-0.2398[-0.3007,-0.2078] legs_med=911[908,917] occ_med=0.7981[0.7959,0.8034]
LEFT K=8 cost=0.0050 group=censored n=4 alpha_ann_med=0.0966[0.0618,0.1070] t_med=1.2368[0.8305,1.3267] se_alpha_ann_med=0.0776 beta_med=0.6798[0.6706,0.7054] resid_vol_wk_med=0.0259[0.0249,0.0272] term_med=2.0592[1.6762,2.1976] dd_med=-0.3459[-0.3746,-0.3149] legs_med=912[911,914] occ_med=0.7999[0.7980,0.8005]
LEFT K=8 cost=0.0050 group=lowQ1_bottom8 n=8 alpha_ann_med=0.1065[0.0618,0.1117] t_med=1.3649[0.8305,1.5052] se_alpha_ann_med=0.0757 beta_med=0.6798[0.6592,0.7054] resid_vol_wk_med=0.0253[0.0241,0.0272] term_med=2.1826[1.6762,2.2583] dd_med=-0.3206[-0.3746,-0.2682] legs_med=912[908,915] occ_med=0.7991[0.7962,0.8009]
LEFT K=8 cost=0.0050 group=mid14 n=14 alpha_ann_med=0.1446[0.1260,0.1918] t_med=1.8530[1.5816,2.0197] se_alpha_ann_med=0.0781 beta_med=0.7154[0.6663,0.7398] resid_vol_wk_med=0.0261[0.0234,0.0356] term_med=2.7307[2.4442,3.6235] dd_med=-0.2731[-0.3278,-0.2226] legs_med=911[908,915] occ_med=0.7981[0.7959,0.8020]
LEFT K=8 cost=0.0050 group=topQ4_top8 n=8 alpha_ann_med=0.1944[0.1610,0.2146] t_med=2.4193[2.1075,2.5802] se_alpha_ann_med=0.0773 beta_med=0.7033[0.6876,0.7330] resid_vol_wk_med=0.0258[0.0255,0.0305] term_med=3.6533[3.0053,4.1124] dd_med=-0.2582[-0.2884,-0.2486] legs_med=911[908,917] occ_med=0.7980[0.7962,0.8034]
LEFT K=8 cost=0.0050 group=rest22 n=22 alpha_ann_med=0.1608[0.1260,0.2146] t_med=1.9527[1.5816,2.5802] se_alpha_ann_med=0.0773 beta_med=0.7090[0.6663,0.7398] resid_vol_wk_med=0.0258[0.0234,0.0356] term_med=3.0055[2.4442,4.1124] dd_med=-0.2614[-0.3278,-0.2226] legs_med=911[908,917] occ_med=0.7981[0.7959,0.8034]
LEFT K=8 cost=0.0075 group=censored n=4 alpha_ann_med=0.0519[0.0175,0.0619] t_med=0.6578[0.2347,0.7636] se_alpha_ann_med=0.0779 beta_med=0.6786[0.6692,0.7036] resid_vol_wk_med=0.0260[0.0250,0.0273] term_med=1.5485[1.2642,1.6473] dd_med=-0.3818[-0.4190,-0.3465] legs_med=912[911,914] occ_med=0.7999[0.7980,0.8005]
LEFT K=8 cost=0.0075 group=lowQ1_bottom8 n=8 alpha_ann_med=0.0619[0.0175,0.0667] t_med=0.7681[0.2347,0.9001] se_alpha_ann_med=0.0758 beta_med=0.6786[0.6580,0.7042] resid_vol_wk_med=0.0253[0.0241,0.0273] term_med=1.6419[1.2642,1.6942] dd_med=-0.3523[-0.4190,-0.3139] legs_med=912[908,915] occ_med=0.7991[0.7962,0.8009]
LEFT K=8 cost=0.0075 group=mid14 n=14 alpha_ann_med=0.1016[0.0816,0.1499] t_med=1.3244[1.0301,1.4855] se_alpha_ann_med=0.0784 beta_med=0.7140[0.6643,0.7395] resid_vol_wk_med=0.0262[0.0235,0.0359] term_med=2.0724[1.8412,2.7651] dd_med=-0.2985[-0.3540,-0.2562] legs_med=911[908,915] occ_med=0.7981[0.7959,0.8020]
LEFT K=8 cost=0.0075 group=topQ4_top8 n=8 alpha_ann_med=0.1515[0.1183,0.1728] t_med=1.8974[1.5430,2.0321] se_alpha_ann_med=0.0775 beta_med=0.7019[0.6869,0.7315] resid_vol_wk_med=0.0259[0.0256,0.0307] term_med=2.7730[2.2850,3.1270] dd_med=-0.2997[-0.3369,-0.2707] legs_med=911[908,917] occ_med=0.7980[0.7962,0.8034]
LEFT K=8 cost=0.0075 group=rest22 n=22 alpha_ann_med=0.1166[0.0816,0.1728] t_med=1.3991[1.0301,2.0321] se_alpha_ann_med=0.0775 beta_med=0.7074[0.6643,0.7395] resid_vol_wk_med=0.0259[0.0235,0.0359] term_med=2.2650[1.8412,3.1270] dd_med=-0.2997[-0.3540,-0.2562] legs_med=911[908,917] occ_med=0.7981[0.7959,0.8034]
LEFT K=8 cost=0.0100 group=censored n=4 alpha_ann_med=0.0065[-0.0268,0.0177] t_med=0.0781[-0.3576,0.2149] se_alpha_ann_med=0.0783 beta_med=0.6774[0.6676,0.7016] resid_vol_wk_med=0.0262[0.0251,0.0275] term_med=1.1637[0.9532,1.2354] dd_med=-0.4231[-0.4608,-0.3805] legs_med=912[911,914] occ_med=0.7999[0.7980,0.8005]
LEFT K=8 cost=0.0100 group=lowQ1_bottom8 n=8 alpha_ann_med=0.0172[-0.0268,0.0222] t_med=0.2101[-0.3576,0.2979] se_alpha_ann_med=0.0760 beta_med=0.6774[0.6566,0.7028] resid_vol_wk_med=0.0254[0.0242,0.0275] term_med=1.2349[0.9532,1.2708] dd_med=-0.3903[-0.4608,-0.3602] legs_med=912[908,915] occ_med=0.7991[0.7962,0.8009]
LEFT K=8 cost=0.0100 group=mid14 n=14 alpha_ann_med=0.0585[0.0372,0.1080] t_med=0.7432[0.4841,0.9965] se_alpha_ann_med=0.0786 beta_med=0.7121[0.6622,0.7391] resid_vol_wk_med=0.0263[0.0236,0.0362] term_med=1.5725[1.3866,2.1096] dd_med=-0.3305[-0.3843,-0.2829] legs_med=911[908,915] occ_med=0.7981[0.7959,0.8020]
LEFT K=8 cost=0.0100 group=topQ4_top8 n=8 alpha_ann_med=0.1085[0.0756,0.1309] t_med=1.3857[0.9816,1.5124] se_alpha_ann_med=0.0778 beta_med=0.7004[0.6862,0.7300] resid_vol_wk_med=0.0260[0.0257,0.0310] term_med=2.1045[1.7373,2.3909] dd_med=-0.3507[-0.3822,-0.2937] legs_med=911[908,917] occ_med=0.7980[0.7962,0.8034]
LEFT K=8 cost=0.0100 group=rest22 n=22 alpha_ann_med=0.0724[0.0372,0.1309] t_med=0.8851[0.4841,1.5124] se_alpha_ann_med=0.0779 beta_med=0.7056[0.6622,0.7391] resid_vol_wk_med=0.0260[0.0236,0.0362] term_med=1.7068[1.3866,2.3909] dd_med=-0.3503[-0.3843,-0.2829] legs_med=911[908,917] occ_med=0.7981[0.7959,0.8034]
LEFTSEG K=8 cost=0.0050 group=censored n=4 seg1_term_med=1.4108[1.3600,1.4549] seg2_term_med=1.4448[1.2324,1.5403] alpha1_med=0.0766[0.0650,0.0836] t1_med=0.8071[0.7153,0.8423] alpha2_med=0.1104[0.0561,0.1327] t2_med=0.9113[0.4742,0.9903] y2021_med=1.1806 y2022_med=1.1780 y2023_med=1.0218 y2024_med=1.0964 y2025_med=1.5762 y2026_med=0.8262
LEFTSEG K=8 cost=0.0050 group=lowQ1_bottom8 n=8 seg1_term_med=1.4595[1.3600,1.6013] seg2_term_med=1.4254[1.2324,1.5403] alpha1_med=0.0856[0.0650,0.1192] t1_med=0.9174[0.7153,1.2449] alpha2_med=0.1061[0.0561,0.1327] t2_med=0.9245[0.4742,0.9903] y2021_med=1.1806 y2022_med=1.1941 y2023_med=1.0483 y2024_med=1.0894 y2025_med=1.4834 y2026_med=0.8804
LEFTSEG K=8 cost=0.0050 group=mid14 n=14 seg1_term_med=1.5750[1.3763,1.8664] seg2_term_med=1.7811[1.4453,2.1111] alpha1_med=0.1131[0.0655,0.1709] t1_med=1.1845[0.7266,1.8158] alpha2_med=0.1829[0.1104,0.2406] t2_med=1.4341[0.9766,1.9131] y2021_med=1.1922 y2022_med=1.1715 y2023_med=1.1103 y2024_med=1.2049 y2025_med=1.5845 y2026_med=0.9157
LEFTSEG K=8 cost=0.0050 group=topQ4_top8 n=8 seg1_term_med=1.5201[1.4232,1.9361] seg2_term_med=2.1307[1.9562,2.8896] alpha1_med=0.1017[0.0785,0.1834] t1_med=1.0925[0.8671,1.9236] alpha2_med=0.2434[0.2141,0.3485] t2_med=1.9253[1.7394,2.4165] y2021_med=1.2134 y2022_med=1.2243 y2023_med=1.0929 y2024_med=1.1323 y2025_med=1.8526 y2026_med=1.0312
LEFTSEG K=8 cost=0.0050 group=rest22 n=22 seg1_term_med=1.5528[1.3763,1.9361] seg2_term_med=1.9535[1.4453,2.8896] alpha1_med=0.1095[0.0655,0.1834] t1_med=1.1425[0.7266,1.9236] alpha2_med=0.2129[0.1104,0.3485] t2_med=1.6835[0.9766,2.4165] y2021_med=1.2048 y2022_med=1.1805 y2023_med=1.1064 y2024_med=1.1439 y2025_med=1.7268 y2026_med=0.9424
LEFTSEED seed=0 bp=<0.250 alpha025=0.1500 t025=1.85 term025=2.8703 alpha05=0.1059 t05=1.30 term05=2.1677 alpha10=0.0177 t10=0.21 term10=1.2354 beta05=0.6743 resid05=0.0272 dd05=-0.3266 legs=913 occ=0.8002 alpha1=0.0774 t1=0.83 alpha2=0.1327 t2=0.99
LEFTSEED seed=11 bp=<0.250 alpha025=0.1521 t025=1.89 term025=2.9311 alpha05=0.1070 t05=1.33 term05=2.1976 alpha10=0.0167 t10=0.21 term10=1.2344 beta05=0.7054 resid05=0.0270 dd05=-0.3652 legs=914 occ=0.8005 alpha1=0.0836 t1=0.84 alpha2=0.1259 t2=0.99
LEFTSEED seed=16 bp=<0.250 alpha025=0.1061 t025=1.43 term025=2.2219 alpha05=0.0618 t05=0.83 term05=1.6762 alpha10=-0.0268 t10=-0.36 term10=0.9532 beta05=0.6706 resid05=0.0249 dd05=-0.3746 legs=912 occ=0.7995 alpha1=0.0650 t1=0.72 alpha2=0.0561 t2=0.47
LEFTSEED seed=17 bp=<0.250 alpha025=0.1327 t025=1.78 term025=2.6048 alpha05=0.0873 t05=1.17 term05=1.9507 alpha10=-0.0037 t10=-0.05 term10=1.0929 beta05=0.6853 resid05=0.0249 dd05=-0.3149 legs=911 occ=0.7980 alpha1=0.0758 t1=0.78 alpha2=0.0949 t2=0.83
LEFTSEED seed=10 bp=0.276% alpha025=0.1553 t025=2.02 term025=2.9850 alpha05=0.1101 t05=1.43 term05=2.2362 alpha10=0.0195 t10=0.25 term10=1.2541 beta05=0.7046 resid05=0.0257 dd05=-0.2920 legs=911 occ=0.7987 alpha1=0.1083 t1=1.11 alpha2=0.1094 t2=0.92
LEFTSEED seed=14 bp=0.280% alpha025=0.1462 t025=2.04 term025=2.8056 alpha05=0.1010 t05=1.40 term05=2.1051 alpha10=0.0105 t10=0.15 term10=1.1843 beta05=0.6706 resid05=0.0241 dd05=-0.2682 legs=908 occ=0.7962 alpha1=0.0877 t1=0.99 alpha2=0.1097 t2=0.96
LEFTSEED seed=24 bp=0.283% alpha025=0.1567 t025=2.04 term025=3.0099 alpha05=0.1117 t05=1.45 term05=2.2583 alpha10=0.0217 t10=0.28 term10=1.2708 beta05=0.7054 resid05=0.0257 dd05=-0.3124 legs=910 occ=0.7971 alpha1=0.1161 t1=1.08 alpha2=0.1029 t2=0.93
LEFTSEED seed=22 bp=0.313% alpha025=0.1557 t025=2.11 term025=2.9553 alpha05=0.1112 t05=1.51 term05=2.2276 alpha10=0.0222 t10=0.30 term10=1.2647 beta05=0.6592 resid05=0.0247 dd05=-0.3264 legs=915 occ=0.8009 alpha1=0.1192 t1=1.24 alpha2=0.0986 t2=0.88
LEFTCORR bp_bound_vs_alpha05 pearson=+0.919 spearman=+0.909 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_t05 pearson=+0.972 spearman=+0.989 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_term05 pearson=+0.919 spearman=+0.907 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_beta05 pearson=+0.250 spearman=+0.204 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_resid05 pearson=+0.198 spearman=+0.300 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_legs pearson=+0.054 spearman=-0.031 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_occ pearson=+0.053 spearman=-0.106 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_dd05 pearson=+0.608 spearman=+0.585 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_alpha1 pearson=+0.362 spearman=+0.334 (n=30, censored at 0.250 bound)
LEFTCORR bp_bound_vs_alpha2 pearson=+0.849 spearman=+0.859 (n=30, censored at 0.250 bound)
LEFTCORR alpha05_vs_resid05 pearson=+0.526 alpha05_vs_beta05=+0.412 alpha1_vs_alpha2=+0.011
LEFTDECOMP group=censored alpha_med=0.0966 se_med=0.0776 t_med=1.24 resid_med=0.0259
LEFTDECOMP group=lowQ1_bottom8 alpha_med=0.1065 se_med=0.0757 t_med=1.36 resid_med=0.0253
LEFTDECOMP group=topQ4_top8 alpha_med=0.1944 se_med=0.0773 t_med=2.42 resid_med=0.0258
LEFTRECOVER K=8 group=censored bp_pct_med=0.250 bp_list=0.250 0.250 0.250 0.250 rank_in_K=[1, 1, 1, 1] alpha05_med=0.0966 t05_med=1.24 term05_med=2.0592 all30_alpha05_med=0.1446 all30_t05_med=1.85 all30_term05_med=2.7307
LEFTRECOVER K=8 group=lowQ1_bottom8 bp_pct_med=0.263 bp_list=0.250 0.250 0.250 0.250 0.276 0.280 0.283 0.313 rank_in_K=[1, 1, 1, 1, 5, 6, 7, 8] alpha05_med=0.1065 t05_med=1.36 term05_med=2.1826 all30_alpha05_med=0.1446 all30_t05_med=1.85 all30_term05_med=2.7307
LEFTRECOVER K=12 group=censored bp_pct_med=0.630 bp_list=0.646 0.615 0.437 0.900 rank_in_K=[21, 17, 5, 30] alpha05_med=0.1536 t05_med=2.26 term05_med=2.8118 all30_alpha05_med=0.1466 all30_t05_med=2.11 all30_term05_med=2.6968
LEFTRECOVER K=12 group=lowQ1_bottom8 bp_pct_med=0.559 bp_list=0.646 0.615 0.437 0.900 0.492 0.504 0.440 0.697 rank_in_K=[21, 17, 5, 30, 11, 14, 6, 25] alpha05_med=0.1389 t05_med=2.09 term05_med=2.5982 all30_alpha05_med=0.1466 all30_t05_med=2.11 all30_term05_med=2.6968
LEFTRECOVER K=16 group=censored bp_pct_med=0.636 bp_list=0.659 0.682 0.613 0.594 rank_in_K=[20, 23, 15, 12] alpha05_med=0.1399 t05_med=2.28 term05_med=2.5786 all30_alpha05_med=0.1330 all30_t05_med=2.25 all30_term05_med=2.4702
LEFTRECOVER K=16 group=lowQ1_bottom8 bp_pct_med=0.606 bp_list=0.659 0.682 0.613 0.594 0.709 0.515 0.558 0.599 rank_in_K=[20, 23, 15, 12, 24, 5, 8, 13] alpha05_med=0.1310 t05_med=2.22 term05_med=2.4497 all30_alpha05_med=0.1330 all30_t05_med=2.25 all30_term05_med=2.4702
NOTE groups defined by bp rank only (censored tied lowest, bottom8/next14/top8); no threshold scan, no rule change
NOTE seeds differ only by rng pick from same frozen candidate pool; mechanical channels checked = legs/occ/beta/resid_vol; alpha/term gaps beyond those = pick luck by construction
NOTE per-seed bp = 4512 piecewise-linear interp on each seed 4-tier t_alpha (vs same-tier bench); censored below not extrapolated, bound used only for rank/corr
NOTE cost in engine = per-leg round-trip deduction at exit (gross_factor-cost); bench cost = monthly one-way turnover x same rate (matched tiers, approx)
NOTE OLS t descriptive (autocorr/non-normal/in-sample rule, burst-day variant in-sample-inspired); n=30 seeds, group medians noisy
formal_pass=0 (left-tail seed composition audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)
```

formal_pass=0
