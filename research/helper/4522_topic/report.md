# 4522 548 偶独有7周逐一剔除审计（续 4517）：独有周同向是否靠单周

机制一句：4517 独有周残差两半同向为正（奇独有17周+1.028%/周、偶独有7周+0.684%/周），但偶独有仅7周，同向可能靠某一周撑起；本项逐一剔除（leave-one-out）偶独有7周、奇独有17周同法对照，每次重算月份匹配 residual_bench 与月份分层置换尾部——任一剔除翻号即靠单周，全正只说明符号不靠单周、量级与尾部仍看范围。本项只作观察、不改冻结规则、不扫阈值，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 全样本548事件153（69日）、暴露44周；奇独有17周、偶独有7周、重叠25周；LOO子集偶7个（各6周）、奇17个（各16周）；周302；新试0格（逐一剔除审计非策略格） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | pubDate后首交易日t开盘入场→(t+4)收盘（跌停顺延、开盘封涨停不入），单仓串行、事件间空仓；分半=事件股票代码末位奇/偶，各半独立重跑冻结引擎（30种子中位曲线、暴露周≥15/30种子），周按周末日归月 | 终值全样本=2.0577/1.9259/1.6865，奇半=1.7258/1.6201/1.4273，偶半=1.9987/1.9091/1.7412，基准同档=1.2898/1.2434/1.1554（毛1.3380） | 扣0.5%全样本1.9259 p10 1.7610 p90 2.4331；奇半1.6201 p10 1.4881 p90 1.7869；偶半1.9091 p10 1.6878 p90 2.0403 | 扣0.5%种子中位全样本-0.0914、奇半-0.0861、偶半-0.1343；基准-0.3120 | 终值奇半=1.3076/1.2240、偶半=1.6452/1.1462（全样本1.3065/1.4433、基准0.5%=1.1580/1.0738） | 年因子奇半=1.0842/1.1753/1.0262/1.0272/1.0037/1.1871，偶半=1.1092/1.4996/0.9891/1.0476/1.0788/1.0142（2021~2026，2026至11-30，扣0.5%） | LOO残差t（描述性）：偶6周子集0.70~3.52（3.52为剔负残差周后）、奇16周子集1.72~2.93；全组残差t奇独有2.08、偶独有1.21（4517） | 对照=4494规范PIT主板等权（毛1.3380/0.5%档1.2434 assert复现）；月份分层置换B=20000、种子4522每子集新起算：偶全组尾部24.19%、LOO尾部12.43%~35.99%（0/7<10%）；奇全组4.70%、LOO尾部1.92%~9.38%（6/17<5%、17/17<10%） | 不适用（同一样本冻结曲线逐一剔除审计，无真样本外；置换为安慰剂非样本外，滚动样本外未核实） | 独有周同向符号不靠单周：偶LOO残差7/7为正（+0.414~+1.176%/周）、奇17/17为正（+0.842~+1.298%/周），无单周翻号；但偶量级集中（最强周占残差和48.17%）且置换尾部从未低于12.43%，证据仍弱，只作观察不升级，formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2057/4522_topic && python3 run.py > output.txt` |

已实跑 exit=0，约30秒；只读本地 18w-work 面板+fin_bs。

## 口径与定义（防误读）

- **先复现 4517 才出新数**：脚本为 4517 run.py 原样复制后在末尾新增第9节（4517 末尾 NOTE/formal_pass 被本项新节取代）；assert 对账基准毛1.3380/0.5%档1.2434、548终值1.9259、HALF_OVERLAP exposed_both=25 odd_only=17 even_only=7、独有组 residual_bench 奇0.01028/偶0.00684，打印 `REPLICA_OK 4522 ...` 后才算 LOO。output.txt 前122行与 4517 output.txt 逐行一致。
- **LOO 定义**：对独有组逐周剔除一周，剩余周（偶6周/奇16周）重算 residual_bench=剩余周基准均值−剩余周月份匹配期望均值（期望=全部302周同月基准均值，同4517）；逐周残差=该周基准−该月全部周基准均值，removed_share=被剔周残差/全组残差和（可为负、可超份额合计，因有负残差周抵消）。
- **置换尾部**：月份分层置换 B=20000、种子4522（每个全组/LOO子集各以4522新起算，向量化无放回抽样，设计同4517 GROUP_PERM），按剩余周月份构成从全部302周同月池无放回抽样，尾部=抽样基准均值≥实际基准均值的比例；分层池含暴露周本身，尾部偏保守（沿4508/4517）。4517 尾部（种子4517）奇4.76%/偶24.20%，本项全组尾部（种子4522）奇4.70%/偶24.19%，差异仅种子；LOO 尾部只在本项内比较。

## 结果（全数字见 output.txt）

### 1. 偶独有7周逐一剔除（全组 residual_bench=+0.684%/周，置换尾部24.19%）

| 剔除周（周末日） | 被剔周残差%/周 | 占全组残差和 | LOO残差%/周（6周） | Δ残差pp | LOO残差t | LOO置换尾部 |
|---|---|---|---|---|---|---|
| 2022-08-26 | -2.267 | -47.35% | +1.176 | +0.492 | 3.52 | 12.43% |
| 2023-04-28 | +1.301 | 27.17% | +0.581 | -0.103 | 0.88 | 29.92% |
| 2024-04-30 | +2.307 | 48.17% | +0.414 | -0.270 | 0.70 | 35.99% |
| 2024-05-10 | +1.914 | 39.97% | +0.479 | -0.205 | 0.77 | 33.60% |
| 2025-04-30 | +0.184 | 3.84% | +0.767 | +0.083 | 1.16 | 23.81% |
| 2025-11-07 | +0.795 | 16.59% | +0.666 | -0.018 | 0.99 | 24.85% |
| 2026-08-14 | +0.556 | 11.60% | +0.705 | +0.021 | 1.05 | 25.69% |

- **符号不靠单周**：7/7 个 LOO 残差为正，范围+0.414~+1.176%/周、中位+0.666%/周；最伤剔除（2024-04-30，该周残差占全组残差和48.17%）后残差仍+0.414%/周（较全组-0.270pp，约-39%）。
- **量级集中、尾部始终弱**：最强两周（2024-04-30 48.17% + 2024-05-10 39.97%）份额合计88.14%（另有一周-47.35%抵消）；LOO 尾部12.43%~35.99%、中位25.69%，0/7 低于10%——连剔掉负残差周后尾部也只到12.43%。偶独有为正不是单周制造，但也从未接近可辨识水平。

### 2. 奇独有17周逐一剔除对照（全组 residual_bench=+1.028%/周，置换尾部4.70%）

| 剔除周（周末日） | 被剔周残差%/周 | 占全组残差和 | LOO残差%/周（16周） | Δ残差pp | LOO残差t | LOO置换尾部 |
|---|---|---|---|---|---|---|
| 2021-05-07 | -0.185 | -1.06% | +1.104 | +0.076 | 2.12 | 4.35% |
| 2021-05-14 | +1.927 | 11.03% | +0.972 | -0.056 | 1.86 | 6.52% |
| 2021-08-06 | +1.694 | 9.69% | +0.987 | -0.042 | 1.88 | 6.30% |
| 2021-08-13 | +2.854 | 16.33% | +0.914 | -0.114 | 1.78 | 7.76% |
| 2021-08-27 | +2.999 | 17.16% | +0.905 | -0.123 | 1.77 | 8.01% |
| 2021-09-10 | +2.929 | 16.76% | +0.909 | -0.119 | 1.78 | 6.97% |
| 2021-10-22 | +0.332 | 1.90% | +1.072 | +0.043 | 2.04 | 4.37% |
| 2022-09-09 | +1.267 | 7.25% | +1.013 | -0.015 | 1.92 | 5.07% |
| 2022-10-28 | -3.280 | -18.76% | +1.298 | +0.269 | 2.93 | 1.92% |
| 2023-07-28 | +1.660 | 9.50% | +0.989 | -0.039 | 1.88 | 6.12% |
| 2023-08-04 | +0.024 | 0.14% | +1.091 | +0.063 | 2.09 | 4.45% |
| 2023-09-08 | -0.544 | -3.11% | +1.127 | +0.098 | 2.18 | 3.53% |
| 2024-04-19 | -3.233 | -18.49% | +1.295 | +0.266 | 2.91 | 2.05% |
| 2024-08-02 | +2.172 | 12.43% | +0.957 | -0.072 | 1.83 | 6.86% |
| 2025-05-16 | +0.578 | 3.31% | +1.056 | +0.028 | 2.01 | 5.15% |
| 2026-08-07 | +4.014 | 22.96% | +0.842 | -0.187 | 1.72 | 9.38% |
| 2026-08-28 | +2.270 | 12.98% | +0.951 | -0.078 | 1.83 | 6.98% |

- **符号与量级都更稳**：17/17 个 LOO 残差为正，范围+0.842~+1.298%/周、中位+0.989%/周；最伤剔除（2026-08-07，占残差和22.96%）后仍+0.842%/周（-0.187pp，约-18%），单周最大份额22.96%远低于偶组48.17%。
- **尾部在5%上下摆动**：LOO 尾部1.92%~9.38%、中位6.12%，6/17 低于5%、17/17 低于10%；全组4.70%不是单周撑的，但「低于5%」这一档位本身靠具体周构成，不可当稳健显著。

## 读法与判定

1. **同向符号不靠单周（两组皆然），但这不等于证据变强。** 偶7/7、奇17/17 个 LOO 残差为正，排除了「独有周同向由某一周单独制造」；可偶组量级集中于两周（份额合计88.14%、有负周抵消）、尾部LOO后12.43%~35.99%从未低于10%，奇组尾部亦在5%上下摆动（6/17<5%）。4517 的判定不变：偶独有不可靠、不能当独立复现。
2. **对548的含义不变**：残差为主的结构在独有周上描述性保持且非单周假象，但残差是择时还是簇集运气仍不可分（4508/4513/4517原判定），纸面期无日历理由预期复现。冻结规则不变，不得据此加日历/择时/代码末位过滤（须另计试验并过五线+分半门槛）。
3. formal_pass=0，只作观察不升级；548 paper-only 冻结规则不变，正式主线仍0。

## 未核实与边界

- 样本小：偶独有仅7周（LOO子集6周）、奇独有17周，LOO 残差/尾部本身不可靠；LOO 只查单周影响，未查两周/簇集（如同年同月）共同影响，簇集运气未排除。
- 中位曲线非可交易路径；残差 t 未做自相关/簇集修正，显著性未核实；置换分层池含暴露周本身，尾部偏保守（沿4508）。
- 两半仍共用同一基准序列，独有组之间也非完全独立（同一市场周收益序列的不同子集）；本项未换分半方式、未扫阈值。
- 周月份按周末日归类、持有窗跨月，月份匹配是近似日历控制；封涨/跌停日线近似、真封单/滑点未核实；面板日收益连乘、精确复权/分红未核实；财报快照重述回写泄露未核实（沿用既有边界）。滚动样本外未核实。
- 本项为审计、无新策略格（trials_new=0）。

## 全结果（output.txt 原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (calendar/timing audit on frozen 548, no new rule search)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST incl_delisted_in_panel
BENCH_FUNNEL elig_stockdays=4093668 per_day_mean=2860.7 min=2571 max=2996
BENCH_TURNOVER total_oneway=14.6553 months=71 method=monthly_oneway_4473
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
EVENTS548 total=153 days=69
WEEKS n_nav=303 n_ret=302 first_end=2021-01-08 last_end=2026-11-30 per_year=y2021:51 y2022:50 y2023:50 y2024:51 y2025:53 y2026:47
CAND548 cost=0.0025 term=2.0577 p10=1.8827 p90=2.5999 dd_med=-0.0867 seg1=1.3530 seg2=1.4907 legs_med=29 y2021=1.1991 y2022=1.0647 y2023=1.0246 y2024=1.1326 y2025=1.1173 y2026=1.1820
CAND548 cost=0.0050 term=1.9259 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1=1.3065 seg2=1.4433 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline=1.9259
CAND548 cost=0.0100 term=1.6865 p10=1.5400 p90=2.1300 dd_med=-0.1126 seg1=1.2180 seg2=1.3526 legs_med=29 y2021=1.1493 y2022=1.0429 y2023=0.9832 y2024=1.0930 y2025=1.0942 y2026=1.1348
EXPO548 exposed=44 idle=258 of 302 per_seed_med=44
REG548 EXPOSED_ONLY n=44 alpha_wk=0.00789 t_alpha=1.33 beta=0.8170 t_beta=3.79 corr=0.5051 R2=0.2551 ymean_wk=0.01490 xmean_wk=0.00858
DECOMP548 EXPOSED_ONLY ymean_wk=0.01490 alpha_wk=0.00789 beta_xmean_wk=0.00701 mkt_share_of_ymean=0.4704 bench_mean_exposed_wk=0.00858 bench_mean_idle_wk=-0.00055
REPLICA_OK 4504 exposed beta=0.8170 mkt_share=0.4704
DIST bench_exposed n=44 mean=0.00858 median=0.00867 p10=-0.03182 p25=-0.00689 p75=0.02748 p90=0.03560 frac_pos=0.6818 vol=0.0265 mean_t=2.15 sum=0.3773
DIST bench_idle n=258 mean=-0.00055 median=0.00195 p10=-0.03430 p25=-0.01433 p75=0.01659 p90=0.03031 frac_pos=0.5349 vol=0.0290 mean_t=-0.31 sum=-0.1425
DIST bench_all n=302 mean=0.00078 median=0.00246 p10=-0.03430 p25=-0.01389 p75=0.01752 p90=0.03141 frac_pos=0.5563 vol=0.0288 mean_t=0.47 sum=0.2349
DIST y_exposed n=44 mean=0.01490 median=0.00972 p10=-0.03241 p25=-0.00511 p75=0.02902 p90=0.05484 frac_pos=0.6818 vol=0.0428 mean_t=2.31 sum=0.6554
DIST bench_exposed_minus_idle mean_diff=0.00913 welch_t=2.08 (descriptive)
EVENTCAL Q1_stat3 n_events=23 share=0.1503 entry_days=13 pub_months={4: 23} entry_months={4: 9, 5: 14} entry_years={2021: 1, 2022: 2, 2023: 6, 2024: 4, 2025: 5, 2026: 5}
EVENTCAL H1_stat6 n_events=50 share=0.3268 entry_days=32 pub_months={7: 2, 8: 48} entry_months={7: 2, 8: 38, 9: 10} entry_years={2021: 6, 2022: 3, 2023: 19, 2024: 14, 2025: 4, 2026: 4}
EVENTCAL Q3_stat9 n_events=80 share=0.5229 entry_days=24 pub_months={10: 80} entry_months={10: 55, 11: 25} entry_years={2021: 7, 2022: 21, 2023: 21, 2025: 6, 2026: 25}
EVENTCAL all n=153 entry_months={4: 9, 5: 14, 7: 2, 8: 38, 9: 10, 10: 55, 11: 25}
WEEKCAL month=01 exposed_n=0 exposed_bench_mean=nan exposed_bench_median=nan exposed_y_mean=nan all_n=23 all_bench_mean=-0.00582 all_bench_median=-0.00571 idle_n=23 idle_bench_mean=-0.00582
WEEKCAL month=02 exposed_n=0 exposed_bench_mean=nan exposed_bench_median=nan exposed_y_mean=nan all_n=21 all_bench_mean=0.00731 all_bench_median=0.01368 idle_n=21 idle_bench_mean=0.00731
WEEKCAL month=03 exposed_n=0 exposed_bench_mean=nan exposed_bench_median=nan exposed_y_mean=nan all_n=26 all_bench_mean=-0.00183 all_bench_median=0.00219 idle_n=26 idle_bench_mean=-0.00183
WEEKCAL month=04 exposed_n=6 exposed_bench_mean=0.00255 exposed_bench_median=0.00791 exposed_y_mean=0.04301 all_n=29 all_bench_mean=-0.00595 all_bench_median=0.00045 idle_n=23 idle_bench_mean=-0.00817
WEEKCAL month=05 exposed_n=9 exposed_bench_mean=0.01784 exposed_bench_median=0.02350 exposed_y_mean=0.01083 all_n=24 all_bench_mean=0.00436 all_bench_median=0.00311 idle_n=15 idle_bench_mean=-0.00373
WEEKCAL month=06 exposed_n=0 exposed_bench_mean=nan exposed_bench_median=nan exposed_y_mean=nan all_n=25 all_bench_mean=-0.00151 all_bench_median=0.00143 idle_n=25 idle_bench_mean=-0.00151
WEEKCAL month=07 exposed_n=1 exposed_bench_mean=0.01682 exposed_bench_median=0.01682 exposed_y_mean=-0.00331 all_n=27 all_bench_mean=0.00022 all_bench_median=0.00572 idle_n=26 idle_bench_mean=-0.00042
WEEKCAL month=08 exposed_n=13 exposed_bench_mean=0.00985 exposed_bench_median=0.02116 exposed_y_mean=0.02098 all_n=26 all_bench_mean=0.00423 all_bench_median=0.00545 idle_n=13 idle_bench_mean=-0.00139
WEEKCAL month=09 exposed_n=5 exposed_bench_mean=0.00200 exposed_bench_median=-0.00798 exposed_y_mean=0.00587 all_n=30 all_bench_mean=0.00275 all_bench_median=-0.00303 idle_n=25 idle_bench_mean=0.00290
WEEKCAL month=10 exposed_n=6 exposed_bench_mean=-0.01284 exposed_bench_median=-0.00958 exposed_y_mean=-0.01803 all_n=21 all_bench_mean=-0.00484 all_bench_median=-0.00152 idle_n=15 idle_bench_mean=-0.00164
WEEKCAL month=11 exposed_n=4 exposed_bench_mean=0.03092 exposed_bench_median=0.02441 exposed_y_mean=0.02732 all_n=26 all_bench_mean=0.00959 all_bench_median=0.01339 idle_n=22 idle_bench_mean=0.00571
WEEKCAL month=12 exposed_n=0 exposed_bench_mean=nan exposed_bench_median=nan exposed_y_mean=nan all_n=24 all_bench_mean=0.00094 all_bench_median=0.00543 idle_n=24 idle_bench_mean=0.00094
CONTRIB month=04 exposed_n=6 bench_sum=0.0153 share_of_exposed_bench_sum=0.0406 y_sum=0.2581
CONTRIB month=05 exposed_n=9 bench_sum=0.1605 share_of_exposed_bench_sum=0.4254 y_sum=0.0975
CONTRIB month=07 exposed_n=1 bench_sum=0.0168 share_of_exposed_bench_sum=0.0446 y_sum=-0.0033
CONTRIB month=08 exposed_n=13 bench_sum=0.1280 share_of_exposed_bench_sum=0.3393 y_sum=0.2727
CONTRIB month=09 exposed_n=5 bench_sum=0.0100 share_of_exposed_bench_sum=0.0265 y_sum=0.0293
CONTRIB month=10 exposed_n=6 bench_sum=-0.0770 share_of_exposed_bench_sum=-0.2042 y_sum=-0.1082
CONTRIB month=11 exposed_n=4 bench_sum=0.1237 share_of_exposed_bench_sum=0.3278 y_sum=0.1093
WEEKTYPE Q1_only exposed_n=15 bench_mean=0.01172 bench_median=0.00877 y_mean=0.02371 all_weeks_with_type_n=17 all_bench_mean=0.00966
WEEKTYPE H1_only exposed_n=19 bench_mean=0.00815 bench_median=0.01351 y_mean=0.01572 all_weeks_with_type_n=23 all_bench_mean=0.00856
WEEKTYPE Q3_only exposed_n=10 bench_mean=0.00467 bench_median=0.00760 y_mean=0.00011 all_weeks_with_type_n=13 all_bench_mean=0.00709
WEEKTYPE mixed exposed_n=0 bench_mean=nan bench_median=nan y_mean=nan all_weeks_with_type_n=0 all_bench_mean=nan
WEEKTYPE none exposed_n=0 bench_mean=nan bench_median=nan y_mean=nan all_weeks_with_type_n=249 all_bench_mean=-0.00088
EVENTHOLD Q1_stat3 n=23 bench_hold_log_mean=0.02412 median=0.02601 frac_pos=0.7826 stock_r_mean=0.05676 stock_r_median=0.03095 (events overlap/cluster, descriptive)
EVENTHOLD H1_stat6 n=50 bench_hold_log_mean=0.01406 median=0.01755 frac_pos=0.8000 stock_r_mean=0.01880 stock_r_median=0.00544 (events overlap/cluster, descriptive)
EVENTHOLD Q3_stat9 n=80 bench_hold_log_mean=0.02350 median=0.02340 frac_pos=0.8375 stock_r_mean=0.03821 stock_r_median=0.02352 (events overlap/cluster, descriptive)
EVENTHOLD all n=153 bench_hold_log_mean=0.02051 median=0.02340 frac_pos=0.8170 stock_r_mean=0.03466 stock_r_median=0.01750 (events overlap/cluster, descriptive)
MONTHMATCH exposed_month_counts={4: 6, 5: 9, 7: 1, 8: 13, 9: 5, 10: 6, 11: 4}
MONTHMATCH bench_mean_exposed_actual=0.00858 month_matched_expected=0.00186 residual=0.00672 bench_mean_all=0.00078 bench_mean_idle=-0.00055
MONTHMATCH decomp ymean=0.01490 alpha=0.00789 beta=0.8170 mkt_actual=0.00701 share_actual=0.4704 mkt_monthmatched=0.00152 share_monthmatched=0.1019 mkt_residual=0.00549 share_residual=0.3684
YEARMATCH exposed_year_counts={2021: 9, 2022: 6, 2023: 9, 2024: 8, 2025: 5, 2026: 7} year_matched_expected=0.00073 residual=0.00785
YMPEER exposed_yearmonths=31 ['2021-05', '2021-08', '2021-09', '2021-10', '2021-11', '2022-05', '2022-08', '2022-09', '2022-10', '2022-11', '2023-04', '2023-05', '2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2024-04', '2024-05', '2024-08', '2024-09', '2025-04', '2025-05', '2025-08', '2025-09', '2025-10', '2026-04', '2026-05', '2026-08', '2026-10', '2026-11']
YMPEER n_paired=44 n_no_peer=0 exposed_mean_paired=0.00858 peer_mean_avg=-0.00294 diff_mean=0.01152 diff_median=0.01683 frac_diff_pos=0.6591 paired_t=2.38 (descriptive, shared peers)
SHIFT -52wk n=35 bench_mean=-0.00063 bench_median=0.00199 frac_pos=0.5143
SHIFT -26wk n=42 bench_mean=0.00593 bench_median=0.00307 frac_pos=0.6429
SHIFT -8wk n=44 bench_mean=0.00167 bench_median=0.00084 frac_pos=0.5227
SHIFT -4wk n=44 bench_mean=-0.00402 bench_median=-0.00230 frac_pos=0.5000
SHIFT -2wk n=44 bench_mean=-0.00557 bench_median=-0.00684 frac_pos=0.4318
SHIFT -1wk n=44 bench_mean=-0.00440 bench_median=-0.00544 frac_pos=0.4318
SHIFT +1wk n=44 bench_mean=0.01015 bench_median=0.00996 frac_pos=0.6591
SHIFT +2wk n=44 bench_mean=-0.00084 bench_median=0.00000 frac_pos=0.5000
SHIFT +4wk n=44 bench_mean=0.00598 bench_median=0.00230 frac_pos=0.5909
SHIFT +8wk n=42 bench_mean=0.00594 bench_median=0.00421 frac_pos=0.6190
SHIFT +26wk n=39 bench_mean=0.00464 bench_median=0.00856 frac_pos=0.6923
SHIFT +52wk n=37 bench_mean=0.00888 bench_median=0.00644 frac_pos=0.5676
PERM unconstrained_44of302 B=20000 mean=0.00076 p50=0.00083 p90=0.00588 p95=0.00733 p99=0.00988 frac_ge_actual=0.0246 actual=0.00858
PERM month_stratified B=20000 mean=0.00188 p50=0.00189 p90=0.00638 p95=0.00768 p99=0.00995 frac_ge_actual=0.0288 actual=0.00858
PERM year_stratified B=20000 mean=0.00074 p50=0.00078 p90=0.00588 p95=0.00731 p99=0.00999 frac_ge_actual=0.0244 actual=0.00858
PERM yearmonth_stratified B=20000 mean=0.00349 p50=0.00346 p90=0.00758 p95=0.00870 p99=0.01079 frac_ge_actual=0.0542 actual=0.00858
SEASON AprAugOct months=(4, 8, 10) n_weeks=76 bench_mean=-0.00216 bench_median=0.00199 frac_pos=0.5132 exposed_n=25 exposed_share_of_44=0.5682 exposed_bench_mean=0.00265 idle_bench_mean=-0.00452
SEASON AprJulAugOct months=(4, 7, 8, 10) n_weeks=103 bench_mean=-0.00154 bench_median=0.00352 frac_pos=0.5340 exposed_n=26 exposed_share_of_44=0.5909 exposed_bench_mean=0.00320 idle_bench_mean=-0.00314
SEASON other_months months=(1, 2, 3, 5, 6, 7, 9, 11, 12) n_weeks=226 bench_mean=0.00177 bench_median=0.00246 frac_pos=0.5708 exposed_n=19 exposed_share_of_44=0.4318 exposed_bench_mean=0.01637 idle_bench_mean=0.00043
REPLICA_OK 4508 mechanical_pp=10.19 residual_pp=36.84 (perm tail month_stratified printed above, target 0.0288)
HALF odd parity=1 events=90 entry_days=52 codes=88
HALF548 odd cost=0.0025 term=1.7258 p10=1.5854 p90=1.9028 dd_med=-0.0794 seg1=1.3545 seg2=1.2586 legs_med=27 y2021=1.0997 y2022=1.1832 y2023=1.0410 y2024=1.0371 y2025=1.0109 y2026=1.2004
HALF548 odd cost=0.0050 term=1.6201 p10=1.4881 p90=1.7869 dd_med=-0.0861 seg1=1.3076 seg2=1.2240 legs_med=27 y2021=1.0842 y2022=1.1753 y2023=1.0262 y2024=1.0272 y2025=1.0037 y2026=1.1871
HALF548 odd cost=0.0100 term=1.4273 p10=1.3104 p90=1.5751 dd_med=-0.1033 seg1=1.2183 seg2=1.1574 legs_med=27 y2021=1.0538 y2022=1.1596 y2023=0.9971 y2024=1.0076 y2025=0.9895 y2026=1.1609
HALF_EXPO odd exposed=42 idle=260 of 302 per_seed_med=42 month_counts={4: 3, 5: 9, 7: 1, 8: 11, 9: 8, 10: 6, 11: 4} year_counts={2021: 10, 2022: 6, 2023: 9, 2024: 6, 2025: 5, 2026: 6}
HALF_REG odd n=42 alpha_wk=0.00395 t_alpha=0.87 beta=0.7966 t_beta=4.92 corr=0.6141 R2=0.3772 ymean_wk=0.01149 xmean_wk=0.00946 bench_idle_mean=-0.00062
HALF_DECOMP odd bench_exposed_mean=0.00946 month_matched_expected=0.00237 residual_bench=0.00709 mkt_actual=0.00754 share_actual=0.6560 mkt_mechanical=0.00189 share_mechanical=0.1641 mkt_residual=0.00565 share_residual=0.4919
HALF_PERM odd month_stratified B=20000 seed=4513 mean=0.00236 p50=0.00237 p90=0.00712 p95=0.00849 p99=0.01105 frac_ge_actual=0.0287 actual=0.00946
HALF even parity=0 events=63 entry_days=38 codes=63
HALF548 even cost=0.0025 term=1.9987 p10=1.7672 p90=2.1342 dd_med=-0.1222 seg1=1.6828 seg2=1.1728 legs_med=20 y2021=1.1144 y2022=1.5091 y2023=1.0007 y2024=1.0547 y2025=1.0861 y2026=1.0238
HALF548 even cost=0.0050 term=1.9091 p10=1.6878 p90=2.0403 dd_med=-0.1343 seg1=1.6452 seg2=1.1462 legs_med=20 y2021=1.1092 y2022=1.4996 y2023=0.9891 y2024=1.0476 y2025=1.0788 y2026=1.0142
HALF548 even cost=0.0100 term=1.7412 p10=1.5391 p90=1.8640 dd_med=-0.1582 seg1=1.5722 seg2=1.0945 legs_med=20 y2021=1.0987 y2022=1.4806 y2023=0.9664 y2024=1.0335 y2025=1.0643 y2026=0.9951
HALF_EXPO even exposed=32 idle=270 of 302 per_seed_med=32 month_counts={4: 5, 5: 7, 8: 6, 9: 5, 10: 4, 11: 5} year_counts={2021: 3, 2022: 5, 2023: 7, 2024: 6, 2025: 6, 2026: 5}
HALF_REG even n=32 alpha_wk=0.01082 t_alpha=1.04 beta=1.2546 t_beta=3.30 corr=0.5161 R2=0.2663 ymean_wk=0.02021 xmean_wk=0.00748 bench_idle_mean=-0.00002
HALF_DECOMP even bench_exposed_mean=0.00748 month_matched_expected=0.00214 residual_bench=0.00534 mkt_actual=0.00939 share_actual=0.4646 mkt_mechanical=0.00268 share_mechanical=0.1328 mkt_residual=0.00671 share_residual=0.3319
HALF_PERM even month_stratified B=20000 seed=4513 mean=0.00214 p50=0.00211 p90=0.00800 p95=0.00970 p99=0.01285 frac_ge_actual=0.1192 actual=0.00748
HALF_OVERLAP exposed_both=25 odd_only=17 even_only=7 full_exposed=44
HALF_VERDICT residual_bench odd=0.00709 even=0.00534 same_direction=1 residual_mkt odd=0.00565 even=0.00671 same_direction_mkt=1 share_residual odd=0.4919 even=0.3319 perm_tail odd=0.0287 even=0.1192 formal_pass=0
REPLICA_OK 4517 baseline548=1.9259 HALF_OVERLAP exposed_both=25 odd_only=17 even_only=7 residual_bench odd=0.00709 even=0.00534
GROUP odd_only half=odd n=17 month_counts={4: 1, 5: 3, 7: 1, 8: 7, 9: 3, 10: 2} year_counts={2021: 7, 2022: 2, 2023: 3, 2024: 2, 2025: 1, 2026: 2}
GROUP_BENCH odd_only half=odd bench_mean=0.01237 bench_median=0.01682 bench_frac_pos=0.7647 month_matched_expected=0.00209 expected_median=0.00423 residual_bench=0.01028 residual_median=0.01660 residual_frac_pos=0.7647 residual_t_descriptive=2.08
GROUP_MKT odd_only half=odd beta=0.7966 ymean_group=0.01952 ymedian_group=0.01002 residual_mkt=0.00819 share_of_group_ymean=0.4197 share_of_half_exposed_ymean=0.7130 half_exposed_ymean=0.01149 mech_mkt=0.00166 share_mech_of_group_ymean=0.0853
GROUP_WEEKS odd_only week_ends=['2021-05-07', '2021-05-14', '2021-08-06', '2021-08-13', '2021-08-27', '2021-09-10', '2021-10-22', '2022-09-09', '2022-10-28', '2023-07-28', '2023-08-04', '2023-09-08', '2024-04-19', '2024-08-02', '2025-05-16', '2026-08-07', '2026-08-28']
GROUP even_only half=even n=7 month_counts={4: 3, 5: 1, 8: 2, 11: 1} year_counts={2022: 1, 2023: 1, 2024: 2, 2025: 2, 2026: 1}
GROUP_BENCH even_only half=even bench_mean=0.00749 bench_median=0.00978 bench_frac_pos=0.7143 month_matched_expected=0.00065 expected_median=0.00423 residual_bench=0.00684 residual_median=0.00795 residual_frac_pos=0.8571 residual_t_descriptive=1.21
GROUP_MKT even_only half=even beta=1.2546 ymean_group=0.02562 ymedian_group=0.00767 residual_mkt=0.00858 share_of_group_ymean=0.3350 share_of_half_exposed_ymean=0.4247 half_exposed_ymean=0.02021 mech_mkt=0.00081 share_mech_of_group_ymean=0.0318
GROUP_WEEKS even_only week_ends=['2022-08-26', '2023-04-28', '2024-04-30', '2024-05-10', '2025-04-30', '2025-11-07', '2026-08-14']
GROUP overlap half=odd n=25 month_counts={4: 2, 5: 6, 8: 4, 9: 5, 10: 4, 11: 4} year_counts={2021: 3, 2022: 4, 2023: 6, 2024: 4, 2025: 4, 2026: 4}
GROUP_BENCH overlap half=odd bench_mean=0.00748 bench_median=0.00804 bench_frac_pos=0.6400 month_matched_expected=0.00256 expected_median=0.00423 residual_bench=0.00493 residual_median=0.00059 residual_frac_pos=0.5200 residual_t_descriptive=0.87
GROUP_MKT overlap half=odd beta=0.7966 ymean_group=0.00603 ymedian_group=0.00795 residual_mkt=0.00392 share_of_group_ymean=0.6509 share_of_half_exposed_ymean=0.3416 half_exposed_ymean=0.01149 mech_mkt=0.00204 share_mech_of_group_ymean=0.3377
GROUP_WEEKS overlap week_ends=['2021-09-03', '2021-10-29', '2021-11-05', '2022-05-06', '2022-05-13', '2022-09-02', '2022-11-04', '2023-05-05', '2023-05-12', '2023-08-25', '2023-09-01', '2023-10-27', '2023-11-03', '2024-04-26', '2024-08-23', '2024-08-30', '2024-09-06', '2025-05-09', '2025-08-29', '2025-09-05', '2025-10-31', '2026-04-30', '2026-05-08', '2026-10-30', '2026-11-06']
GROUP overlap half=even n=25 month_counts={4: 2, 5: 6, 8: 4, 9: 5, 10: 4, 11: 4} year_counts={2021: 3, 2022: 4, 2023: 6, 2024: 4, 2025: 4, 2026: 4}
GROUP_BENCH overlap half=even bench_mean=0.00748 bench_median=0.00804 bench_frac_pos=0.6400 month_matched_expected=0.00256 expected_median=0.00423 residual_bench=0.00493 residual_median=0.00059 residual_frac_pos=0.5200 residual_t_descriptive=0.87
GROUP_MKT overlap half=even beta=1.2546 ymean_group=0.01869 ymedian_group=-0.00421 residual_mkt=0.00618 share_of_group_ymean=0.3306 share_of_half_exposed_ymean=0.3058 half_exposed_ymean=0.02021 mech_mkt=0.00321 share_mech_of_group_ymean=0.1716
GROUP_WEEKS overlap week_ends=['2021-09-03', '2021-10-29', '2021-11-05', '2022-05-06', '2022-05-13', '2022-09-02', '2022-11-04', '2023-05-05', '2023-05-12', '2023-08-25', '2023-09-01', '2023-10-27', '2023-11-03', '2024-04-26', '2024-08-23', '2024-08-30', '2024-09-06', '2025-05-09', '2025-08-29', '2025-09-05', '2025-10-31', '2026-04-30', '2026-05-08', '2026-10-30', '2026-11-06']
GROUP_DECOMP odd half_residual_bench=0.00709 recon=0.00709 exclusive_resid_sum=0.17480 overlap_resid_sum=0.12315 exclusive_share_of_half_resid_sum=0.5867 overlap_share_of_half_resid_sum=0.4133
GROUP_DECOMP even half_residual_bench=0.00534 recon=0.00534 exclusive_resid_sum=0.04789 overlap_resid_sum=0.12315 exclusive_share_of_half_resid_sum=0.2800 overlap_share_of_half_resid_sum=0.7200
GROUP_PERM odd_only month_stratified B=20000 seed=4517 mean=0.00209 p50=0.00193 p90=0.00980 p95=0.01221 p99=0.01645 frac_ge_actual=0.0476 actual=0.01237
GROUP_PERM even_only month_stratified B=20000 seed=4517 mean=0.00068 p50=0.00109 p90=0.01256 p95=0.01579 p99=0.02124 frac_ge_actual=0.2420 actual=0.00749
GROUP_VERDICT residual_bench odd_only=0.01028 even_only=0.00684 overlap=0.00493 exclusive_same_direction=1 residual_mkt odd_only=0.00819 even_only=0.00858 overlap_odd_beta=0.00392 overlap_even_beta=0.00618 formal_pass=0
REPLICA_OK 4522 odd_only_residual_bench=0.01028 even_only_residual_bench=0.00684 (4517 GROUP_PERM tails odd_only=0.0476 even_only=0.2420 seed=4517 printed above)
LOO_BASE even_only n=7 bench_mean=0.00749 month_matched_expected=0.00065 residual_bench=0.00684 perm_tail_seed4522=0.2419 perm_mean=0.00063 perm_p95=0.01564 B=20000
LOO even_only drop_week=2022-08-26 drop_month=08 removed_bench=-0.01845 removed_expected=0.00423 removed_resid=-0.02267 removed_share_of_group_resid_sum=-0.4735 n_loo=6 bench_mean_loo=0.01181 expected_loo=0.00005 residual_bench_loo=0.01176 delta_resid=0.00492 resid_median_loo=0.01048 resid_frac_pos_loo=1.0000 resid_t_loo=3.52 perm_tail_loo=0.1243 perm_mean_loo=0.00004 perm_p95_loo=0.01629 B=20000 seed=4522
LOO even_only drop_week=2023-04-28 drop_month=04 removed_bench=0.00706 removed_expected=-0.00595 removed_resid=0.01301 removed_share_of_group_resid_sum=0.2717 n_loo=6 bench_mean_loo=0.00756 expected_loo=0.00175 residual_bench_loo=0.00581 delta_resid=-0.00103 resid_median_loo=0.00675 resid_frac_pos_loo=0.8333 resid_t_loo=0.88 perm_tail_loo=0.2992 perm_mean_loo=0.00172 perm_p95_loo=0.01791 B=20000 seed=4522
LOO even_only drop_week=2024-04-30 drop_month=04 removed_bench=0.01712 removed_expected=-0.00595 removed_resid=0.02307 removed_share_of_group_resid_sum=0.4817 n_loo=6 bench_mean_loo=0.00589 expected_loo=0.00175 residual_bench_loo=0.00414 delta_resid=-0.00270 resid_median_loo=0.00675 resid_frac_pos_loo=0.8333 resid_t_loo=0.70 perm_tail_loo=0.3599 perm_mean_loo=0.00172 perm_p95_loo=0.01791 B=20000 seed=4522
LOO even_only drop_week=2024-05-10 drop_month=05 removed_bench=0.02350 removed_expected=0.00436 removed_resid=0.01914 removed_share_of_group_resid_sum=0.3997 n_loo=6 bench_mean_loo=0.00482 expected_loo=0.00003 residual_bench_loo=0.00479 delta_resid=-0.00205 resid_median_loo=0.00675 resid_frac_pos_loo=0.8333 resid_t_loo=0.77 perm_tail_loo=0.3360 perm_mean_loo=-0.00000 perm_p95_loo=0.01641 B=20000 seed=4522
LOO even_only drop_week=2025-04-30 drop_month=04 removed_bench=-0.00411 removed_expected=-0.00595 removed_resid=0.00184 removed_share_of_group_resid_sum=0.0384 n_loo=6 bench_mean_loo=0.00942 expected_loo=0.00175 residual_bench_loo=0.00767 delta_resid=0.00083 resid_median_loo=0.01048 resid_frac_pos_loo=0.8333 resid_t_loo=1.16 perm_tail_loo=0.2381 perm_mean_loo=0.00172 perm_p95_loo=0.01791 B=20000 seed=4522
LOO even_only drop_week=2025-11-07 drop_month=11 removed_bench=0.01753 removed_expected=0.00959 removed_resid=0.00795 removed_share_of_group_resid_sum=0.1659 n_loo=6 bench_mean_loo=0.00582 expected_loo=-0.00084 residual_bench_loo=0.00666 delta_resid=-0.00018 resid_median_loo=0.00928 resid_frac_pos_loo=0.8333 resid_t_loo=0.99 perm_tail_loo=0.2485 perm_mean_loo=-0.00081 perm_p95_loo=0.01458 B=20000 seed=4522
LOO even_only drop_week=2026-08-14 drop_month=08 removed_bench=0.00978 removed_expected=0.00423 removed_resid=0.00556 removed_share_of_group_resid_sum=0.1160 n_loo=6 bench_mean_loo=0.00711 expected_loo=0.00005 residual_bench_loo=0.00705 delta_resid=0.00021 resid_median_loo=0.01048 resid_frac_pos_loo=0.8333 resid_t_loo=1.05 perm_tail_loo=0.2569 perm_mean_loo=0.00004 perm_p95_loo=0.01629 B=20000 seed=4522
LOO_SUMMARY even_only n_drop=7 full_residual_bench=0.00684 loo_resid_min=0.00414 loo_resid_min_drop_week=2024-04-30 loo_resid_median=0.00666 loo_resid_max=0.01176 loo_resid_max_drop_week=2022-08-26 n_loo_resid_pos=7/7 full_perm_tail_seed4522=0.2419 loo_tail_min=0.1243 loo_tail_median=0.2569 loo_tail_max=0.3599 loo_tail_max_drop_week=2024-04-30 n_loo_tail_lt_0.05=0/7 n_loo_tail_lt_0.10=0/7
LOO_BASE odd_only n=17 bench_mean=0.01237 month_matched_expected=0.00209 residual_bench=0.01028 perm_tail_seed4522=0.0470 perm_mean=0.00210 perm_p95=0.01217 B=20000
LOO odd_only drop_week=2021-05-07 drop_month=05 removed_bench=0.00251 removed_expected=0.00436 removed_resid=-0.00185 removed_share_of_group_resid_sum=-0.0106 n_loo=16 bench_mean_loo=0.01299 expected_loo=0.00195 residual_bench_loo=0.01104 delta_resid=0.00076 resid_median_loo=0.01677 resid_frac_pos_loo=0.8125 resid_t_loo=2.12 perm_tail_loo=0.0435 perm_mean_loo=0.00196 perm_p95_loo=0.01260 B=20000 seed=4522
LOO odd_only drop_week=2021-05-14 drop_month=05 removed_bench=0.02363 removed_expected=0.00436 removed_resid=0.01927 removed_share_of_group_resid_sum=0.1103 n_loo=16 bench_mean_loo=0.01167 expected_loo=0.00195 residual_bench_loo=0.00972 delta_resid=-0.00056 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.86 perm_tail_loo=0.0652 perm_mean_loo=0.00196 perm_p95_loo=0.01260 B=20000 seed=4522
LOO odd_only drop_week=2021-08-06 drop_month=08 removed_bench=0.02116 removed_expected=0.00423 removed_resid=0.01694 removed_share_of_group_resid_sum=0.0969 n_loo=16 bench_mean_loo=0.01182 expected_loo=0.00196 residual_bench_loo=0.00987 delta_resid=-0.00042 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.88 perm_tail_loo=0.0630 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2021-08-13 drop_month=08 removed_bench=0.03277 removed_expected=0.00423 removed_resid=0.02854 removed_share_of_group_resid_sum=0.1633 n_loo=16 bench_mean_loo=0.01110 expected_loo=0.00196 residual_bench_loo=0.00914 delta_resid=-0.00114 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.78 perm_tail_loo=0.0776 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2021-08-27 drop_month=08 removed_bench=0.03422 removed_expected=0.00423 removed_resid=0.02999 removed_share_of_group_resid_sum=0.1716 n_loo=16 bench_mean_loo=0.01101 expected_loo=0.00196 residual_bench_loo=0.00905 delta_resid=-0.00123 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.77 perm_tail_loo=0.0801 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2021-09-10 drop_month=09 removed_bench=0.03205 removed_expected=0.00275 removed_resid=0.02929 removed_share_of_group_resid_sum=0.1676 n_loo=16 bench_mean_loo=0.01114 expected_loo=0.00205 residual_bench_loo=0.00909 delta_resid=-0.00119 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.78 perm_tail_loo=0.0697 perm_mean_loo=0.00205 perm_p95_loo=0.01221 B=20000 seed=4522
LOO odd_only drop_week=2021-10-22 drop_month=10 removed_bench=-0.00152 removed_expected=-0.00484 removed_resid=0.00332 removed_share_of_group_resid_sum=0.0190 n_loo=16 bench_mean_loo=0.01324 expected_loo=0.00252 residual_bench_loo=0.01072 delta_resid=0.00043 resid_median_loo=0.01677 resid_frac_pos_loo=0.7500 resid_t_loo=2.04 perm_tail_loo=0.0437 perm_mean_loo=0.00252 perm_p95_loo=0.01280 B=20000 seed=4522
LOO odd_only drop_week=2022-09-09 drop_month=09 removed_bench=0.01542 removed_expected=0.00275 removed_resid=0.01267 removed_share_of_group_resid_sum=0.0725 n_loo=16 bench_mean_loo=0.01218 expected_loo=0.00205 residual_bench_loo=0.01013 delta_resid=-0.00015 resid_median_loo=0.01677 resid_frac_pos_loo=0.7500 resid_t_loo=1.92 perm_tail_loo=0.0507 perm_mean_loo=0.00205 perm_p95_loo=0.01221 B=20000 seed=4522
LOO odd_only drop_week=2022-10-28 drop_month=10 removed_bench=-0.03764 removed_expected=-0.00484 removed_resid=-0.03280 removed_share_of_group_resid_sum=-0.1876 n_loo=16 bench_mean_loo=0.01550 expected_loo=0.00252 residual_bench_loo=0.01298 delta_resid=0.00269 resid_median_loo=0.01677 resid_frac_pos_loo=0.8125 resid_t_loo=2.93 perm_tail_loo=0.0192 perm_mean_loo=0.00252 perm_p95_loo=0.01280 B=20000 seed=4522
LOO odd_only drop_week=2023-07-28 drop_month=07 removed_bench=0.01682 removed_expected=0.00022 removed_resid=0.01660 removed_share_of_group_resid_sum=0.0950 n_loo=16 bench_mean_loo=0.01209 expected_loo=0.00221 residual_bench_loo=0.00989 delta_resid=-0.00039 resid_median_loo=0.01481 resid_frac_pos_loo=0.7500 resid_t_loo=1.88 perm_tail_loo=0.0612 perm_mean_loo=0.00226 perm_p95_loo=0.01280 B=20000 seed=4522
LOO odd_only drop_week=2023-08-04 drop_month=08 removed_bench=0.00447 removed_expected=0.00423 removed_resid=0.00024 removed_share_of_group_resid_sum=0.0014 n_loo=16 bench_mean_loo=0.01287 expected_loo=0.00196 residual_bench_loo=0.01091 delta_resid=0.00063 resid_median_loo=0.01677 resid_frac_pos_loo=0.7500 resid_t_loo=2.09 perm_tail_loo=0.0445 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2023-09-08 drop_month=09 removed_bench=-0.00269 removed_expected=0.00275 removed_resid=-0.00544 removed_share_of_group_resid_sum=-0.0311 n_loo=16 bench_mean_loo=0.01331 expected_loo=0.00205 residual_bench_loo=0.01127 delta_resid=0.00098 resid_median_loo=0.01677 resid_frac_pos_loo=0.8125 resid_t_loo=2.18 perm_tail_loo=0.0353 perm_mean_loo=0.00205 perm_p95_loo=0.01221 B=20000 seed=4522
LOO odd_only drop_week=2024-04-19 drop_month=04 removed_bench=-0.03828 removed_expected=-0.00595 removed_resid=-0.03233 removed_share_of_group_resid_sum=-0.1849 n_loo=16 bench_mean_loo=0.01554 expected_loo=0.00259 residual_bench_loo=0.01295 delta_resid=0.00266 resid_median_loo=0.01677 resid_frac_pos_loo=0.8125 resid_t_loo=2.91 perm_tail_loo=0.0205 perm_mean_loo=0.00259 perm_p95_loo=0.01294 B=20000 seed=4522
LOO odd_only drop_week=2024-08-02 drop_month=08 removed_bench=0.02595 removed_expected=0.00423 removed_resid=0.02172 removed_share_of_group_resid_sum=0.1243 n_loo=16 bench_mean_loo=0.01152 expected_loo=0.00196 residual_bench_loo=0.00957 delta_resid=-0.00072 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.83 perm_tail_loo=0.0686 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2025-05-16 drop_month=05 removed_bench=0.01014 removed_expected=0.00436 removed_resid=0.00578 removed_share_of_group_resid_sum=0.0331 n_loo=16 bench_mean_loo=0.01251 expected_loo=0.00195 residual_bench_loo=0.01056 delta_resid=0.00028 resid_median_loo=0.01677 resid_frac_pos_loo=0.7500 resid_t_loo=2.01 perm_tail_loo=0.0515 perm_mean_loo=0.00196 perm_p95_loo=0.01260 B=20000 seed=4522
LOO odd_only drop_week=2026-08-07 drop_month=08 removed_bench=0.04437 removed_expected=0.00423 removed_resid=0.04014 removed_share_of_group_resid_sum=0.2296 n_loo=16 bench_mean_loo=0.01037 expected_loo=0.00196 residual_bench_loo=0.00842 delta_resid=-0.00187 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.72 perm_tail_loo=0.0938 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO odd_only drop_week=2026-08-28 drop_month=08 removed_bench=0.02692 removed_expected=0.00423 removed_resid=0.02270 removed_share_of_group_resid_sum=0.1298 n_loo=16 bench_mean_loo=0.01146 expected_loo=0.00196 residual_bench_loo=0.00951 delta_resid=-0.00078 resid_median_loo=0.01464 resid_frac_pos_loo=0.7500 resid_t_loo=1.83 perm_tail_loo=0.0698 perm_mean_loo=0.00195 perm_p95_loo=0.01249 B=20000 seed=4522
LOO_SUMMARY odd_only n_drop=17 full_residual_bench=0.01028 loo_resid_min=0.00842 loo_resid_min_drop_week=2026-08-07 loo_resid_median=0.00989 loo_resid_max=0.01298 loo_resid_max_drop_week=2022-10-28 n_loo_resid_pos=17/17 full_perm_tail_seed4522=0.0470 loo_tail_min=0.0192 loo_tail_median=0.0612 loo_tail_max=0.0938 loo_tail_max_drop_week=2026-08-07 n_loo_tail_lt_0.05=6/17 n_loo_tail_lt_0.10=17/17
LOO_VERDICT even_only full_resid=0.00684 loo_resid_range=[0.00414,0.01176] n_pos=7/7 loo_tail_range=[0.1243,0.3599] odd_only full_resid=0.01028 loo_resid_range=[0.00842,0.01298] n_pos=17/17 loo_tail_range=[0.0192,0.0938] single_week_sign_flip_even=0 single_week_sign_flip_odd=0 formal_pass=0
NOTE week month = month of week-end trading day; holding windows can cross months, WEEKTYPE uses overlapping buyable events
NOTE permutations/shifts are calendar placebos on bench only, not tradable rules; t/frac descriptive (clustering, in-sample)
NOTE exclusive groups are small (odd_only=17wk, even_only=7wk): group means/shares/perm tails unreliable, observation only
NOTE LOO perm tail = month-stratified B=20000 seed=4522 fresh per subset (vectorised); compare within 4522, 4517 tails used seed=4517
formal_pass=0 (exclusive-week leave-one-out audit only; frozen paper-only 548 unchanged, observation only)
```

formal_pass=0
