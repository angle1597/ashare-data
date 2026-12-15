# 4499 候选回撤恢复期审计（62爆发日变体＋548季报epsTTM负转正×低位冷票）

机制一句：纸面期可承受性由回撤深度×水下时长决定而非终值倍数——深而久（62型）与浅而久、靠空仓摊薄（548型）对纸面跟踪的破坏方式不同。本项只判定、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 62候选6258（1182日）、腿中位911/种子、30种子净值曲线；548事件153（69日）、腿中位29/种子、30种子曲线；新试0格（冻结曲线回撤审计，深度带2/5/10%仅描述不扫阈值） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0 | 62信号u=t-1收盘、t收盘入场→(t+10)收盘（跌停封死顺延），8槽；548 pubDate后首交易日t开盘入场→(t+4)收盘，单仓串行、事件间空仓；回撤事件=峰→谷→首个≥前峰日（恢复），窗末未恢复记删失 | 62终值0.25%/0.5%/1%=3.5975/2.7307/1.5725，中位曲线最大回撤-0.2418/-0.2610/-0.3381、最长水下283/399/549日；548终值2.0577/1.9259/1.6865，最大回撤-0.0842/-0.0866/-0.1022、最长水下221/277/401日 | 62扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现）；548 1.9259 p10 1.7610 p90 2.4331（assert复现） | 扣0.5%中位曲线62 -0.2610（2026-02-25峰→2026-07-22谷，窗末未恢复、期末-0.1875）、种子中位-0.2797/最差-0.3746；548中位曲线-0.0866（2025-09-02→2026-08-03）、种子中位-0.0914/最差-0.1290 | 终值62 2021-23 1.5217/2024-26 1.7811，548 1.3065/1.4433；段内最大回撤（峰重置）62 -0.1942/-0.2610、全局水下占比0.843/0.903，548 -0.0865/-0.0866、水下占比0.754/0.976 | 年因子中位62 y2021~2026=1.1985/1.1892/1.0966/1.1323/1.6752/0.9298，548=1.1823/1.0574/1.0107/1.1193/1.1096/1.1661（2026至11-30）；逐年段内最大回撤与水下天数见PERIOD行 | 基线62 1.819、548 2.217（302周，中位净值曲线含空仓周） | 对照=主板点时非ST价≥3日等权（无成本）：终值1.3220、最大回撤-0.3055、最长水下425日、水下占比0.927、周t 0.620；无配对差值t（曲线级审计，对照仅同口径回撤画像） | 不适用（同一样本冻结曲线审计，无真样本外，滚动样本外未核实） | 62深且久：中位曲线最长水下399交易日（2023-03-01峰→2024-10-25才恢复、深-0.2287）、当前一轮-0.2610未恢复、水下占比0.873，纸面期须预设能扛约1.6年不创新高且中途浮亏逾两成；548浅但久：最大回撤仅-0.0866却最长水下277日（种子中位400日）、水下占比0.863，浅主要来自约九成时间空仓（暴露0.101），纸面期痛感低但验证极慢；formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-2007-1215/4499_topic && python3 run.py > output.txt`（已实跑exit=0，约11秒；只读本地18w-work面板+fin_bs） |

## 口径与定义（防误读）

- **曲线**：主报30种子逐日中位净值曲线（扣0.5%为主，0.25%/1%同算），中位曲线不是可交易路径，逐种子分布（SEEDDIST）并列——548中位曲线最长水下277日而种子中位400日，说明逐点中位拼出了单个种子没有的恢复，纸面实际体验应以种子分布为准。
- **水下日**=净值<历史峰值（严格）；空仓期净值走平但仍低于前峰，照样计水下——548水下占比0.863大半是空仓走平而非持续下跌，读时长须与深度合看。事件跨度span=恢复日-峰日（交易日），事件内水下日=span-1（恢复日本身不水下）；最长连续水下与最大span事件对应（62：399=400-1；548：277=278-1）。
- **逐年/两段**：段内最大回撤在期初重置峰（并入上期收盘为起点），水下天数按全局历史峰计，两口径并列不混。PERIOD行factor为中位曲线首尾比，与表头年因子中位（种子比值的中位）口径不同、数值略异（如62 y2025 1.7315 vs 1.6752），不矛盾。
- **暴露**：62为8槽平均占用率中位0.798；548为持仓日占比中位0.101。深度带（≤-2%/-5%/-10%）为预先描述分档，不据此改规则。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (drawdown audit on frozen curves, descriptive depth bands 2/5pct, no threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29
BASE62 term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REPLICA_OK 62 baseline=2.7307 takenlegs30_pooled=27342
EVENTS548 total=153 days=69 events_per_day_max=13
BASE548 term_c025=2.0577 term_c05=1.9259 term_c10=1.6865 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1_2021_23=1.3065 seg2_2024_26=1.4433 week_t=2.217 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline=1.9259 takenlegs30_pooled=870
DDMED62 cost=0.0025 term_med=3.5975 maxdd=-0.2418 peak=2026-02-25 trough=2026-07-22 uw_days=1226 uw_share=0.857 longest_uw_days=283 longest_uw_end=2024-04-30 below1_days=2 end_dd=-0.1637 n_events=61 n_censored=1 exposure_med=0.798
DDMED62 cost=0.0050 term_med=2.7307 maxdd=-0.2610 peak=2026-02-25 trough=2026-07-22 uw_days=1249 uw_share=0.873 longest_uw_days=399 longest_uw_end=2024-10-24 below1_days=27 end_dd=-0.1875 n_events=54 n_censored=1 exposure_med=0.798
DDMED62 cost=0.0100 term_med=1.5725 maxdd=-0.3381 peak=2023-02-09 trough=2024-09-18 uw_days=1293 uw_share=0.904 longest_uw_days=549 longest_uw_end=2025-05-19 below1_days=121 end_dd=-0.2341 n_events=32 n_censored=1 exposure_med=0.798
EVENTS62 all n=54 depth_med=-0.0214 depth_p90shallow=-0.0026 depth_worst=-0.2610 span_td_med=4 span_td_p90=50 span_td_max=400 decline_td_med=2 decline_td_p90=22 decline_td_max=378 recover_td_med=2 recover_td_p90=19 recover_td_max=87 censored=1
EVENTS62 depth_le_-2pct n=28 depth_med=-0.0503 depth_p90shallow=-0.0232 depth_worst=-0.2610 span_td_med=14 span_td_p90=95 span_td_max=400 decline_td_med=6 decline_td_p90=76 decline_td_max=378 recover_td_med=8 recover_td_p90=24 recover_td_max=87 censored=1
EVENTS62 depth_le_-5pct n=14 depth_med=-0.1084 depth_p90shallow=-0.0596 depth_worst=-0.2610 span_td_med=36 span_td_p90=163 span_td_max=400 decline_td_med=18 decline_td_p90=98 decline_td_max=378 recover_td_med=18 recover_td_p90=33 recover_td_max=87 censored=1
EVENTS62 depth_le_-10pct n=8 depth_med=-0.1333 depth_p90shallow=-0.1086 depth_worst=-0.2610 span_td_med=88 span_td_p90=251 span_td_max=400 decline_td_med=67 decline_td_p90=183 decline_td_max=378 recover_td_med=22 recover_td_p90=50 recover_td_max=87 censored=1
TOPSPAN62 #1 peak=2023-03-01 trough=2024-09-18 rec=2024-10-25 depth=-0.2287 span_td=400 decline_td=378 recover_td=22
TOPSPAN62 #2 peak=2026-02-25 trough=2026-07-22 rec=CENSORED@2026-11-30 depth=-0.2610 span_td=187 decline_td=100 recover_td=87
TOPSPAN62 #3 peak=2021-06-09 trough=2021-10-28 rec=2021-11-17 depth=-0.1274 span_td=107 decline_td=93 recover_td=14
TOPSPAN62 #4 peak=2022-01-13 trough=2022-04-28 rec=2022-06-02 depth=-0.1568 span_td=90 decline_td=68 recover_td=22
TOPSPAN62 #5 peak=2022-06-30 trough=2022-10-10 rec=2022-11-04 depth=-0.1189 span_td=85 decline_td=66 recover_td=19
TOPDEPTH62 #1 peak=2026-02-25 trough=2026-07-22 rec=CENSORED@2026-11-30 depth=-0.2610 span_td=187 decline_td=100 recover_td=87
TOPDEPTH62 #2 peak=2023-03-01 trough=2024-09-18 rec=2024-10-25 depth=-0.2287 span_td=400 decline_td=378 recover_td=22
TOPDEPTH62 #3 peak=2022-01-13 trough=2022-04-28 rec=2022-06-02 depth=-0.1568 span_td=90 decline_td=68 recover_td=22
TOPDEPTH62 #4 peak=2025-03-18 trough=2025-04-08 rec=2025-05-08 depth=-0.1393 span_td=33 decline_td=14 recover_td=19
TOPDEPTH62 #5 peak=2021-06-09 trough=2021-10-28 rec=2021-11-17 depth=-0.1274 span_td=107 decline_td=93 recover_td=14
SEEDDIST62 cost=0.0050 nseeds=30 maxdd_med=-0.2797 maxdd_p10=-0.3267 maxdd_worst=-0.3746 longest_uw_med=412 longest_uw_p90=436 longest_uw_max=569 uw_share_med=0.880 uw_share_p90=0.887 end_dd_med=-0.1896 end_underwater_seeds=30/30 below1_days_med=23
PERIOD62 y2021 2021-01-04..2021-12-31 days=243 factor=1.1985 intra_maxdd=-0.1274 intra_longest_uw=106 global_uw_days=161 global_uw_share=0.663 end_global_dd=0.0000
PERIOD62 y2022 2022-01-04..2022-12-30 days=242 factor=1.1729 intra_maxdd=-0.1568 intra_longest_uw=89 global_uw_days=222 global_uw_share=0.917 end_global_dd=-0.0598
PERIOD62 y2023 2023-01-03..2023-12-29 days=242 factor=1.0825 intra_maxdd=-0.1942 intra_longest_uw=205 global_uw_days=230 global_uw_share=0.950 end_global_dd=-0.1012
PERIOD62 y2024 2024-01-02..2024-12-31 days=242 factor=1.1384 intra_maxdd=-0.2060 intra_longest_uw=93 global_uw_days=233 global_uw_share=0.963 end_global_dd=-0.0936
PERIOD62 y2025 2025-01-02..2025-12-31 days=243 factor=1.7315 intra_maxdd=-0.1393 intra_longest_uw=36 global_uw_days=195 global_uw_share=0.802 end_global_dd=-0.0136
PERIOD62 y2026 2026-01-05..2026-11-30 days=219 factor=0.9104 intra_maxdd=-0.2610 intra_longest_uw=187 global_uw_days=208 global_uw_share=0.950 end_global_dd=-0.1875
PERIOD62 seg1_2021_23 2021-01-04..2023-12-29 days=727 factor=1.5217 intra_maxdd=-0.1942 intra_longest_uw=205 global_uw_days=613 global_uw_share=0.843 end_global_dd=-0.1012
PERIOD62 seg2_2024_26 2024-01-02..2026-11-30 days=704 factor=1.7945 intra_maxdd=-0.2610 intra_longest_uw=187 global_uw_days=636 global_uw_share=0.903 end_global_dd=-0.1875
DDMED548 cost=0.0025 term_med=2.0577 maxdd=-0.0842 peak=2022-08-29 trough=2022-10-28 uw_days=1232 uw_share=0.861 longest_uw_days=221 longest_uw_end=2026-08-04 below1_days=0 end_dd=-0.0073 n_events=23 n_censored=1 exposure_med=0.101
DDMED548 cost=0.0050 term_med=1.9259 maxdd=-0.0866 peak=2025-09-02 trough=2026-08-03 uw_days=1235 uw_share=0.863 longest_uw_days=277 longest_uw_end=2023-10-24 below1_days=0 end_dd=-0.0109 n_events=20 n_censored=1 exposure_med=0.101
DDMED548 cost=0.0100 term_med=1.6865 maxdd=-0.1022 peak=2025-05-06 trough=2026-08-03 uw_days=1245 uw_share=0.870 longest_uw_days=401 longest_uw_end=2024-04-26 below1_days=0 end_dd=-0.0212 n_events=13 n_censored=1 exposure_med=0.101
EVENTS548 all n=20 depth_med=-0.0270 depth_p90shallow=-0.0094 depth_worst=-0.0866 span_td_med=19 span_td_p90=182 span_td_max=278 decline_td_med=2 decline_td_p90=22 decline_td_max=220 recover_td_med=2 recover_td_p90=129 recover_td_max=240 censored=1
EVENTS548 depth_le_-2pct n=13 depth_med=-0.0460 depth_p90shallow=-0.0226 depth_worst=-0.0866 span_td_med=25 span_td_p90=213 span_td_max=278 decline_td_med=4 decline_td_p90=34 decline_td_max=220 recover_td_med=2 recover_td_p90=152 recover_td_max=240 censored=1
EVENTS548 depth_le_-5pct n=4 depth_med=-0.0770 depth_p90shallow=-0.0642 depth_worst=-0.0866 span_td_med=178 span_td_p90=261 span_td_max=278 decline_td_med=22 decline_td_p90=165 decline_td_max=220 recover_td_med=74 recover_td_p90=206 recover_td_max=240 censored=1
EVENTS548 depth_le_-10pct n=0
TOPSPAN548 #1 peak=2022-08-29 trough=2022-10-28 rec=2023-10-25 depth=-0.0865 span_td=278 decline_td=38 recover_td=240
TOPSPAN548 #2 peak=2025-09-02 trough=2026-08-03 rec=2026-08-05 depth=-0.0866 span_td=222 decline_td=220 recover_td=2
TOPSPAN548 #3 peak=2024-07-31 trough=2024-08-28 rec=2025-04-28 depth=-0.0480 span_td=178 decline_td=20 recover_td=158
TOPSPAN548 #4 peak=2021-10-19 trough=2021-10-28 rec=2022-05-09 depth=-0.0627 span_td=133 decline_td=7 recover_td=126
TOPSPAN548 #5 peak=2023-10-30 trough=2023-11-02 rec=2024-04-19 depth=-0.0162 span_td=115 decline_td=3 recover_td=112
TOPDEPTH548 #1 peak=2025-09-02 trough=2026-08-03 rec=2026-08-05 depth=-0.0866 span_td=222 decline_td=220 recover_td=2
TOPDEPTH548 #2 peak=2022-08-29 trough=2022-10-28 rec=2023-10-25 depth=-0.0865 span_td=278 decline_td=38 recover_td=240
TOPDEPTH548 #3 peak=2026-10-26 trough=2026-10-30 rec=CENSORED@2026-11-30 depth=-0.0676 span_td=25 decline_td=4 recover_td=21
TOPDEPTH548 #4 peak=2021-10-19 trough=2021-10-28 rec=2022-05-09 depth=-0.0627 span_td=133 decline_td=7 recover_td=126
TOPDEPTH548 #5 peak=2024-07-31 trough=2024-08-28 rec=2025-04-28 depth=-0.0480 span_td=178 decline_td=20 recover_td=158
SEEDDIST548 cost=0.0050 nseeds=30 maxdd_med=-0.0914 maxdd_p10=-0.1226 maxdd_worst=-0.1290 longest_uw_med=400 longest_uw_p90=401 longest_uw_max=401 uw_share_med=0.854 uw_share_p90=0.866 end_dd_med=-0.0471 end_underwater_seeds=25/30 below1_days_med=0
PERIOD548 y2021 2021-01-04..2021-12-31 days=243 factor=1.1823 intra_maxdd=-0.0627 intra_longest_uw=53 global_uw_days=70 global_uw_share=0.288 end_global_dd=-0.0499
PERIOD548 y2022 2022-01-04..2022-12-30 days=242 factor=1.0574 intra_maxdd=-0.0865 intra_longest_uw=83 global_uw_days=238 global_uw_share=0.983 end_global_dd=-0.0443
PERIOD548 y2023 2023-01-03..2023-12-29 days=242 factor=1.0451 intra_maxdd=-0.0579 intra_longest_uw=114 global_uw_days=240 global_uw_share=0.992 end_global_dd=-0.0050
PERIOD548 y2024 2024-01-02..2024-12-31 days=242 factor=1.1058 intra_maxdd=-0.0480 intra_longest_uw=102 global_uw_days=235 global_uw_share=0.971 end_global_dd=-0.0421
PERIOD548 y2025 2025-01-02..2025-12-31 days=243 factor=1.1128 intra_maxdd=-0.0636 intra_longest_uw=83 global_uw_days=238 global_uw_share=0.979 end_global_dd=-0.0440
PERIOD548 y2026 2026-01-05..2026-11-30 days=219 factor=1.1979 intra_maxdd=-0.0764 intra_longest_uw=66 global_uw_days=214 global_uw_share=0.977 end_global_dd=-0.0109
PERIOD548 seg1_2021_23 2021-01-04..2023-12-29 days=727 factor=1.3065 intra_maxdd=-0.0865 intra_longest_uw=277 global_uw_days=548 global_uw_share=0.754 end_global_dd=-0.0050
PERIOD548 seg2_2024_26 2024-01-02..2026-11-30 days=704 factor=1.4741 intra_maxdd=-0.0866 intra_longest_uw=221 global_uw_days=687 global_uw_share=0.976 end_global_dd=-0.0109
CONTROL_EW term=1.3220 maxdd=-0.3055 peak=2023-03-01 trough=2024-02-05 uw_days=1326 uw_share=0.927 longest_uw_days=425 below1_days=151 end_dd=-0.2382 n_events=45
CONTROLEVENTS all n=45 depth_worst=-0.3055 span_td_med=5 span_td_p90=55 span_td_max=426
CONTROLEVENTS depth_le_-5pct n=8 depth_worst=-0.3055 span_td_med=94 span_td_p90=308 span_td_max=426
CONTROL_EW week_t=0.620 nweeks=302
NOTE median NAV curve is pointwise median of 30 seeds, not a tradable path; per-seed distribution printed alongside
NOTE 548 exposure<1 (cash between sparse events) mechanically shallows DD; 62 exposure=mean slot occupancy
NOTE depth bands 2/5/10pct are descriptive only, no rule change / no threshold scan
formal_pass=0 (drawdown recovery audit only; frozen paper-only candidates unchanged)
```

## 读法

1. **62：深且久，纸面期是耐力测试。** 扣0.5%中位曲线最大回撤-0.2610（2026-02-25峰→2026-07-22谷、至2026-11-30未恢复、期末仍-0.1875，30/30种子期末水下）；已恢复的最长一轮2023-03-01峰→2024-09-18谷（-0.2287）→2024-10-25恢复，跨度400交易日，其中下跌段378日、恢复段仅22日——痛感来自长阴跌而非深V。全部54个回撤事件深度中位-0.0214、跨度中位4日，但≤-5%的14个事件跨度中位36日/p90 163日，≤-10%的8个跨度中位88日/p90 251日；水下1249/1431日（0.873）、低于净值1.0共27日。逐年段内最大回撤年年不浅（2021 -0.1274、2022 -0.1568、2023 -0.1942、2024 -0.2060、2025 -0.1393、2026 -0.2610），全局水下占比2022年起0.802~0.963；两段段内最大回撤-0.1942/-0.2610，后段更深。种子分布更差：最大回撤中位-0.2797/p10 -0.3267/最差-0.3746，最长水下中位412日/p90 436日/最长569日。成本升至1%时中位曲线最大回撤-0.3381、最长水下549日——滑点恶化直接放大水下期。对照等权最大回撤-0.3055/最长水下425日，62深度略浅于等权但时长同级，不是低回撤策略。判定：纸面跟踪须预先接受约1.6年（400交易日）不创新高、中途浮亏两成以上且当前样本末端正处未恢复回撤中；扛不住这个时长，终值2.7307与纸面无关。
2. **548：浅但久，浅来自空仓。** 中位曲线最大回撤-0.0866（2025-09-02峰→2026-08-03谷、2026-08-05恢复，跨度222日中下跌段220日、恢复2日），次深-0.0865（2022-08-29→2022-10-28谷→2023-10-25恢复，跨度278日、恢复段240日）；无≤-10%事件，≤-5%仅4个但跨度中位178日/p90 261日。水下1235日（0.863）与62同级，但从未跌破净值1.0（0日），逐年段内最大回撤-0.0480~-0.0865、2022年起全局水下占比0.971~0.992——几乎常年在前峰之下小幅徘徊。种子分布：最大回撤中位-0.0914/最差-0.1290，最长水下中位400日/p90 401日（远长于中位曲线的277日），期末25/30种子水下、期末回撤中位-0.0471。暴露仅0.101、腿中位29条：回撤浅是九成时间空仓摊薄的结果，单腿风险并未被本审计放大呈现；纸面期痛感低，但以年均约5条腿的速度，30条纸面腿需要多年，水下时长主要在等事件而非等恢复。成本1%时最大回撤-0.1022、最长水下401日，仍浅。
3. **判定**：两候选水下占比都在0.86以上，常态即水下、创新高是例外，纸面期评价不能以「是否创新高」为健康信号。62可承受性瓶颈是深度×时长（-0.26量级、400日量级、且正处未恢复段）；548瓶颈是验证速度（浅回撤换不来快验证，种子最长水下400日多为空仓等待）。冻结规则不变。

## 未核实与边界

- 中位曲线为逐点中位、非可交易路径，与种子分布并读；548中位曲线恢复时点（277日）明显乐观于种子中位（400日），以种子为准。
- 水下计数含空仓走平日，548时长不可与满仓策略直接比；62暴露0.798为槽位占用率、非市值权重暴露，精确市值暴露未核实。
- 封涨/跌停为日线近似，真封单/排队与真实滑点未核实，成本三档为假设值；1%档显示62水下期对成本高度敏感，真实滑点若超0.5%须按1%档画像预设耐力。
- 面板日收益连乘（|日收益|>25%置0）、精确复权/分红未核实；财报当前快照重述回写泄露未核实（沿用既有边界）。滚动样本外未核实；窗末删失事件（62当前-0.2610、548 -0.0676）最终深度与恢复时长未核实。
- 本项为审计、无新策略格；任何据此加回撤止损/降仓规则须另计试验并过五线+代码末位奇偶分半。正式主线仍0，两候选paper-only冻结规则不变。

formal_pass=0
