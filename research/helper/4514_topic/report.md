# 4514 62 alpha 成本断点逐年审计（续 4509：逐年/两段 alpha、t 与 t=1.96 断点成本，判定断点是否由单一年份驱动）

机制一句：成本每腿离场整额扣减、腿数固定，alpha 随成本近线性衰减（斜率约 −0.17/年化每 +1pp 往返成本）；若全样本 t=1.96 断点（4509：≈0.505%）只靠某一年撑起，则「基线贴 1.96」不是跨年稳健性而是单年事件，本项逐年/两段/剔一年复核，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；周收益302周（逐年51/50/50/51/53/47周，中位曲线主报、逐种子并列）；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权日均2860.7股 | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽；成本=每腿往返扣减；周按周末日归年/段 | 四档0.25/0.5/0.75/1%全样本alpha年化≈0.1874/0.1444/0.1015/0.0585、t_alpha=2.58/1.97/1.37/0.79、断点≈0.505%（assert对账4509）；逐年0.5%档alpha/t见下表 | 扣0.5% 2.7307 p10 2.1614 p90 3.7849；四档终值3.5975/2.7307/2.0724/1.5725 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617 | 段1 alpha年化四档0.1465/0.1036/0.0607/0.0176、t=1.60/1.13/0.66/0.19、断点≈0.060%（外推，0.25%档t已<1.96）；段2 alpha=0.2271/0.1843/0.1415/0.0986、t=2.00/1.61/1.22/0.85、断点≈0.275%（档间插值）；两段断点均远低于0.5%基线 | 0.5%档alpha年化/t：2021 0.1016/0.68、2022 0.2244/1.22、2023 0.0494/0.38、2024 0.1244/0.50、2025 0.3506/2.34、2026 0.0341/0.18；仅2025单年t>1.96、断点≈0.761%，其余五年0.25%档t亦<1.96、断点为负（线性外推） | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性） | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；同期随机=候选内30种子，0.5%档逐年种子t中位0.64/1.25/0.43/0.48/1.75/0.28、t>1.96占比仅2025达0.467（2022为0.100、余0.000）；周超额差值t四档2.263/1.713/1.170/0.641 | 不适用（同一样本冻结曲线审计，无真样本外，滚动样本外未核实） | 断点由2025单年主导：2025占全样本alpha份额约42.6%（近似）、剔2025后0.5%档t由1.97掉至1.16、断点由0.505%掉至≈0.109%（外推），次之为2022（份额约25.7%、剔除后t=1.62/断点0.344%）；alpha符号逐年皆正（0.5%档）但名义显著性跨年不成立——两段断点0.060%/0.275%均在基线之下，全样本0.505%只是合并302周+2025强年的产物，不得当稳健证据；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2037/4514_topic && python3 run.py > output.txt`（已实跑 exit=0，约10秒；只读本地 18w-work 面板）

对账（4509）：全样本 0.5% 档 t_alpha=1.97、t=1.96 断点成本≈0.505%——脚本 assert 复现（REPLICA_OK 行）；终值 2.7307、beta=0.7060、alpha年化≈0.1444 同 4504/4509。

## 公式与断点解法

成本线性进入周收益的近似：腿数/换手跨档固定、成本在离场整额扣减，故周对数收益 `y_w(c) ≈ y_w(c0) − k·(c−c0)`（k 为有效周腿数含基准成本抵消；复利与中位曲线使之为近似非恒等）。于是 `alpha(c) ≈ alpha(c0) + slope_alpha·(c−c0)`，`t(c)=alpha(c)/SE_alpha(c)`，SE 随 c 缓变。实测 slope_alpha 逐段 −0.1392~−0.1964（年化每 +1pp 往返成本，全样本 −0.1718），与 4509 衰减步长一致。断点两解法：(i) t(c) 在 [0.25%,1%] 内穿 1.96 时档间分段线性插值；(ii) 穿越在档外时四点线性拟合 `t(c)=a+b·c` 解 `c*=(1.96−a)/b`，标 EXTRAP（未模拟）；断点为负表示线性近似下零/负成本 t 亦 <1.96，即该段 alpha 本身不够显著、与成本无关。

## 逐年/两段表（中位曲线 vs 同档基准；全数字见 output.txt SEG/DRIVER/SEED 行）

| 段 | 周数 | alpha年化≈ @0.25/0.5/0.75/1% | t_alpha @同四档 | beta@0.5% | t=1.96断点成本 | alpha归零成本（外推） |
|---|---|---|---|---|---|---|
| 全样本 | 302 | 0.1874/0.1444/0.1015/0.0585 | 2.58/1.97/1.37/0.79 | 0.7060 | ≈0.505%（插值） | ≈1.341% |
| 段1 2021–23 | 151 | 0.1465/0.1036/0.0607/0.0176 | 1.60/1.13/0.66/0.19 | 0.7261 | ≈0.060%（外推） | ≈1.103% |
| 段2 2024–26 | 151 | 0.2271/0.1843/0.1415/0.0986 | 2.00/1.61/1.22/0.85 | 0.6974 | ≈0.275%（插值） | ≈1.576% |
| 2021 | 51 | 0.1364/0.1016/0.0668/0.0320 | 0.92/0.68/0.45/0.22 | 0.3902 | ≈−0.867%（外推） | ≈1.230% |
| 2022 | 50 | 0.2735/0.2244/0.1754/0.1262 | 1.49/1.22/0.95/0.68 | 0.7609 | ≈−0.190%（外推） | ≈1.643% |
| 2023 | 50 | 0.0954/0.0494/0.0039/−0.0415 | 0.74/0.38/0.03/−0.31 | 1.0881 | ≈−0.630%（外推） | ≈0.772% |
| 2024 | 51 | 0.1648/0.1244/0.0839/0.0434 | 0.66/0.50/0.33/0.17 | 0.6537 | ≈−1.737%（外推） | ≈1.268% |
| 2025 | 53 | 0.3969/0.3506/0.3005/0.2502 | 2.70/2.34/1.97/1.65 | 0.8042 | ≈0.761%（插值） | ≈2.280% |
| 2026（至11-30） | 47 | 0.0749/0.0341/−0.0038/−0.0430 | 0.40/0.18/−0.02/−0.22 | 0.6827 | ≈−1.649%（外推） | ≈0.724% |

## 驱动判定（剔一年，0.5% 档）

| 剔除年 | 该年alpha份额≈ | 剔除后alpha年化/t | 剔除后断点 | Δt / Δ断点(pp) |
|---|---|---|---|---|
| 2021 | 0.119 | 0.1666/2.02 | ≈0.526% | +0.05/+0.021 |
| 2022 | 0.257 | 0.1300/1.62 | ≈0.344% | −0.35/−0.161 |
| 2023 | 0.057 | 0.1621/1.95 | ≈0.493% | −0.03/−0.012 |
| 2024 | 0.145 | 0.1476/2.04 | ≈0.532% | +0.07/+0.027 |
| 2025 | 0.426 | 0.0960/1.16 | ≈0.109%（外推） | −0.81/−0.396 |
| 2026 | 0.037 | 0.1636/2.05 | ≈0.541% | +0.08/+0.036 |

读法：**是，单一年份（2025）主导**。六年中仅 2025 单年 t 在基线档 >1.96（2.34，断点 0.761% 亦为唯一高于基线的单年断点），逐种子口径同向（种子 t 中位 1.75、46.7% 种子 >1.96，其余年份 ≤10%）。剔 2025 是唯一使全样本 t 跌破 1.96 且断点塌到 0.25% 档之下的剔除（Δt=−0.81、Δ断点=−0.396pp，均数倍于次大项 2022 的 −0.35/−0.161pp）；剔 2022 后亦跌破（t=1.62），即显著性实际靠 2025+2022 两年、2025 为主。反面：alpha 符号不靠单年——0.5% 档逐年 alpha 全正（0.0341~0.3506），剔任一年 alpha 仍正（0.0960~0.1666）、归零成本外推 1.077%~1.460%；脆的是 t 不是符号，与 4509 结论一致且定位到年份。两段各自断点（0.060%/0.275%）都低于基线，说明全样本断点 0.505% 还含「合并周数放大 t」的机械成分，分段看基线档从未显著。

## 未核实与边界

- 逐年仅 47–53 周，单年 t/断点噪声极大、beta 逐年漂移明显（0.3902~1.0881），只作描述不作判定；alpha 份额为 alpha×周数 的近似分解（各年 beta/SE 不同，非精确归因）。
- OLS t 未做自相关/异方差修正；中位曲线非可交易；爆发日变体样本内启发、无真样本外，alpha 水平可能高估、断点随之乐观；2026 为至 11-30 的不完整年。
- 档外断点/归零成本为四点线性外推、未模拟；负断点只表示该段显著性不足、非可达成本。真实滑点未核实，纸面 0 腿。
- 本项为审计、无新策略格；冻结规则不变，62 仍 paper-only，formal_pass=0。

## 全结果（output.txt 原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (cost-breakpoint audit on frozen 62, no new rule search)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST incl_delisted_in_panel
BENCH_FUNNEL elig_stockdays=4093668 per_day_mean=2860.7 min=2571 max=2996
BENCH_TURNOVER total_oneway=14.6553 months=71 method=monthly_oneway_4473
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0075 term=1.1986 dd=-0.3153 seg1=1.1371 seg2=1.0541
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
CAND62 total=6258 cand_days=1182
WEEKS n_nav=303 n_ret=302 first_end=2021-01-08 last_end=2026-11-30 per_year=y2021:51 y2022:50 y2023:50 y2024:51 y2025:53 y2026:47
BENCHWK rate=0.0025 n=302 mean_wk=0.00090 vol_wk=0.0288 week_t=0.543
BENCHWK rate=0.0050 n=302 mean_wk=0.00078 vol_wk=0.0288 week_t=0.469
BENCHWK rate=0.0075 n=302 mean_wk=0.00066 vol_wk=0.0288 week_t=0.396
BENCHWK rate=0.0100 n=302 mean_wk=0.00053 vol_wk=0.0288 week_t=0.322
COST62 cost=0.0025 term=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1=1.7476 seg2=2.0519 week_t=2.327 excess_t=2.263 excess_mean_wk=0.00334 legs_med=911 y2021=1.2443 y2022=1.2546 y2023=1.1531 y2024=1.1812 y2025=1.7703 y2026=0.9718
REG62 cost=0.0025 FULL n=302 alpha_wk=0.00360 alpha_ann52=0.1874 t_alpha=2.58 beta=0.7075 t_beta=14.56 corr=0.6434 R2=0.4140 ymean_wk=0.00424 xmean_wk=0.00090 resid_vol_wk=0.0243
REG62 cost=0.0025 SEG1_2021_23 n=151 alpha_ann52=0.1465 t_alpha=1.60 beta=0.7296 corr=0.6095
REG62 cost=0.0025 SEG2_2024_26 n=151 alpha_ann52=0.2271 t_alpha=2.00 beta=0.6981 corr=0.6628
SEEDREG62 cost=0.0025 alpha_ann_med=0.1875 p10=0.1496 p90=0.2439 beta_med=0.7045 t_alpha_med=2.43 frac_seeds_t_gt1.96=0.867
COST62 cost=0.0050 term=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1=1.5217 seg2=1.7811 week_t=1.819 excess_t=1.713 excess_mean_wk=0.00255 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REG62 cost=0.0050 FULL n=302 alpha_wk=0.00278 alpha_ann52=0.1444 t_alpha=1.97 beta=0.7060 t_beta=14.42 corr=0.6398 R2=0.4093 ymean_wk=0.00333 xmean_wk=0.00078 resid_vol_wk=0.0245
REG62 cost=0.0050 SEG1_2021_23 n=151 alpha_ann52=0.1036 t_alpha=1.13 beta=0.7261 corr=0.6065
REG62 cost=0.0050 SEG2_2024_26 n=151 alpha_ann52=0.1843 t_alpha=1.61 beta=0.6974 corr=0.6587
SEEDREG62 cost=0.0050 alpha_ann_med=0.1446 p10=0.1055 p90=0.2003 beta_med=0.7032 t_alpha_med=1.85 frac_seeds_t_gt1.96=0.367
COST62 cost=0.0075 term=2.0724 p10=1.6309 p90=2.8604 dd_med=-0.3201 seg1=1.3248 seg2=1.5461 week_t=1.314 excess_t=1.170 excess_mean_wk=0.00176 legs_med=911 y2021=1.1543 y2022=1.1271 y2023=1.0428 y2024=1.0858 y2025=1.5851 y2026=0.8890
REG62 cost=0.0075 FULL n=302 alpha_wk=0.00195 alpha_ann52=0.1015 t_alpha=1.37 beta=0.7034 t_beta=14.24 corr=0.6351 R2=0.4034 ymean_wk=0.00241 xmean_wk=0.00066 resid_vol_wk=0.0247
REG62 cost=0.0075 SEG1_2021_23 n=151 alpha_ann52=0.0607 t_alpha=0.66 beta=0.7216 corr=0.6032
REG62 cost=0.0075 SEG2_2024_26 n=151 alpha_ann52=0.1415 t_alpha=1.22 beta=0.6957 corr=0.6530
SEEDREG62 cost=0.0075 alpha_ann_med=0.1016 p10=0.0612 p90=0.1566 beta_med=0.7018 t_alpha_med=1.32 frac_seeds_t_gt1.96=0.100
COST62 cost=0.0100 term=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1=1.1533 seg2=1.3421 week_t=0.818 excess_t=0.641 excess_mean_wk=0.00096 legs_med=911 y2021=1.1121 y2022=1.0682 y2023=0.9917 y2024=1.0416 y2025=1.4998 y2026=0.8501
REG62 cost=0.0100 FULL n=302 alpha_wk=0.00113 alpha_ann52=0.0585 t_alpha=0.79 beta=0.6985 t_beta=14.14 corr=0.6323 R2=0.3999 ymean_wk=0.00150 xmean_wk=0.00053 resid_vol_wk=0.0247
REG62 cost=0.0100 SEG1_2021_23 n=151 alpha_ann52=0.0176 t_alpha=0.19 beta=0.7187 corr=0.6006
REG62 cost=0.0100 SEG2_2024_26 n=151 alpha_ann52=0.0986 t_alpha=0.85 beta=0.6899 corr=0.6504
SEEDREG62 cost=0.0100 alpha_ann_med=0.0585 p10=0.0161 p90=0.1126 beta_med=0.7003 t_alpha_med=0.74 frac_seeds_t_gt1.96=0.000
REPLICA_OK 4504 cost05 term=2.7307 beta=0.7060 alpha_ann=0.1444 t_alpha=1.97 | cost10 alpha_ann=0.0585 t_alpha=0.79
SEG_TABLE seg n | alpha_ann@0.25/0.5/0.75/1.0 | t_alpha@same | beta@0.5 | bp_t1.96 method | alpha0_cost_extrap slope_alpha_per_1pp
SEG FULL n=302 alpha_ann=0.1874/0.1444/0.1015/0.0585 t_alpha=2.58/1.97/1.37/0.79 beta05=0.7060 bp_t196_cost=0.0051 (0.505%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0134 (1.341%) slope_alpha_per_1pp=-0.1718
SEG SEG1_2021_23 n=151 alpha_ann=0.1465/0.1036/0.0607/0.0176 t_alpha=1.60/1.13/0.66/0.19 beta05=0.7261 bp_t196_cost=0.0006 (0.060%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0110 (1.103%) slope_alpha_per_1pp=-0.1719
SEG SEG2_2024_26 n=151 alpha_ann=0.2271/0.1843/0.1415/0.0986 t_alpha=2.00/1.61/1.22/0.85 beta05=0.6974 bp_t196_cost=0.0028 (0.275%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0158 (1.576%) slope_alpha_per_1pp=-0.1713
SEG Y2021 n=51 alpha_ann=0.1364/0.1016/0.0668/0.0320 t_alpha=0.92/0.68/0.45/0.22 beta05=0.3902 bp_t196_cost=-0.0087 (-0.867%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0123 (1.230%) slope_alpha_per_1pp=-0.1392
SEG Y2022 n=50 alpha_ann=0.2735/0.2244/0.1754/0.1262 t_alpha=1.49/1.22/0.95/0.68 beta05=0.7609 bp_t196_cost=-0.0019 (-0.190%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0164 (1.643%) slope_alpha_per_1pp=-0.1964
SEG Y2023 n=50 alpha_ann=0.0954/0.0494/0.0039/-0.0415 t_alpha=0.74/0.38/0.03/-0.31 beta05=1.0881 bp_t196_cost=-0.0063 (-0.630%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0077 (0.772%) slope_alpha_per_1pp=-0.1824
SEG Y2024 n=51 alpha_ann=0.1648/0.1244/0.0839/0.0434 t_alpha=0.66/0.50/0.33/0.17 beta05=0.6537 bp_t196_cost=-0.0174 (-1.737%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0127 (1.268%) slope_alpha_per_1pp=-0.1618
SEG Y2025 n=53 alpha_ann=0.3969/0.3506/0.3005/0.2502 t_alpha=2.70/2.34/1.97/1.65 beta05=0.8042 bp_t196_cost=0.0076 (0.761%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0228 (2.280%) slope_alpha_per_1pp=-0.1961
SEG Y2026 n=47 alpha_ann=0.0749/0.0341/-0.0038/-0.0430 t_alpha=0.40/0.18/-0.02/-0.22 beta05=0.6827 bp_t196_cost=-0.0165 (-1.649%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0072 (0.724%) slope_alpha_per_1pp=-0.1567
SEG FULL_EXCL_Y2021 n=251 alpha_ann=0.2114/0.1666/0.1218/0.0768 t_alpha=2.58/2.02/1.46/0.92 beta05=0.7361 bp_t196_cost=0.0053 (0.526%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0143 (1.428%) slope_alpha_per_1pp=-0.1794
SEG FULL_EXCL_Y2022 n=252 alpha_ann=0.1718/0.1300/0.0882/0.0467 t_alpha=2.16/1.62/1.09/0.58 beta05=0.6967 bp_t196_cost=0.0034 (0.344%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0128 (1.279%) slope_alpha_per_1pp=-0.1668
SEG FULL_EXCL_Y2023 n=252 alpha_ann=0.2043/0.1621/0.1199/0.0776 t_alpha=2.47/1.95/1.43/0.92 beta05=0.6787 bp_t196_cost=0.0049 (0.493%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0146 (1.460%) slope_alpha_per_1pp=-0.1689
SEG FULL_EXCL_Y2024 n=251 alpha_ann=0.1909/0.1476/0.1043/0.0610 t_alpha=2.66/2.04/1.43/0.84 beta05=0.7356 bp_t196_cost=0.0053 (0.532%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0135 (1.352%) slope_alpha_per_1pp=-0.1732
SEG FULL_EXCL_Y2025 n=249 alpha_ann=0.1383/0.0960/0.0544/0.0130 t_alpha=1.68/1.16/0.65/0.15 beta05=0.6873 bp_t196_cost=0.0011 (0.109%) method=EXTRAP_linear4pt_below_0.25pct alpha0_cost=0.0108 (1.077%) slope_alpha_per_1pp=-0.1670
SEG FULL_EXCL_Y2026 n=255 alpha_ann=0.2069/0.1636/0.1197/0.0755 t_alpha=2.61/2.05/1.49/0.94 beta05=0.7091 bp_t196_cost=0.0054 (0.541%) method=interp_in_[0.25,1.0]pct alpha0_cost=0.0143 (1.432%) slope_alpha_per_1pp=-0.1752
REPLICA_OK 4509 FULL t_alpha@0.5pct=1.97 bp_t196=0.505% (4509: t~1.97, bp~0.505%)
DRIVER Y2021 alpha05=0.1016 t05=0.68 bp=-0.867%(EXTRAP_linear4pt_below_0.25pct) alpha_share_approx=0.119 | excl_this_year alpha05=0.1666 t05=2.02 bp=0.526%(interp_in_[0.25,1.0]pct) d_t_vs_full=+0.05 d_bp_pp=+0.021
DRIVER Y2022 alpha05=0.2244 t05=1.22 bp=-0.190%(EXTRAP_linear4pt_below_0.25pct) alpha_share_approx=0.257 | excl_this_year alpha05=0.1300 t05=1.62 bp=0.344%(interp_in_[0.25,1.0]pct) d_t_vs_full=-0.35 d_bp_pp=-0.161
DRIVER Y2023 alpha05=0.0494 t05=0.38 bp=-0.630%(EXTRAP_linear4pt_below_0.25pct) alpha_share_approx=0.057 | excl_this_year alpha05=0.1621 t05=1.95 bp=0.493%(interp_in_[0.25,1.0]pct) d_t_vs_full=-0.03 d_bp_pp=-0.012
DRIVER Y2024 alpha05=0.1244 t05=0.50 bp=-1.737%(EXTRAP_linear4pt_below_0.25pct) alpha_share_approx=0.145 | excl_this_year alpha05=0.1476 t05=2.04 bp=0.532%(interp_in_[0.25,1.0]pct) d_t_vs_full=+0.07 d_bp_pp=+0.027
DRIVER Y2025 alpha05=0.3506 t05=2.34 bp=0.761%(interp_in_[0.25,1.0]pct) alpha_share_approx=0.426 | excl_this_year alpha05=0.0960 t05=1.16 bp=0.109%(EXTRAP_linear4pt_below_0.25pct) d_t_vs_full=-0.81 d_bp_pp=-0.396
DRIVER Y2026 alpha05=0.0341 t05=0.18 bp=-1.649%(EXTRAP_linear4pt_below_0.25pct) alpha_share_approx=0.037 | excl_this_year alpha05=0.1636 t05=2.05 bp=0.541%(interp_in_[0.25,1.0]pct) d_t_vs_full=+0.08 d_bp_pp=+0.036
SEED_Y2021 n=51 alpha_ann_med=0.1016 p10=0.0568 p90=0.1373 t_med=0.64 frac_t_gt1.96=0.000
SEED_Y2022 n=50 alpha_ann_med=0.2464 p10=0.1565 p90=0.3562 t_med=1.25 frac_t_gt1.96=0.100
SEED_Y2023 n=50 alpha_ann_med=0.0618 p10=-0.0385 p90=0.1162 t_med=0.43 frac_t_gt1.96=0.000
SEED_Y2024 n=51 alpha_ann_med=0.1200 p10=0.0573 p90=0.2617 t_med=0.48 frac_t_gt1.96=0.000
SEED_Y2025 n=53 alpha_ann_med=0.3385 p10=0.1681 p90=0.4318 t_med=1.75 frac_t_gt1.96=0.467
SEED_Y2026 n=47 alpha_ann_med=0.0544 p10=-0.1176 p90=0.1930 t_med=0.28 frac_t_gt1.96=0.000
NOTE yearly n~47-53 weeks: single-year t/breakpoint very noisy, descriptive only; OLS t no autocorr/HAC correction
NOTE breakpoint outside [0.25%,1%] is linear extrapolation of 4 tiers, not simulated; negative bp means t<1.96 even at zero/negative cost in linear approx
NOTE median curve not tradable; burst-day variant in-sample-inspired, no true OOS; no threshold scanning, frozen rule unchanged
formal_pass=0 (by-year breakpoint audit only; 62 remains paper-only)
```

formal_pass=0
