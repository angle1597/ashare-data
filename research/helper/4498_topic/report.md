# 4498 548同日多事件取舍敏感性（随机取一 vs 全取等权篮子）

机制一句：若548终值主要靠同日多事件中随机抽中赢家，随机取一的终值分布应很宽、相当比例种子终值≤1或远低于全取篮子；若分布窄且篮子接近随机中位，单票顺序押注的取舍运气小、终值主要来自事件池平均漂移。本项只判定、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 548事件153（69日；单事件日42、多事件日27、多事件日事件111占0.725，单日最多13）；(a)基线30种子腿中位29；(b)随机取一2000种子腿中位29；(c)篮子29个（多事件篮子9、成分腿64，顺序单槽跳过40日/89事件）；新试3臂＋2事后最优/最差界诊断，不扫阈值 | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板（548事件构造同4486/4492），点时isST<0.5剔真实ST，含面板内退市股（3446股） | pubDate后首交易日t开盘入场→(t+4)收盘（跌停顺延、封涨停不可买、价≥3）；三臂同为顺序单槽、持有期事件日跳过：(a)(b)取仓日同日事件随机取一整手押注，(c)取仓日全部事件等权、腿收益等权平均、篮子离场=成分最晚离场日 | 扣0.25%/0.5%/1%终值：(a)2.0577/1.9259/1.6865，(b)2.2467/2.1012/1.8375，(c)2.5058/2.3352/2.0270，(c)整手f调整稳健性2.3210/2.1709/1.8983 | 扣0.5%：(a)1.9259 p10 1.7610 p90 2.4331（assert复现）；(b)2.1012 p10 1.7472 p90 2.6264，min 1.5234 max 2.9953；(c)2.3352（确定性单曲线，p10=p90=终值） | (a)-0.0914；(b)-0.0937（种子中位）；(c)-0.1033 | 2021-23/2024-26：(a)1.3065/1.4433，(b)1.3762/1.4642，(c)1.5194/1.5369 | 年因子中位y2021~2026：(a)1.1823/1.0574/1.0107/1.1193/1.1096/1.1661；(b)1.1823/1.0574/1.0116/1.0953/1.1063/1.1937；(c)1.1851/1.2623/1.0156/1.1101/1.1092/1.2482（2026至11-30） | (a)2.217、(b)2.403、(c)2.244（302周，中位净值曲线含空仓周） | 对照=(b)2000种子分布 vs (c)篮子配对份额（篮子确定性、无t）：扣0.5%随机中位/篮子=0.8998、med_log_diff=-0.1056、0.6240种子低于篮子、篮子位于(b)分布0.624分位；三档成本同向（低于篮子份额0.6305/0.6240/0.6095） | 不适用（同一样本取舍审计，无真样本外，滚动样本外未核实） | 取舍运气对终值点估计很大（(b)IQR 0.6175、p90/p10=1.5032、基线30种子中位仅在(b)分布0.356分位）但不决定盈亏方向（2000种子无一≤1.5、事后最差取一仍1.5146），全取篮子2.3352高于随机中位2.1012且整手f调整后2.1709仍高于随机中位；formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2007-1215/4498_topic && python3 run.py > output.txt`（已实跑exit=0，约8秒；只读本地18w-work面板+fin_bs） |

## 口径与时点（防前视）

- **事件构造**：照4492（548口径）：季报（statDate月3/6/9）epsTTM负转正披露、同股180天去重、pubDate后首交易日t、低位冷票过滤（pos60[t-1]≤0.40且20日涨幅≤0）、点时非ST、昨收≥3、t开盘未封涨停；t开盘入场→(t+4)收盘、跌停顺延。assert复现事件153/69日、基线扣0.5%终值中位1.9259，不符停。
- **(a)与(b)是同一引擎**：原模拟本身就是取仓日同日事件均匀随机取一、顺序单槽整手押注；(a)=冻结报告口径30种子（0-29）中位，(b)=同引擎2000种子（0-1999，含(a)为子集）分布。故(b)-(a)差异纯为种子数抽样误差，(b)分布即「同日取舍运气」分布本身。
- **(c)篮子**：顺序单槽同(a)(b)（持有期事件日跳过，跳过40日/89事件），取仓日全部事件等权、腿收益=mean(r-cost)、离场日=成分最晚离场日（各自跌停顺延）。主口径为分数等权、不含整手利用率f；稳健性行把单票f放入等权平均内。分仓后真实整手取整/滑点未核实。
- **事后界诊断**：取仓日取事后腿收益最优/最差一票的顺序终值，只给取舍运气上下界，不可交易、非候选。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=3 prespecified arms (a baseline30 / b random-one 2000 seeds / c equal-weight basket) +2 ex-post oracle/worst bounds diagnostic, no threshold scanning
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard(via 548 event construction as 4486/4492) PIT_isST<0.5 incl_delisted_in_panel
EVENTS548 total=153 days=69 events_per_day_max=13
DAY_SIZE_HIST k1=42 k2=11 k3=5 k4=3 k5=4 k8=1 k10=1 k11=1 k13=1 single_days=42 multi_days=27 events_on_multi_days=111 share_events_multi=0.725 mean_k=2.217
WITHIN_DAY multi_days=27 leg_r_spread_best_minus_worst_mean=0.0769 med=0.0573 p90=0.1396 within_sd_mean=0.0398 med=0.0274 share_days_best_pos_worst_neg_net05=0.519
EVENT_NET05 single_day_events n=42 mean=0.0199 med=0.0059 winrate=0.571
EVENT_NET05 multi_day_events n=111 mean=0.0333 med=0.0200 winrate=0.658
EVENT_NET05 all_events n=153 mean=0.0297 med=0.0125 winrate=0.634
CELL a_baseline30 term_c025=2.0577 term_c05=1.9259 term_c10=1.6865 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1_2021_23=1.3065 seg2_2024_26=1.4433 week_t=2.217 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline30 term_c05=1.9259
CELL b_random_one_2000seeds term_c025=2.2467 term_c05=2.1012 term_c10=1.8375 p10=1.7472 p90=2.6264 dd_med=-0.0937 seg1_2021_23=1.3762 seg2_2024_26=1.4642 week_t=2.403 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0116 y2024=1.0953 y2025=1.1063 y2026=1.1937
DIST_B term_c05 nseeds=2000 mean=2.1626 sd=0.3463 min=1.5234 p5=1.6913 p10=1.7472 p25=1.8565 med=2.1012 p75=2.4740 p90=2.6264 p95=2.7180 max=2.9953 iqr=0.6175 p90_div_p10=1.5032 share_term_le1=0.0000 share_term_lt1.5=0.0000 share_term_ge2=0.5650
B_VS_A med_diff_b_minus_a=0.1753 ratio=1.0910 baseline30_med_percentile_in_b=0.356 (same engine, b seeds 0-1999 superset of a 0-29; diff is seed-count sampling error only)
CELL c_basket_eq term_c025=2.5058 term_c05=2.3352 term_c10=2.0270 p10=2.3352 p90=2.3352 dd_med=-0.1033 seg1_2021_23=1.5194 seg2_2024_26=1.5369 week_t=2.244 nweeks=302 legs_med=64 y2021=1.1851 y2022=1.2623 y2023=1.0156 y2024=1.1101 y2025=1.1092 y2026=1.2482 baskets=29 legs_total=64 multi_baskets=9 k_mean=2.207 k_max=11 skipped_days=40 skipped_events=89 (deterministic: p10=p90=term)
CELL c_basket_f_adj_robustness term_c025=2.3210 term_c05=2.1709 term_c10=1.8983 p10=2.1709 p90=2.1709 dd_med=-0.0865 seg1_2021_23=1.4830 seg2_2024_26=1.4639 week_t=2.286 nweeks=302 legs_med=64 y2021=1.1823 y2022=1.2352 y2023=1.0154 y2024=1.1073 y2025=1.1096 y2026=1.1915
PAIRED_B_VS_C cost=0.0025 basket_term=2.5058 random_med=2.2467 med_ratio_b_div_c=0.8966 med_log_diff=-0.1091 share_seeds_below_basket=0.6305 share_seeds_above_basket=0.3695 basket_percentile_in_b=0.630
PAIRED_B_VS_C cost=0.0050 basket_term=2.3352 random_med=2.1012 med_ratio_b_div_c=0.8998 med_log_diff=-0.1056 share_seeds_below_basket=0.6240 share_seeds_above_basket=0.3760 basket_percentile_in_b=0.624
PAIRED_B_VS_C cost=0.0100 basket_term=2.0270 random_med=1.8375 med_ratio_b_div_c=0.9065 med_log_diff=-0.0982 share_seeds_below_basket=0.6095 share_seeds_above_basket=0.3905 basket_percentile_in_b=0.610
CELL diag_pick_max_expost term_c025=3.3432 term_c05=3.1285 term_c10=2.7383 p10=3.1285 p90=3.1285 dd_med=-0.0865 seg1_2021_23=1.8899 seg2_2024_26=1.6554 week_t=2.656 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.4130 y2023=1.1313 y2024=1.1193 y2025=1.1128 y2026=1.3290
CELL diag_pick_min_expost term_c025=1.6203 term_c05=1.5146 term_c10=1.3227 p10=1.5146 p90=1.5146 dd_med=-0.1174 seg1_2021_23=1.1648 seg2_2024_26=1.3002 week_t=1.375 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=0.9317 y2024=1.0953 y2025=1.1063 y2026=1.0730
NOTE a and b are the SAME sequential random-one engine; a=30-seed median (frozen reporting), b=2000-seed distribution (luck distribution); c differs only in taking all same-day events equal-weight instead of one
NOTE basket leg=mean(r-cost) fractional equal weight (no whole-lot f, no per-name lot rounding on split capital); f_adj robustness applies single-name f inside the mean; real split-capital lot rounding/slippage unverified
NOTE all arms sequential single slot: event days during holding are skipped (basket skipped counts printed); overlapping-basket capital reuse not modelled
NOTE oracle/worst pick uses ex-post r, bounds only, not tradable and not a candidate
NOTE pubDate intraday time unverified; restatement write-back leakage unverified (4486 boundary); rolling OOS unverified
formal_pass=0 (same-day pick sensitivity audit only; frozen paper-only 548 unchanged, basket not adopted)
```

## 读法

1. **取舍机会确实大**：69事件日中多事件日27个、承载111/153=0.725的事件，单日最多13个；多事件日内腿收益最优-最差均值0.0769、中位0.0573、p90 0.1396，0.519的多事件日最优为正、最差为负（扣0.5%）。多事件日事件本身不差（净收益均值0.0333/中位0.0200/胜率0.658，高于单事件日0.0199/0.0059/0.571），取舍是在好池子里抽签、不是避开坏池子。
2. **运气决定点估计、不决定方向**：(b)2000种子扣0.5%终值均值2.1626、sd 0.3463、IQR 0.6175（p25 1.8565~p75 2.4740）、p10 1.7472~p90 2.6264（p90/p10=1.5032）、min 1.5234~max 2.9953，≥2的种子占0.5650、无一≤1.5。事后界同向：每仓都取最差一票终值仍1.5146（周t 1.375、两段1.1648/1.3002），都取最优3.1285。即单票顺序押注的终值点估计带约±三成量级的取舍噪声，但样本内盈亏方向不靠抽中赢家。
3. **基线30种子中位偏低是抽样误差**：(a)1.9259位于(b)分布0.356分位，(b)中位2.1012比(a)高0.1753（ratio=1.0910）；两段/逐年/周t同向小幅上移（周t 2.217→2.403）。冻结报告的1.9259应读作30种子抽样中位、不是引擎期望终值；今后报548终值宜附种子数与分布分位，本项不改冻结数字。
4. **全取篮子高于随机取一、但差距大半是整手利用率**：(c)2.3352位于(b)分布0.624分位、0.6240种子低于篮子、随机中位/篮子=0.8998，三档成本同向（0.8966/0.8998/0.9065），两段1.5194/1.5369均高于(b)的1.3762/1.4642、周t 2.244≈(b)2.403、回撤-0.1033略深于(b)-0.0937。但(c)主口径无整手f，把f放回等权平均后终值2.1709、与(b)中位2.1012的差距大幅收窄（两段1.4830/1.4639、周t 2.286、回撤-0.0865）；剩余差距与等权分散降波动拖累一致，但分仓整手取整未核实、且实际只取到29个篮子（多事件篮子仅9个、成分腿64，89个事件因顺序单槽被跳过），不足以据此把篮子采纳为新规则——采纳须另计试验并过五线+代码末位奇偶分半。
5. **判定**：548终值对同日取舍高度敏感于点估计层面（30种子中位低估、种子间IQR 0.6175），但取舍运气不决定样本内盈亏方向；全取等权篮子终值更高、整手调整后仍略高于随机中位。冻结规则不变。

## 未核实与边界

- (c)篮子为分数等权理想化：分仓后每票整手取整（小资金下k大时可能买不满一手）、分票滑点/冲击未核实；f调整行只是把单票整手利用率放入平均、非真实分仓模拟。
- 三臂同为顺序单槽、持有期事件日整日跳过（篮子跳过89/153事件）；重叠篮子/多槽资金复用未建模，终值不可外推为全事件组合收益。
- (b)分布是同一样本内取舍重抽、非样本外分布；事件池本身（153事件、收益集中年份）抽样不确定性不在本项内。pubDate盘中披露时刻、财报重述回写泄露、封涨/跌停日线近似、精确复权/分红均未核实（沿用4486/4492边界）；滚动样本外未核实。
- 事后最优/最差界用了离场后才知道的腿收益，仅作界、不可交易。本项为审计、无新策略格；任何据此改规则（如改篮子、改种子数报告口径之外的新过滤）须另计试验并过五线+分半后才可报候选。正式主线仍0，548 paper-only冻结不变。

formal_pass=0
