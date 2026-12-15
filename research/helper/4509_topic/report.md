# 4509 62 alpha 成本断点审计（续 4504：成本 0.25/0.5/0.75/1% 四档 alpha/beta/周 t 与滑点杀线对照）

机制一句：62 每腿往返成本在离场时整额扣减、腿数中位 911/种子（8 槽），换手高则 alpha 应随成本近线性衰减而 beta 基本不动；本项只找 alpha 对成本假设的脆弱点、不改冻结规则，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；周收益302周（ISO周末净值对数差，中位曲线主报、逐种子并列）；新试0格（四档成本为审计档、断点为档间插值/四点线性外推，非新模拟） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停封死顺延、封涨停不入），8槽；成本=每腿往返扣减（离场槽资本×(毛因子−cost)）；周按周末日归年/段 | 四档0.25/0.5/0.75/1%：终值3.5975/2.7307/2.0724/1.5725，alpha年化≈0.1874/0.1444/0.1015/0.0585，t_alpha=2.58/1.97/1.37/0.79，beta=0.7075/0.7060/0.7034/0.6985，周t=2.327/1.819/1.314/0.818；基准同档终值1.2898/1.2434/1.1986/1.1554（毛1.3380） | 扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现4504）；四档p10=2.8639/2.1614/1.6309/1.2294，p90=5.0041/3.7849/2.8604/2.1569 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617；基准同档-0.3088/-0.3120/-0.3153/-0.3185 | 终值段1=1.7476/1.5217/1.3248/1.1533、段2=2.0519/1.7811/1.5461/1.3421；alpha年化段1=0.1465/0.1036/0.0607/0.0176（t=1.60/1.13/0.66/0.19）、段2=0.2271/0.1843/0.1415/0.0986（t=2.00/1.61/1.22/0.85） | 年因子0.5%档1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；1%档1.1121/1.0682/0.9917/1.0416/1.4998/0.8501（2021~2026，2026至11-30；四档全列见output） | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性）；周t=1.96断点成本≈0.431%、周t=1.0断点≈0.908%（档间插值） | 对照=4504规范PIT主板等权同档成本（毛1.3380/0.5%档1.2434 assert复现）；同期随机=候选内30种子随机选股分布（逐种子alpha年化中位四档0.1875/0.1446/0.1016/0.0585，t_alpha>1.96种子占比0.867/0.367/0.100/0.000）；周超额差值t四档2.263/1.713/1.170/0.641（描述性） | 不适用（同一样本冻结曲线审计，无真样本外；断点为四档插值/外推，滚动样本外未核实） | alpha的脆弱点在统计显著性不在符号：衰减近乎完美线性（每+0.25pp往返成本alpha年化−0.0429、t_alpha约−0.60、周t约−0.50，beta仅0.7075→0.6985），t_alpha=1.96断点成本≈0.505%——恰在0.5%基线本身，基线之上任何额外成本即跌破名义1.96（周t/超额t断点更低，0.431%/0.388%，基线档已在断点之下）；但alpha符号不脆，1%档仍+0.0585（t=0.79）、归零外推≈1.34%（段1≈1.10%/段2≈1.58%，外推未模拟）；滑点杀线（中位单边>0.15%降级）纸面0腿不可判，若按基线外增量读、杀线对应有效成本0.80%、alpha≈0.093/t≈1.26/终值≈1.96，远在t断点之外；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2027-1215/4509_topic && python3 run.py > output.txt`（已实跑 exit=0，约11秒；只读本地 18w-work 面板）

对账（4504）：0.5%档 term=2.7307、beta=0.7060、alpha年化≈0.1444、t_alpha=1.97；1%档 alpha年化≈0.0585、t_alpha=0.79——脚本 assert 全部复现（REPLICA_OK 行）。

## 四档主表（中位曲线 vs 同档基准，302 周；全数字见 output.txt）

| 往返成本/腿 | 终值中位 (p10~p90) | alpha年化≈ | t_alpha | beta | corr/R² | 周t | 超额差值t | 逐种子alpha中位 (p10~p90) | 种子t_alpha>1.96占比 |
|---|---|---|---|---|---|---|---|---|---|
| 0.25% | 3.5975 (2.8639~5.0041) | 0.1874 | 2.58 | 0.7075 | 0.6434/0.4140 | 2.327 | 2.263 | 0.1875 (0.1496~0.2439) | 0.867 |
| 0.50%（基线） | 2.7307 (2.1614~3.7849) | 0.1444 | 1.97 | 0.7060 | 0.6398/0.4093 | 1.819 | 1.713 | 0.1446 (0.1055~0.2003) | 0.367 |
| 0.75% | 2.0724 (1.6309~2.8604) | 0.1015 | 1.37 | 0.7034 | 0.6351/0.4034 | 1.314 | 1.170 | 0.1016 (0.0612~0.1566) | 0.100 |
| 1.00% | 1.5725 (1.2294~2.1569) | 0.0585 | 0.79 | 0.6985 | 0.6323/0.3999 | 0.818 | 0.641 | 0.0585 (0.0161~0.1126) | 0.000 |

衰减步长（每 +0.25pp 往返成本，三步几乎恒定）：alpha年化 −0.0429/−0.0429/−0.0429；t_alpha −0.606/−0.599/−0.582；周t −0.508/−0.505/−0.496；beta −0.0015/−0.0026/−0.0048（全程仅 −0.0090）。换算：alpha年化每 +0.1pp 往返成本 −0.0172，每 +0.1pp 单边（双边合计）−0.0344。成本打的是 alpha 不是 beta——与 4504「成本敏感性在 alpha 不在 beta」一致，且四档下衰减线性度极高（腿数/换手固定、成本整额扣减的机械结果，不构成新证据）。

## 断点（档间分段线性插值；归零为四点线性外推，未模拟）

| 判据 | 断点往返成本 | 相对 0.5% 基线 |
|---|---|---|
| t_alpha = 1.96 | ≈0.505% | 基线本身（+0.005pp 即破） |
| 周t = 1.96 | ≈0.431% | 基线已在断点之下（基线周t=1.819） |
| 超额差值t = 1.96 | ≈0.388% | 基线已在断点之下（基线1.713） |
| t_alpha = 1.0 / 周t = 1.0 / 超额t = 1.0 | ≈0.910% / 0.908% / 0.830% | 基线 +0.33~0.41pp |
| alpha年化 = 0（外推） | ≈1.341%（段1≈1.103%、段2≈1.576%） | 基线 +0.84pp，未模拟仅描述 |
| 终值 = 1（log终值外推） | ≈1.410% | 未模拟仅描述 |

读法：**统计脆弱点就在基线**。0.5% 档 t_alpha=1.97 只是贴着 1.96，逐种子口径更弱（t中位1.85、仅36.7%种子>1.96），周t 与超额t 在基线档已低于 1.96；成本假设只要比 0.5% 高一丝，名义显著性即消失。但**经济符号不脆**：1% 档 alpha 仍 +0.0585、终值1.5725，两段 alpha 在 1% 档仍为正（段1 0.0176/t=0.19 已近零、段2 0.0986/t=0.85），归零需成本升至约1.34%（外推）。即「alpha 是否存在」对成本的容忍度（约+0.84pp）远大于「alpha 是否名义显著」的容忍度（约0）——引用 62 时不得把 t=1.97 当稳健证据，它是成本假设的函数。OLS t 本身未做自相关/异方差修正且规则样本内（爆发日变体样本内启发），1.96 只是描述性标尺、非显著性宣称。

## 滑点杀线对照（纸面 0 腿，不可判）

杀线：中位单边滑点 >0.15% 降级，有效腿 ≥30 且买卖各 ≥10 才判定；纸面目前 0 腿，**不可判**，以下仅为两种记账读法的算术对照，真实滑点未核实：

- **读法A（滑点为 0.5% 基线之外的增量）**：单边0.10%/0.15%/0.20% → 有效往返成本0.70%/0.80%/0.90%，档间插值 alpha年化≈0.110/0.093/0.076、t_alpha≈1.49/1.26/1.02、周t≈1.42/1.22/1.02、终值≈2.19/1.96/1.76。杀线（0.15%单边）在此读法下对应终值跌破2、t远低于1.96——杀线位置与「0.1%过/0.2%挂」证据带一致，定得不松。
- **读法B（0.5% 为含滑点的总预算）**：单边0.15% → 往返滑点0.30pp，预算内只剩0.20pp 给佣金/印花/其他；费用拆分未核实，预算是否够用无法在此判定。单边0.20%时只剩0.10pp。
- 两种读法下结论方向相同：杀线附近的执行质量已足以把 alpha 的名义显著性抹掉（读法A直接、读法B取决于未核实的费用拆分）；纸面攒满30腿前，成本假设仍是 62 最大的未核实项之一。

## 未核实与边界

- 中位曲线非可交易路径，与逐种子分布并读（方向一致、逐种子更弱）；OLS t 未做自相关/异方差修正，显著性未核实；爆发日变体样本内启发、无真样本外，alpha 水平本身可能高估，断点随之乐观。
- 成本模型为每腿固定往返扣减，不随成交额/波动/涨跌停排队变化；基准成本为月度单向换手近似（总单向换手14.6553），与候选每腿扣减口径不对称，alpha 衰减主要来自候选侧换手。真实滑点、封单排队、精确复权/分红未核实。
- 断点插值假设档间线性（四档实测衰减近恒定，插值误差小但仍为近似）；归零/终值=1 为四点线性外推、超出模拟范围，只作量级描述，不作判定依据；不扫阈值救活、不换分半方式。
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
DECAY alpha_ann per_+0.25pp_cost_steps=-0.0429 -0.0429 -0.0429 total_0.25_to_1.0=-0.1288
DECAY t_alpha per_+0.25pp_cost_steps=-0.6062 -0.5989 -0.5820 total_0.25_to_1.0=-1.7871
DECAY beta per_+0.25pp_cost_steps=-0.0015 -0.0026 -0.0048 total_0.25_to_1.0=-0.0090
DECAY week_t per_+0.25pp_cost_steps=-0.5082 -0.5049 -0.4962 total_0.25_to_1.0=-1.5093
DECAY excess_t per_+0.25pp_cost_steps=-0.5492 -0.5432 -0.5297 total_0.25_to_1.0=-1.6220
DECAY log_term per_+0.25pp_cost_steps=-0.2757 -0.2759 -0.2760 total_0.25_to_1.0=-0.8276
DECAY alpha_seg1 per_+0.25pp_cost_steps=-0.0429 -0.0429 -0.0431 total_0.25_to_1.0=-0.1289
DECAY alpha_seg2 per_+0.25pp_cost_steps=-0.0428 -0.0428 -0.0428 total_0.25_to_1.0=-0.1285
BREAKPOINT t_alpha=1.96 interp_cost=0.0051 (0.505% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT t_alpha=1.0 interp_cost=0.0091 (0.910% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT week_t=1.96 interp_cost=0.0043 (0.431% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT week_t=1.0 interp_cost=0.0091 (0.908% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT excess_t=1.96 interp_cost=0.0039 (0.388% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT excess_t=1.0 interp_cost=0.0083 (0.830% round-trip) [piecewise-linear between tiers, descriptive]
BREAKPOINT alpha_seg1=0.0 interp_cost=nan (nan% round-trip) [piecewise-linear between tiers, descriptive]
EXTRAP alpha_ann=0 linear4pt cost=0.0134 (1.341%) slope_per_1pp_cost=-0.1718 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP alpha_seg1=0 linear4pt cost=0.0110 (1.103%) slope_per_1pp_cost=-0.1719 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP alpha_seg2=0 linear4pt cost=0.0158 (1.576%) slope_per_1pp_cost=-0.1713 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
EXTRAP log_term=0 linear4pt cost=0.0141 (1.410%) slope_per_1pp_cost=-1.1034 [EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]
SENS alpha_ann slope=-17.179 per unit cost = -0.0172 per +0.1pp round-trip = -0.0344 per +0.1pp one-sided (both sides) [endpoint slope 0.25->1.0%]
SENS beta range 0.7075..0.6985 span=0.0090 (cost hits alpha, not beta)
SLIPKILL rule=median_one_sided_slippage>0.15%_downgrade judge_after>=30_paper_legs(buys>=10,sells>=10) paper_legs=0 status=NOT_JUDGEABLE
SLIPMAP_IF_INCREMENTAL one_sided=0.0010 eff_roundtrip_cost=0.0070 interp_alpha_ann=0.1101 interp_t_alpha=1.49 interp_week_t=1.415 interp_term=2.1899 [assumes slippage is EXTRA beyond 0.5% baseline budget; interp between tiers]
SLIPMAP_IF_WITHIN_BUDGET one_sided=0.0010 roundtrip_slippage=0.0020 remaining_of_0.5pct_budget_for_fees_etc=0.0030 [assumes 0.5% is total budget incl. slippage; fee split unverified]
SLIPMAP_IF_INCREMENTAL one_sided=0.0015 eff_roundtrip_cost=0.0080 interp_alpha_ann=0.0929 interp_t_alpha=1.26 interp_week_t=1.215 interp_term=1.9611 [assumes slippage is EXTRA beyond 0.5% baseline budget; interp between tiers]
SLIPMAP_IF_WITHIN_BUDGET one_sided=0.0015 roundtrip_slippage=0.0030 remaining_of_0.5pct_budget_for_fees_etc=0.0020 [assumes 0.5% is total budget incl. slippage; fee split unverified]
SLIPMAP_IF_INCREMENTAL one_sided=0.0020 eff_roundtrip_cost=0.0090 interp_alpha_ann=0.0757 interp_t_alpha=1.02 interp_week_t=1.016 interp_term=1.7561 [assumes slippage is EXTRA beyond 0.5% baseline budget; interp between tiers]
SLIPMAP_IF_WITHIN_BUDGET one_sided=0.0020 roundtrip_slippage=0.0040 remaining_of_0.5pct_budget_for_fees_etc=0.0010 [assumes 0.5% is total budget incl. slippage; fee split unverified]
NOTE cost in engine = per-leg round-trip deduction at exit (gross_factor-cost); bench cost = monthly one-way turnover x same rate (matched tiers, approx)
NOTE median curve not tradable; per-seed SEEDREG alongside; OLS t descriptive (autocorr/non-normal/in-sample rule, burst-day variant in-sample-inspired)
NOTE breakpoints are interpolation/extrapolation of 4 simulated tiers, not new simulations; no threshold scanning to revive, frozen rule unchanged
formal_pass=0 (alpha cost-breakpoint audit only; 62 remains paper-only, slippage kill line not judgeable at 0 paper legs)
```

formal_pass=0
