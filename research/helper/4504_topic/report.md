# 4504 候选与主板等权基准逐年相关与 beta（62 爆发日变体＋548 季报 epsTTM 负转正×低位冷票）

机制一句：若候选只是市场暴露，周收益回归应 beta≈暴露水平、corr/R² 高、alpha≈0；若选股/择时另有贡献，alpha 应为正且 beta 低于满仓水平。本项只判定、不改冻结规则，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；548事件153（69日）、腿中位29/种子×30种子；周收益302周（ISO周末净值对数差，逐年51/50/50/51/53/47周，逐年n≈50为小样本）；548仅暴露周44周（逐年9/6/9/8/5/7，极小样本）；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停封死顺延、封涨停不入），8槽；548 pubDate后首交易日t开盘入场→(t+4)收盘（跌停顺延、开盘封涨停不入），单仓串行、事件间空仓；周按周末日归年/段 | 终值62=3.5975/2.7307/1.5725、548=2.0577/1.9259/1.6865，基准同档=1.2898/1.2434/1.1554（毛1.3380）；全样本回归（中位曲线vs同档基准）62 beta=0.7075/0.7060/0.6985、alpha年化≈0.1874/0.1444/0.0585；548 beta=0.1233/0.1190/0.1104、alpha年化≈0.1185/0.1080/0.0869（含空仓周，见下） | 扣0.5% 62=2.7307 p10 2.1614 p90 3.7849（assert复现）；548=1.9259 p10 1.7610 p90 2.4331（assert复现） | 扣0.5%种子中位62 -0.2797、548 -0.0914；基准-0.3120 | 终值62=1.5217/1.7811、548=1.3065/1.4433、基准0.5%=1.1580/1.0738；回归62 beta=0.7261/0.6974、corr=0.6065/0.6587、alpha年化≈0.1036/0.1843；548 beta=0.1762/0.0937、corr=0.2554/0.1734、alpha年化≈0.0821/0.1313（含空仓）；548仅暴露周beta=0.7602（n=24）/0.8890（n=20） | 年因子62=1.1985/1.1892/1.0966/1.1323/1.6752/0.9298，548=1.1823/1.0574/1.0107/1.1193/1.1096/1.1661（2021~2026，2026至11-30）；逐年beta/corr/alpha见下表（n≈50小样本） | 中位曲线周t 62=1.819、548=2.217、基准0.5%=0.469（302周，含空仓周，描述性） | 对照=4494规范PIT主板等权（毛1.3380/0.5%成本1.2434 assert复现）；同期随机=候选内30种子随机选股分布（SEEDREG：62 beta中位0.7032、548全周0.1242/仅暴露0.8563）；周超额差值t（中位曲线-同档基准）62=2.263/1.713/0.641、548=0.855/0.797/0.681（0.25/0.5/1%档，描述性） | 不适用（同一样本冻结曲线审计，无真样本外；52周滚动beta仅描述区间：62中位0.8460、p10~p90=0.4022~1.1007，548中位0.0792、0.0047~0.2011，重叠窗不独立；滚动样本外未核实） | 两者都不是纯市场暴露、但市场成分不可忽略：62全样本beta0.706/corr0.640/R²0.409、alpha年化≈0.144（t_alpha=1.97，1%成本档降至0.059、t=0.79），约四成周方差来自等权市场、均值分解中市场项仅占16.5%；548全周beta0.119/corr0.202是85.4%空仓周的机械稀释，仅暴露44周beta0.817/corr0.505/R²0.255、alpha周0.00789（t=1.33，弱），且暴露周基准均值+0.858%/周vs空仓周-0.055%/周、市场项占暴露周均值47.0%——548一半像信号择时踩中市场上涨周；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2017-1215/4504_topic && python3 run.py > output.txt`（已实跑 exit=0，约12秒；只读本地 18w-work 面板+fin_bs）

## 口径与定义（防误读）

- **回归**：周对数收益 OLS `y=alpha+beta·x`，x=4494 规范 PIT 主板等权基准（同档成本，月度单向换手成本法），y 主报 30 种子逐日中位净值曲线（非可交易路径），逐种子分布（SEEDREG）并列。alpha 年化=alpha_wk×52（对数近似）；t 为 OLS 标准误，仅描述（周收益自相关/非正态、规则样本内，不作显著性宣称）。周归属按周末交易日所在年/段。
- **548 空仓稀释（关键）**：548 暴露约一成，302 周中仅 44 周有持仓（每种子同为 44 周，事件时点决定），258 周 y=0。主回归含空仓周，beta/corr 被机械压向 0，**不能**读作「与市场无关」；仅暴露周敏感性（≥15/30 种子在该周区间内有持仓，实际 44 周全种子一致）才是选股口径，但 n=44、逐年 n=5~9 极小，且暴露周由信号时点选出、基准在这些周系统性偏强（均值分解见 DECOMP548），alpha 含择时成分。空仓周回归 y 恒 0 无定义，输出 nan 为预期。
- **62 暴露**：8 槽平均占用约 0.798（4499 口径），beta 0.706 与占用率同量级，部分 beta<1 是空槽而非低 beta 选股；精确市值权重暴露未核实，不做 beta/占用率的精确归一。
- 逐年 n=47~53 周，beta 逐年跳动大半是抽样噪声；2026 年仅至 11-30。成本三档回归 beta 几乎不变、alpha 随成本近线性下降，成本敏感性在 alpha 不在 beta。

## 回归结果（扣0.5%，中位曲线 vs 同档基准；全数字见 output.txt）

| 切片 | n周 | 62 alpha年化≈ (t) | 62 beta | 62 corr/R² | 548 alpha年化≈ (t) | 548 beta | 548 corr/R² | 548仅暴露 n / beta / corr |
|---|---|---|---|---|---|---|---|---|
| 全样本 | 302 | 0.1444 (1.97) | 0.7060 | 0.6398/0.4093 | 0.1080 (2.16) | 0.1190 | 0.2015/0.0406 | 44 / 0.8170 / 0.5051（alpha周0.00789，t=1.33） |
| 2021-23 | 151 | 0.1036 (1.13) | 0.7261 | 0.6065/0.3678 | 0.0821 (1.28) | 0.1762 | 0.2554/0.0652 | 24 / 0.7602 / 0.5013 |
| 2024-26 | 151 | 0.1843 (1.61) | 0.6974 | 0.6587/0.4339 | 0.1313 (1.71) | 0.0937 | 0.1734/0.0301 | 20 / 0.8890 / 0.5233 |
| 2021 | 51 | 0.1016 (0.68) | 0.3902 | 0.3707/0.1374 | 0.1373 (0.92) | 0.1573 | 0.1585/0.0251 | 9 / 0.7488 / 0.2709 |
| 2022 | 50 | 0.2244 (1.22) | 0.7609 | 0.6552/0.4292 | 0.0718 (0.74) | 0.1791 | 0.3624/0.1314 | 6 / 0.7536 / 0.7305 |
| 2023 | 50 | 0.0494 (0.38) | 1.0881 | 0.7512/0.5643 | 0.0404 (0.48) | 0.1807 | 0.2830/0.0801 | 9 / 0.7137 / 0.5431 |
| 2024 | 51 | 0.1244 (0.50) | 0.6537 | 0.6322/0.3997 | 0.1016 (1.26) | 0.0276 | 0.1064/0.0113 | 8 / 0.3635 / 0.4014 |
| 2025 | 53 | 0.3506 (2.34) | 0.8042 | 0.6955/0.4838 | 0.1037 (0.94) | 0.0052 | 0.0085/0.0001 | 5 / 0.1755 / 0.0584 |
| 2026 | 47 | 0.0341 (0.18) | 0.6827 | 0.6702/0.4492 | 0.2571 (1.34) | 0.2836 | 0.3491/0.1218 | 7 / 1.4173 / 0.7278 |

逐种子全样本（扣0.5%）：62 alpha_wk 中位0.0028、beta中位0.7032（p10~p90=0.6706~0.7330）、corr中位0.6145；548 alpha_wk中位0.0021、beta中位0.1242（0.1063~0.1548）、corr中位0.1909；548仅暴露逐种子 beta中位0.8563（0.7264~1.0506）、corr中位0.4782、alpha_wk中位0.0077——中位曲线结论非拼凑假象。

涨跌周拆分（扣0.5%）：62 基准上涨168周 beta0.8098、下跌134周 beta0.3959，周均值 +1.864% vs 基准+1.976%（上涨跟随约94%）、-1.588% vs -2.302%（下跌跟随约69%）；548 全周口径上涨周均值+0.495%、下跌周-0.132%（空仓稀释，不作捕获率解读）。

## 读法与判定

1. **62：市场成分大，但不是纯暴露。** beta 两段稳定（0.7261/0.6974）、逐年 0.3902~1.0881（2021 低、2023 高，n≈50 噪声大），corr 0.64、R² 0.41——四成周波动是等权市场，纸面期净值必然随主板等权同涨同跌，不能按「独立 alpha」预期回撤。alpha 六年全为正（年化≈0.034~0.351）、全样本 0.144（t=1.97），均值分解市场项仅占周均值 16.5%（两段 28.3%/8.5%），收益主体不是 beta×市场均值；但 alpha 集中在 2025（0.351，t=2.34），其余年份 t≤1.22，1% 成本档 alpha 降至 0.059（t=0.79）——alpha 对成本/滑点的脆弱性与既有结论一致。下跌周 beta（0.396）低于上涨周（0.810）是样本内描述，不构成不对称保护的证据（分样本回归截距/选择效应，未做正式检验，未核实）。
2. **548：全周低 beta 是空仓假象，暴露时是正常 beta 股票+择时。** 全周 beta0.119/corr0.202/R²0.041 只反映 85.4% 周空仓；仅暴露 44 周 beta0.817（逐种子中位0.856）、corr0.505、R²0.255，与单票持仓的正常市场敏感度一致。暴露周周均值1.490% 分解为 alpha0.789%+beta×基准均值0.701%（市场项占47.0%），且暴露周基准均值+0.858%/周远高于空仓周-0.055%/周——信号披露时点系统性落在市场偏强周，近半暴露周收益可由「那几周市场在涨」解释，剩余 alpha t=1.33、n=44，不足以与择时/运气分离。逐年仅暴露 beta 0.1755~1.4173（n=5~9）无解读价值，仅列示。两段仅暴露 beta0.7602/0.8890、corr约0.50/0.52，方向一致但样本极小。
3. **判定**：两候选均非「只是市场暴露」——62 alpha 为正且均值主体非市场项，548 暴露周 alpha 为正；但 62 的波动四成来自市场、alpha 成本脆弱且年份集中，548 的低相关是空仓摊薄、暴露时 beta≈0.82 且近半收益伴随市场上涨周。组合/纸面预期须按 beta 计入主板等权风险，不得把 548 全周 corr0.20 当分散化证据。冻结规则不变，formal_pass=0。

## 未核实与边界

- 中位曲线非可交易路径，与逐种子分布并读（结论一致）；OLS t 未做自相关/异方差修正，显著性未核实；逐年/仅暴露逐年 n 极小，beta 跳动不可作结构变化解读。
- 基准为日等权再平衡指数（满仓），与候选空仓/空槽口径不同，beta 混暴露与选股；62 精确市值暴露、548 暴露周内逐日暴露权重未核实。基准成本为月度换手法近似，真实可交易等权组合成本未核实。
- 封涨/跌停为日线近似，真封单/排队与真实滑点未核实；面板日收益连乘（|日收益|>25%置0）、精确复权/分红未核实；财报当前快照重述回写泄露未核实（沿用既有边界）。滚动样本外未核实。
- 本项为审计、无新策略格；任何据此做 beta 对冲/择时过滤须另计试验并过五线+代码末位奇偶分半。正式主线仍0，两候选 paper-only 冻结规则不变。

## 全结果（output.txt 原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (beta/corr audit on frozen curves, no new rule search)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST incl_delisted_in_panel
BENCH_FUNNEL elig_stockdays=4093668 per_day_mean=2860.7 min=2571 max=2996
BENCH_TURNOVER total_oneway=14.6553 months=71 method=monthly_oneway_4473
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
CAND62 total=6258 cand_days=1182
EVENTS548 total=153 days=69
WEEKS n_nav=303 n_ret=302 first_end=2021-01-08 last_end=2026-11-30 per_year=y2021:51 y2022:50 y2023:50 y2024:51 y2025:53 y2026:47
BENCHWK rate=0.0025 n=302 mean_wk=0.00090 vol_wk=0.0288 week_t=0.543
BENCHWK rate=0.0050 n=302 mean_wk=0.00078 vol_wk=0.0288 week_t=0.469
BENCHWK rate=0.0100 n=302 mean_wk=0.00053 vol_wk=0.0288 week_t=0.322
CAND62 cost=0.0025 term=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1=1.7476 seg2=2.0519 week_t=2.327 nweeks=302 legs_med=911 y2021=1.2443 y2022=1.2546 y2023=1.1531 y2024=1.1812 y2025=1.7703 y2026=0.9718
REG62 FULL cost=0.0025 matched_bench median_curve n=302 alpha_wk=0.00360 alpha_ann52=0.1874 t_alpha=2.58 beta=0.7075 t_beta=14.56 corr=0.6434 R2=0.4140 ymean_wk=0.00424 xmean_wk=0.00090 yvol_wk=0.0317 xvol_wk=0.0288 resid_vol_wk=0.0243
EXCESSWK62 cost=0.0025 diff_mean_wk=0.00334 diff_t=2.263 frac_y_gt_x=0.5464 (descriptive)
CAND62 cost=0.0050 term=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1=1.5217 seg2=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REPLICA_OK 62 baseline=2.7307
REG62 FULL cost=0.0050 matched_bench median_curve n=302 alpha_wk=0.00278 alpha_ann52=0.1444 t_alpha=1.97 beta=0.7060 t_beta=14.42 corr=0.6398 R2=0.4093 ymean_wk=0.00333 xmean_wk=0.00078 yvol_wk=0.0318 xvol_wk=0.0288 resid_vol_wk=0.0245
EXCESSWK62 cost=0.0050 diff_mean_wk=0.00255 diff_t=1.713 frac_y_gt_x=0.5331 (descriptive)
CAND62 cost=0.0100 term=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1=1.1533 seg2=1.3421 week_t=0.818 nweeks=302 legs_med=911 y2021=1.1121 y2022=1.0682 y2023=0.9917 y2024=1.0416 y2025=1.4998 y2026=0.8501
REG62 FULL cost=0.0100 matched_bench median_curve n=302 alpha_wk=0.00113 alpha_ann52=0.0585 t_alpha=0.79 beta=0.6985 t_beta=14.14 corr=0.6323 R2=0.3999 ymean_wk=0.00150 xmean_wk=0.00053 yvol_wk=0.0318 xvol_wk=0.0288 resid_vol_wk=0.0247
EXCESSWK62 cost=0.0100 diff_mean_wk=0.00096 diff_t=0.641 frac_y_gt_x=0.5132 (descriptive)
REG62 SEG1_2021_23 cost=0.0050 n=151 alpha_wk=0.00199 alpha_ann52=0.1036 t_alpha=1.13 beta=0.7261 t_beta=9.31 corr=0.6065 R2=0.3678 ymean_wk=0.00278 xmean_wk=0.00108 yvol_wk=0.0271 xvol_wk=0.0227 resid_vol_wk=0.0216
REG62 SEG2_2024_26 cost=0.0050 n=151 alpha_wk=0.00354 alpha_ann52=0.1843 t_alpha=1.61 beta=0.6974 t_beta=10.69 corr=0.6587 R2=0.4339 ymean_wk=0.00387 xmean_wk=0.00047 yvol_wk=0.0359 xvol_wk=0.0339 resid_vol_wk=0.0271
REG62 Y2021 cost=0.0050 (small_n~52wk) n=51 alpha_wk=0.00195 alpha_ann52=0.1016 t_alpha=0.68 beta=0.3902 t_beta=2.79 corr=0.3707 R2=0.1374 ymean_wk=0.00355 xmean_wk=0.00409 yvol_wk=0.0213 xvol_wk=0.0202 resid_vol_wk=0.0200
REG62 Y2022 cost=0.0050 (small_n~52wk) n=50 alpha_wk=0.00432 alpha_ann52=0.2244 t_alpha=1.22 beta=0.7609 t_beta=6.01 corr=0.6552 R2=0.4292 ymean_wk=0.00319 xmean_wk=-0.00148 yvol_wk=0.0328 xvol_wk=0.0283 resid_vol_wk=0.0251
REG62 Y2023 cost=0.0050 (small_n~52wk) n=50 alpha_wk=0.00095 alpha_ann52=0.0494 t_alpha=0.38 beta=1.0881 t_beta=7.89 corr=0.7512 R2=0.5643 ymean_wk=0.00159 xmean_wk=0.00058 yvol_wk=0.0266 xvol_wk=0.0184 resid_vol_wk=0.0178
REG62 Y2024 cost=0.0050 (small_n~52wk) n=51 alpha_wk=0.00239 alpha_ann52=0.1244 t_alpha=0.50 beta=0.6537 t_beta=5.71 corr=0.6322 R2=0.3997 ymean_wk=0.00281 xmean_wk=0.00064 yvol_wk=0.0439 xvol_wk=0.0425 resid_vol_wk=0.0344
REG62 Y2025 cost=0.0050 (small_n~52wk) n=53 alpha_wk=0.00674 alpha_ann52=0.3506 t_alpha=2.34 beta=0.8042 t_beta=6.91 corr=0.6955 R2=0.4838 ymean_wk=0.01010 xmean_wk=0.00417 yvol_wk=0.0285 xvol_wk=0.0247 resid_vol_wk=0.0207
REG62 Y2026 cost=0.0050 (small_n~52wk) n=47 alpha_wk=0.00066 alpha_ann52=0.0341 t_alpha=0.18 beta=0.6827 t_beta=6.06 corr=0.6702 R2=0.4492 ymean_wk=-0.00200 xmean_wk=-0.00389 yvol_wk=0.0332 xvol_wk=0.0326 resid_vol_wk=0.0249
REG62 BENCH_UP_WK cost=0.0050 n=168 alpha_wk=0.00264 alpha_ann52=0.1375 t_alpha=0.95 beta=0.8098 t_beta=7.68 corr=0.5119 R2=0.2620 ymean_wk=0.01864 xmean_wk=0.01976 yvol_wk=0.0278 xvol_wk=0.0176 resid_vol_wk=0.0240
REG62 BENCH_DN_WK cost=0.0050 n=134 alpha_wk=-0.00676 alpha_ann52=-0.3517 t_alpha=-2.22 beta=0.3959 t_beta=4.09 corr=0.3351 R2=0.1123 ymean_wk=-0.01588 xmean_wk=-0.02302 yvol_wk=0.0254 xvol_wk=0.0215 resid_vol_wk=0.0241
CAPTURE62 up_mean_y=0.01864 up_mean_x=0.01976 dn_mean_y=-0.01588 dn_mean_x=-0.02302 n_up=168 n_dn=134
DECOMP62 FULL ymean_wk=0.00333 alpha_wk=0.00278 beta_xmean_wk=0.00055 mkt_share_of_ymean=0.1651
DECOMP62 SEG1 ymean_wk=0.00278 alpha_wk=0.00199 beta_xmean_wk=0.00079 mkt_share_of_ymean=0.2832
DECOMP62 SEG2 ymean_wk=0.00387 alpha_wk=0.00354 beta_xmean_wk=0.00033 mkt_share_of_ymean=0.0849
SEEDREG62 alpha med=0.0028 p10=0.0020 p90=0.0039 min=0.0012 max=0.0041 nseeds=30
SEEDREG62 beta med=0.7032 p10=0.6706 p90=0.7330 min=0.6592 max=0.7398 nseeds=30
SEEDREG62 corr med=0.6145 p10=0.5813 p90=0.6351 min=0.5145 max=0.6477 nseeds=30
SEEDREG62 r2 med=0.3776 p10=0.3379 p90=0.4033 min=0.2647 max=0.4195 nseeds=30
ROLL5262 nwin=251 beta_med=0.8460 beta_p10=0.4022 beta_p90=1.1007 beta_min=0.2963 beta_max=1.1932 corr_med=0.7063 corr_p10=0.4528 corr_p90=0.7912 (overlapping windows, not independent)
CAND548 cost=0.0025 term=2.0577 p10=1.8827 p90=2.5999 dd_med=-0.0867 seg1=1.3530 seg2=1.4907 week_t=2.422 nweeks=302 legs_med=29 y2021=1.1991 y2022=1.0647 y2023=1.0246 y2024=1.1326 y2025=1.1173 y2026=1.1820
REG548 FULL cost=0.0025 matched_bench median_curve n=302 alpha_wk=0.00228 alpha_ann52=0.1185 t_alpha=2.36 beta=0.1233 t_beta=3.67 corr=0.2070 R2=0.0429 ymean_wk=0.00239 xmean_wk=0.00090 yvol_wk=0.0171 xvol_wk=0.0288 resid_vol_wk=0.0168
EXCESSWK548 cost=0.0025 diff_mean_wk=0.00149 diff_t=0.855 frac_y_gt_x=0.4669 (descriptive)
CAND548 cost=0.0050 term=1.9259 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1=1.3065 seg2=1.4433 week_t=2.217 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline=1.9259
REG548 FULL cost=0.0050 matched_bench median_curve n=302 alpha_wk=0.00208 alpha_ann52=0.1080 t_alpha=2.16 beta=0.1190 t_beta=3.56 corr=0.2015 R2=0.0406 ymean_wk=0.00217 xmean_wk=0.00078 yvol_wk=0.0170 xvol_wk=0.0288 resid_vol_wk=0.0167
EXCESSWK548 cost=0.0050 diff_mean_wk=0.00139 diff_t=0.797 frac_y_gt_x=0.4702 (descriptive)
CAND548 cost=0.0100 term=1.6865 p10=1.5400 p90=2.1300 dd_med=-0.1126 seg1=1.2180 seg2=1.3526 week_t=1.788 nweeks=302 legs_med=29 y2021=1.1493 y2022=1.0429 y2023=0.9832 y2024=1.0930 y2025=1.0942 y2026=1.1348
REG548 FULL cost=0.0100 matched_bench median_curve n=302 alpha_wk=0.00167 alpha_ann52=0.0869 t_alpha=1.76 beta=0.1104 t_beta=3.34 corr=0.1892 R2=0.0358 ymean_wk=0.00173 xmean_wk=0.00053 yvol_wk=0.0168 xvol_wk=0.0288 resid_vol_wk=0.0165
EXCESSWK548 cost=0.0100 diff_mean_wk=0.00120 diff_t=0.681 frac_y_gt_x=0.4669 (descriptive)
REG548 SEG1_2021_23 cost=0.0050 n=151 alpha_wk=0.00158 alpha_ann52=0.0821 t_alpha=1.28 beta=0.1762 t_beta=3.22 corr=0.2554 R2=0.0652 ymean_wk=0.00177 xmean_wk=0.00108 yvol_wk=0.0156 xvol_wk=0.0227 resid_vol_wk=0.0152
REG548 SEG2_2024_26 cost=0.0050 n=151 alpha_wk=0.00253 alpha_ann52=0.1313 t_alpha=1.71 beta=0.0937 t_beta=2.15 corr=0.1734 R2=0.0301 ymean_wk=0.00257 xmean_wk=0.00047 yvol_wk=0.0183 xvol_wk=0.0339 resid_vol_wk=0.0181
REG548 Y2021 cost=0.0050 (small_n~52wk) n=51 alpha_wk=0.00264 alpha_ann52=0.1373 t_alpha=0.92 beta=0.1573 t_beta=1.12 corr=0.1585 R2=0.0251 ymean_wk=0.00328 xmean_wk=0.00409 yvol_wk=0.0201 xvol_wk=0.0202 resid_vol_wk=0.0200
REG548 Y2022 cost=0.0050 (small_n~52wk) n=50 alpha_wk=0.00138 alpha_ann52=0.0718 t_alpha=0.74 beta=0.1791 t_beta=2.69 corr=0.3624 R2=0.1314 ymean_wk=0.00112 xmean_wk=-0.00148 yvol_wk=0.0140 xvol_wk=0.0283 resid_vol_wk=0.0132
REG548 Y2023 cost=0.0050 (small_n~52wk) n=50 alpha_wk=0.00078 alpha_ann52=0.0404 t_alpha=0.48 beta=0.1807 t_beta=2.04 corr=0.2830 R2=0.0801 ymean_wk=0.00088 xmean_wk=0.00058 yvol_wk=0.0117 xvol_wk=0.0184 resid_vol_wk=0.0114
REG548 Y2024 cost=0.0050 (small_n~52wk) n=51 alpha_wk=0.00195 alpha_ann52=0.1016 t_alpha=1.26 beta=0.0276 t_beta=0.75 corr=0.1064 R2=0.0113 ymean_wk=0.00197 xmean_wk=0.00064 yvol_wk=0.0110 xvol_wk=0.0425 resid_vol_wk=0.0111
REG548 Y2025 cost=0.0050 (small_n~52wk) n=53 alpha_wk=0.00199 alpha_ann52=0.1037 t_alpha=0.94 beta=0.0052 t_beta=0.06 corr=0.0085 R2=0.0001 ymean_wk=0.00202 xmean_wk=0.00417 yvol_wk=0.0151 xvol_wk=0.0247 resid_vol_wk=0.0153
REG548 Y2026 cost=0.0050 (small_n~52wk) n=47 alpha_wk=0.00494 alpha_ann52=0.2571 t_alpha=1.34 beta=0.2836 t_beta=2.50 corr=0.3491 R2=0.1218 ymean_wk=0.00384 xmean_wk=-0.00389 yvol_wk=0.0265 xvol_wk=0.0326 resid_vol_wk=0.0251
REG548 BENCH_UP_WK cost=0.0050 n=168 alpha_wk=0.00198 alpha_ann52=0.1029 t_alpha=0.91 beta=0.1504 t_beta=1.82 corr=0.1396 R2=0.0195 ymean_wk=0.00495 xmean_wk=0.01976 yvol_wk=0.0189 xvol_wk=0.0176 resid_vol_wk=0.0188
REG548 BENCH_DN_WK cost=0.0050 n=134 alpha_wk=-0.00058 alpha_ann52=-0.0302 t_alpha=-0.34 beta=0.0319 t_beta=0.59 corr=0.0509 R2=0.0026 ymean_wk=-0.00132 xmean_wk=-0.02302 yvol_wk=0.0135 xvol_wk=0.0215 resid_vol_wk=0.0136
CAPTURE548 up_mean_y=0.00495 up_mean_x=0.01976 dn_mean_y=-0.00132 dn_mean_x=-0.02302 n_up=168 n_dn=134
DECOMP548 FULL ymean_wk=0.00217 alpha_wk=0.00208 beta_xmean_wk=0.00009 mkt_share_of_ymean=0.0426
DECOMP548 SEG1 ymean_wk=0.00177 alpha_wk=0.00158 beta_xmean_wk=0.00019 mkt_share_of_ymean=0.1079
DECOMP548 SEG2 ymean_wk=0.00257 alpha_wk=0.00253 beta_xmean_wk=0.00004 mkt_share_of_ymean=0.0172
SEEDREG548 alpha med=0.0021 p10=0.0018 p90=0.0028 min=0.0017 max=0.0031 nseeds=30
SEEDREG548 beta med=0.1242 p10=0.1063 p90=0.1548 min=0.0948 max=0.1753 nseeds=30
SEEDREG548 corr med=0.1909 p10=0.1804 p90=0.2072 min=0.1595 max=0.2129 nseeds=30
SEEDREG548 r2 med=0.0364 p10=0.0325 p90=0.0429 min=0.0254 max=0.0453 nseeds=30
ROLL52548 nwin=251 beta_med=0.0792 beta_p10=0.0047 beta_p90=0.2011 beta_min=-0.0069 beta_max=0.3220 corr_med=0.1750 corr_p10=0.0076 corr_p90=0.3619 (overlapping windows, not independent)
EXPO548 exposed_weeks_per_seed med=44 min=44 max=44 of 302 idle_share_med=0.8543
EXPO548 thr_seeds>=1 n_weeks=44 share=0.1457
EXPO548 thr_seeds>=15 n_weeks=44 share=0.1457
REG548 EXPOSED_ONLY_maj15 cost=0.0050 median_curve n=44 alpha_wk=0.00789 alpha_ann52=0.4103 t_alpha=1.33 beta=0.8170 t_beta=3.79 corr=0.5051 R2=0.2551 ymean_wk=0.01490 xmean_wk=0.00858 yvol_wk=0.0428 xvol_wk=0.0265 resid_vol_wk=0.0374
REG548 IDLE_ONLY_maj15 cost=0.0050 median_curve n=258 alpha_wk=nan alpha_ann52=nan t_alpha=nan beta=nan t_beta=nan corr=nan R2=nan ymean_wk=0.00000 xmean_wk=-0.00055 yvol_wk=0.0000 xvol_wk=0.0290 resid_vol_wk=nan
REG548 EXPOSED_Y2021 cost=0.0050 (very_small_n) n=9 alpha_wk=0.00886 alpha_ann52=0.4605 t_alpha=0.43 beta=0.7488 t_beta=0.74 corr=0.2709 R2=0.0734 ymean_wk=0.01861 xmean_wk=0.01302 yvol_wk=0.0469 xvol_wk=0.0170 resid_vol_wk=0.0482
REG548 EXPOSED_Y2022 cost=0.0050 (very_small_n) n=6 alpha_wk=0.00278 alpha_ann52=0.1443 t_alpha=0.20 beta=0.7536 t_beta=2.14 corr=0.7305 R2=0.5337 ymean_wk=0.00930 xmean_wk=0.00866 yvol_wk=0.0427 xvol_wk=0.0414 resid_vol_wk=0.0326
REG548 EXPOSED_Y2023 cost=0.0050 (very_small_n) n=9 alpha_wk=0.00002 alpha_ann52=0.0011 t_alpha=0.00 beta=0.7137 t_beta=1.71 corr=0.5431 R2=0.2950 ymean_wk=0.00490 xmean_wk=0.00683 yvol_wk=0.0287 xvol_wk=0.0218 resid_vol_wk=0.0257
REG548 EXPOSED_Y2024 cost=0.0050 (very_small_n) n=8 alpha_wk=0.01135 alpha_ann52=0.5904 t_alpha=1.21 beta=0.3635 t_beta=1.07 corr=0.4014 R2=0.1611 ymean_wk=0.01257 xmean_wk=0.00334 yvol_wk=0.0267 xvol_wk=0.0295 resid_vol_wk=0.0265
REG548 EXPOSED_Y2025 cost=0.0050 (very_small_n) n=5 alpha_wk=0.02069 alpha_ann52=1.0757 t_alpha=0.78 beta=0.1755 t_beta=0.10 corr=0.0584 R2=0.0034 ymean_wk=0.02138 xmean_wk=0.00394 yvol_wk=0.0495 xvol_wk=0.0165 resid_vol_wk=0.0571
REG548 EXPOSED_Y2026 cost=0.0050 (very_small_n) n=7 alpha_wk=0.00551 alpha_ann52=0.2865 t_alpha=0.26 beta=1.4173 t_beta=2.37 corr=0.7278 R2=0.5297 ymean_wk=0.02580 xmean_wk=0.01431 yvol_wk=0.0688 xvol_wk=0.0353 resid_vol_wk=0.0517
REG548 EXPOSED_SEG1_2021_23 cost=0.0050 n=24 alpha_wk=0.00383 alpha_ann52=0.1994 t_alpha=0.51 beta=0.7602 t_beta=2.72 corr=0.5013 R2=0.2513 ymean_wk=0.01114 xmean_wk=0.00961 yvol_wk=0.0385 xvol_wk=0.0254 resid_vol_wk=0.0341
REG548 EXPOSED_SEG2_2024_26 cost=0.0050 n=20 alpha_wk=0.01288 alpha_ann52=0.6699 t_alpha=1.32 beta=0.8890 t_beta=2.61 corr=0.5233 R2=0.2738 ymean_wk=0.01940 xmean_wk=0.00733 yvol_wk=0.0481 xvol_wk=0.0283 resid_vol_wk=0.0421
EXPO548 thr_seeds>=30 n_weeks=44 share=0.1457
DECOMP548 EXPOSED_ONLY ymean_wk=0.01490 alpha_wk=0.00789 beta_xmean_wk=0.00701 mkt_share_of_ymean=0.4704 bench_mean_exposed_wk=0.00858 bench_mean_idle_wk=-0.00055
SEEDREG548_EXPOSED alpha med=0.0077 p10=0.0063 p90=0.0115 min=0.0050 max=0.0122 nseeds=30
SEEDREG548_EXPOSED beta med=0.8563 p10=0.7264 p90=1.0506 min=0.6470 max=1.1983 nseeds=30
SEEDREG548_EXPOSED corr med=0.4782 p10=0.4482 p90=0.5223 min=0.3907 max=0.5383 nseeds=30
SEEDREG548_EXPOSED r2 med=0.2287 p10=0.2009 p90=0.2728 min=0.1526 max=0.2898 nseeds=30
NOTE548 primary weekly series includes idle-cash weeks (y~0): beta/corr mechanically shrunk; exposed-only is the selection-relevant sensitivity but n small and weeks selected on signal timing
NOTE median curve is pointwise median of 30 seeds, not a tradable path; per-seed SEEDREG alongside
NOTE alpha annualised = alpha_wk*52 (log approx); OLS t descriptive only (autocorr/non-normal/in-sample rules)
NOTE bench is daily-EW rebalanced full exposure; candidates have idle cash/slot occupancy<1, beta mixes exposure and selection
formal_pass=0 (beta/corr audit only; frozen paper-only candidates unchanged)
```

formal_pass=0
