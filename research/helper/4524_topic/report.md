# 4524 62 的 2025 年 alpha 贡献集中度审计（续 4519：2025 入槽腿 log 贡献 top5/top10 占比、重复入选票贡献与剔除 top 腿后 alpha/t）

机制一句：4519 判定 2025 显著以 alpha 大为主（年化 0.3506、t=2.34）；本项把 2025 入槽腿逐腿记账，腿 log 贡献 c=w_entry·log(net_factor)（w_entry=入场时该槽资金/组合标记净值，net_factor=持有期毛因子−成本），并事后剔除 top 腿（该槽改持现金、后续腿不变、不重抽）重构曲线看 alpha/t 塌多少，只归因不改冻结，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；2025入场已平仓腿中位184/种子（唯一票140、胜率0.587，0.5%档）；周收益302周（2025年53周）；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08；2025腿按入场年定义 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权日均2860.7股 | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽；成本=每腿往返扣减；剔腿=该槽持现金至原离场日、后续腿不变 | 2025 alpha年化/t四档0.25/0.5/0.75/1%：0.3969/2.70、0.3506/2.34、0.3005/1.97、0.2502/1.65；剔top5后同四档alpha 0.1537/0.1036/0.0511/0.0034、t 1.11/0.74/0.37/0.02；剔top10后alpha 0.0540/0.0038/-0.0469/-0.1022、t 0.44/0.03/-0.36/-0.77（主报0.5%档） | 扣0.5% 2.7307 p10 2.1614 p90 3.7849；剔2025 top5后终值中位2.1096、剔top10后1.8581、剔top20后1.6179 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617 | 段1 alpha年化0.1036、t=1.13；段2 alpha年化0.1843、t=1.61（0.5%档，4519口径） | 0.5%档alpha年化/t：2021 0.1016/0.68、2022 0.2244/1.22、2023 0.0494/0.38、2024 0.1244/0.50、2025 0.3506/2.34、2026 0.0341/0.18；逐年top5占正贡献比0.299/0.253/0.279/0.278/0.276/0.425 | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性）；全样本alpha t四档2.58/1.97/1.37/0.79，剔2025 top5后全样本alpha年化0.1014、t=1.42（0.5%档） | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；同期随机=候选内30种子，2025逐种子alpha中位0.3385、t中位1.75、t>1.96占比0.467；腿超额c_ex（扣同档基准持有期log）净和中位0.1956，top5/top10超额占净超额1.257/1.731（0.5%档） | 不适用（同一样本冻结曲线归因，无真样本外，滚动样本外未核实） | 2025大alpha在绝对量上靠少数腿、但集中度本身并不异常：184腿中top5占净log贡献0.505（占正贡献0.276）、top10占净0.734，事后剔top5后2025 alpha年化由0.3506塌到0.1036、t由2.34塌到0.74，剔top10后alpha≈0.0038、t=0.03；重复入选票贡献占净0.342、单票最高占0.164——然而top5占正贡献比0.276与其它年份0.253–0.299无异、剔top5在每一年都把当年alpha打到≤0.1036，说明这是62固有的肥尾依赖，2025特殊在净贡献总量大（sum_c净中位0.5008，其它年-0.2025–0.1711）而非更集中；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2057/4524_topic && python3 run.py > output.txt`（已实跑 exit=0，约17秒；只读本地 18w-work 面板；基础引擎与输出复制自 4519，新增 LEG 段）

复现门（先于新数字）：脚本 assert 并打印 `REPLICA_OK 4519 Y2025 alpha_ann=0.3506 t=2.34 sigma_eps=0.0207 se=0.00289`，另有 4504/4509/4514 的 REPLICA_OK；腿重构校验 `RECON_OK max_abs_diff_vs_engine_0.5pct=1.78e-15`（30 种子无剔除重构与引擎净值逐日一致，剔腿数字可信）。

## 2025 腿集中度（30 种子逐种子算、报中位；数字原样取自 output.txt CONC25/REPEAT25 行）

定义：2025 入场且已平仓的腿（中位 184 腿/种子）；c=w_entry·log(net_factor)，w_entry 为入场时槽资金占组合标记净值比（槽资金漂移使 w 可远离 1/8，seed0 top1 腿 w=0.2962）；c_ex=w_entry·(log(net_factor)−同档基准持有期 log 收益)。占比分母有二：净和 sum_c（含负腿）与正贡献和。sum_c 不是组合 log 收益的精确分解（8 槽复利/盯市），只作集中度诊断。

| 成本 | sum_c净中位 | sum_c正中位 | sum_cex净中位 | top1占净 | top3占净 | top5占净(p10–p90) | top10占净(p10–p90) | top20占净 | top5占正 | top10占正 | top5超额占净超额 | top10超额占净超额 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.25% | 0.5577 | 0.9364 | 0.2468 | 0.137 | 0.343 | 0.461(0.365–0.602) | 0.670(0.578–0.840) | 0.931 | 0.267 | 0.403 | 0.990 | 1.381 |
| 0.5% | 0.5008 | 0.9029 | 0.1956 | 0.154 | 0.374 | 0.505(0.407–0.692) | 0.734(0.650–0.946) | 1.038 | 0.276 | 0.414 | 1.257 | 1.731 |
| 0.75% | 0.4439 | 0.8697 | 0.1443 | 0.174 | 0.406 | 0.560(0.456–0.801) | 0.818(0.733–1.087) | 1.166 | 0.285 | 0.425 | 1.572 | 2.115 |
| 1% | 0.3871 | 0.8376 | 0.0931 | 0.210 | 0.460 | 0.635(0.519–0.941) | 0.940(0.845–1.327) | 1.352 | 0.295 | 0.437 | 1.471 | 2.062 |

等权参照：top5/top10 若贡献均摊应占 5/184=0.027、10/184=0.054；实际占净 0.505/0.734（0.5% 档）为均摊的约 19/14 倍。占净比随成本上升而变大是分母 sum_c净 被成本侵蚀、top 腿毛收益不变所致；占正贡献比四档仅 0.267–0.295，稳定得多。超额口径更极端：top5 腿超额已超过全部腿净超额（1.257），即其余 179 腿合计超额为负——2025 的 alpha 净额确实由极少数腿扛起。top1 腿毛因子中位 1.4906（10 日 +49%），胜率中位 0.587。

重复入选（0.5% 档）：184 腿分布在中位 140 只票；重复入选（≥2 次）票中位 30 只、涉 73 腿，其贡献占净 0.342（p10–p90：0.187–0.511），≥3 次票占净 0.182；单票贡献最高占净 0.164（中位涉 2 腿），单票最多入选次数中位 7 次。剔除贡献最高单票全部腿：2025 alpha 年化 0.2695、t=1.91，全样本 alpha 0.1331、t=1.85——单票依赖存在但不如 top5 腿（跨票）致命。

## 剔除 top 腿后 alpha/t（事后剔除、槽持现金、后续腿不变；中位曲线）

| 成本 | 基准 alpha25/t25 | 剔top1 | 剔top3 | 剔top5 | 剔top10 | 剔top20 |
|---|---|---|---|---|---|---|
| 0.25% | 0.3969/2.70 | 0.3146/2.20 | 0.2212/1.71 | 0.1537/1.11 | 0.0540/0.44 | -0.1058/-0.83 |
| 0.5% | 0.3506/2.34 | 0.2643/1.83 | 0.1670/1.30 | 0.1036/0.74 | 0.0038/0.03 | -0.1532/-1.17 |
| 0.75% | 0.3005/1.97 | 0.2148/1.49 | 0.1141/0.88 | 0.0511/0.37 | -0.0469/-0.36 | -0.2014/-1.53 |
| 1% | 0.2502/1.65 | 0.1685/1.20 | 0.0619/0.47 | 0.0034/0.02 | -0.1022/-0.77 | -0.2478/-1.86 |

0.5% 档剔 top5 使 2025 alpha 缩水约 70%、剔 top10 缩水约 99%；全样本 alpha 同步由 0.1444/t=1.97 降至剔 top5 的 0.1014/1.42、剔 top10 的 0.0794/1.12，终值中位 2.7307→2.1096→1.8581。仅剔 top1 腿 t 已跌破 1.96（1.83）。

## 与其它年份对照（0.5% 档，YEARCONC/YEARREMOVE_TOP5 行）

| 年 | 腿中位 | sum_c净中位 | top5占净 | top10占净 | top5占正 | 当年alpha/t | 剔当年top5后alpha/t |
|---|---|---|---|---|---|---|---|
| 2021 | 126 | 0.1711 | 0.947 | 1.464 | 0.299 | 0.1016/0.68 | -0.0693/-0.65 |
| 2022 | 168 | 0.1189 | 1.452 | 2.350 | 0.253 | 0.2244/1.22 | 0.0427/0.27 |
| 2023 | 160 | -0.0050 | -1.192 | -1.759 | 0.279 | 0.0494/0.38 | -0.0762/-0.75 |
| 2024 | 146 | 0.0909 | 2.048 | 3.225 | 0.278 | 0.1244/0.50 | -0.0733/-0.38 |
| 2025 | 184 | 0.5008 | 0.505 | 0.734 | 0.276 | 0.3506/2.34 | 0.1036/0.74 |
| 2026 | 128 | -0.2025 | -0.727 | -1.033 | 0.425 | 0.0341/0.18 | -0.1397/-0.80 |

判定：**靠少数腿是真的，但这是 62 的常态、不是 2025 的异象**。占净比在其它年份更高甚至为负（分母 sum_c净 小或为负），占正贡献比 2025 的 0.276 居中；剔 top5 在每一年都把当年 alpha 打残，2025 剔后残值 0.1036 反而是六年最高。2025 的特殊性在于：腿更多（184 vs 126–168）、净贡献总量 sum_c净=0.5008 远超其它年（最高 0.1711），即肥尾腿在 2025 不仅大、且负腿拖累相对小，净额堆出了大 alpha。这与 4519「alpha 大为主、残差波动小为辅」一致，并补上腿级证据：该大 alpha 的净额由 top5–top10 腿主导（超额口径 top5 已超净额），单年 t=2.34 对个位数的腿极度敏感，事后剔 1 腿即跌破 1.96——显著性脆弱性再添一层，但不构成对冻结规则的新否定（肥尾依赖在六年中一贯）。

## 未核实与边界

- c=w_entry·log(net_factor) 为入场权重 log 归因，sum_c≠组合 log 收益精确值；w_entry 含槽资金漂移（赢家槽权重变大本身放大 top 腿 c），与「等权腿贡献」口径不同，未核实等权口径下占比。
- 2025 腿按入场年定义：2024 年末入场、2025 年离场的腿计入 2024，2025 年末入场、2026 年离场的腿计入 2025，与周 alpha 的年份边界不完全对齐；跨界腿数量未单独核实。
- 剔腿是事后知道 top 腿的反事实（槽持现金、不重抽、不补位），只测依赖度、不是可交易规则；真实交易中 top 腿不可预知。
- 逐种子中位与中位曲线 alpha 非同一对象（中位曲线不可交易）；OLS t 未做自相关/异方差修正；爆发日变体样本内启发、无真样本外；真实滑点未核实，纸面 0 腿。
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
REPLICA_OK 4519 Y2025 alpha_ann=0.3506 t=2.34 sigma_eps=0.0207 se=0.00289
RECON_OK max_abs_diff_vs_engine_0.5pct=1.78e-15 (30 seeds)
CONC25 cost=0.0025 legs_med=184 sum_c_net_med=0.5577 sum_c_pos_med=0.9364 sum_cex_net_med=0.2468 winrate_med=0.609 top1_gross_med=1.4906 top1_share_net_med=0.137(p10=0.086,p90=0.240) top3_share_net_med=0.343(p10=0.237,p90=0.465) top5_share_net_med=0.461(p10=0.365,p90=0.602) top10_share_net_med=0.670(p10=0.578,p90=0.840) top20_share_net_med=0.931(p10=0.876,p90=1.152)top5_share_pos_med=0.267 top10_share_pos_med=0.403top5_exshare_net_med=0.990 top10_exshare_net_med=1.381 equal_share_top5=0.027 equal_share_top10=0.054
CONC25 cost=0.0050 legs_med=184 sum_c_net_med=0.5008 sum_c_pos_med=0.9029 sum_cex_net_med=0.1956 winrate_med=0.587 top1_gross_med=1.4906 top1_share_net_med=0.154(p10=0.099,p90=0.282) top3_share_net_med=0.374(p10=0.265,p90=0.517) top5_share_net_med=0.505(p10=0.407,p90=0.692) top10_share_net_med=0.734(p10=0.650,p90=0.946) top20_share_net_med=1.038(p10=0.955,p90=1.316)top5_share_pos_med=0.276 top10_share_pos_med=0.414top5_exshare_net_med=1.257 top10_exshare_net_med=1.731 equal_share_top5=0.027 equal_share_top10=0.054
CONC25 cost=0.0075 legs_med=184 sum_c_net_med=0.4439 sum_c_pos_med=0.8697 sum_cex_net_med=0.1443 winrate_med=0.582 top1_gross_med=1.4906 top1_share_net_med=0.174(p10=0.112,p90=0.324) top3_share_net_med=0.406(p10=0.304,p90=0.655) top5_share_net_med=0.560(p10=0.456,p90=0.801) top10_share_net_med=0.818(p10=0.733,p90=1.087) top20_share_net_med=1.166(p10=1.039,p90=1.506)top5_share_pos_med=0.285 top10_share_pos_med=0.425top5_exshare_net_med=1.572 top10_exshare_net_med=2.115 equal_share_top5=0.027 equal_share_top10=0.054
CONC25 cost=0.0100 legs_med=184 sum_c_net_med=0.3871 sum_c_pos_med=0.8376 sum_cex_net_med=0.0931 winrate_med=0.560 top1_gross_med=1.4906 top1_share_net_med=0.210(p10=0.130,p90=0.385) top3_share_net_med=0.460(p10=0.360,p90=0.777) top5_share_net_med=0.635(p10=0.519,p90=0.941) top10_share_net_med=0.940(p10=0.845,p90=1.327) top20_share_net_med=1.352(p10=1.115,p90=1.681)top5_share_pos_med=0.295 top10_share_pos_med=0.437top5_exshare_net_med=1.471 top10_exshare_net_med=2.062 equal_share_top5=0.027 equal_share_top10=0.054
YEARCONC yr=2021 legs_med=126 sum_c_net_med=0.1711 top5_share_net_med=0.947 top10_share_net_med=1.464 top5_share_pos_med=0.299 top1_gross_med=1.3918
YEARCONC yr=2022 legs_med=168 sum_c_net_med=0.1189 top5_share_net_med=1.452 top10_share_net_med=2.350 top5_share_pos_med=0.253 top1_gross_med=1.2919
YEARCONC yr=2023 legs_med=160 sum_c_net_med=-0.0050 top5_share_net_med=-1.192 top10_share_net_med=-1.759 top5_share_pos_med=0.279 top1_gross_med=1.6540
YEARCONC yr=2024 legs_med=146 sum_c_net_med=0.0909 top5_share_net_med=2.048 top10_share_net_med=3.225 top5_share_pos_med=0.278 top1_gross_med=1.3589
YEARCONC yr=2025 legs_med=184 sum_c_net_med=0.5008 top5_share_net_med=0.505 top10_share_net_med=0.734 top5_share_pos_med=0.276 top1_gross_med=1.4906
YEARCONC yr=2026 legs_med=128 sum_c_net_med=-0.2025 top5_share_net_med=-0.727 top10_share_net_med=-1.033 top5_share_pos_med=0.425 top1_gross_med=1.7255
REPEAT25 cost=0.0050 legs_med=184 uniq_stocks_med=140 repeat_stocks_med=30 repeat_legs_med=73 repeat_share_net_med=0.342(p10=0.187,p90=0.511) repeat3_share_net_med=0.182 top_stock_share_net_med=0.164 top_stock_legs_med=2 max_count_med=7
REMOVE25 cost=0.0025 top1 alpha25_ann=0.3146(base=0.3969) t25=2.20(base=2.70) beta25=0.7462 alpha_full_ann=0.1753(base=0.1874) t_full=2.46(base=2.58) term_med=3.3348(base=3.5975)
REMOVE25 cost=0.0025 top3 alpha25_ann=0.2212(base=0.3969) t25=1.71(base=2.70) beta25=0.6686 alpha_full_ann=0.1587(base=0.1874) t_full=2.25(base=2.58) term_med=3.0148(base=3.5975)
REMOVE25 cost=0.0025 top5 alpha25_ann=0.1537(base=0.3969) t25=1.11(base=2.70) beta25=0.6723 alpha_full_ann=0.1453(base=0.1874) t_full=2.05(base=2.58) term_med=2.7910(base=3.5975)
REMOVE25 cost=0.0025 top10 alpha25_ann=0.0540(base=0.3969) t25=0.44(base=2.70) beta25=0.6514 alpha_full_ann=0.1235(base=0.1874) t_full=1.75(base=2.58) term_med=2.4618(base=3.5975)
REMOVE25 cost=0.0025 top20 alpha25_ann=-0.1058(base=0.3969) t25=-0.83(base=2.70) beta25=0.6730 alpha_full_ann=0.1000(base=0.1874) t_full=1.41(base=2.58) term_med=2.1431(base=3.5975)
REMOVE25 cost=0.0050 top1 alpha25_ann=0.2643(base=0.3506) t25=1.83(base=2.34) beta25=0.7396 alpha_full_ann=0.1312(base=0.1444) t_full=1.83(base=1.97) term_med=2.5178(base=2.7307)
REMOVE25 cost=0.0050 top3 alpha25_ann=0.1670(base=0.3506) t25=1.30(base=2.34) beta25=0.6827 alpha_full_ann=0.1148(base=0.1444) t_full=1.63(base=1.97) term_med=2.2818(base=2.7307)
REMOVE25 cost=0.0050 top5 alpha25_ann=0.1036(base=0.3506) t25=0.74(base=2.34) beta25=0.6672 alpha_full_ann=0.1014(base=0.1444) t_full=1.42(base=1.97) term_med=2.1096(base=2.7307)
REMOVE25 cost=0.0050 top10 alpha25_ann=0.0038(base=0.3506) t25=0.03(base=2.34) beta25=0.6626 alpha_full_ann=0.0794(base=0.1444) t_full=1.12(base=1.97) term_med=1.8581(base=2.7307)
REMOVE25 cost=0.0050 top20 alpha25_ann=-0.1532(base=0.3506) t25=-1.17(base=2.34) beta25=0.6713 alpha_full_ann=0.0557(base=0.1444) t_full=0.78(base=1.97) term_med=1.6179(base=2.7307)
REMOVE25 cost=0.0075 top1 alpha25_ann=0.2148(base=0.3005) t25=1.49(base=1.97) beta25=0.7285 alpha_full_ann=0.0878(base=0.1015) t_full=1.22(base=1.37) term_med=1.9063(base=2.0724)
REMOVE25 cost=0.0075 top3 alpha25_ann=0.1141(base=0.3005) t25=0.88(base=1.97) beta25=0.6909 alpha_full_ann=0.0710(base=0.1015) t_full=1.00(base=1.37) term_med=1.7267(base=2.0724)
REMOVE25 cost=0.0075 top5 alpha25_ann=0.0511(base=0.3005) t25=0.37(base=1.97) beta25=0.6607 alpha_full_ann=0.0567(base=0.1015) t_full=0.79(base=1.37) term_med=1.5871(base=2.0724)
REMOVE25 cost=0.0075 top10 alpha25_ann=-0.0469(base=0.3005) t25=-0.36(base=1.97) beta25=0.6606 alpha_full_ann=0.0354(base=0.1015) t_full=0.50(base=1.37) term_med=1.4022(base=2.0724)
REMOVE25 cost=0.0075 top20 alpha25_ann=-0.2014(base=0.3005) t25=-1.53(base=1.97) beta25=0.6733 alpha_full_ann=0.0109(base=0.1015) t_full=0.15(base=1.37) term_med=1.2166(base=2.0724)
REMOVE25 cost=0.0100 top1 alpha25_ann=0.1685(base=0.2502) t25=1.20(base=1.65) beta25=0.7142 alpha_full_ann=0.0443(base=0.0585) t_full=0.62(base=0.79) term_med=1.4430(base=1.5725)
REMOVE25 cost=0.0100 top3 alpha25_ann=0.0619(base=0.2502) t25=0.47(base=1.65) beta25=0.6964 alpha_full_ann=0.0264(base=0.0585) t_full=0.37(base=0.79) term_med=1.2997(base=1.5725)
REMOVE25 cost=0.0100 top5 alpha25_ann=0.0034(base=0.2502) t25=0.02(base=1.65) beta25=0.6500 alpha_full_ann=0.0122(base=0.0585) t_full=0.17(base=0.79) term_med=1.1952(base=1.5725)
REMOVE25 cost=0.0100 top10 alpha25_ann=-0.1022(base=0.2502) t25=-0.77(base=1.65) beta25=0.6595 alpha_full_ann=-0.0088(base=0.0585) t_full=-0.12(base=0.79) term_med=1.0579(base=1.5725)
REMOVE25 cost=0.0100 top20 alpha25_ann=-0.2478(base=0.2502) t25=-1.86(base=1.65) beta25=0.6664 alpha_full_ann=-0.0328(base=0.0585) t_full=-0.46(base=0.79) term_med=0.9206(base=1.5725)
REMOVE25 cost=0.0050 top_stock_all_legs alpha25_ann=0.2695 t25=1.91 alpha_full_ann=0.1331 t_full=1.85 term_med=2.5420
YEARREMOVE_TOP5 yr=2021 alpha_ann=-0.0693(base=0.1016) t=-0.65(base=0.68)
YEARREMOVE_TOP5 yr=2022 alpha_ann=0.0427(base=0.2244) t=0.27(base=1.22)
YEARREMOVE_TOP5 yr=2023 alpha_ann=-0.0762(base=0.0494) t=-0.75(base=0.38)
YEARREMOVE_TOP5 yr=2024 alpha_ann=-0.0733(base=0.1244) t=-0.38(base=0.50)
YEARREMOVE_TOP5 yr=2025 alpha_ann=0.1036(base=0.3506) t=0.74(base=2.34)
YEARREMOVE_TOP5 yr=2026 alpha_ann=-0.1397(base=0.0341) t=-0.80(base=0.18)
TOPLEG_SEED0 rank=1 sym=sh605169 entry=2025-08-01 exit=2025-08-15 gross=1.7227 net=1.7177 w_entry=0.2962 c=0.1603 c_ex=0.1476
TOPLEG_SEED0 rank=2 sym=sz000590 entry=2025-02-17 exit=2025-03-03 gross=1.2231 net=1.2181 w_entry=0.2893 c=0.0571 c_ex=0.0579
TOPLEG_SEED0 rank=3 sym=sh603192 entry=2025-10-13 exit=2025-10-27 gross=1.4106 net=1.4056 w_entry=0.1623 c=0.0553 c_ex=0.0530
TOPLEG_SEED0 rank=4 sym=sh603669 entry=2025-04-28 exit=2025-05-15 gross=1.1780 net=1.1730 w_entry=0.1787 c=0.0285 c_ex=0.0203
TOPLEG_SEED0 rank=5 sym=sh603615 entry=2025-06-20 exit=2025-07-04 gross=1.1185 net=1.1135 w_entry=0.2643 c=0.0284 c_ex=0.0147
TOPLEG_SEED0 rank=6 sym=sh603232 entry=2025-10-14 exit=2025-10-28 gross=1.4906 net=1.4856 w_entry=0.0657 c=0.0260 c_ex=0.0247
TOPLEG_SEED0 rank=7 sym=sz002871 entry=2025-08-13 exit=2025-08-27 gross=1.5590 net=1.5540 w_entry=0.0586 c=0.0259 c_ex=0.0247
TOPLEG_SEED0 rank=8 sym=sh605068 entry=2025-07-18 exit=2025-08-01 gross=1.0950 net=1.0900 w_entry=0.2812 c=0.0242 c_ex=0.0210
TOPLEG_SEED0 rank=9 sym=sz002633 entry=2025-05-06 exit=2025-05-20 gross=1.0900 net=1.0850 w_entry=0.2707 c=0.0221 c_ex=0.0127
TOPLEG_SEED0 rank=10 sym=sh603949 entry=2025-02-13 exit=2025-02-27 gross=1.4215 net=1.4165 w_entry=0.0619 c=0.0215 c_ex=0.0197
NOTE leg c=w_entry*log(net_factor) is an entry-weighted log attribution, sum_c != portfolio log return exactly (8-slot compounding/marks); shares are concentration diagnostics
NOTE 2025 legs defined by entry year; legs entered late-2024 exiting in 2025 and entered late-2025 exiting in 2026 cross the weekly-alpha year boundary
NOTE removal is ex-post (top legs known after the fact, slot in cash, no re-picking/RNG change); it measures dependence, not a tradable rule
NOTE yearly n~47-53 weeks: single-year t/breakpoint very noisy, descriptive only; OLS t no autocorr/HAC correction
NOTE breakpoint outside [0.25%,1%] is linear extrapolation of 4 tiers, not simulated; negative bp means t<1.96 even at zero/negative cost in linear approx
NOTE median curve not tradable; burst-day variant in-sample-inspired, no true OOS; no threshold scanning, frozen rule unchanged
formal_pass=0 (2025 leg concentration attribution only; frozen rule unchanged, 62 remains paper-only)
```

formal_pass=0
