# 4497 62候选供给结构逐年审计（候选日/爆发日/枯竭日占比与槽位占用率）

机制一句：若62供给衰减，逐年候选/日与候选日占比应下行、爆发/枯竭占比上行、8槽占用率与入槽腿密度下滑；若逐年大体稳定或仅随合格池规模/市场状态波动，供给未衰减，终值波动另有原因。本项只判定、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（候选日1182/入场日1430）、基线腿中位911/种子、30种子；新试0格（供给审计，无规则变体、不扫阈值） | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026为至11-30部分年（入场日218） | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；另上市≥120日、bad60=0、价≥3 | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘（跌停封死顺延），入场封涨停剔除可替补，8槽等权；供给按入场日t归年 | 基线62 0.25%/0.5%/1%=3.5975/2.7307/1.5725 | 62扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现，腿中位911） | 62 -0.2797（基线中位） | 终值2021-23 1.5217/2024-26 1.7811；供给候选日占比0.8281→0.8250、候选/入场日4.4993→4.2489、爆发占比0.0028→0.0569、枯竭占比0.1692→0.1181、占用率0.7781→0.8197、腿/百入场日62.45→65.01 | 年因子y2021~2026=1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；供给逐年见下表 | 基线62 1.819（302周，中位净值曲线含空仓周） | 对照=同日合格池elig[u]规模：候选/千合格两段1.7350→1.4821（ratio 0.8543），合格池均值2593.3→2866.8（ratio 1.1054）；无变体故无配对差值t | 不适用（同一样本供给结构审计，无真样本外，滚动样本外未核实） | 供给未见结构性衰减：候选日占比两段基本持平、占用率与腿密度后段反升，可用候选/日后段仅-5.6%，波动主要来自2021上半年面板预热、2024爆发日集中弃权与2026枯竭回升的状态波动；formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2007-1215/4497_topic && python3 run.py > output.txt`（已实跑exit=0，约12秒；只读本地18w-work面板） |

## 口径与时点（防前视）

- **划分**：入场日t∈[s,e-1]共1430日为分母，按t所在年归属。raw=mask[t-1]计数（信号日u=t-1收盘已知）；爆发日raw>20（冻结规则弃权、候选清零）；候选日=非爆发且过滤（traded[t]&elig[t]&~luS[t]）后候选>0；枯竭日=非爆发且过滤后候选=0（附raw=0子集，全窗口枯竭206日中raw0占204日，过滤致枯竭仅2日）。三类划分全部入场日，脚本assert校验。
- **占用率**：30种子8槽基线模拟逐日（入场后占用槽/8）逐年均值取种子中位；附空槽/日、实际填入/日、未填空槽/日与入槽腿/百入场日（种子中位）。占用率在入场日集合上统计。
- **对照**：同日合格池elig[u]均值与候选/千合格、raw/千合格逐年，区分供给衰减与合格池收缩；raw含爆发日被弃权候选，cand_total为弃权+过滤后实际可用供给。
- **趋势**：2021-2025完整年OLS斜率/年与相关（描述性，5点不作显著性断言）；2026部分年单列不入趋势。

## 逐年供给（output.txt SUPPLY行摘录）

| 年 | 入场日 | 候选日占比 | 爆发占比 | 枯竭占比 | 候选总数 | 候选/入场日 | 候选/候选日 | raw/入场日 | 合格池均值 | 候选/千合格 | 槽位占用率 | 腿/百入场日 | 最长无候选连段 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 243 | 0.6872 | 0.0000 | 0.3128 | 712 | 2.9300 | 4.2635 | 2.9835 | 2069.1 | 1.4161 | 0.6332 | 51.85 | 57 |
| 2022 | 242 | 0.8760 | 0.0041 | 0.1198 | 1393 | 5.7562 | 6.5708 | 5.9835 | 2828.8 | 2.0349 | 0.8691 | 69.42 | 5 |
| 2023 | 242 | 0.9215 | 0.0041 | 0.0744 | 1166 | 4.8182 | 5.2287 | 4.9504 | 2884.3 | 1.6705 | 0.8337 | 66.12 | 6 |
| 2024 | 242 | 0.7190 | 0.1488 | 0.1322 | 870 | 3.5950 | 5.0000 | 11.5041 | 2807.3 | 1.2806 | 0.7614 | 60.33 | 15 |
| 2025 | 243 | 0.9547 | 0.0082 | 0.0370 | 1275 | 5.2469 | 5.4957 | 5.5761 | 2899.0 | 1.8099 | 0.9313 | 75.51 | 4 |
| 2026（至11-30） | 218 | 0.7982 | 0.0092 | 0.1927 | 842 | 3.8624 | 4.8391 | 4.1881 | 2896.8 | 1.3333 | 0.7626 | 58.72 | 14 |
| 全窗口 | 1430 | 0.8266 | 0.0294 | 0.1441 | 6258 | 4.3762 | 5.2944 | 5.8902 | 2727.7 | 1.6043 | 0.7987 | 63.71 | — |

## 判定

- **不衰减（结构）**：候选日占比两段0.8281→0.8250（ratio 0.9963）基本持平；槽位占用率0.7781→0.8197、腿/百入场日62.45→65.01后段反升；2021-2025趋势候选日占比斜率+0.0378/年、占用率+0.0488/年、枯竭占比-0.0539/年，均非衰减方向（5点描述性）。
- **可用供给后段略薄**：候选/入场日4.4993→4.2489（ratio 0.9444），候选/千合格1.7350→1.4821（ratio 0.8543），而合格池后段更大（2593.3→2866.8），即单位合格池产出下降，但尚未传导为占用率/腿密度下降（8槽需求低于供给上限，未填空槽/日后段1.4424<前段1.7751）。
- **波动来源是状态而非趋势**：2021低供给为面板预热（上半年合格池均值1361.6、候选日占比0.5000、占用率0.4645；下半年2736.9/0.8640/0.7915，nhist≥120在面板2020-09-28起点后逐步满足）；2024爆发日36日占全窗口42日的绝大部分（占比0.1488、爆发日raw均值52.50），弃权把当年raw/日11.5041压成可用3.5950，2025/2026爆发占比已回落至0.0082/0.0092；2026枯竭占比0.1927、候选/日3.8624、占用率0.7626较2025回落，但仍在2021/2024历史区间内，单年回落不构成衰减判定，需后续纸面跟踪观察是否延续。
- **供给从未断流**：候选日间隔最大16个交易日、p90=1.0日，间隔>5日占比0.0110；最长无候选连段除2021预热期57日外，2024为15日、2026为14日。
- 冻结规则不变，formal_pass=0；本项不涉及过线候选报告。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (supply audit only, no rule variant, no threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 entry_days=1430 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29 cand_per_day_med=4.0
BASE62 term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REPLICA_OK 62 baseline=2.7307 legs_med=911
SUPPLY y2021 entry_days=243 cand_days=167(0.6872) burst_days=0(0.0000) dry_days=76(0.3128) raw0_days=76(0.3128) cand_total=712 cand_per_entryday=2.9300 cand_per_candday=4.2635 cand_med_candday=4.0 raw_total=725 raw_per_entryday=2.9835 raw_nonburst_per_entryday=2.9835 burst_raw_mean=nan elig_mean=2069.1 cand_per_1000elig=1.4161 raw_per_1000elig=1.4420 slot_occ_med=0.6332 free_slots_per_day_med=3.4527 fill_per_day_med=0.5185 unfilled_free_per_day_med=2.9342 legs_entered_med=126 legs_per_100entrydays=51.85
SUPPLY y2022 entry_days=242 cand_days=212(0.8760) burst_days=1(0.0041) dry_days=29(0.1198) raw0_days=28(0.1157) cand_total=1393 cand_per_entryday=5.7562 cand_per_candday=6.5708 cand_med_candday=5.0 raw_total=1448 raw_per_entryday=5.9835 raw_nonburst_per_entryday=5.8967 burst_raw_mean=21.00 elig_mean=2828.8 cand_per_1000elig=2.0349 raw_per_1000elig=2.1152 slot_occ_med=0.8691 free_slots_per_day_med=1.7417 fill_per_day_med=0.6942 unfilled_free_per_day_med=1.0475 legs_entered_med=168 legs_per_100entrydays=69.42
SUPPLY y2023 entry_days=242 cand_days=223(0.9215) burst_days=1(0.0041) dry_days=18(0.0744) raw0_days=17(0.0702) cand_total=1166 cand_per_entryday=4.8182 cand_per_candday=5.2287 cand_med_candday=4.0 raw_total=1198 raw_per_entryday=4.9504 raw_nonburst_per_entryday=4.8595 burst_raw_mean=22.00 elig_mean=2884.3 cand_per_1000elig=1.6705 raw_per_1000elig=1.7163 slot_occ_med=0.8337 free_slots_per_day_med=1.9917 fill_per_day_med=0.6612 unfilled_free_per_day_med=1.3306 legs_entered_med=160 legs_per_100entrydays=66.12
SUPPLY y2024 entry_days=242 cand_days=174(0.7190) burst_days=36(0.1488) dry_days=32(0.1322) raw0_days=32(0.1322) cand_total=870 cand_per_entryday=3.5950 cand_per_candday=5.0000 cand_med_candday=4.0 raw_total=2784 raw_per_entryday=11.5041 raw_nonburst_per_entryday=3.6942 burst_raw_mean=52.50 elig_mean=2807.3 cand_per_1000elig=1.2806 raw_per_1000elig=4.0979 slot_occ_med=0.7614 free_slots_per_day_med=2.5124 fill_per_day_med=0.6033 unfilled_free_per_day_med=1.9091 legs_entered_med=146 legs_per_100entrydays=60.33
SUPPLY y2025 entry_days=243 cand_days=232(0.9547) burst_days=2(0.0082) dry_days=9(0.0370) raw0_days=9(0.0370) cand_total=1275 cand_per_entryday=5.2469 cand_per_candday=5.4957 cand_med_candday=4.0 raw_total=1355 raw_per_entryday=5.5761 raw_nonburst_per_entryday=5.3827 burst_raw_mean=23.50 elig_mean=2899.0 cand_per_1000elig=1.8099 raw_per_1000elig=1.9235 slot_occ_med=0.9313 free_slots_per_day_med=1.3066 fill_per_day_med=0.7551 unfilled_free_per_day_med=0.5494 legs_entered_med=184 legs_per_100entrydays=75.51
SUPPLY y2026 entry_days=218 cand_days=174(0.7982) burst_days=2(0.0092) dry_days=42(0.1927) raw0_days=42(0.1927) cand_total=842 cand_per_entryday=3.8624 cand_per_candday=4.8391 cand_med_candday=4.0 raw_total=913 raw_per_entryday=4.1881 raw_nonburst_per_entryday=3.9358 burst_raw_mean=27.50 elig_mean=2896.8 cand_per_1000elig=1.3333 raw_per_1000elig=1.4457 slot_occ_med=0.7626 free_slots_per_day_med=2.5000 fill_per_day_med=0.6009 unfilled_free_per_day_med=1.8991 legs_entered_med=128 legs_per_100entrydays=58.72
SUPPLY y2021H1_warmup_check entry_days=118 cand_days=59(0.5000) burst_days=0(0.0000) dry_days=59(0.5000) raw0_days=59(0.5000) cand_total=337 cand_per_entryday=2.8559 cand_per_candday=5.7119 cand_med_candday=5.0 raw_total=339 raw_per_entryday=2.8729 raw_nonburst_per_entryday=2.8729 burst_raw_mean=nan elig_mean=1361.6 cand_per_1000elig=2.0975 raw_per_1000elig=2.1099 slot_occ_med=0.4645 free_slots_per_day_med=4.6907 fill_per_day_med=0.4068 unfilled_free_per_day_med=4.2839 legs_entered_med=48 legs_per_100entrydays=40.68
SUPPLY y2021H2_warmup_check entry_days=125 cand_days=108(0.8640) burst_days=0(0.0000) dry_days=17(0.1360) raw0_days=17(0.1360) cand_total=375 cand_per_entryday=3.0000 cand_per_candday=3.4722 cand_med_candday=3.0 raw_total=386 raw_per_entryday=3.0880 raw_nonburst_per_entryday=3.0880 burst_raw_mean=nan elig_mean=2736.9 cand_per_1000elig=1.0961 raw_per_1000elig=1.1283 slot_occ_med=0.7915 free_slots_per_day_med=2.2960 fill_per_day_med=0.6240 unfilled_free_per_day_med=1.6680 legs_entered_med=78 legs_per_100entrydays=62.40
SUPPLY seg1_2021_23 entry_days=727 cand_days=602(0.8281) burst_days=2(0.0028) dry_days=123(0.1692) raw0_days=121(0.1664) cand_total=3271 cand_per_entryday=4.4993 cand_per_candday=5.4336 cand_med_candday=4.0 raw_total=3371 raw_per_entryday=4.6369 raw_nonburst_per_entryday=4.5777 burst_raw_mean=21.50 elig_mean=2593.3 cand_per_1000elig=1.7350 raw_per_1000elig=1.7880 slot_occ_med=0.7781 free_slots_per_day_med=2.4003 fill_per_day_med=0.6245 unfilled_free_per_day_med=1.7751 legs_entered_med=454 legs_per_100entrydays=62.45
SUPPLY seg2_2024_26 entry_days=703 cand_days=580(0.8250) burst_days=40(0.0569) dry_days=83(0.1181) raw0_days=83(0.1181) cand_total=2987 cand_per_entryday=4.2489 cand_per_candday=5.1500 cand_med_candday=4.0 raw_total=5052 raw_per_entryday=7.1863 raw_nonburst_per_entryday=4.3528 burst_raw_mean=49.80 elig_mean=2866.8 cand_per_1000elig=1.4821 raw_per_1000elig=2.5068 slot_occ_med=0.8197 free_slots_per_day_med=2.0967 fill_per_day_med=0.6543 unfilled_free_per_day_med=1.4424 legs_entered_med=457 legs_per_100entrydays=65.01
SUPPLY full entry_days=1430 cand_days=1182(0.8266) burst_days=42(0.0294) dry_days=206(0.1441) raw0_days=204(0.1427) cand_total=6258 cand_per_entryday=4.3762 cand_per_candday=5.2944 cand_med_candday=4.0 raw_total=8423 raw_per_entryday=5.8902 raw_nonburst_per_entryday=4.4671 burst_raw_mean=48.45 elig_mean=2727.7 cand_per_1000elig=1.6043 raw_per_1000elig=2.1594 slot_occ_med=0.7987 free_slots_per_day_med=2.2497 fill_per_day_med=0.6392 unfilled_free_per_day_med=1.6105 legs_entered_med=911 legs_per_100entrydays=63.71
SEG_DIFF cand_share seg1=0.8281 seg2=0.8250 diff=-0.0030 ratio=0.9963
SEG_DIFF burst_share seg1=0.0028 seg2=0.0569 diff=+0.0541 ratio=20.6828
SEG_DIFF dry_share seg1=0.1692 seg2=0.1181 diff=-0.0511 ratio=0.6978
SEG_DIFF cand_per_day seg1=4.4993 seg2=4.2489 diff=-0.2504 ratio=0.9444
SEG_DIFF cand_per_1000elig seg1=1.7350 seg2=1.4821 diff=-0.2528 ratio=0.8543
SEG_DIFF occ seg1=0.7781 seg2=0.8197 diff=+0.0416 ratio=1.0534
SEG_DIFF elig seg1=2593.3109 seg2=2866.7568 diff=+273.4459 ratio=1.1054
SEG_DIFF legs100 seg1=62.4484 seg2=65.0071 diff=+2.5587 ratio=1.0410
TREND_2021_2025 cand_share slope_per_year=+0.0378 corr=+0.493 y2021=0.6872 y2025=0.9547 y2026partial=0.7982
TREND_2021_2025 burst_share slope_per_year=+0.0161 corr=+0.393 y2021=0.0000 y2025=0.0082 y2026partial=0.0092
TREND_2021_2025 dry_share slope_per_year=-0.0539 corr=-0.803 y2021=0.3128 y2025=0.0370 y2026partial=0.1927
TREND_2021_2025 cand_per_day slope_per_year=+0.2473 corr=+0.333 y2021=2.9300 y2025=5.2469 y2026partial=3.8624
TREND_2021_2025 cand_per_1000elig slope_per_year=+0.0033 corr=+0.017 y2021=1.4161 y2025=1.8099 y2026partial=1.3333
TREND_2021_2025 occ slope_per_year=+0.0488 corr=+0.676 y2021=0.6332 y2025=0.9313 y2026partial=0.7626
TREND_2021_2025 elig slope_per_year=+163.8364 corr=+0.733 y2021=2069.0658 y2025=2898.9712 y2026partial=2896.8349
GAP cand_day_gap_max=16 cand_day_gap_p90=1.0 share_gaps_gt5=0.0110 share_gaps_gt10=0.0025
NOCAND_STREAK y2021 max_consecutive_noncand_entrydays=57
NOCAND_STREAK y2022 max_consecutive_noncand_entrydays=5
NOCAND_STREAK y2023 max_consecutive_noncand_entrydays=6
NOCAND_STREAK y2024 max_consecutive_noncand_entrydays=15
NOCAND_STREAK y2025 max_consecutive_noncand_entrydays=4
NOCAND_STREAK y2026 max_consecutive_noncand_entrydays=14
NOTE 2026 is partial (entry days to 2026-11-29, window ends 2026-11-30); yearly rates are per entry day, counts not directly comparable
NOTE occupancy measured after entry each window day (incl. final day e in full-window sim; yearly/segment occupancy uses entry days only)
NOTE burst days discard raw candidates by frozen rule; raw_total includes burst-day raw counts, cand_total is post-abstention post-filter supply actually usable
formal_pass=0 (supply-structure audit only; frozen paper-only 62 unchanged)
```
