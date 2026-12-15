# 4508 548 暴露周市场择时分解（续 4504）：披露日历机械效应 vs 信号择时

机制一句：548 披露时点被季报日历锁死（Q1→4月、半年报→7/8月、三季报→10月），若暴露周基准偏强只是这些月份季节性强，月份匹配/同年月对照后残差应≈0；若残差仍大，则是具体信号周踩中上涨（择时或簇集运气）。本项只判定、不改冻结规则，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 548事件153（69日）、腿中位29/种子×30种子；周302、暴露44周/空仓258周（31个年月簇）；事件Q1 23/H1 50/Q3 80；新试0格（日历安慰剂非策略格） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | pubDate后首交易日t开盘入场→(t+4)收盘（跌停顺延、开盘封涨停不入），单仓串行、事件间空仓；周按周末日归月/年，暴露周=≥15/30种子周内有持仓 | 终值548=2.0577/1.9259/1.6865，基准同档=1.2898/1.2434/1.1554（毛1.3380）；暴露周回归（0.5%档）beta=0.8170、alpha周=0.00789（t=1.33）、市场项占暴露周均值47.0%（assert复现4504） | 扣0.5% 1.9259 p10 1.7610 p90 2.4331（assert复现） | 扣0.5%种子中位-0.0914；基准-0.3120 | 终值548=1.3065/1.4433、基准0.5%=1.1580/1.0738；暴露周逐年9/6/9/8/5/7周（4504） | 年因子548=1.1823/1.0574/1.0107/1.1193/1.1096/1.1661（2021~2026，2026至11-30） | 暴露周基准均值t=2.15（n=44）、空仓周t=-0.31（n=258）、全周t=0.47；y暴露周均值t=2.31（均描述性） | 对照=4494规范PIT主板等权（毛1.3380/0.5%成本1.2434 assert复现）；同期随机=置换安慰剂20000次：无约束尾部2.46%、月份分层2.88%、年份分层2.44%、年月分层5.42%（抽样均值≥实际0.858%/周的比例）；同年月非暴露周配对差+1.152%/周、t=2.38（描述性） | 不适用（同一样本冻结曲线日历审计，无真样本外；移位/置换为安慰剂非样本外，滚动样本外未核实） | 近半市场项不是披露日历机械效应为主：月份季节性只解释市场项约两成（占暴露周均值10.2pp/47.0pp），其余36.8pp是同日历内具体信号周踩中市场上涨——择时与簇集运气在n=44周/31年月簇下不可分，不构成可重复择时证据；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2027-1215/4508_topic && python3 run.py > output.txt`（已实跑 exit=0，约14~17秒；只读本地 18w-work 面板+fin_bs）

## 口径与定义（防误读）

- **完全复用 4504**：4494 规范 PIT 主板等权基准（同档成本）、548 引擎（pubDate+1 开盘→t+4 收盘、串行空仓、30 种子中位曲线）、ISO 周末净值对数周收益、暴露周≥15/30 种子。脚本 assert 复现：基准毛1.3380/0.5%档1.2434、548终值1.9259、暴露周 beta=0.8170、市场项占比0.4704，对账通过才出下文数字。
- **周月份**=周末交易日所在月；持有窗可跨月（入场月与周末月不同），故另按重叠可买事件的报告类型归类暴露周（WEEKTYPE，153 个可买事件、非种子实际取票）。事件入场月分布 {4月:9, 5月:14, 7月:2, 8月:38, 9月:10, 10月:55, 11月:25}，暴露周周末月 {4:6, 5:9, 7:1, 8:13, 9:5, 10:6, 11:4}——披露月后溢出到 5/9/11 月是常态。
- **月份匹配反事实**：按暴露周月份构成加权全部 302 周的同月基准均值，即「只继承月份季节性」时的期望基准周均值。**同年月对照**：每个暴露周减同年月非暴露周基准均值（共享对照周，t 仅描述）。**置换**：20000 次、种子4508，分层抽样保持暴露周的月/年/年月构成不变。移位安慰剂把暴露周集合整体平移 ±k 周。以上均为基准侧日历安慰剂，不是可交易规则、不计策略试验格。

## 结果（扣0.5%，全数字见 output.txt）

### 1. 暴露周基准分布 vs 空仓/全周

| 切片 | n周 | 均值%/周 | 中位%/周 | p10/p90 % | 上涨周占比 | 周波动 |
|---|---|---|---|---|---|---|
| 暴露周基准 | 44 | +0.858 | +0.867 | -3.182/+3.560 | 68.18% | 0.0265 |
| 空仓周基准 | 258 | -0.055 | +0.195 | -3.430/+3.031 | 53.49% | 0.0290 |
| 全周基准 | 302 | +0.078 | +0.246 | -3.430/+3.141 | 55.63% | 0.0288 |
| 暴露周 y（548） | 44 | +1.490 | +0.972 | -3.241/+5.484 | 68.18% | 0.0428 |

暴露-空仓基准均值差 +0.913%/周（Welch t=2.08，描述性）。暴露周不是靠极端右尾拉均值：中位 +0.867% 与均值接近、上涨占比 68% vs 空仓 53%。

### 2. 事件日历交叉（报告类型 × 月份）

| 报告类型 | 事件数/占比 | 入场日数 | pub月 | 入场月 | 暴露周数（重叠归类） | 该类暴露周基准均值/中位 % | 该类暴露周 y均值 % |
|---|---|---|---|---|---|---|---|
| Q1（stat3） | 23 / 15.03% | 13 | 4月:23 | 4月:9, 5月:14 | 15 | +1.172 / +0.877 | +2.371 |
| H1（stat6） | 50 / 32.68% | 32 | 7月:2, 8月:48 | 7月:2, 8月:38, 9月:10 | 19 | +0.815 / +1.351 | +1.572 |
| Q3（stat9） | 80 / 52.29% | 24 | 10月:80 | 10月:55, 11月:25 | 10 | +0.467 / +0.760 | +0.011 |

注：Q3 事件最多但高度簇集（80个/24日）且串行单仓只取一票，暴露周仅10周、y均值≈0——548 暴露周收益主体来自 Q1/H1 周，Q3 周只有市场项、没有选股项。事件持有窗基准对数收益均值 Q1 +2.412%/H1 +1.406%/Q3 +2.350%、为正占比 78.26%/80.00%/83.75%（153事件簇集重叠，仅描述）。

暴露周基准和的月份贡献（总和 +0.3773）：5月 9周占42.54%、8月 13周占33.93%、11月 4周占32.78%、10月 6周占-20.42%、4月占4.06%。即市场项主要来自披露溢出月（5/11月）的上涨周，而非披露月本身：通用披露季（周末4/8/10月）76周基准均值 -0.216%/周、其中暴露25周仅 +0.265%/周；其余月份暴露19周基准均值 +1.637%/周。逐月看，4月全部29周基准均值 -0.595%、10月全部21周 -0.484%——披露月季节性本身偏弱。

### 3. 机械 vs 残差分解（核心判定）

| 口径 | 基准周均值 % | beta×该均值（市场项） | 占暴露周 y均值(1.490%) |
|---|---|---|---|
| 实际暴露周 | +0.858 | 0.00701 | 47.04% |
| 月份匹配期望（只继承月份季节性） | +0.186 | 0.00152 | 10.19% |
| 残差（同日历内具体周） | +0.672 | 0.00549 | 36.84% |
| 年份匹配期望（只继承年份构成） | +0.073 | — | — |
| 同年月非暴露周均值（配对对照） | -0.294 | — | — |

月份季节性只解释市场项的约两成（10.19/47.04），约八成是残差。同年月对照更强：暴露周比同年月其他周高 +1.152%/周（中位差+1.683%、65.91%为正、配对t=2.38，共享对照仅描述）——连「那年那个月市场强」也解释不了，是具体那几周强。

### 4. 安慰剂（移位 + 置换）

- 移位基准均值%/周：-8周+0.167、-4周-0.402、-2周-0.557、-1周-0.440、**实际+0.858**、+1周+1.015、+2周-0.084、+4周+0.598、+8周+0.594（n=42）、-52周-0.063（n=35）、+52周+0.888（n=37）。信号前一周市场偏弱、信号周与次周强，形态像事件窗附近的市场动量/簇集，而非固定日历周效应；+52周同高与-52周为负并存、n缩减，只作警示不作季节性证据。
- 置换20000次（抽44周基准均值≥实际+0.858%的比例）：无约束2.46%（抽样均值+0.076%）、月份分层2.88%（+0.188%）、年份分层2.44%（+0.074%）、年月分层5.42%（+0.349%，抽样池含暴露周本身故期望偏高）。控制日历构成后实际值仍在约95~97百分位。

## 读法与判定

1. **不是披露日历机械效应为主。** 三条独立口径一致：月份匹配期望仅+0.186%/周（实际+0.858%）、披露月（4/8/10月）全部周基准均值为负、同年月非暴露周均值-0.294%/周。机械季节性占市场项约两成（占暴露周均值10.2pp），其余36.8pp是信号周在同日历内踩中上涨。
2. **残差是「择时」还是运气，未核实、不可分。** 44周只分布在31个年月簇、事件高度簇集（Q3 80个/24日），有效独立样本远小于44；置换尾部2.88%~5.42%是描述性、未做多重安慰剂校正，样本内规则下不能读作可重复择时技能。可能机制（低位冷票×eps转正的公司在市场已转强时更易通过过滤/披露）只是假设，未在本项验证。
3. **对548的含义不变且更差一层**：暴露周均值1.490%/周中 alpha 0.789%（t=1.33，4504）+市场项0.701%，而市场项八成靠样本内具体周运气/择时、非日历可预期成分；纸面期若信号周市场转弱，这近半收益无日历理由复现。Q3周 y≈0 进一步说明收益集中于 Q1/H1 簇。冻结规则不变，formal_pass=0，不得据此加日历/择时过滤（须另计试验并过五线+代码末位奇偶分半）。

## 未核实与边界

- 中位曲线非可交易路径（4504逐种子结论一致）；OLS/配对 t 未做自相关/簇集修正，显著性未核实；置换分层池含暴露周本身，年月分层期望偏高、尾部偏保守。
- 周月份按周末日归类、持有窗跨月，月份匹配是近似日历控制；WEEKTYPE 按全部可买事件重叠归类，与种子实际取票不完全一致。事件持有窗基准含入场日全天（前收→离场收），与开盘入场口径差未核实。
- 封涨/跌停日线近似、真封单/滑点未核实；面板日收益连乘、精确复权/分红未核实；财报快照重述回写泄露未核实（沿用既有边界）。滚动样本外未核实。
- 本项为审计、无新策略格；正式主线仍0，548 paper-only 冻结规则不变。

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
NOTE week month = month of week-end trading day; holding windows can cross months, WEEKTYPE uses overlapping buyable events
NOTE permutations/shifts are calendar placebos on bench only, not tradable rules; t/frac descriptive (clustering, in-sample)
formal_pass=0 (timing/calendar audit only; frozen paper-only 548 unchanged)
```

formal_pass=0
