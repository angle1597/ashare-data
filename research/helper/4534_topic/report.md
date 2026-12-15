# 4534 62 的 2025 胜率来源分解（续 4529：按入场月份与重复/首次入选分胜率/净贡献，与其它年同口径对照）

机制一句：4529 判定 2025 净总量大以胜率为主（0.587、净中位 0.5008）；本项以同一腿级归因 c=w_entry·log(net_factor)（扣 0.5%、30 种子）把 2025 入槽腿按入场月份（1–12）与重复/首次入选拆开，判定高胜率是全年月均匀还是月份/重复票集中，只归因不改冻结，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子×30种子；2025入场已平仓腿中位183.5/种子、不同股票中位140/种子，月份腿中位9–18/种子，重复腿中位99.5、首次83.5；周收益302周；新试0格 | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08；腿按入场年/月定义，2026为截至11-30的部分年（无12月入场腿） | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权日均2860.7股 | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽；成本=每腿往返扣减；c=w_entry·log(net_factor)，胜=c>0；重复=同种子内按(entry_t,slot)时序该股此前已被选过（任意往年），首次=此前从未被选 | 2025 sum_c净中位三档0.5577/0.5008/0.3871、胜率0.609/0.587/0.560（月份/重复分解主报0.5%档，其它档未分解） | 扣0.5% 2.7307 p10 2.1614 p90 3.7849 | 种子中位四档-0.2471/-0.2797/-0.3201/-0.3617 | 段1 alpha年化0.1036、t=1.13；段2 alpha年化0.1843、t=1.61（0.5%档） | 0.5%档逐年sum_c净中位0.1711/0.1189/-0.0050/0.0909/0.5008/-0.2025、胜率中位0.524/0.512/0.502/0.486/0.587/0.433 | 中位曲线周t四档2.327/1.819/1.314/0.818（302周，描述性）；全样本alpha t四档2.58/1.97/1.37/0.79 | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；同期随机=候选内30种子，0.5%档周超额t=1.713 | 不适用（同一样本冻结曲线归因，无真样本外，滚动样本外未核实） | 2025高胜率月份上是广谱抬升而非单月集中（9/12月胜率>0.5、9月净为正、top3月占净53.5%远低于其它年top3占正月净75–98%、月胜率标准差0.156为六年最低），但并非均匀（1/4/7/12月胜率0.745–0.778，3/9/11月0.306–0.479且净为负）；重复票则是明显集中源（占腿54.7%却占净74.4%、胜率0.607 vs 首次0.552、净/腿0.0037 vs 0.0015），且首次票胜率也高于其它年（0.552 vs 其它年合并0.486）——全年月广谱+重复票放大，不是某月或某几只票独撑；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-2117/4534_topic && python3 run.py > output.txt`（已实跑 exit=0，约75秒；只读本地 18w-work 面板；基础引擎与输出复制自 4529，末尾新增 4534 月份/重复分解段）

复现门（先于新数字）：脚本 assert 并打印 `REPLICA_OK 4529 Y2025 net_med=0.5008 win_med=0.587 legs_med=183.5`，另有 4504/4509/4514/4524 的 REPLICA_OK。

口径注：月份/重复的净份额用 30 种子合并后每种子均值（net_pool，划分间精确可加，2025 合并净 0.4958、合并胜率 0.582，与中位 0.5008/0.587 略有差）；胜率/净同时报跨种子中位。其它年对照两口径：合并（2021–24、2026 池化，净除以可用年数）与逐年中位再取中位。1/2 月其它年可用年数=4（2021 年初无入场腿），12 月=4（2026 窗口截至 11-30）。

## 按入场月份（0.5% 档；数字原样取自 output.txt MONTH/PERIOD/MONTHCONC 行）

| 月 | 2025腿中位 | 2025胜率中位(p10–p90) | 2025胜率合并 | 2025净中位 | 2025净合并 | 占2025净份额 | 其它年合并胜率 | 其它年合并净/年 | 其它年中位之胜率中位 | Δ胜率(vs其它合并) | Δ净 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | 9.0 | 0.778(0.778–0.778) | 0.778 | 0.0432 | 0.0429 | 8.7% | 0.609 | 0.0215 | 0.533 | +0.169 | +0.0214 |
| 02 | 14.0 | 0.500(0.424–0.643) | 0.508 | 0.0349 | 0.0380 | 7.7% | 0.328 | -0.0190 | 0.273 | +0.180 | +0.0570 |
| 03 | 17.0 | 0.389(0.294–0.474) | 0.387 | -0.0338 | -0.0196 | -4.0% | 0.364 | -0.0250 | 0.444 | +0.023 | +0.0054 |
| 04 | 16.0 | 0.750(0.733–0.801) | 0.758 | 0.0842 | 0.0801 | 16.2% | 0.537 | 0.0154 | 0.455 | +0.220 | +0.0647 |
| 05 | 14.0 | 0.643(0.568–0.786) | 0.650 | 0.0437 | 0.0455 | 9.2% | 0.468 | -0.0070 | 0.364 | +0.183 | +0.0524 |
| 06 | 16.0 | 0.562(0.500–0.629) | 0.572 | 0.0098 | 0.0101 | 2.0% | 0.393 | -0.0231 | 0.353 | +0.179 | +0.0332 |
| 07 | 18.0 | 0.778(0.667–0.847) | 0.761 | 0.0748 | 0.0771 | 15.6% | 0.492 | -0.0102 | 0.500 | +0.270 | +0.0873 |
| 08 | 16.0 | 0.500(0.438–0.625) | 0.518 | 0.0769 | 0.0819 | 16.5% | 0.509 | 0.0075 | 0.458 | +0.009 | +0.0744 |
| 09 | 18.0 | 0.500(0.444–0.506) | 0.479 | 0.0000 | -0.0027 | -0.5% | 0.465 | 0.0112 | 0.385 | +0.013 | -0.0139 |
| 10 | 12.0 | 0.583(0.457–0.730) | 0.589 | 0.0714 | 0.0710 | 14.3% | 0.633 | 0.0462 | 0.667 | -0.043 | +0.0248 |
| 11 | 16.0 | 0.312(0.250–0.375) | 0.306 | -0.0320 | -0.0317 | -6.4% | 0.592 | 0.0300 | 0.583 | -0.286 | -0.0617 |
| 12 | 18.0 | 0.757(0.663–0.833) | 0.745 | 0.0976 | 0.1033 | 20.8% | 0.548 | -0.0038 | 0.426 | +0.197 | +0.1071 |

月份集中度同口径对照（MONTHCONC，合并口径）：2025 净为正月份 9/12、胜率>0.5 月份 9/12、月胜率极差 0.306–0.778、跨月胜率标准差 0.156（六年最低，其它年 0.180–0.286）、top1 月（12 月）占净 20.8%、top3 月（12/8/4 月）占净 53.5%、top3 占正净月份合计 48.2%（其它年 75.3%–97.8%）、|净| HHI 0.114（六年最低）。即 2025 是六年里月份分布最不集中的一年，高胜率不是靠一两个月。

但不均匀：强月 1/4/7/12 月胜率合并 0.745–0.778；弱月 3 月 0.387、9 月 0.479、11 月 0.306 且三月净均为负。与其它年同月比，胜率抬升主要在 1/2/4/5/6/7/12 月（Δ+0.169 至 +0.270），3/8/9 月仅 +0.009 至 +0.023（8 月净大靠正腿幅度：正贡献合并 0.1189 为各月最高、胜率仅 0.518），10 月 -0.043、11 月 -0.286 反而低于其它年同月。半年度：H1 胜率合并 0.593、净份额 39.7%；H2 胜率 0.572、净份额 60.3%（腿更多）。季度胜率 Q1 0.518 / Q2 0.660 / Q3 0.589 / Q4 0.552，净份额 12.4%/27.4%/31.5%/28.8%——四季净均为正，无单季独撑。

## 重复 vs 首次入选（0.5% 档；REPEAT/ORDINAL 行）

定义写清：每种子内腿按 (entry_t, slot) 时序排列；同一种子内该股在任意此前腿（任意往年，不论该腿是否已离场）被选过 → 重复，此前从未被选 → 首次；序数 ordinal=该股在该种子内第几次被选。注：重复占比随日历机械上升（历史自 2021-01-04 累积，2021 年首次占 84.8% 为构造使然），跨年比重复占比须带此注；2025 重复占腿 54.7%，与 2024 年 48.6%、2026 年 51.7% 相比只是温和上升，并非 2025 突然全是重复票。

| 组 | 2025腿中位 | 占腿(合并) | 胜率中位(p10–p90) | 胜率合并 | 净中位 | 净合并 | 占2025净 | 净/腿(合并) | 其它年合并胜率 | 其它年净/年 | 其它年净/腿 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 首次(ordinal=1) | 83.5 | 45.3% | 0.551(0.498–0.595) | 0.552 | 0.1197 | 0.1268 | 25.6% | 0.0015 | 0.486 | 0.0013 | 0.0000 |
| 重复(ordinal≥2) | 99.5 | 54.7% | 0.612(0.566–0.641) | 0.607 | 0.3719 | 0.3690 | 74.4% | 0.0037 | 0.498 | 0.0427 | 0.0008 |
| 其中第2次 | 52.5 | 28.5% | 0.589 | 0.599 | — | 0.2434 | 49.1% | 0.0047 | 0.494 | 0.0492 | 0.0015 |
| 其中第3次+ | 47.0 | 26.2% | 0.617 | 0.615 | — | 0.1256 | 25.3% | 0.0026 | 0.505 | -0.0065 | -0.0003 |

逐年同口径（REPEAT 行）：重复组胜率合并 2021–2026 为 0.583/0.557/0.520/0.443/0.607/0.472，首次组 0.512/0.488/0.483/0.529/0.552/0.389。2025 两组胜率均为各自六年最高（重复组次高 2021 年 0.583、首次组次高 2024 年 0.529），即抬升不是重复组独有；但 2025 重复−首次胜率差 +0.055、净/腿差 2.4 倍，远大于其它年合并差（胜率 +0.012、净/腿 0.0008 vs 0.0000），重复放大在 2025 显著强于常态。敏感性（同年内重复口径，REPEAT_SAMEYR）：2025 年内重复占腿 23.5%、胜率 0.644、占净 36.3%、净/腿 0.0042，年内首次胜率 0.562——同年反复入选的票同样更强，结论不依赖「往年历史」定义。

月份×重复（MONTHxREPEAT，合并）：重复组净在 12 月（0.0908，占该月净绝大部分）、8 月（0.0789）、4 月（0.0551）、10 月（0.0532）、7 月（0.0516）最突出；但 2/6/9 月重复组弱于首次组，11 月两组皆负——重复优势亦非逐月均匀。重复票广度：2025 合并 30 种子重复腿涉及 148 只不同股票、top10 股票占重复腿 27.4%；单票净贡献最高两只（sh603709 每种子净 0.0334、sz002633 0.0310，代码原样取自 output.txt）合计约占 2025 总净 13.0%，有单票集中但远非一两只独撑（且同一票在不同种子重复入选次数为种子-腿计数）。

判定：**月份上广谱、重复票上集中放大**。2025 高胜率分布在 9 个正净月份、四季皆正、集中度六年最低，不能归因于某个月份窗口；同时重复入选票以 54.7% 的腿贡献 74.4% 净、胜率与净/腿全面高于首次票且差距远超其它年，是净与胜率的主要放大器，但首次票胜率本身也创六年新高，故也不是「只靠老票」。该分解为事后归因：重复入选是信号持续性的结果而非可事前交易的筛选（改规则即新策略、需另行验证），月份强弱亦不可事前择时；冻结不变。

## 未核实与边界

- c=w_entry·log(net_factor) 为入场权重 log 归因，sum_c≠组合 log 收益精确值；净份额用合并口径（2025 净 0.4958）与中位口径（0.5008）差 0.0050，份额结论对口径不敏感（未逐项重算中位份额）。
- 月份腿中位仅 9–18/种子，单月胜率 p10–p90 宽（如 2 月 0.424–0.643），月间差异含抽样噪声；30 种子为同一候选集随机抽样、非独立月份样本，份额无显著性含义。
- 重复定义依赖种子内历史且占比随时间机械上升；其它年合并重复占比（35.9%）被早期年份拉低，与 2025 比占比时应以 2024/2026 年（48.6%/51.7%）为近邻参照，正文已注。重复组更强可能含信号持续/幸存者效应（能被再次选中的票本身已通过冷票筛选），因果未核实。
- 其它年含 2026 部分年（无 12 月、11 月末未平仓腿排除）且为表现最差年，纳入会压低其它年基准；1/2/12 月其它年可用年数=4，正文已注。成本仅分解 0.5% 档，其它档月份/重复结构未核实。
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
REPLICA_OK 4529 Y2025 net_med=0.5008 win_med=0.587 legs_med=183.5
MONTH_TOT 2025 n_med=183.5 win_med=0.587 net_med=0.5008 net_pool_per_seed=0.4958 win_pool=0.582 distinct_stocks_med=140
MONTH_TABLE mo | 2025 n_med win_med(p10-p90) net_med net_pool share_of_2025_net_pool pos_pool neg_pool | other_pooled_per_year n win net | other_median_of_yearly_medians win net | d_win_vs_other_pool d_net_vs_other_pool
MONTH mo=01 2025 n_med=9.0 win_med=0.778(0.778-0.778) net_med=0.0432 net_pool=0.0429 share_net=0.087 pos_pool=0.0491 neg_pool=-0.0062 win_pool=0.778 | other_pool/yr(ny=4) n=10.7 win=0.609 net=0.0215 | other_med_of_meds win=0.533 net=-0.0042 | d_win=+0.169 d_net=+0.0214
MONTH mo=02 2025 n_med=14.0 win_med=0.500(0.424-0.643) net_med=0.0349 net_pool=0.0380 share_net=0.077 pos_pool=0.0656 neg_pool=-0.0276 win_pool=0.508 | other_pool/yr(ny=4) n=10.0 win=0.328 net=-0.0190 | other_med_of_meds win=0.273 net=-0.0168 | d_win=+0.180 d_net=+0.0570
MONTH mo=03 2025 n_med=17.0 win_med=0.389(0.294-0.474) net_med=-0.0338 net_pool=-0.0196 share_net=-0.040 pos_pool=0.0847 neg_pool=-0.1043 win_pool=0.387 | other_pool/yr(ny=5) n=14.2 win=0.364 net=-0.0250 | other_med_of_meds win=0.444 net=-0.0279 | d_win=+0.023 d_net=+0.0054
MONTH mo=04 2025 n_med=16.0 win_med=0.750(0.733-0.801) net_med=0.0842 net_pool=0.0801 share_net=0.162 pos_pool=0.1074 neg_pool=-0.0274 win_pool=0.758 | other_pool/yr(ny=5) n=10.2 win=0.537 net=0.0154 | other_med_of_meds win=0.455 net=-0.0152 | d_win=+0.220 d_net=+0.0647
MONTH mo=05 2025 n_med=14.0 win_med=0.643(0.568-0.786) net_med=0.0437 net_pool=0.0455 share_net=0.092 pos_pool=0.0631 neg_pool=-0.0176 win_pool=0.650 | other_pool/yr(ny=5) n=12.3 win=0.468 net=-0.0070 | other_med_of_meds win=0.364 net=-0.0064 | d_win=+0.183 d_net=+0.0524
MONTH mo=06 2025 n_med=16.0 win_med=0.562(0.500-0.629) net_med=0.0098 net_pool=0.0101 share_net=0.020 pos_pool=0.0349 neg_pool=-0.0248 win_pool=0.572 | other_pool/yr(ny=5) n=15.3 win=0.393 net=-0.0231 | other_med_of_meds win=0.353 net=-0.0204 | d_win=+0.179 d_net=+0.0332
MONTH mo=07 2025 n_med=18.0 win_med=0.778(0.667-0.847) net_med=0.0748 net_pool=0.0771 share_net=0.156 pos_pool=0.0921 neg_pool=-0.0150 win_pool=0.761 | other_pool/yr(ny=5) n=14.1 win=0.492 net=-0.0102 | other_med_of_meds win=0.500 net=-0.0039 | d_win=+0.270 d_net=+0.0873
MONTH mo=08 2025 n_med=16.0 win_med=0.500(0.438-0.625) net_med=0.0769 net_pool=0.0819 share_net=0.165 pos_pool=0.1189 neg_pool=-0.0370 win_pool=0.518 | other_pool/yr(ny=5) n=14.1 win=0.509 net=0.0075 | other_med_of_meds win=0.458 net=0.0059 | d_win=+0.009 d_net=+0.0744
MONTH mo=09 2025 n_med=18.0 win_med=0.500(0.444-0.506) net_med=0.0000 net_pool=-0.0027 share_net=-0.005 pos_pool=0.0445 neg_pool=-0.0472 win_pool=0.479 | other_pool/yr(ny=5) n=14.7 win=0.465 net=0.0112 | other_med_of_meds win=0.385 net=-0.0045 | d_win=+0.013 d_net=-0.0139
MONTH mo=10 2025 n_med=12.0 win_med=0.583(0.457-0.730) net_med=0.0714 net_pool=0.0710 share_net=0.143 pos_pool=0.0848 neg_pool=-0.0137 win_pool=0.589 | other_pool/yr(ny=5) n=11.0 win=0.633 net=0.0462 | other_med_of_meds win=0.667 net=0.0345 | d_win=-0.043 d_net=+0.0248
MONTH mo=11 2025 n_med=16.0 win_med=0.312(0.250-0.375) net_med=-0.0320 net_pool=-0.0317 share_net=-0.064 pos_pool=0.0323 neg_pool=-0.0641 win_pool=0.306 | other_pool/yr(ny=5) n=12.5 win=0.592 net=0.0300 | other_med_of_meds win=0.583 net=0.0322 | d_win=-0.286 d_net=-0.0617
MONTH mo=12 2025 n_med=18.0 win_med=0.757(0.663-0.833) net_med=0.0976 net_pool=0.1033 share_net=0.208 pos_pool=0.1197 neg_pool=-0.0164 win_pool=0.745 | other_pool/yr(ny=4) n=13.4 win=0.548 net=-0.0038 | other_med_of_meds win=0.426 net=-0.0281 | d_win=+0.197 d_net=+0.1071
MONTHCONC yr=2021 net_pool=0.1758 active_months=10 pos_net_months=7 win_gt0.50_months=4 win_range=0.188-0.908 win_std_across_months=0.198 top1_share_net=0.714 top3_share_net=1.205 top3_of_pos_months=0.753 hhi_abs_net=0.178 best_mo=12 worst_mo=07
MONTHCONC yr=2022 net_pool=0.1268 active_months=12 pos_net_months=6 win_gt0.50_months=4 win_range=0.175-0.850 win_std_across_months=0.180 top1_share_net=0.957 top3_share_net=1.796 top3_of_pos_months=0.821 hhi_abs_net=0.148 best_mo=05 worst_mo=01
MONTHCONC yr=2023 net_pool=-0.0038 active_months=12 pos_net_months=5 win_gt0.50_months=6 win_range=0.167-0.933 win_std_across_months=0.226 top1_share_net=nan top3_share_net=nan top3_of_pos_months=0.978 hhi_abs_net=0.184 best_mo=01 worst_mo=04
MONTHCONC yr=2024 net_pool=0.1064 active_months=12 pos_net_months=4 win_gt0.50_months=4 win_range=0.000-0.846 win_std_across_months=0.286 top1_share_net=1.527 top3_share_net=3.787 top3_of_pos_months=0.867 hhi_abs_net=0.126 best_mo=04 worst_mo=05
MONTHCONC yr=2025 net_pool=0.4958 active_months=12 pos_net_months=9 win_gt0.50_months=9 win_range=0.306-0.778 win_std_across_months=0.156 top1_share_net=0.208 top3_share_net=0.535 top3_of_pos_months=0.482 hhi_abs_net=0.114 best_mo=12 worst_mo=11
MONTHCONC yr=2026 net_pool=-0.1850 active_months=11 pos_net_months=4 win_gt0.50_months=4 win_range=0.000-0.746 win_std_across_months=0.267 top1_share_net=nan top3_share_net=nan top3_of_pos_months=0.920 hhi_abs_net=0.127 best_mo=01 worst_mo=03
PERIOD H1 2025 n_med=85.0 win_med=0.602 win_pool=0.593 net_med=0.1878 net_pool=0.1970 share_net=0.397 | other_pool win=0.441 net_per_year_approx=-0.0376 (2026 Dec absent, slight understate for H2/Q4)
PERIOD H2 2025 n_med=98.0 win_med=0.579 win_pool=0.572 net_med=0.2949 net_pool=0.2989 share_net=0.603 | other_pool win=0.534 net_per_year_approx=0.0816 (2026 Dec absent, slight understate for H2/Q4)
PERIOD Q1 2025 n_med=40.0 win_med=0.513 win_pool=0.518 net_med=0.0557 net_pool=0.0613 share_net=0.124 | other_pool win=0.423 net_per_year_approx=-0.0230 (2026 Dec absent, slight understate for H2/Q4)
PERIOD Q2 2025 n_med=45.0 win_med=0.656 win_pool=0.660 net_med=0.1441 net_pool=0.1357 share_net=0.274 | other_pool win=0.456 net_per_year_approx=-0.0147 (2026 Dec absent, slight understate for H2/Q4)
PERIOD Q3 2025 n_med=52.0 win_med=0.594 win_pool=0.589 net_med=0.1504 net_pool=0.1563 share_net=0.315 | other_pool win=0.488 net_per_year_approx=0.0085 (2026 Dec absent, slight understate for H2/Q4)
PERIOD Q4 2025 n_med=46.0 win_med=0.556 win_pool=0.552 net_med=0.1376 net_pool=0.1426 share_net=0.288 | other_pool win=0.591 net_per_year_approx=0.0731 (2026 Dec absent, slight understate for H2/Q4)
REPEAT_DEF per seed chronological (entry_t,slot); repeat=same stock selected in any earlier leg of same seed (any prior year); first=never before in seed
REPEAT yr=2021 grp=first n_med=107.0 n_share_pool=0.848 win_med=0.514(0.491-0.541) win_pool=0.512 net_med=0.0957 net_pool=0.1022 share_of_year_net_pool=0.581 net_per_leg_pool=0.0010 pos_pool=0.4213 neg_pool=-0.3190 distinct_med=107
REPEAT yr=2021 grp=repeat n_med=19.0 n_share_pool=0.152 win_med=0.584(0.526-0.647) win_pool=0.583 net_med=0.0693 net_pool=0.0736 share_of_year_net_pool=0.419 net_per_leg_pool=0.0039 pos_pool=0.1152 neg_pool=-0.0416 distinct_med=19
REPEAT yr=2022 grp=first n_med=122.0 n_share_pool=0.726 win_med=0.494(0.456-0.508) win_pool=0.488 net_med=0.0360 net_pool=0.0500 share_of_year_net_pool=0.394 net_per_leg_pool=0.0004 pos_pool=0.4875 neg_pool=-0.4375 distinct_med=122
REPEAT yr=2022 grp=repeat n_med=45.5 n_share_pool=0.274 win_med=0.553(0.500-0.632) win_pool=0.557 net_med=0.0823 net_pool=0.0768 share_of_year_net_pool=0.606 net_per_leg_pool=0.0017 pos_pool=0.1965 neg_pool=-0.1198 distinct_med=38
REPEAT yr=2023 grp=first n_med=100.5 n_share_pool=0.630 win_med=0.485(0.449-0.510) win_pool=0.483 net_med=-0.0518 net_pool=-0.0532 share_of_year_net_pool=14.039 net_per_leg_pool=-0.0005 pos_pool=0.3014 neg_pool=-0.3547 distinct_med=100
REPEAT yr=2023 grp=repeat n_med=58.5 n_share_pool=0.370 win_med=0.517(0.481-0.565) win_pool=0.520 net_med=0.0449 net_pool=0.0494 share_of_year_net_pool=-13.039 net_per_leg_pool=0.0008 pos_pool=0.1777 neg_pool=-0.1283 distinct_med=51
REPEAT yr=2024 grp=first n_med=75.0 n_share_pool=0.514 win_med=0.532(0.492-0.558) win_pool=0.529 net_med=0.0549 net_pool=0.0480 share_of_year_net_pool=0.451 net_per_leg_pool=0.0006 pos_pool=0.3457 neg_pool=-0.2978 distinct_med=75
REPEAT yr=2024 grp=repeat n_med=71.0 n_share_pool=0.486 win_med=0.444(0.403-0.481) win_pool=0.443 net_med=0.0581 net_pool=0.0584 share_of_year_net_pool=0.549 net_per_leg_pool=0.0008 pos_pool=0.3921 neg_pool=-0.3337 distinct_med=59
REPEAT yr=2025 grp=first n_med=83.5 n_share_pool=0.453 win_med=0.551(0.498-0.595) win_pool=0.552 net_med=0.1197 net_pool=0.1268 share_of_year_net_pool=0.256 net_per_leg_pool=0.0015 pos_pool=0.2980 neg_pool=-0.1712 distinct_med=84
REPEAT yr=2025 grp=repeat n_med=99.5 n_share_pool=0.547 win_med=0.612(0.566-0.641) win_pool=0.607 net_med=0.3719 net_pool=0.3690 share_of_year_net_pool=0.744 net_per_leg_pool=0.0037 pos_pool=0.5990 neg_pool=-0.2300 distinct_med=75
REPEAT yr=2026 grp=first n_med=62.0 n_share_pool=0.483 win_med=0.391(0.349-0.432) win_pool=0.389 net_med=-0.1373 net_pool=-0.1404 share_of_year_net_pool=0.759 net_per_leg_pool=-0.0023 pos_pool=0.1605 neg_pool=-0.3009 distinct_med=62
REPEAT yr=2026 grp=repeat n_med=66.0 n_share_pool=0.517 win_med=0.467(0.445-0.501) win_pool=0.472 net_med=-0.0448 net_pool=-0.0445 share_of_year_net_pool=0.241 net_per_leg_pool=-0.0007 pos_pool=0.2331 neg_pool=-0.2777 distinct_med=52
REPEAT yr=other_pool_per_year grp=first n_per_year=93.3 n_share=0.641 win_pool=0.486 net_per_year=0.0013 share_of_other_net=0.030 net_per_leg=0.0000
REPEAT yr=other_median_of_yearly_medians grp=first n_med=100.5 win_med=0.494 net_med=0.0360
REPEAT yr=other_pool_per_year grp=repeat n_per_year=52.3 n_share=0.359 win_pool=0.498 net_per_year=0.0427 share_of_other_net=0.970 net_per_leg=0.0008
REPEAT yr=other_median_of_yearly_medians grp=repeat n_med=58.5 win_med=0.517 net_med=0.0581
ORDINAL grp=ord1_first 2025 n_med=83.5 n_share_pool=0.453 win_pool=0.552 win_med=0.551 net_pool=0.1268 share_net=0.256 net_per_leg=0.0015 | other_pool win=0.486 net_per_year=0.0013 net_per_leg=0.0000
ORDINAL grp=ord2 2025 n_med=52.5 n_share_pool=0.285 win_pool=0.599 win_med=0.589 net_pool=0.2434 share_net=0.491 net_per_leg=0.0047 | other_pool win=0.494 net_per_year=0.0492 net_per_leg=0.0015
ORDINAL grp=ord3plus 2025 n_med=47.0 n_share_pool=0.262 win_pool=0.615 win_med=0.617 net_pool=0.1256 share_net=0.253 net_per_leg=0.0026 | other_pool win=0.505 net_per_year=-0.0065 net_per_leg=-0.0003
REPEAT_SAMEYR 2025 grp=first_in_year n_med=140.0 n_share_pool=0.765 win_pool=0.562 net_pool=0.3156 share_net=0.637 net_per_leg=0.0023
REPEAT_SAMEYR 2025 grp=repeat_same_year n_med=43.0 n_share_pool=0.235 win_pool=0.644 net_pool=0.1802 share_net=0.363 net_per_leg=0.0042
MONTHxREPEAT 2025 mo=01 first n_pool=5.8 win_pool=0.653 net_pool=0.0246 | repeat n_pool=3.2 win_pool=1.000 net_pool=0.0183 repeat_n_share=0.359
MONTHxREPEAT 2025 mo=02 first n_pool=5.5 win_pool=0.536 net_pool=0.0230 | repeat n_pool=8.4 win_pool=0.490 net_pool=0.0150 repeat_n_share=0.602
MONTHxREPEAT 2025 mo=03 first n_pool=6.0 win_pool=0.276 net_pool=-0.0193 | repeat n_pool=11.0 win_pool=0.448 net_pool=-0.0004 repeat_n_share=0.646
MONTHxREPEAT 2025 mo=04 first n_pool=6.3 win_pool=0.729 net_pool=0.0250 | repeat n_pool=9.3 win_pool=0.777 net_pool=0.0551 repeat_n_share=0.597
MONTHxREPEAT 2025 mo=05 first n_pool=8.8 win_pool=0.582 net_pool=0.0165 | repeat n_pool=5.4 win_pool=0.761 net_pool=0.0290 repeat_n_share=0.383
MONTHxREPEAT 2025 mo=06 first n_pool=7.6 win_pool=0.630 net_pool=0.0070 | repeat n_pool=7.9 win_pool=0.517 net_pool=0.0031 repeat_n_share=0.512
MONTHxREPEAT 2025 mo=07 first n_pool=9.4 win_pool=0.658 net_pool=0.0255 | repeat n_pool=8.8 win_pool=0.871 net_pool=0.0516 repeat_n_share=0.484
MONTHxREPEAT 2025 mo=08 first n_pool=5.8 win_pool=0.509 net_pool=0.0030 | repeat n_pool=10.6 win_pool=0.524 net_pool=0.0789 repeat_n_share=0.647
MONTHxREPEAT 2025 mo=09 first n_pool=9.0 win_pool=0.616 net_pool=0.0120 | repeat n_pool=8.9 win_pool=0.340 net_pool=-0.0147 repeat_n_share=0.497
MONTHxREPEAT 2025 mo=10 first n_pool=5.8 win_pool=0.520 net_pool=0.0179 | repeat n_pool=6.0 win_pool=0.656 net_pool=0.0532 repeat_n_share=0.510
MONTHxREPEAT 2025 mo=11 first n_pool=6.9 win_pool=0.173 net_pool=-0.0208 | repeat n_pool=9.1 win_pool=0.408 net_pool=-0.0109 repeat_n_share=0.567
MONTHxREPEAT 2025 mo=12 first n_pool=6.4 win_pool=0.654 net_pool=0.0124 | repeat n_pool=11.7 win_pool=0.794 net_pool=0.0908 repeat_n_share=0.647
TOP_REPEAT_STOCKS_2025 pooled_across_30_seeds (count is seed-legs, max 30+ if multiple entries/seed): sh603709:n=195,win=0.76,net_pool_per_seed=0.0334 sz002633:n=109,win=0.95,net_pool_per_seed=0.0310 sz002963:n=107,win=0.57,net_pool_per_seed=-0.0040 sz002942:n=84,win=0.36,net_pool_per_seed=-0.0096 sh600421:n=62,win=0.11,net_pool_per_seed=-0.0136 sh603499:n=56,win=0.25,net_pool_per_seed=-0.0013 sz002830:n=55,win=0.24,net_pool_per_seed=-0.0036 sh600319:n=53,win=1.00,net_pool_per_seed=0.0131 sz001202:n=52,win=0.31,net_pool_per_seed=0.0072 sz000428:n=50,win=0.60,net_pool_per_seed=0.0046
REPEAT_STOCK_BREADTH 2025 distinct_repeat_stocks_pooled=148 repeat_legs_pooled=3008 top10_repeat_leg_share=0.274
NOTE month shares use pooled per-seed net (exact additivity); medians across seeds need not sum to yearly median
NOTE other-years pooled divides by available years per month (Dec: 4, 2026 window ends 2026-11-30); 2026 partial year included in other
NOTE repeat share mechanically rises over time (history accumulates from 2021); 2021 first-heavy by construction
NOTE attribution only: month/repeat splits are ex-post accounting, not tradable signals; no threshold scanning
formal_pass=0 (2025 win-rate month/repeat source attribution only; frozen rule unchanged, 62 remains paper-only)
```
