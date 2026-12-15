# 4529 62 的 2025 净贡献总量来源分解（续 4524：逐年正/负贡献总量、胜率、单腿幅度，判定净总量大是胜率、幅度还是负尾变浅）

机制一句：4524 判定 2025 特殊在净贡献总量大（sum_c 净中位 0.5008，其它年 -0.2025–0.1711）而非更集中；本项以同一腿级归因 c=w_entry·log(net_factor) 逐年拆正贡献总量/负贡献总量/胜率/正负腿幅度，用恒等式 net=n·[p·mu_pos+(1-p)·mu_neg] 做 2025 vs 其它年 Shapley 分解，只归因不改冻结，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；逐年入场已平仓腿中位126–183.5/种子（2025年183.5、胜率0.587，0.5%档）；周收益302周（2025年53周）；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08；腿按入场年定义，2026为截至11-30的部分年 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权日均2860.7股 | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽；成本=每腿往返扣减；c=w_entry·log(net_factor)，w_entry=入场时槽资金/组合标记净值 | 2025 sum_c净中位三档0.5577/0.5008/0.3871，其它年中位0.1339/0.0909/0.0053，差+0.4238/+0.4099/+0.3817；2025胜率三档0.609/0.587/0.560，其它年中位0.511/0.502/0.462（主报0.5%档，0.75%档见正文） | 扣0.5% 2.7307 p10 2.1614 p90 3.7849 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617 | 段1 alpha年化0.1036、t=1.13；段2 alpha年化0.1843、t=1.61（0.5%档） | 0.5%档alpha年化/t：2021 0.1016/0.68、2022 0.2244/1.22、2023 0.0494/0.38、2024 0.1244/0.50、2025 0.3506/2.34、2026 0.0341/0.18；逐年sum_c净中位0.1711/0.1189/-0.0050/0.0909/0.5008/-0.2025 | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性）；全样本alpha t四档2.58/1.97/1.37/0.79 | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；同期随机=候选内30种子，0.5%档周超额t=1.713；2025逐种子胜率中位0.587（p10–p90：0.543–0.607） | 不适用（同一样本冻结曲线归因，无真样本外，滚动样本外未核实） | 2025净总量大以胜率为主、负尾变浅次之、正腿幅度最弱：2025 vs 其它年中位净差+0.4099的Shapley分解（合成中位口径）中胜率占47.2%、负腿变浅占27.1%、腿数多占15.5%、正腿幅度仅占10.2%（聚合精确口径47.5%/30.4%/12.8%/9.3%同序）；2025胜率0.587为六年最高（次高0.524）、负腿均值-0.0051为六年最浅，而典型正腿中位0.0047反而低于其它年中位0.0052——不是靠正腿打得更大，是赢的腿更多且输的腿输得更少；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2107-1215/4529_topic && python3 run.py > output.txt`（已实跑 exit=0，约24秒；只读本地 18w-work 面板；基础引擎与输出复制自 4524，4524 集中度/剔腿段替换为 YEARLEG 逐年分解段）

复现门（先于新数字）：脚本 assert 并打印 `REPLICA_OK 4524 Y2025 legs_med=184 net_med=0.5008 pos_total_med=0.9029 win_med=0.587 other_year_net_meds=Y2021:0.1711 Y2022:0.1189 Y2023:-0.0050 Y2024:0.0909 Y2026:-0.2025`（腿中位实际183.5，4524 以 `:.0f` 打印为184），另有 4504/4509/4514 的 REPLICA_OK；每种子-年恒等式 net=pos_total+neg_total 与 net_per_leg=p·mu_pos+(1-p)·mu_neg 在脚本内 assert（容差1e-12）。

## 逐年分解（0.5% 档，30 种子逐种子算、报中位；数字原样取自 output.txt YEARLEG 行）

定义：腿按入场年、已平仓（exit≤窗口末）；c=w_entry·log(net_factor)；胜率 p=c>0 腿占比；mu_pos/med_pos=正腿 c 均值/中位，mu_neg/med_neg=负腿 c 均值/中位（负值，越接近0越浅）；net_per_leg=net/腿数。各列均为跨种子中位，中位分量之间不保证恒等式精确成立（见下方注）。

| 年 | 腿中位(p10–p90) | 正腿/负腿中位 | 正贡献总量 | 负贡献总量 | 净(p10–p90) | 胜率(p10–p90) | mu_pos | med_pos | mu_neg | med_neg | 净/腿 | 正腿q90 | 负腿q10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 126(125–127) | 66/60 | 0.5339 | -0.3593 | 0.1711(0.1377–0.2063) | 0.524(0.504–0.540) | 0.0081 | 0.0052 | -0.0060 | -0.0045 | 0.0014 | 0.0192 | -0.0120 |
| 2022 | 168(167–169) | 86/82 | 0.6768 | -0.5562 | 0.1189(0.0268–0.2480) | 0.512(0.473–0.531) | 0.0079 | 0.0052 | -0.0067 | -0.0046 | 0.0007 | 0.0173 | -0.0144 |
| 2023 | 160(159–161) | 80/80 | 0.4802 | -0.4818 | -0.0050(-0.0790–0.0676) | 0.502(0.465–0.522) | 0.0061 | 0.0038 | -0.0060 | -0.0037 | -0.0000 | 0.0127 | -0.0130 |
| 2024 | 146(146–146) | 71/75 | 0.7291 | -0.6260 | 0.0909(0.0245–0.2297) | 0.486(0.471–0.507) | 0.0102 | 0.0073 | -0.0084 | -0.0070 | 0.0006 | 0.0222 | -0.0184 |
| 2025 | 183.5(183–184) | 108/76 | 0.9029 | -0.3994 | 0.5008(0.3589–0.6304) | 0.587(0.543–0.607) | 0.0084 | 0.0047 | -0.0051 | -0.0032 | 0.0027 | 0.0173 | -0.0116 |
| 2026 | 128(126–129) | 55/72 | 0.3882 | -0.5747 | -0.2025(-0.3107–-0.0869) | 0.433(0.406–0.454) | 0.0069 | 0.0039 | -0.0079 | -0.0051 | -0.0016 | 0.0142 | -0.0166 |
| 其它年中位* | 146 | — | 0.5339 | -0.5562 | 0.0909 | 0.502 | 0.0079 | 0.0052 | -0.0067 | -0.0046 | 0.0006 | — | — |
| 2025−其它年中位 | +37.5 | — | +0.3690 | +0.1569 | +0.4099 | +0.0854 | +0.0005 | -0.0004 | +0.0015 | +0.0014 | +0.0021 | — | — |

\*其它年中位=2021–24、2026 五个逐年中位再取中位（OTHER_MEDIAN 行）。**注：该行各分量来自不同年份**（正总量中位取自2021、负总量中位取自2022、净中位取自2024），故 +0.3690 与 +0.1569 不能相加去对 +0.4099；正/负总量两分法只在下文聚合精确口径下成立，归因以恒等式 Shapley 为准。

六年排名（RANK25 行）：2025 腿数、正贡献总量、净、胜率、净/腿均第1/6；mu_neg、med_neg 最浅第1/6（负总量-0.3994仅次于2021的-0.3593，但2025腿数多45%）；mu_pos 第2/6（仅次于2024的0.0102），但 med_pos 仅第4/6——正腿均值略高靠右尾，典型正腿并不更大，正腿q90=0.0173亦居中（2024为0.0222、2021为0.0192）。负侧则均值、中位、q10 三处同时最浅（-0.0051/-0.0032/-0.0116），是整条负腿分布变浅，不只是尾部截断。

权重 vs 收益幅度（YEARLEG_W 行）：2025 w_entry 均值中位0.1243，其它年中位0.1254（差-0.0011），槽权重漂移不是来源；正腿 log(net) 均值中位2025为0.0696、比其它年中位高+0.0081，负腿 log(net) 均值-0.0412、比其它年中位浅+0.0120——收益口径下同样是负侧改善大于正侧。

## 恒等分解：2025 vs 其它年（Shapley，四因子 n/p/mu_pos/mu_neg）

恒等式 net=n·[p·mu_pos+(1-p)·mu_neg]。Shapley=对四因子全部24种替换顺序的边际贡献取平均，四项之和精确等于净差（脚本 assert），避免单顺序分解的路径依赖。三口径同序、份额接近：

| 口径 | 净差 | 腿数 n | 胜率 p | 正幅度 mu_pos | 负变浅 mu_neg |
|---|---|---|---|---|---|
| 合成中位（2025中位输入 vs 其它年中位输入；合成净0.5092 vs 0.0922，与中位净差残差-0.0070） | +0.4170 | +0.0644（15.5%） | +0.1969（47.2%） | +0.0427（10.2%） | +0.1129（27.1%） |
| 聚合精确（30种子池化比值，每种子-年均值：2025净0.4958 vs 其它年均0.0440） | +0.4518 | +0.0576（12.8%） | +0.2147（47.5%） | +0.0420（9.3%） | +0.1375（30.4%） |
| 逐种子（每种子2025 vs 该种子其它年池化年均，报贡献中位；中位之和不必等于净差中位+0.4675） | +0.4675（p10–p90：0.3069–0.5451） | +0.0563 | +0.2280 | +0.0379 | +0.1375 |

逐种子稳健性：胜率贡献为四因子最大者占73.3%种子，负变浅最大占23.3%，正幅度最大仅3.3%且贡献为正在70.0%种子（p10为负-0.0646，即近三成种子2025正幅度反而不及其它年）；腿数、胜率、负变浅贡献在100%种子为正。只看单腿（n固定为1的合成口径）：净/腿差+0.0021中胜率占55.9%、负变浅占32.1%、正幅度占12.1%——剔掉腿数效应后胜率+负变浅合计近九成。

聚合口径正/负总量两分法（精确可加）：正总量每种子-年0.8970 vs 其它年均0.5662（差+0.3308，占净差73.2%），负总量-0.4012 vs -0.5222（差+0.1210，占26.8%）；但正总量差内部主要是胜率与腿数在推（正腿更多），正腿单腿幅度只贡献约一成，不能把「正总量大」读成「正腿打得更大」。

成本敏感性（COSTSENS 行）：四档成本下2025净差恒为+0.3817–+0.4238，胜率差恒在+0.098上下（0.25%档0.609 vs 0.511、1%档0.560 vs 0.462），mu_pos差恒约+0.0004–0.0006、mu_neg差恒约+0.0014–0.0016，排序不随成本档翻转。

判定：**2025 净总量大 = 胜率主导（约47%）+ 负尾变浅次之（约27–30%）+ 腿数多（约13–15%），正腿幅度最弱（约9–10%）**。这与4524「肥尾依赖是62常态、2025特殊在净总量」衔接：2025 不是靠更大的肥尾腿（典型正腿中位甚至偏低、top5占正比居中），而是入槽腿整体胜率抬升到0.587（六年最高、次高0.524）且输腿普遍输得更浅，净额被「多赢、少输」堆出来；腿数183.5为六年最多亦有贡献，但其成因（候选日多/爆发日过滤少触发等）本项未核实。胜率为何在2025抬升是市场状态问题，本归因不回答、也不构成可交易信号。

## 未核实与边界

- c=w_entry·log(net_factor) 为入场权重 log 归因，sum_c≠组合 log 收益精确值；幅度比较含 w_entry，但已用 YEARLEG_W 分离显示权重差异可忽略。
- 腿按入场年定义，跨年腿与周 alpha 年份边界不完全对齐；2026 为部分年（截至2026-11-30、年末未平仓腿排除）且是其它年集合中表现最差一年，纳入会压低其它年基准、放大净差——剔除2026的敏感性未核实（中位口径受其影响小于聚合口径）。
- 其它年中位各分量来自不同年份、不可加总（正文已注）；Shapley 合成中位口径与中位净差有-0.0070残差，聚合与逐种子口径为精确/逐种子精确。
- Shapley 份额是事后会计归因、非因果；单年样本、30种子为同一候选集的随机抽样而非独立年份，份额无显著性含义；爆发日变体样本内启发、无真样本外；真实滑点未核实，纸面0腿。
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
REPLICA_OK 4524 Y2025 legs_med=184 net_med=0.5008 pos_total_med=0.9029 win_med=0.587 other_year_net_meds=Y2021:0.1711 Y2022:0.1189 Y2023:-0.0050 Y2024:0.0909 Y2026:-0.2025
YEARLEG_TABLE cost=0.0050 yr legs_med(p10-p90) pos_legs neg_legs pos_total neg_total net(p10-p90) win(p10-p90) mu_pos med_pos mu_neg med_neg net_per_leg  [all medians over 30 seeds; median components need not satisfy identity exactly]
YEARLEG yr=2021 legs_med=126(125-127) pos_legs_med=66 neg_legs_med=60 pos_total_med=0.5339 neg_total_med=-0.3593 net_med=0.1711(0.1377-0.2063) win_med=0.524(0.504-0.540) mu_pos_med=0.0081 med_pos_med=0.0052 mu_neg_med=-0.0060 med_neg_med=-0.0045 net_per_leg_med=0.0014 pos_q90_med=0.0192 neg_q10_med=-0.0120
YEARLEG yr=2022 legs_med=168(167-169) pos_legs_med=86 neg_legs_med=82 pos_total_med=0.6768 neg_total_med=-0.5562 net_med=0.1189(0.0268-0.2480) win_med=0.512(0.473-0.531) mu_pos_med=0.0079 med_pos_med=0.0052 mu_neg_med=-0.0067 med_neg_med=-0.0046 net_per_leg_med=0.0007 pos_q90_med=0.0173 neg_q10_med=-0.0144
YEARLEG yr=2023 legs_med=160(159-161) pos_legs_med=80 neg_legs_med=80 pos_total_med=0.4802 neg_total_med=-0.4818 net_med=-0.0050(-0.0790-0.0676) win_med=0.502(0.465-0.522) mu_pos_med=0.0061 med_pos_med=0.0038 mu_neg_med=-0.0060 med_neg_med=-0.0037 net_per_leg_med=-0.0000 pos_q90_med=0.0127 neg_q10_med=-0.0130
YEARLEG yr=2024 legs_med=146(146-146) pos_legs_med=71 neg_legs_med=75 pos_total_med=0.7291 neg_total_med=-0.6260 net_med=0.0909(0.0245-0.2297) win_med=0.486(0.471-0.507) mu_pos_med=0.0102 med_pos_med=0.0073 mu_neg_med=-0.0084 med_neg_med=-0.0070 net_per_leg_med=0.0006 pos_q90_med=0.0222 neg_q10_med=-0.0184
YEARLEG yr=2025 legs_med=184(183-184) pos_legs_med=108 neg_legs_med=76 pos_total_med=0.9029 neg_total_med=-0.3994 net_med=0.5008(0.3589-0.6304) win_med=0.587(0.543-0.607) mu_pos_med=0.0084 med_pos_med=0.0047 mu_neg_med=-0.0051 med_neg_med=-0.0032 net_per_leg_med=0.0027 pos_q90_med=0.0173 neg_q10_med=-0.0116
YEARLEG yr=2026 legs_med=128(126-129) pos_legs_med=55 neg_legs_med=72 pos_total_med=0.3882 neg_total_med=-0.5747 net_med=-0.2025(-0.3107--0.0869) win_med=0.433(0.406-0.454) mu_pos_med=0.0069 med_pos_med=0.0039 mu_neg_med=-0.0079 med_neg_med=-0.0051 net_per_leg_med=-0.0016 pos_q90_med=0.0142 neg_q10_med=-0.0166
YEARLEG_W yr w_mean_med w_pos_med w_neg_med ln_net_pos_mean_med ln_net_pos_med_med ln_net_neg_mean_med ln_net_neg_med_med [c=w*log(net); separates slot-weight drift from leg return amplitude]
YEARLEG_W yr=2021 w_mean=0.1265 w_pos=0.1259 w_neg=0.1269 ln_pos_mean=0.0656 ln_pos_med=0.0416 ln_neg_mean=-0.0478 ln_neg_med=-0.0389
YEARLEG_W yr=2022 w_mean=0.1254 w_pos=0.1267 w_neg=0.1245 ln_pos_mean=0.0615 ln_pos_med=0.0402 ln_neg_mean=-0.0532 ln_neg_med=-0.0403
YEARLEG_W yr=2023 w_mean=0.1254 w_pos=0.1212 w_neg=0.1287 ln_pos_mean=0.0510 ln_pos_med=0.0403 ln_neg_mean=-0.0444 ln_neg_med=-0.0334
YEARLEG_W yr=2024 w_mean=0.1241 w_pos=0.1231 w_neg=0.1258 ln_pos_mean=0.0814 ln_pos_med=0.0720 ln_neg_mean=-0.0683 ln_neg_med=-0.0661
YEARLEG_W yr=2025 w_mean=0.1243 w_pos=0.1241 w_neg=0.1246 ln_pos_mean=0.0696 ln_pos_med=0.0465 ln_neg_mean=-0.0412 ln_neg_med=-0.0350
YEARLEG_W yr=2026 w_mean=0.1237 w_pos=0.1212 w_neg=0.1253 ln_pos_mean=0.0586 ln_pos_med=0.0436 ln_neg_mean=-0.0627 ln_neg_med=-0.0508
OTHER_MEDIAN median of the 5 other yearly medians (2021-24,2026; 2026 partial to 2026-11-30): n=146.0000 pos_total=0.5339 neg_total=-0.5562 net=0.0909 win=0.5016 mu_pos=0.0079 med_pos=0.0052 mu_neg=-0.0067 med_neg=-0.0046 net_per_leg=0.0006
CONTRAST25 2025 minus other_median: d_n=+37.5000 d_pos_total=+0.3690 d_neg_total=+0.1569 d_net=+0.4099 d_win=+0.0854 d_mu_pos=+0.0005 d_med_pos=-0.0004 d_mu_neg=+0.0015 d_med_neg=+0.0014 d_net_per_leg=+0.0021 d_w_mean=-0.0011 d_ln_pos_mean=+0.0081 d_ln_pos_med=+0.0049 d_ln_neg_mean=+0.0120 d_ln_neg_med=+0.0053 | ratios 2025/other: n=1.257 pos_total=1.691 |neg_total|=0.718 win=1.170 mu_pos=1.060 |mu_neg|=0.773 net_per_leg_ratio_unstable_if_other_near0=4.374
RANK25 field=n rank_desc=1/6 order=Y2025:183.5000 Y2022:168.0000 Y2023:160.0000 Y2024:146.0000 Y2026:128.0000 Y2021:126.0000
RANK25 field=pos_total rank_desc=1/6 order=Y2025:0.9029 Y2024:0.7291 Y2022:0.6768 Y2021:0.5339 Y2023:0.4802 Y2026:0.3882
RANK25 field=neg_total rank_desc=2/6 order=Y2021:-0.3593 Y2025:-0.3994 Y2023:-0.4818 Y2022:-0.5562 Y2026:-0.5747 Y2024:-0.6260
RANK25 field=net rank_desc=1/6 order=Y2025:0.5008 Y2021:0.1711 Y2022:0.1189 Y2024:0.0909 Y2023:-0.0050 Y2026:-0.2025
RANK25 field=win rank_desc=1/6 order=Y2025:0.5870 Y2021:0.5238 Y2022:0.5118 Y2023:0.5016 Y2024:0.4863 Y2026:0.4331
RANK25 field=mu_pos rank_desc=2/6 order=Y2024:0.0102 Y2025:0.0084 Y2021:0.0081 Y2022:0.0079 Y2026:0.0069 Y2023:0.0061
RANK25 field=med_pos rank_desc=4/6 order=Y2024:0.0073 Y2022:0.0052 Y2021:0.0052 Y2025:0.0047 Y2026:0.0039 Y2023:0.0038
RANK25 field=mu_neg rank_desc=1/6 order=Y2025:-0.0051 Y2021:-0.0060 Y2023:-0.0060 Y2022:-0.0067 Y2026:-0.0079 Y2024:-0.0084
RANK25 field=med_neg rank_desc=1/6 order=Y2025:-0.0032 Y2023:-0.0037 Y2021:-0.0045 Y2022:-0.0046 Y2026:-0.0051 Y2024:-0.0070
RANK25 field=net_per_leg rank_desc=1/6 order=Y2025:0.0027 Y2021:0.0014 Y2022:0.0007 Y2024:0.0006 Y2023:-0.0000 Y2026:-0.0016
SHAPLEY_SYNTH_MEDIAN f_2025_median_inputs=0.5092 (median net=0.5008) f_other_median_inputs=0.0922 (other median net=0.0909) delta_synth=0.4170 delta_median_net=0.4099 residual_median_vs_synth=-0.0070
SHAPLEY_SYNTH_MEDIAN contrib: n=+0.0644(share=0.155) p=+0.1969(share=0.472) mu_pos=+0.0427(share=0.102) mu_neg=+0.1129(share=0.271) [n=leg count, p=win rate, mu_pos=pos amplitude, mu_neg=neg amplitude/shallowness]
SHAPLEY_SYNTH_PERLEG net_per_leg_synth_2025=0.0028 other=0.0006 delta=0.0021 contrib: p=+0.0012(share=0.559) mu_pos=+0.0003(share=0.121) mu_neg=+0.0007(share=0.321)
AGG 2025 n_per_seed=183.43 p=0.5817 mu_pos=0.0084 mu_neg=-0.0052 pos_total=0.8970 neg_total=-0.4012 net=0.4958
AGG other_per_year n_per_seed=145.59 p=0.4903 mu_pos=0.0079 mu_neg=-0.0070 pos_total=0.5662 neg_total=-0.5222 net=0.0440
SHAPLEY_AGG delta_net=0.4518 contrib: n=+0.0576(share=0.128) p=+0.2147(share=0.475) mu_pos=+0.0420(share=0.093) mu_neg=+0.1375(share=0.304)
SHAPLEY_PERSEED delta_net_med=0.4675 (p10=0.3069,p90=0.5451) contrib_medians: n=+0.0563(p10=+0.0432,p90=+0.0729) p=+0.2280(p10=+0.1274,p90=+0.2893) mu_pos=+0.0379(p10=-0.0646,p90=+0.1369) mu_neg=+0.1375(p10=+0.1012,p90=+0.1718) [medians of contributions need not sum to median delta]
SHAPLEY_PERSEED frac_seeds_n_contrib_positive=1.000 frac_n_largest_contrib=0.000
SHAPLEY_PERSEED frac_seeds_p_contrib_positive=1.000 frac_p_largest_contrib=0.733
SHAPLEY_PERSEED frac_seeds_mu_pos_contrib_positive=0.700 frac_mu_pos_largest_contrib=0.033
SHAPLEY_PERSEED frac_seeds_mu_neg_contrib_positive=1.000 frac_mu_neg_largest_contrib=0.233
COSTSENS cost=0.0025 Y2025 net=0.5577 pos=0.9364 neg=-0.3754 win=0.609 mu_pos=0.0084 mu_neg=-0.0051 net_per_leg=0.0030 | other_med net=0.1339 pos=0.5541 neg=-0.5300 win=0.511 mu_pos=0.0080 mu_neg=-0.0066 net_per_leg=0.0009 | d_net=+0.4238
COSTSENS cost=0.0050 Y2025 net=0.5008 pos=0.9029 neg=-0.3994 win=0.587 mu_pos=0.0084 mu_neg=-0.0051 net_per_leg=0.0027 | other_med net=0.0909 pos=0.5339 neg=-0.5562 win=0.502 mu_pos=0.0079 mu_neg=-0.0067 net_per_leg=0.0006 | d_net=+0.4099
COSTSENS cost=0.0075 Y2025 net=0.4439 pos=0.8697 neg=-0.4230 win=0.582 mu_pos=0.0082 mu_neg=-0.0054 net_per_leg=0.0024 | other_med net=0.0480 pos=0.5144 neg=-0.5832 win=0.479 mu_pos=0.0077 mu_neg=-0.0068 net_per_leg=0.0003 | d_net=+0.3959
COSTSENS cost=0.0100 Y2025 net=0.3871 pos=0.8376 neg=-0.4484 win=0.560 mu_pos=0.0082 mu_neg=-0.0054 net_per_leg=0.0021 | other_med net=0.0053 pos=0.4957 neg=-0.6108 win=0.462 mu_pos=0.0076 mu_neg=-0.0070 net_per_leg=0.0000 | d_net=+0.3817
NOTE legs defined by entry year, exit<=window end; 2026 partial (to 2026-11-30, late-2026 entries still open excluded), 2021 from 2021-01-04
NOTE c=w_entry*log(net_factor): amplitude in c mixes leg return log(net) and slot weight w_entry (winner-slot drift); YEARLEG_W separates the two descriptively
NOTE median pos/neg leg c (med_pos/med_neg) is the typical leg and is NOT in the identity (means are); mean>>median gap = fat tail (4524)
NOTE Shapley shares are accounting attribution of an ex-post year contrast, not causal/tradable; no threshold scanning, frozen rule unchanged
formal_pass=0 (2025 net-contribution source attribution only; frozen rule unchanged, 62 remains paper-only)
```
