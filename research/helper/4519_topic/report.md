# 4519 62 alpha 逐年显著性来源分解（续 4514：逐年 alpha/beta/残差波动/基准波动分解，判定 2025 显著是 alpha 大还是残差波动小）

机制一句：t_alpha=alpha/se_alpha，se_alpha=sigma_eps·sqrt(1/n+xbar²/Sxx)（sigma_eps=sqrt(RSS/(n-2))、Sxx=Σ(x-xbar)²=(n-1)sigma_x²，x=同档成本 PIT 主板等权基准周对数收益）；2025 是六年中唯一单年 t>1.96 的年份（4514），本项只做 alpha 分子 vs se 分母的算术归因与反事实互换，不改冻结规则、不扫阈值，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；周收益302周（逐年51/50/50/51/53/47周，中位曲线主报、逐种子并列）；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权日均2860.7股 | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽；成本=每腿往返扣减；周按周末日归年/段 | 四档0.25/0.5/0.75/1%全样本alpha年化≈0.1874/0.1444/0.1015/0.0585、t_alpha=2.58/1.97/1.37/0.79、断点≈0.505%；2025同四档alpha年化0.3969/0.3506/0.3005/0.2502、t=2.70/2.34/1.97/1.65、sigma_eps=0.0202/0.0207/0.0210/0.0209（分解主报0.5%档） | 扣0.5% 2.7307 p10 2.1614 p90 3.7849；四档终值3.5975/2.7307/2.0724/1.5725 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617 | 段1 alpha年化0.1036、se_alpha_wk=0.00176、t=1.13、beta=0.7261、sigma_eps=0.0216、sigma_x=0.0227、R2=0.3678；段2 alpha年化0.1843、se=0.00221、t=1.61、beta=0.6974、sigma_eps=0.0271、sigma_x=0.0339、R2=0.4339（均0.5%档） | 0.5%档alpha年化/se_wk/t：2021 0.1016/0.00286/0.68、2022 0.2244/0.00355/1.22、2023 0.0494/0.00251/0.38、2024 0.1244/0.00482/0.50、2025 0.3506/0.00289/2.34、2026 0.0341/0.00366/0.18；sigma_eps同序0.0200/0.0251/0.0178/0.0344/0.0207/0.0249 | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性） | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；同期随机=候选内30种子，0.5%档逐年种子t中位0.64/1.25/0.43/0.48/1.75/0.28、t>1.96占比仅2025达0.467；周超额差值t四档2.263/1.713/1.170/0.641 | 不适用（同一样本冻结曲线归因，无真样本外，滚动样本外未核实） | 2025显著以alpha大为主、残差波动偏小为辅：alpha年化0.3506为六年最高、约为其它五年中位0.1016的3.450倍，se=0.00289仅为其它五年中位0.00355的0.813倍（六年第三小、sigma_eps=0.0207亦第三小）；反事实换alpha为其它年中位而保留2025 se则t由2.34塌到0.68（换全期alpha亦仅0.96），保留2025 alpha换其它年中位se则t=1.90——对数分解alpha占85.7%、se占14.3%，但se的帮助恰是跨过1.96的那一小步；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2047-1215/4519_topic && python3 run.py > output.txt`（已实跑 exit=0，约13秒；只读本地 18w-work 面板；基础引擎与输出复制自 4514，新增 DECOMP/CF 段）

复现门（先于新数字）：脚本 assert 并打印 `REPLICA_OK 4514 Y2025 t05=2.34 excl2025_t05=1.16 FULL bp=0.505% alpha_share2025_approx=0.426`，另有 4504/4509 的 REPLICA_OK（终值 2.7307、beta=0.7060、alpha年化 0.1444、t=1.97、断点 0.505%）。

## 逐年分解表（0.5% 档，中位曲线 vs 同档基准；数字原样取自 output.txt DECOMP 行）

| 段 | n周 | alpha_wk | alpha年化≈ | se_alpha_wk | t_alpha | beta | sigma_eps | sigma_x | y波动 | R2 | corr |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 全样本 | 302 | 0.00278 | 0.1444 | 0.00141 | 1.97 | 0.7060 | 0.0245 | 0.0288 | 0.0318 | 0.4093 | 0.6398 |
| 段1 2021–23 | 151 | 0.00199 | 0.1036 | 0.00176 | 1.13 | 0.7261 | 0.0216 | 0.0227 | 0.0271 | 0.3678 | 0.6065 |
| 段2 2024–26 | 151 | 0.00354 | 0.1843 | 0.00221 | 1.61 | 0.6974 | 0.0271 | 0.0339 | 0.0359 | 0.4339 | 0.6587 |
| 2021 | 51 | 0.00195 | 0.1016 | 0.00286 | 0.68 | 0.3902 | 0.0200 | 0.0202 | 0.0213 | 0.1374 | 0.3707 |
| 2022 | 50 | 0.00432 | 0.2244 | 0.00355 | 1.22 | 0.7609 | 0.0251 | 0.0283 | 0.0328 | 0.4292 | 0.6552 |
| 2023 | 50 | 0.00095 | 0.0494 | 0.00251 | 0.38 | 1.0881 | 0.0178 | 0.0184 | 0.0266 | 0.5643 | 0.7512 |
| 2024 | 51 | 0.00239 | 0.1244 | 0.00482 | 0.50 | 0.6537 | 0.0344 | 0.0425 | 0.0439 | 0.3997 | 0.6322 |
| 2025 | 53 | 0.00674 | 0.3506 | 0.00289 | 2.34 | 0.8042 | 0.0207 | 0.0247 | 0.0285 | 0.4838 | 0.6955 |
| 2026（至11-30） | 47 | 0.00066 | 0.0341 | 0.00366 | 0.18 | 0.6827 | 0.0249 | 0.0326 | 0.0332 | 0.4492 | 0.6702 |
| 全样本剔2025 | 249 | 0.00185 | 0.0960 | 0.00159 | 1.16 | 0.6873 | 0.0251 | 0.0296 | 0.0323 | 0.3967 | 0.6298 |

se 口径：`se_alpha = sigma_eps·sqrt(1/n + xbar²/Sxx)`，脚本逐段 assert 该式与 OLS 协方差 se 一致（se_check 行）。2025 的 lev=sqrt(1/n+xbar²/Sxx)=0.1393，其中 1/sqrt(n)=0.1374（n=53 为六年最多）、xbar²/Sxx=0.000550（xmean_wk=0.00417，基准周均收益偏高使该项不为零但仍小）；其它五年 lev 中位 0.1416，lev 比 0.984——n 与基准离散度的贡献很小，se 差异几乎全来自 sigma_eps（2025/其它年中位比 0.830）。beta 2025=0.8042（其它年中位 0.6827）、R2=0.4838（中位 0.4292），但 beta 本身不直接进 se_alpha，只经残差 sigma_eps 体现。

## 反事实分解（0.5% 档；alpha/se 算术互换，非重模拟年份）

参照：其它五年（2021–24、2026）alpha_wk 中位 0.00195（年化 0.1016，恰为 2021 值）、均值 0.00205；se 中位 0.00355、均值 0.00348；sigma_eps 中位 0.0249、sigma_x 中位 0.0283。2025：alpha_wk=0.00674、se=0.00289、t=2.34。

| 反事实 | t |
|---|---|
| 2025 实际 | 2.34 |
| alpha 换其它年中位、保留 2025 se | 0.68 |
| alpha 换其它年均值、保留 2025 se | 0.71 |
| alpha 换全期 alpha（年化 0.1444）、保留 2025 se | 0.96 |
| 保留 2025 alpha、se 换其它年中位 | 1.90 |
| 保留 2025 alpha、se 换其它年均值 | 1.94 |
| 合成参照（其它年中位 alpha / 中位 se） | 0.55 |
| 保留 2025 alpha、sigma_eps 换其它年中位（lev 保留 2025） | 1.94 |
| 保留 2025 alpha 与 sigma_eps、lev 换其它年中位 | 2.30 |

逐年互换（CF_SWAP 行）：把任一其它年 alpha 放进 2025 的 se，t 仅 0.23–1.50（最高 2022 的 1.50）；把 2025 alpha 放进其它年 se，t 为 1.40（2024 的大 se）–2.68（2023 的小 se），2021/2023 的 se 下仍 >1.96。alpha 比（2025/各年）1.562–10.273，se 比 0.599–1.148。

对数分解（vs 合成参照）：ln t 比 1.4457 = ln alpha 比（3.450）1.2383 − ln se 比（0.813）(−0.2073)，即 alpha 占对数差距 85.7%、se 占 14.3%。

判定：**alpha 大是主因，残差波动小是次要助力**。2025 的 alpha 六年最高且与次高年（2022 年化 0.2244）拉开 1.562 倍；其 sigma_eps=0.0207/se=0.00289 只是六年第三小（2023、2021 更小却因 alpha 小而 t=0.38/0.68），不是「波动异常小」造出的显著。反事实两方向不对称：拿掉大 alpha 显著性立刻消失（t=0.68/0.96），拿掉小 se 只是从 2.34 降到 1.90——量级上次要，但恰好跌破 1.96，故「跨线」这一步仍依赖 2025 偏低的残差波动（sigma_eps 比其它年中位低 17.0%）；lev（n=53 与基准离散度）贡献可忽略（换 lev 中位 t 仍 2.30）。这与 4514「剔 2025 全样本 t 掉至 1.16」一致：全样本贴线显著靠的是 2025 的大 alpha 年，不是低波动年。

## 未核实与边界

- 逐年仅 47–53 周，单年 alpha/se/t 噪声极大，只作归因描述不作判定；反事实是 alpha/se 算术互换（se 打包 sigma_eps、n、xbar/Sxx），不是把某年收益序列重模拟，互换后 beta/R2 不自洽、未核实。
- OLS t 未做自相关/异方差修正；中位曲线非可交易；爆发日变体样本内启发、无真样本外，alpha 水平可能高估；2026 为至 11-30 的不完整年；真实滑点未核实，纸面 0 腿。
- 本项为归因审计、无新策略格；冻结规则不变，62 仍 paper-only，formal_pass=0。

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
REPLICA_OK 4514 Y2025 t05=2.34 excl2025_t05=1.16 FULL bp=0.505% alpha_share2025_approx=0.426
DECOMP_TABLE cost=0.0050 seg n alpha_wk alpha_ann52 se_alpha_wk t_alpha beta sigma_eps sigma_x yvol R2 corr xmean_wk lev_sqrt(1/n+xbar2/Sxx) se_check
DECOMP FULL n=302 alpha_wk=0.00278 alpha_ann52=0.1444 se_alpha_wk=0.00141 t_alpha=1.97 beta=0.7060 sigma_eps=0.0245 sigma_x=0.0288 yvol=0.0318 R2=0.4093 corr=0.6398 xmean_wk=0.00078 lev=0.0576 se_check=0.00141
DECOMP SEG1_2021_23 n=151 alpha_wk=0.00199 alpha_ann52=0.1036 se_alpha_wk=0.00176 t_alpha=1.13 beta=0.7261 sigma_eps=0.0216 sigma_x=0.0227 yvol=0.0271 R2=0.3678 corr=0.6065 xmean_wk=0.00108 lev=0.0815 se_check=0.00176
DECOMP SEG2_2024_26 n=151 alpha_wk=0.00354 alpha_ann52=0.1843 se_alpha_wk=0.00221 t_alpha=1.61 beta=0.6974 sigma_eps=0.0271 sigma_x=0.0339 yvol=0.0359 R2=0.4339 corr=0.6587 xmean_wk=0.00047 lev=0.0814 se_check=0.00221
DECOMP Y2021 n=51 alpha_wk=0.00195 alpha_ann52=0.1016 se_alpha_wk=0.00286 t_alpha=0.68 beta=0.3902 sigma_eps=0.0200 sigma_x=0.0202 yvol=0.0213 R2=0.1374 corr=0.3707 xmean_wk=0.00409 lev=0.1429 se_check=0.00286
DECOMP Y2022 n=50 alpha_wk=0.00432 alpha_ann52=0.2244 se_alpha_wk=0.00355 t_alpha=1.22 beta=0.7609 sigma_eps=0.0251 sigma_x=0.0283 yvol=0.0328 R2=0.4292 corr=0.6552 xmean_wk=-0.00148 lev=0.1416 se_check=0.00355
DECOMP Y2023 n=50 alpha_wk=0.00095 alpha_ann52=0.0494 se_alpha_wk=0.00251 t_alpha=0.38 beta=1.0881 sigma_eps=0.0178 sigma_x=0.0184 yvol=0.0266 R2=0.5643 corr=0.7512 xmean_wk=0.00058 lev=0.1415 se_check=0.00251
DECOMP Y2024 n=51 alpha_wk=0.00239 alpha_ann52=0.1244 se_alpha_wk=0.00482 t_alpha=0.50 beta=0.6537 sigma_eps=0.0344 sigma_x=0.0425 yvol=0.0439 R2=0.3997 corr=0.6322 xmean_wk=0.00064 lev=0.1400 se_check=0.00482
DECOMP Y2025 n=53 alpha_wk=0.00674 alpha_ann52=0.3506 se_alpha_wk=0.00289 t_alpha=2.34 beta=0.8042 sigma_eps=0.0207 sigma_x=0.0247 yvol=0.0285 R2=0.4838 corr=0.6955 xmean_wk=0.00417 lev=0.1393 se_check=0.00289
DECOMP Y2026 n=47 alpha_wk=0.00066 alpha_ann52=0.0341 se_alpha_wk=0.00366 t_alpha=0.18 beta=0.6827 sigma_eps=0.0249 sigma_x=0.0326 yvol=0.0332 R2=0.4492 corr=0.6702 xmean_wk=-0.00389 lev=0.1469 se_check=0.00366
DECOMP FULL_EXCL_Y2025 n=249 alpha_wk=0.00185 alpha_ann52=0.0960 se_alpha_wk=0.00159 t_alpha=1.16 beta=0.6873 sigma_eps=0.0251 sigma_x=0.0296 yvol=0.0323 R2=0.3967 corr=0.6298 xmean_wk=0.00005 lev=0.0634 se_check=0.00159
DECOMP_COST cost=0.0025 Y2025 alpha_ann52=0.3969 se_alpha_wk=0.00282 t_alpha=2.70 sigma_eps=0.0202 sigma_x=0.0246 beta=0.8055 | FULL alpha_ann52=0.1874 t_alpha=2.58 sigma_eps=0.0243
DECOMP_COST cost=0.0050 Y2025 alpha_ann52=0.3506 se_alpha_wk=0.00289 t_alpha=2.34 sigma_eps=0.0207 sigma_x=0.0247 beta=0.8042 | FULL alpha_ann52=0.1444 t_alpha=1.97 sigma_eps=0.0245
DECOMP_COST cost=0.0075 Y2025 alpha_ann52=0.3005 se_alpha_wk=0.00293 t_alpha=1.97 sigma_eps=0.0210 sigma_x=0.0247 beta=0.8068 | FULL alpha_ann52=0.1015 t_alpha=1.37 sigma_eps=0.0247
DECOMP_COST cost=0.0100 Y2025 alpha_ann52=0.2502 se_alpha_wk=0.00291 t_alpha=1.65 sigma_eps=0.0209 sigma_x=0.0248 beta=0.8032 | FULL alpha_ann52=0.0585 t_alpha=0.79 sigma_eps=0.0247
CF_REF other_years(2021-24,2026) alpha_wk_med=0.00195 alpha_ann52_med=0.1016 alpha_wk_mean=0.00205 se_alpha_wk_med=0.00355 se_alpha_wk_mean=0.00348 sigma_eps_med=0.0249 sigma_x_med=0.0283 beta_med=0.6827 R2_med=0.4292 | Y2025 alpha_wk=0.00674 se_alpha_wk=0.00289 t=2.34 sigma_eps=0.0207 sigma_x=0.0247 beta=0.8042 R2=0.4838 n=53
CF t_actual_2025=2.34
CF t_alpha_other_med__se_2025=0.68 (alpha_ann52=0.1016 with 2025 se)
CF t_alpha_other_mean__se_2025=0.71
CF t_alpha_full__se_2025=0.96 (full alpha_ann52=0.1444 with 2025 se; full n=302 alpha, not a yearly alpha)
CF t_alpha_2025__se_other_med=1.90 (2025 alpha with other-years median se)
CF t_alpha_2025__se_other_mean=1.94
CF t_ref_synthetic_alpha_other_med_over_se_other_med=0.55
CF_SWAP Y2021 t_actual=0.68 t_alpha_2021__se_2025=0.68 t_alpha_2025__se_2021=2.36 alpha_ratio_2025_over_2021=3.450 se_ratio_2025_over_2021=1.010
CF_SWAP Y2022 t_actual=1.22 t_alpha_2022__se_2025=1.50 t_alpha_2025__se_2022=1.90 alpha_ratio_2025_over_2022=1.562 se_ratio_2025_over_2022=0.813
CF_SWAP Y2023 t_actual=0.38 t_alpha_2023__se_2025=0.33 t_alpha_2025__se_2023=2.68 alpha_ratio_2025_over_2023=7.095 se_ratio_2025_over_2023=1.148
CF_SWAP Y2024 t_actual=0.50 t_alpha_2024__se_2025=0.83 t_alpha_2025__se_2024=1.40 alpha_ratio_2025_over_2024=2.819 se_ratio_2025_over_2024=0.599
CF_SWAP Y2026 t_actual=0.18 t_alpha_2026__se_2025=0.23 t_alpha_2025__se_2026=1.84 alpha_ratio_2025_over_2026=10.273 se_ratio_2025_over_2026=0.787
LOGDECOMP vs_other_med ln_t_ratio=1.4457 = ln_alpha_ratio(3.450)=1.2383 - ln_se_ratio(0.813)=-0.2073 alpha_share_of_log_gap=0.857 se_share_of_log_gap=0.143
SE_DECOMP se25=0.00289 sigma_eps25=0.0207 lev25=0.1393 n25=53 one_over_sqrt_n25=0.1374 xbar2_over_Sxx25=0.000550 | other_med sigma_eps=0.0249 lev=0.1416 sigma_ratio=0.830 lev_ratio=0.984
CF t_alpha_2025__se_sigma_other_med_lev_2025=1.94
CF t_alpha_2025__se_sigma_2025_lev_other_med=2.30
RANK alpha_desc=Y2025:0.3506 Y2022:0.2244 Y2024:0.1244 Y2021:0.1016 Y2023:0.0494 Y2026:0.0341
RANK se_asc=Y2023:0.00251 Y2021:0.00286 Y2025:0.00289 Y2022:0.00355 Y2026:0.00366 Y2024:0.00482
RANK sigma_eps_asc=Y2023:0.0178 Y2021:0.0200 Y2025:0.0207 Y2026:0.0249 Y2022:0.0251 Y2024:0.0344
NOTE counterfactuals are arithmetic swaps of alpha/se (se bundles sigma_eps,n,xbar/Sxx), not re-simulated years; yearly n~47-53, descriptive attribution only
NOTE yearly n~47-53 weeks: single-year t/breakpoint very noisy, descriptive only; OLS t no autocorr/HAC correction
NOTE breakpoint outside [0.25%,1%] is linear extrapolation of 4 tiers, not simulated; negative bp means t<1.96 even at zero/negative cost in linear approx
NOTE median curve not tradable; burst-day variant in-sample-inspired, no true OOS; no threshold scanning, frozen rule unchanged
formal_pass=0 (yearly significance source decomposition only; frozen rule unchanged, 62 remains paper-only)
```

formal_pass=0
