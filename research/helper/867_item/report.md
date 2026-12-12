# 867 862批1执行：单格非推断35项从既有output提取补格（提取不到标未核实，不重跑）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 862批1(B1)35项：成本16/样本数6/逐年5/终值4/两段3/入离场1，35项本地既有output.txt全在；零参数搜索（试次=0，提取规则写死在run.py） |
| 区间 | 不适用——非回测；输入为862 report.md/output.txt的B1清单（PAT拉取research/helper/862_item/）与854 output.txt的NONCOMPLIANT行（缺格与本地路径），不查行情区间 |
| 宇宙与ST/退市口径 | 不适用——查报告缺格不查股票；对象宇宙=862 B1的35项（ids见补格表），每项只查其既有output.txt |
| 入场与离场时点 | 不适用——非回测，无入场离场；入离场格本身是314的被补格，其output无时点行，标未核实 |
| 成本0.25%/0.5%/1%三列 | 不适用——本项非回测无成本；成本格被补16项中仅334/474三档结果行齐全提取成功，其余14项缺档标未核实 |
| 终值中位p10p90 | 不适用——非回测无终值；本项结果为提取计数：成功14/35、未核实21/35（成本2/16、样本数6/6、逐年3/5、终值0/4、两段3/3、入离场0/1） |
| 最大回撤 | 不适用——非回测无净值曲线 |
| 两段2021-23/2024-26 | 不适用——非回测；两段格被补3项（546/553/558）均提取成功 |
| 逐年 | 不适用——非回测；逐年格被补5项中392/395/414提取成功，363/438只有两段行、无逐年值标未核实 |
| 按周等权t值 | 不适用——非回测无周收益序列，B1无推断格 |
| 对照组及差值t | 不适用——确定性文本提取，无t值可算 |
| 滚动样本外 | 不适用——一次性提取，无参数拟合 |
| 结论一句 | B1的35项从既有output整格提取成功14项、未核实21项（多为成本缺档与终值审计类无终值行），未重跑、未编数字，无过线候选。 |

可复跑命令：`python research/helper/867_item/run.py`（本地同目录`python3 run.py > output.txt 2>&1`；run.py内嵌35项缺格与本地相对路径，源output根目录默认`~/workspace/goals/goal-4/hidden_files`，可用环境变量`HELPER_HIDDEN`改，源文件缺失标未核实；输出原样见同目录output.txt）

## 口径

- 清单：862的B1 ids=116,334,339,474,587,797,802,807,812,817,822,828,833,838,K1,K2,382,399,401,402,411,421,363,392,395,414,438,250,307,308,337,546,553,558,314；每项缺格与本地output路径取854 output.txt的NONCOMPLIANT行，35项源output本地全在。
- 整格成功标准（写死在run.py）：成本须0.25%/0.5%/1%三档各有结果行（口径约定/冻结清单/checklist不算）；样本数须n=/ntr_med行；逐年须2021-2026逐年值（两段行不算）；终值须terminal/fin中位+p10+p90同行（审计类误差/间隔中位不算终值）；两段须2021-23与2024-26两段结果行；入离场须时点行。部分档位只作证据展示，整格仍标未核实。
- 只提取不重跑：未改35份原报告、未扫参数、未改HELPER_TODO、未push（本轮只交付本地三件套）。

## 补格表（35项）

| 编号 | 缺格 | 状态 | 提取内容（output原文行，截断）/未核实原因 | 来源output（hidden_files相对路径） |
|---|---|---|---|---|
| 116 | 成本0.25%/0.5%/1%三列 | 未核实 | [0.5%] W4 0.5%: {"rule": "W4 WAYLON#4 low-open limit-up (adapted)", "cost": 0.005, "n_trades_median": 150, "terminal_median": 3.7996, "terminal_p10": 2.8857, "terminal_p90": 4.7325, "win_gross": 0.567, "mean_trade_gross": 0.0155, "median_trade_gro...<br>[1%] W4 0.01: {"rule": "W4 cost check", "cost": 0.01, "n_trades_median": 150, "terminal_median": 1.9034, "terminal_p10": 1.4421, "terminal_p90": 2.3701, "win_gross": 0.567, "mean_trade_gross": 0.0155, "median_trade_gross": 0.0082, "segments": {"...<br>未核实：output无0.25%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-run-20261211-1427/116-w4/output.txt |
| 334 | 成本0.25%/0.5%/1%三列 | 提取成功 | [0.25%] BASELINE62 cost=0.25%: med=3.119 p10=2.680 p90=3.620 mdd_med=-0.193 ntr_med=675 occ_mean=4.72<br>[0.5%] BASELINE62 cost=0.5%: med=2.535 p10=2.185 p90=2.947 mdd_med=-0.216 ntr_med=675 occ_mean=4.72<br>[1%] BASELINE62 cost=1%: med=1.676 p10=1.453 p90=1.960 mdd_med=-0.286 ntr_med=675 occ_mean=4.72 | helper-334/output.txt |
| 339 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-339/output.txt |
| 474 | 成本0.25%/0.5%/1%三列 | 提取成功 | [0.25%] COST S9A 0.25%: median 0.0049 p10 0.0021 seg 0.0445/0.1111<br>[0.5%] BASKET S9A main 0.5%: median 0.0037 p10 0.0016 p90 0.0141 n=112 hold 5..8d win=0.304 seg 0.0396/0.0954 maxDD -0.9968 boot_p10 0.0005<br>[1%] COST S9A 1.00%: median 0.0022 p10 0.0009 seg 0.0315/0.0701 | helper-0747/474_r1_slippage/output.txt |
| 587 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-20261212-1027/587_cold_top1_features/output.txt |
| 797 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-797/output.txt |
| 802 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-802/output.txt |
| 807 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-807/output.txt |
| 812 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-812/output.txt |
| 817 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-817/output.txt |
| 822 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-loop/stage/822_cold_first_readback/output.txt |
| 828 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-1647/828_t2_misread_tol/output.txt |
| 833 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-1657/833_t2_misread_asym/output.txt |
| 838 | 成本0.25%/0.5%/1%三列 | 未核实 | —未核实：output无0.25%/0.5%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-20261212-1707/838_t2_slope_decay/output.txt |
| K1 | 成本0.25%/0.5%/1%三列 | 未核实 | [0.5%] after_cost: 0.005:hit=1700 (0.2139%) 0.007:hit=1683 (0.2117%) 0.01:hit=1644 (0.2068%)<br>[1%] after_cost: 0.005:hit=1700 (0.2139%) 0.007:hit=1683 (0.2117%) 0.01:hit=1644 (0.2068%)<br>未核实：output无0.25%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-run-20261211-1427/K1K2/stage/K1_10d50_hit_rate/output.txt |
| K2 | 成本0.25%/0.5%/1%三列 | 未核实 | [0.5%] COST FILT_nonST_price>=3 rate=0.5%: terminal=1.4140 maxDD=-0.3029 drag_vs_gross=0.9301<br>未核实：output无0.25%/1%档成本结果行(口径约定/清单不算结果),整格未核实 | helper-run-20261211-1427/K1K2/stage/K2_benchmark/output.txt |
| 382 | 样本数 | 提取成功 | EVENTS n=1874 codes=1105 buyable=1848 not_buyable=26 [gap>=+9.5%一字涨停类=24 gap<=-9.5%=1 gap_nan=1] skips={'prev_lt3_or_missing': 49, 'st_pit_tminus1': 15, 'incomplete_window20': 8} years={2021: 493, 2022: 428, 2023: 297, 2024: 222, 2025: 217,... | helper-0527/382_incentive_recheck/output.txt |
| 399 | 样本数 | 提取成功 | FULL hold1 ntr_med=150 ntr_p10=150 ntr_p90=150 fin0.25% med=5.1540 p10=3.8725 p90=6.8640 share>1=1.000 fin0.5% med=3.6525 p10=2.7447 p90=4.8691 share>1=1.000 fin1% med=1.8287 p10=1.3737 p90=2.4436 share>1=0.998 MDDmed05=-0.3312 MDDp10_05=-0...<br>FULL hold2 ntr_med=126 ntr_p10=126 ntr_p90=126 fin0.25% med=7.1182 p10=5.2429 p90=9.6807 share>1=1.000 fin0.5% med=5.3352 p10=3.9262 p90=7.2580 share>1=1.000 fin1% med=2.9889 p10=2.1980 p90=4.0713 share>1=1.000 MDDmed05=-0.4283 MDDp10_05=-0... | helper-0557/399_w4_holdN/output.txt |
| 401 | 样本数 | 提取成功 | FULL exec POOL cost=0.25%: med=3.3020 p10=2.5774 p90=4.2583 mdd_med=-0.2268 ntr_med=649 occ_slots=4.54<br>FULL exec POOL cost=0.5%: med=2.7137 p10=2.1220 p90=3.4892 mdd_med=-0.2402 ntr_med=649 occ_slots=4.54 | helper-0557/401_pool_v2_rolling/output.txt |
| 402 | 样本数 | 提取成功 | FULL exec cost=0.25% POOL1000 med=3.3443 p10=2.6209 p90=4.3717 mdd_med=-0.2281 ntr_med=649 occ_slots=4.53 \| RAND10000 med=1.3194 p10=0.8959 p90=2.0350 mdd_med=-0.3134 ntr_med=815 occ_slots=5.70 \| pool_med_percentile_in_rand=99.34 rand_ge_po...<br>FULL exec cost=0.5% POOL1000 med=2.7381 p10=2.1425 p90=3.6104 mdd_med=-0.2421 ntr_med=649 occ_slots=4.53 \| RAND10000 med=1.0227 p10=0.6940 p90=1.5797 mdd_med=-0.3613 ntr_med=815 occ_slots=5.70 \| pool_med_percentile_in_rand=99.56 rand_ge_poo... | helper-0557/402_pool_vs_random/output.txt |
| 411 | 样本数 | 提取成功 | FULL W4_hold1 ntr_med=150 fin0.25% med=5.1540 p10=3.8725 p90=6.8640 share>1=1.000 fin0.5% med=3.6525 p10=2.7447 p90=4.8691 share>1=1.000 fin1% med=1.8287 p10=1.3737 p90=2.4436 share>1=0.998 MDD05 med=-0.3312 p10=-0.4025 p90=-0.2719<br>FULL W4_hold2_nonOOS ntr_med=126 fin0.25% med=7.1182 p10=5.2429 p90=9.6807 share>1=1.000 fin0.5% med=5.3352 p10=3.9262 p90=7.2580 share>1=1.000 fin1% med=2.9889 p10=2.1980 p90=4.0713 share>1=1.000 MDD05 med=-0.4283 p10=-0.4478 p90=-0.3967 | helper-0557/411_yearly_table/output.txt |
| 421 | 样本数 | 提取成功 | FULL A_close ntr_med=150 ntr_p10=150 ntr_p90=150 fin0.25% med=5.1540 p10=3.8725 p90=6.8640 share>1=1.000 fin0.5% med=3.6525 p10=2.7447 p90=4.8691 share>1=1.000 fin1% med=1.8287 p10=1.3737 p90=2.4436 share>1=0.998 MDDmed05=-0.3312 MDDp10_05=...<br>FULL B_open ntr_med=150 ntr_p10=150 ntr_p90=150 fin0.25% med=1.9000 p10=1.5586 p90=2.3110 share>1=1.000 fin0.5% med=1.3435 p10=1.1014 p90=1.6348 share>1=0.968 fin1% med=0.6703 p10=0.5487 p90=0.8158 share>1=0.003 MDDmed05=-0.3446 MDDp10_05=-... | helper-loop/stage/421_w4_stop/output.txt |
| 363 | 逐年 | 未核实 | —未核实：output无2021/2022/2023/2024/2025/2026逐年值(两段/区间行不算逐年),整格未核实 | helper-20261212-0507/363_paper_candidates/output.txt |
| 392 | 逐年 | 提取成功 | EVENT_YEAR 2021 n=27 mean=+0.0231 net05=+0.0181 med=+0.0192 win=0.556 sd=0.0489 CI95=[+0.0038,+0.0424] signals=27<br>EVENT_YEAR 2022 n=64 mean=+0.0202 net05=+0.0152 med=+0.0192 win=0.656 sd=0.0624 CI95=[+0.0046,+0.0358] signals=64<br>EVENT_YEAR 2023 n=12 mean=+0.0369 net05=+0.0319 med=+0.0448 win=0.833 sd=0.0461 CI95=[+0.0076,+0.0662] signals=12<br>EVENT_YEAR 2024 n=33 mean=+0.0099 net05=+0.0049 med=-0.0039 win=0.485 sd=0.0598 CI95=[-0.0113,+0.0311] signals=33<br>EVENT_YEAR 2025 n=26 mean=+0.0133 net05=+0.0083 med=+0.0050 win=0.538 sd=0.0625 CI95=[-0.0119,+0.0385] signals=26<br>EVENT_YEAR 2026 n=85 mean=+0.0009 net05=-0.0041 med=-0.0015 win=0.447 sd=0.0741 CI95=[-0.0151,+0.0169] signals=85 | helper-0527/392_w4_lastq/output.txt |
| 395 | 逐年 | 提取成功 | YEARLY base_1wan 2021=1.4092 2022=1.3686 2023=1.4755 2024=1.1173 2025=1.3429 2026=0.7889 | helper-0527/395_w4_capacity/output.txt |
| 414 | 逐年 | 提取成功 | SEG005 fixed10k 2021-23:2.0811/-0.1222 2024-26:1.2384/-0.1420 2021:1.4487/-0.0869 2022:1.2239/-0.1118 2023:1.1995/-0.0202 2024:1.0889/-0.0726 2025:1.1550/-0.0994 2026:1.0114/-0.1420 | helper-0557/414_kelly_size/output.txt |
| 438 | 逐年 | 未核实 | —未核实：output无2021/2022/2023/2024/2025/2026逐年值(两段/区间行不算逐年),整格未核实 | helper-loop/stage/438_alt_threshold/output.txt |
| 250 | 终值中位p10p90 | 未核实 | —未核实：output无终值中位/p10/p90行(审计类中位/p10/p90非终值分布),未核实 | helper-250/output.txt |
| 307 | 终值中位p10p90 | 未核实 | —未核实：output无终值中位/p10/p90行(审计类中位/p10/p90非终值分布),未核实 | helper-307/output.txt |
| 308 | 终值中位p10p90 | 未核实 | —未核实：output无终值中位/p10/p90行(审计类中位/p10/p90非终值分布),未核实 | helper-308/output.txt |
| 337 | 终值中位p10p90 | 未核实 | —未核实：output无终值中位/p10/p90行(审计类中位/p10/p90非终值分布),未核实 | helper-337/output.txt |
| 546 | 两段2021-23/2024-26 | 提取成功 | SEGMENT cell=BASE 2021-23 2021-01-04..2023-12-29 standalone: 0% med=1.3415 p10=1.2806 p90=1.4751 mdd_med=-0.1568 ntr_med=330 \| 0.25% med=1.2117 p10=1.1540 p90=1.3309 mdd_med=-0.1625 ntr_med=330 \| 0.5% med=1.0942 p10=1.0399 p90=1.2006 mdd_me...<br>SEGMENT cell=BASE 2024-26 2024-01-02..2026-11-30 standalone: 0% med=2.1823 p10=1.9056 p90=2.6017 mdd_med=-0.1817 ntr_med=357 \| 0.25% med=1.9557 p10=1.7103 p90=2.3323 mdd_med=-0.1892 ntr_med=357 \| 0.5% med=1.7523 p10=1.5347 p90=2.0872 mdd_me... | helper-20261212-0927/546_d10_exclusion/output.txt |
| 553 | 两段2021-23/2024-26 | 提取成功 | SEGMENT BASE 2021-23 standalone: 0% med=1.3415 p10=1.2806 p90=1.4751 mdd_med=-0.1568 ntr_med=330 \| 0.25% med=1.2117 p10=1.1540 p90=1.3309 mdd_med=-0.1625 ntr_med=330 \| 0.5% med=1.0942 p10=1.0399 p90=1.2006 mdd_med=-0.1849 ntr_med=330 \| 1% m...<br>SEGMENT BASE 2024-26 standalone: 0% med=2.1823 p10=1.9056 p90=2.6017 mdd_med=-0.1817 ntr_med=357 \| 0.25% med=1.9557 p10=1.7103 p90=2.3323 mdd_med=-0.1892 ntr_med=357 \| 0.5% med=1.7523 p10=1.5347 p90=2.0872 mdd_med=-0.2005 ntr_med=357 \| 1% m... | helper-20261212-0947/553_cold_right_tail/output.txt |
| 558 | 两段2021-23/2024-26 | 提取成功 | SEGMENT 2021-23 K1_200 standalone: 0% med=2.0635 p10=1.3219 p90=3.0597 P_ge2=0.5300 mdd_med=-0.2605 ntr_med=49.0 \| 0.25% med=1.8282 p10=1.1699 p90=2.7133 P_ge2=0.4350 mdd_med=-0.2769 ntr_med=49.0 \| 0.5% med=1.6193 p10=1.0351 p90=2.4054 P_ge...<br>SEGMENT 2024-26 K1_200 standalone: 0% med=1.8652 p10=1.0238 p90=3.3973 P_ge2=0.4150 mdd_med=-0.3461 ntr_med=49.0 \| 0.25% med=1.6517 p10=0.9054 p90=3.0123 P_ge2=0.3450 mdd_med=-0.3566 ntr_med=49.0 \| 0.5% med=1.4623 p10=0.8004 p90=2.6701 P_ge... | helper-20261212-0947/558_cold_single_pick/output.txt |
| 314 | 入场与离场时点 | 未核实 | —未核实：output无入场/离场时点行(仅buyable计数),未核实 | helper-314/output.txt |

## 边界

- 提取成功只证明该格数字已在既有output里，不证明原报告结论正确，也不等于已把格写回原报告；写回时按上表证据行抄录并注来源。
- 未核实21项的下一步不在本项内：成本缺档（116/K1/K2等只有部分档）、终值4项与入离场314疑为非回测/审计类，可后续定性写不适用+原因或原脚本重跑，本项按任务不重跑、不预判。
- 关键词提取可能漏掉生僻写法（如逐年用表格列名而非年份=值），漏检方向是把可提取判未核实，不会把无数字判成功；人工复核以来源output为准。
