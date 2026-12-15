# 4517 548 残差分半非重叠暴露周审计（续 4513）：独有周 vs 重叠周

机制一句：4513 两半残差同向为正，但暴露周重叠 25 周（奇独有 17/偶独有 7），同向可能只是同一批强势周被两半重复计入；本项把奇独有/偶独有/重叠三组拆开各自算月份匹配残差——若独有周残差≈0 或反向，同向靠重叠；独有周亦同向为正，才说明符号不只靠重叠。本项只作观察、不改冻结规则、不扫阈值，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 全样本548事件153（69日）、暴露44周；奇半90事件、暴露42周（独有17+重叠25）；偶半63事件、暴露32周（独有7+重叠25）；周302；新试0格（非重叠审计非策略格） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | pubDate后首交易日t开盘入场→(t+4)收盘（跌停顺延、开盘封涨停不入），单仓串行、事件间空仓；分半=事件股票代码末位奇/偶，各半独立重跑冻结引擎（30种子中位曲线、暴露周≥15/30种子），周按周末日归月 | 终值全样本=2.0577/1.9259/1.6865，奇半=1.7258/1.6201/1.4273，偶半=1.9987/1.9091/1.7412，基准同档=1.2898/1.2434/1.1554（毛1.3380） | 扣0.5%全样本1.9259 p10 1.7610 p90 2.4331；奇半1.6201 p10 1.4881 p90 1.7869；偶半1.9091 p10 1.6878 p90 2.0403 | 扣0.5%种子中位全样本-0.0914、奇半-0.0861、偶半-0.1343；基准-0.3120 | 终值奇半=1.3076/1.2240、偶半=1.6452/1.1462（全样本1.3065/1.4433、基准0.5%=1.1580/1.0738） | 年因子奇半=1.0842/1.1753/1.0262/1.0272/1.0037/1.1871，偶半=1.1092/1.4996/0.9891/1.0476/1.0788/1.0142（2021~2026，2026至11-30，扣0.5%） | 组残差周t（描述性）：奇独有2.08、偶独有1.21、重叠0.87；暴露周OLS alpha t奇半0.87/偶半1.04（beta奇0.7966/偶1.2546） | 对照=4494规范PIT主板等权（毛1.3380/0.5%档1.2434 assert复现）；同期随机=月份分层置换20000次（种子4517，两独有组各新起算）：尾部奇独有4.76%、偶独有24.20%（抽样组基准均值≥实际的比例） | 不适用（同一样本冻结曲线拆组审计，无真样本外；置换为安慰剂非样本外，滚动样本外未核实） | 独有周残差两半同向为正且单周量级高于重叠周（奇独有+1.028%/周、偶独有+0.684%/周、重叠+0.493%/周），同向符号不只靠25周重叠；但偶独有仅7周、置换尾部24.20%不可靠，只作观察不升级，formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2047-1215/4517_topic && python3 run.py > output.txt` |

已实跑 exit=0，约27秒；只读本地 18w-work 面板+fin_bs。

## 口径与定义（防误读）

- **先复现 4513 才出新数**：脚本为 4513 run.py 原样复制后扩展（仅给 audit_half 多回传该半周收益 y、末尾新增第8节）；assert 对账基准毛1.3380/0.5%档1.2434、548终值1.9259、beta=0.8170、市场项占比0.4704、机械10.19pp/残差36.84pp、HALF_OVERLAP exposed_both=25 odd_only=17 even_only=7、两半 residual_bench 奇0.00709/偶0.00534，打印 `REPLICA_OK 4517 ...` 后才算三组。output.txt 前100行与 4513 output.txt 逐行一致（4513 末尾3行 NOTE/formal_pass 被本项新节取代）。
- **三组定义**：奇独有=奇半暴露∧偶半未暴露（17周）；偶独有=偶半暴露∧奇半未暴露（7周）；重叠=两半均暴露（25周）。暴露=≥15/30种子持有（同4513）。
- **残差口径（同4513）**：month-matched expected=按该组周的月份构成加权全部302周同月（周末日所在月）基准周收益均值；residual_bench=组基准周收益均值−expected；逐周残差=该周基准−该月全部周基准均值（中位/正占比/t 由此算，t 为描述性、未做簇集修正）。
- **市场项与 share 口径**：residual_mkt=beta_半×residual_bench（奇beta=0.7966、偶beta=1.2546，均取4513该半暴露周OLS）；share=残差市场项/该组 y 均值，其中 y=该半30种子中位净值的周对数收益（与4513 HALF_REG 同法），独有组用本半 y、重叠组分别用奇/偶两半 beta 与 y 各算一行。另附 share_of_half_exposed_ymean（分母换该半全部暴露周 y 均值）于 output.txt GROUP_MKT 行。组 y 均值分母小且波动大（尤其重叠奇半 y 均值仅0.603%/周），share 只作量级参照、不可靠。
- **置换**：月份分层置换 B=20000、种子4517（两独有组各以4517新起算），按组月份构成从全部302周同月池无放回抽样，尾部=抽样基准均值≥实际的比例；分层池含暴露周本身，期望偏高、尾部偏保守（沿4508/4513）。

## 结果（扣0.5%，全数字见 output.txt）

### 1. 三组残差（基准周对数收益口径）

| 组（半） | 周数 | 基准均值%/周 | 基准中位%/周 | 月份匹配期望%/周 | residual_bench%/周 | 残差中位%/周 | 残差正占比 | 残差t | beta | 组y均值%/周 | residual_mkt%/周 | share（/组y均值） |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 奇独有（奇） | 17 | +1.237 | +1.682 | +0.209 | **+1.028** | +1.660 | 0.7647 | 2.08 | 0.7966 | +1.952 | +0.819 | 41.97% |
| 偶独有（偶） | 7 | +0.749 | +0.978 | +0.065 | **+0.684** | +0.795 | 0.8571 | 1.21 | 1.2546 | +2.562 | +0.858 | 33.50% |
| 重叠（奇beta/y） | 25 | +0.748 | +0.804 | +0.256 | +0.493 | +0.059 | 0.5200 | 0.87 | 0.7966 | +0.603 | +0.392 | 65.09% |
| 重叠（偶beta/y） | 25 | +0.748 | +0.804 | +0.256 | +0.493 | +0.059 | 0.5200 | 0.87 | 1.2546 | +1.869 | +0.618 | 33.06% |

- 两独有组残差同向为正（GROUP_VERDICT exclusive_same_direction=1），且单周量级都高于重叠组（奇独有1.028 > 偶独有0.684 > 重叠0.493 %/周）；重叠组残差中位仅+0.059%/周、正占比0.5200，均值主要靠少数大周。**就符号而言，4513 的同向不是25周重叠单独制造的。**
- 机械项（beta×期望）独有组都很小：奇独有0.166%/周（占组y 8.53%）、偶独有0.081%/周（3.18%）；重叠组0.204/0.321%/周（33.77%/17.16%）。残差为主的结构在独有组同样成立（描述性）。

### 2. 对各半残差总量的贡献（恒等分解，脚本 assert）

| 半 | 半残差%/周 | 独有残差和 | 重叠残差和 | 独有占半残差和 | 重叠占半残差和 |
|---|---|---|---|---|---|
| 奇（42周=17+25） | +0.709 | 0.17480 | 0.12315 | 58.67% | 41.33% |
| 偶（32周=7+25） | +0.534 | 0.04789 | 0.12315 | 28.00% | 72.00% |

奇半残差总量主要来自独有周；偶半单周残差独有更高，但周数7对25，残差总量仍72.00%压在重叠周上——偶半的同向在总量意义上仍大面积与奇半共享同一批周。

### 3. 独有周月份分层置换（B=20000，种子4517）

| 组 | 实际基准均值%/周 | 置换均值%/周 | p50 | p90 | p95 | p99 | 尾部 frac≥actual |
|---|---|---|---|---|---|---|---|
| 奇独有17周 | +1.237 | +0.209 | +0.193 | +0.980 | +1.221 | +1.645 | 4.76% |
| 偶独有7周 | +0.749 | +0.068 | +0.109 | +1.256 | +1.579 | +2.124 | 24.20% |

奇独有实际值约在置换分布95百分位附近；偶独有仅7周、置换分布极宽，实际值毫不极端（24.20%），**偶独有残差为正不可靠、不能当独立复现**。

### 4. 组构成（簇集提示）

- 奇独有17周：月份{4:1,5:3,7:1,8:7,9:3,10:2}，年份{2021:7,2022:2,2023:3,2024:2,2025:1,2026:2}——2021年占7/17、8月占7/17，簇集明显。
- 偶独有7周：月份{4:3,5:1,8:2,11:1}，年份{2022:1,2023:1,2024:2,2025:2,2026:1}——样本太小，任何均值/share/尾部都不可靠。
- 重叠25周：月份{4:2,5:6,8:4,9:5,10:4,11:4}，年份{2021:3,2022:4,2023:6,2024:4,2025:4,2026:4}。逐周周末日期见 output.txt GROUP_WEEKS 行。

## 读法与判定

1. **同向符号不只靠重叠，但证据强度仍弱。** 去掉25周重叠后两独有组残差仍同向为正且单周量级更高，排除了「同向纯属重叠周重复计入」；可偶独有只有7周、置换尾部24.20%、残差t=1.21，偶半残差总量72.00%仍在重叠周，奇独有亦簇集于2021年/8月。独立证据增量有限，不能升级为残差择时成立。
2. **对548的含义不变**：残差（具体周踩中上涨）为主、机械日历项为小头的结构在非重叠周上描述性保持，但残差是择时还是簇集运气仍不可分（4508/4513原判定），纸面期无日历理由预期复现。冻结规则不变，不得据此加日历/择时/代码末位过滤（须另计试验并过五线+分半门槛）。
3. formal_pass=0，只作观察不升级；548 paper-only 冻结规则不变，正式主线仍0。

## 未核实与边界

- 样本小：偶独有仅7周、奇独有17周，组均值/share/置换尾部不可靠；share 分母为组y均值、小样本下极不稳定（重叠奇半65.09%即分母仅0.603%/周所致）。
- 中位曲线非可交易路径；OLS/残差 t 未做自相关/簇集修正，显著性未核实；置换分层池含暴露周本身，尾部偏保守（沿4508）。
- 两半仍共用同一基准序列，独有组之间也非完全独立（同一市场周收益序列的不同子集）；本项只拆暴露周重叠，未换分半方式、未扫阈值。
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
NOTE week month = month of week-end trading day; holding windows can cross months, WEEKTYPE uses overlapping buyable events
NOTE permutations/shifts are calendar placebos on bench only, not tradable rules; t/frac descriptive (clustering, in-sample)
NOTE exclusive groups are small (odd_only=17wk, even_only=7wk): group means/shares/perm tails unreliable, observation only
formal_pass=0 (non-overlapping exposed-week audit only; frozen paper-only 548 unchanged, observation only)
```

formal_pass=0
