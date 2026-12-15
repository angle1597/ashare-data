# 4543 62冷门池入选规则参数邻域逐点稳健性（价格阈值/财报不亏口径/封死判定）

机制一句：事前写死9个扰动点（价格2.5/3.5/4.0、财报PIT epsTTM>0/netProfit>0/roeAvg>0、封死loose9.0%/strict9.8%/noseal）逐点扰动冻结62入选规则、其余全冻结，判定终值/周t/两段是否邻域稳健；只判定不采纳新参数、不扫阈值救活，formal_pass=0。关键事实：冻结引擎无财报过滤（4533 elig仅价≥3/点时isST/bad60=0/上市≥120+分位pr>0.6/pa≤0.2/po≤0.2），财报三点为elig层新增PIT不亏过滤的审计、非既有参数扰动。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 基准候选6258（1182日）、腿中位911/种子×30种子；9扰动点候选5347–6426；周收益302周；试验数=9扰动点+1基准复现（每点30种子×3成本） | 2021-01-04~2026-11-30（1431交易日）；面板2020-09-28~2026-12-08；段分割2023-12-29；fin_bs最新pubDate 2026-11-02 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；基准PIT主板等权（价≥3固定不变） | 62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入，封死口径随扰动点），8槽爆发日raw>20弃权；成本=每腿往返扣减 | 基准终值中位3.5975/2.7307/1.5725；9点0.5%档终值2.2879–2.8979（见下表） | 扣0.5%基准2.7307 p10 2.1614 p90 3.7849；9点p10 1.8992–2.2595 | 基准中位-0.2471/-0.2797/-0.3617；9点0.5%档-0.1995~-0.3000 | 基准段终值1.5217/1.7811、alpha年化0.1036(t1.13)/0.1843(t1.61)；9点两段alpha全为正（段1 t0.11–1.50、段2 t0.17–1.83，0.5%档） | 未逐年分解（本项只做邻域终值/周t/两段，逐年未核实） | 基准中位曲线周t 2.327/1.819/0.818；9点0.5%档周t 1.607–2.028 | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434）；基准周超额t 2.263/1.713/0.641，9点0.5%档1.392–1.910；同期随机=候选内30种子分布 | 不适用（同一样本邻域敏感性审计，无真样本外，滚动样本外未核实） | 邻域稳健但不升级：9点0.5%档终值2.2879–2.8979全在基准2.7307的±16%内、周t1.607–2.028、两段alpha全正，无单点崩塌或翻号；价格非单调（2.5最高2.8979、3.5最低2.3297、4.0回2.6566）说明非阈值刀锋但含种子噪声，财报过滤不增终值（epsTTM2.6975/netProfit2.5235/roeAvg2.2879均≤基准）只降回撤，封死口径近乎无关（strict与基准逐位相同、loose2.6051、noseal2.5338）；只判定不采纳，冻结不变、纸面0/30，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2137/4543_topic && python3 run.py > output.txt`（已实跑 exit=0，约92秒；只读本地18w-work面板+fin_bs.csv.gz）

复现门：`REPLICA_OK bench gross=1.3380 cost05=1.2434`、`REPLICA_OK base term_med_cost05=2.7307 cand=6258/1182 (4533)`，assert全过。事前写死点见output.txt PREREGISTERED行，运行前固定、不事后挑；试验计数9扰动点+1基准，计入累计试验。

## 漏斗（output.txt FUNNEL/FIN_COVERAGE原样）

- FIN_COVERAGE col=epsTTM mainboard_stockday_finite_share=0.9583 latest_pubDate=2026-11-02
- FIN_COVERAGE col=netProfit mainboard_stockday_finite_share=0.9593 latest_pubDate=2026-11-02
- FIN_COVERAGE col=roeAvg mainboard_stockday_finite_share=0.9365 latest_pubDate=2026-11-02
- FUNNEL point=base elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6258
- FUNNEL point=price2.5 elig_stockdays=4011032 raw_cand=8779 burst_days=46 cand_days=1185 cand_total=6426
- FUNNEL point=price3.5 elig_stockdays=3778880 raw_cand=8082 burst_days=39 cand_days=1176 cand_total=6020
- FUNNEL point=price4.0 elig_stockdays=3639513 raw_cand=7688 burst_days=36 cand_days=1170 cand_total=5783
- FUNNEL point=fin_epsTTM elig_stockdays=3188121 raw_cand=7049 burst_days=33 cand_days=1141 cand_total=5347
- FUNNEL point=fin_netProfit elig_stockdays=3279806 raw_cand=7190 burst_days=31 cand_days=1134 cand_total=5498
- FUNNEL point=fin_roeAvg elig_stockdays=3286905 raw_cand=7244 burst_days=32 cand_days=1137 cand_total=5530
- FUNNEL point=seal_loose elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6257
- FUNNEL point=seal_strict elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6259
- FUNNEL point=seal_noseal elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1184 cand_total=6382

财报PIT口径：最新已披露pubDate≤信号日的值（fin_bs.csv.gz，代码sh.600000→sh600000对齐面板），无财报fail-closed剔除；主板股日覆盖epsTTM 0.9583/netProfit 0.9593/roeAvg 0.9365。价格/财报点在elig层改宇宙、分位重算；对照基准固定价≥3不变（控制变量）。

## 逐点结果（30种子中位；alpha为中位曲线周OLS对同档成本基准年化）

| 点 | 成本 | 终值中位 | p10/p90 | 回撤中位 | 段1/段2终值 | 周t | 超额t | 段1/段2 alpha(t) | 腿中位 |
|---|---|---|---|---|---|---|---|---|---|
| base | 0.25% | 3.5975 | 2.8639/5.0041 | -0.2471 | 1.7476/2.0519 | 2.327 | 2.263 | 0.1465(t1.60)/0.2271(t2.00) | 911 |
| base | 0.50% | 2.7307 | 2.1614/3.7849 | -0.2797 | 1.5217/1.7811 | 1.819 | 1.713 | 0.1036(t1.13)/0.1843(t1.61) | 911 |
| base | 1.00% | 1.5725 | 1.2294/2.1569 | -0.3617 | 1.1533/1.3421 | 0.818 | 0.641 | 0.0176(t0.19)/0.0986(t0.85) | 911 |
| price2.5 | 0.25% | 3.8527 | 2.9619/4.8794 | -0.2370 | 1.9362/1.9436 | 2.576 | 2.501 | 0.1799(t1.97)/0.2172(t2.10) | 917 |
| price2.5 | 0.50% | 2.8979 | 2.2131/3.6780 | -0.2561 | 1.6808/1.6823 | 2.028 | 1.910 | 0.1362(t1.50)/0.1720(t1.64) | 917 |
| price2.5 | 1.00% | 1.6368 | 1.2343/2.1393 | -0.3294 | 1.2666/1.2601 | 0.937 | 0.756 | 0.0485(t0.54)/0.0808(t0.76) | 917 |
| price3.5 | 0.25% | 3.1015 | 2.7698/4.0588 | -0.2574 | 1.8849/1.7338 | 2.152 | 2.000 | 0.1738(t1.91)/0.1508(t1.45) | 911 |
| price3.5 | 0.50% | 2.3297 | 2.0829/3.0614 | -0.2848 | 1.6336/1.4984 | 1.607 | 1.419 | 0.1290(t1.42)/0.1058(t1.01) | 911 |
| price3.5 | 1.00% | 1.3197 | 1.1769/1.7379 | -0.3518 | 1.2261/1.1154 | 0.530 | 0.269 | 0.0393(t0.43)/0.0175(t0.17) | 911 |
| price4.0 | 0.25% | 3.5068 | 2.7939/4.8467 | -0.2301 | 1.6859/2.0355 | 2.520 | 2.289 | 0.1380(t1.60)/0.2334(t2.28) | 906 |
| price4.0 | 0.50% | 2.6566 | 2.1070/3.6858 | -0.2481 | 1.4715/1.7610 | 1.960 | 1.725 | 0.0952(t1.11)/0.1886(t1.83) | 906 |
| price4.0 | 1.00% | 1.5231 | 1.1974/2.1308 | -0.2948 | 1.1206/1.3220 | 0.841 | 0.598 | 0.0098(t0.11)/0.0985(t0.95) | 906 |
| fin_epsTTM | 0.25% | 3.5528 | 2.7992/4.7465 | -0.1879 | 1.8434/1.8965 | 2.523 | 2.367 | 0.1641(t1.89)/0.2071(t2.08) | 879 |
| fin_epsTTM | 0.50% | 2.6975 | 2.1328/3.5819 | -0.1995 | 1.6130/1.6488 | 1.970 | 1.790 | 0.1229(t1.41)/0.1622(t1.61) | 879 |
| fin_epsTTM | 1.00% | 1.5541 | 1.2378/2.0389 | -0.2725 | 1.2332/1.2381 | 0.861 | 0.649 | 0.0401(t0.46)/0.0723(t0.69) | 879 |
| fin_netProfit | 0.25% | 3.3283 | 2.5832/3.8255 | -0.2098 | 1.7764/1.8271 | 2.413 | 2.221 | 0.1536(t1.80)/0.1972(t1.98) | 878 |
| fin_netProfit | 0.50% | 2.5235 | 1.9613/2.9346 | -0.2357 | 1.5554/1.5835 | 1.846 | 1.640 | 0.1123(t1.32)/0.1514(t1.50) | 878 |
| fin_netProfit | 1.00% | 1.4556 | 1.1302/1.7091 | -0.3046 | 1.1931/1.1893 | 0.744 | 0.503 | 0.0300(t0.35)/0.0612(t0.59) | 878 |
| fin_roeAvg | 0.25% | 3.0055 | 2.5064/4.1211 | -0.2132 | 1.8252/1.6430 | 2.177 | 1.959 | 0.1613(t1.81)/0.1527(t1.54) | 887 |
| fin_roeAvg | 0.50% | 2.2879 | 1.8992/3.1249 | -0.2311 | 1.5942/1.4373 | 1.631 | 1.392 | 0.1192(t1.33)/0.1093(t1.09) | 887 |
| fin_roeAvg | 1.00% | 1.3112 | 1.0900/1.7951 | -0.2866 | 1.2139/1.0980 | 0.531 | 0.255 | 0.0349(t0.39)/0.0193(t0.19) | 887 |
| seal_loose | 0.25% | 3.4575 | 2.9899/4.5395 | -0.2557 | 1.7476/1.9906 | 2.297 | 2.192 | 0.1465(t1.60)/0.2141(t1.94) | 911 |
| seal_loose | 0.50% | 2.6051 | 2.2595/3.4109 | -0.2824 | 1.5217/1.7230 | 1.774 | 1.626 | 0.1036(t1.13)/0.1687(t1.52) | 911 |
| seal_loose | 1.00% | 1.4796 | 1.2898/1.9259 | -0.3614 | 1.1533/1.2907 | 0.725 | 0.513 | 0.0176(t0.19)/0.0780(t0.70) | 911 |
| seal_strict | 0.25% | 3.5975 | 2.8639/5.0041 | -0.2471 | 1.7476/2.0519 | 2.327 | 2.263 | 0.1465(t1.60)/0.2271(t2.00) | 911 |
| seal_strict | 0.50% | 2.7307 | 2.1614/3.7849 | -0.2797 | 1.5217/1.7811 | 1.819 | 1.713 | 0.1036(t1.13)/0.1843(t1.61) | 911 |
| seal_strict | 1.00% | 1.5725 | 1.2294/2.1569 | -0.3617 | 1.1533/1.3421 | 0.818 | 0.641 | 0.0176(t0.19)/0.0986(t0.85) | 911 |
| seal_noseal | 0.25% | 3.3786 | 2.7576/4.1493 | -0.2700 | 1.7918/1.9377 | 2.164 | 2.102 | 0.1515(t1.77)/0.1968(t1.62) | 920 |
| seal_noseal | 0.50% | 2.5338 | 2.0667/3.1193 | -0.3000 | 1.5591/1.6821 | 1.652 | 1.546 | 0.1088(t1.27)/0.1499(t1.24) | 920 |
| seal_noseal | 1.00% | 1.4239 | 1.1599/1.7611 | -0.3698 | 1.1765/1.2609 | 0.628 | 0.428 | 0.0220(t0.26)/0.0573(t0.47) | 920 |

## 判定

1. **价格阈值**：2.5→2.8979、3.5→2.3297、4.0→2.6566（0.5%档，基准3.0→2.7307），非单调、无刀锋崩塌；3.5点最低（-14.7%）但周t仍1.607、两段alpha仍正。放宽到2.5终值最高只作邻域记录，不采纳（纪律价≥3不变，低价股*ST/流动性风险未核实）。
2. **财报不亏**：冻结引擎本无此过滤；新增PIT过滤后候选6258→5347/5498/5530，终值2.6975/2.5235/2.2879均不高于基准，回撤改善（-0.1995/-0.2357/-0.2311 vs -0.2797）、周t 1.970/1.846/1.631与基准1.819同量级。即「不亏」在本样本是降波不增益；不据此改冻结（改即新规则、需另行验证+分半门）。
3. **封死判定**：strict9.8%与基准逐位相同（候选6259 vs 6258、终值全等），loose9.0% 2.6051、noseal 2.5338（候选6382、腿920）——封死口径对结果影响≤7%，非结论支柱；但noseal含封涨停入场不可成交腿，仅作敏感性上界、不可执行。
4. **总判定**：三类参数邻域内无崩塌/翻号，62的样本内结论非单点刀锋；但这不改变其证据等级——样本内启发、无真样本外、2026段弱、滑点未核实（见4533/4539），纸面0/30照旧。邻域结果不升级为新规则，formal_pass=0，本项不涉及过线候选报告。

## 未核实与边界

- 全部样本内；9点同一样本同30种子、高度相关，非9次独立复现；点间差异含种子抽样噪声（p10–p90宽），未做点间差显著性检验（未核实）。
- 财报pubDate为披露日、未核实盘后披露时滞（信号t-1收盘用pubDate≤t-1，盘后披露可能晚一日可用，方向为轻微乐观）；fin_bs最新2026-11-02，2026Q3后财报缺失段沿用旧值。
- 封死判定用日线R+H/L近似，无盘口/封单量；真实滑点/排队未核实。逐年分解未做（未核实）。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 K=8 seeds=30 costs=0.25/0.5/1% neighbourhood_points=9+base (audit only, no adoption)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
PREREGISTERED points: price_floor=[2.5,3.5,4.0] fin=[epsTTM>0,netProfit>0,roeAvg>0 PIT elig fail-closed] seal=[loose9.0,strict9.8,noseal] base=floor3.0/nofin/seal9.5HL trials=9_perturbation+1_base
FIN_COVERAGE col=epsTTM mainboard_stockday_finite_share=0.9583 latest_pubDate=2026-11-02
FIN_COVERAGE col=netProfit mainboard_stockday_finite_share=0.9593 latest_pubDate=2026-11-02
FIN_COVERAGE col=roeAvg mainboard_stockday_finite_share=0.9365 latest_pubDate=2026-11-02
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
WEEKS n_ret=302 seg1=151 seg2=151
FUNNEL point=base elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6258
POINT point=base cost=0.0025 term_med=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1_term=1.7476 seg2_term=2.0519 week_t=2.327 excess_t=2.263 seg1_alpha=0.1465 seg1_t=1.60 seg2_alpha=0.2271 seg2_t=2.00 legs_med=911 defer_med=12
POINT point=base cost=0.0050 term_med=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_term=1.5217 seg2_term=1.7811 week_t=1.819 excess_t=1.713 seg1_alpha=0.1036 seg1_t=1.13 seg2_alpha=0.1843 seg2_t=1.61 legs_med=911 defer_med=12
POINT point=base cost=0.0100 term_med=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1_term=1.1533 seg2_term=1.3421 week_t=0.818 excess_t=0.641 seg1_alpha=0.0176 seg1_t=0.19 seg2_alpha=0.0986 seg2_t=0.85 legs_med=911 defer_med=12
FUNNEL point=price2.5 elig_stockdays=4011032 raw_cand=8779 burst_days=46 cand_days=1185 cand_total=6426
POINT point=price2.5 cost=0.0025 term_med=3.8527 p10=2.9619 p90=4.8794 dd_med=-0.2370 seg1_term=1.9362 seg2_term=1.9436 week_t=2.576 excess_t=2.501 seg1_alpha=0.1799 seg1_t=1.97 seg2_alpha=0.2172 seg2_t=2.10 legs_med=917 defer_med=9
POINT point=price2.5 cost=0.0050 term_med=2.8979 p10=2.2131 p90=3.6780 dd_med=-0.2561 seg1_term=1.6808 seg2_term=1.6823 week_t=2.028 excess_t=1.910 seg1_alpha=0.1362 seg1_t=1.50 seg2_alpha=0.1720 seg2_t=1.64 legs_med=917 defer_med=9
POINT point=price2.5 cost=0.0100 term_med=1.6368 p10=1.2343 p90=2.1393 dd_med=-0.3294 seg1_term=1.2666 seg2_term=1.2601 week_t=0.937 excess_t=0.756 seg1_alpha=0.0485 seg1_t=0.54 seg2_alpha=0.0808 seg2_t=0.76 legs_med=917 defer_med=9
FUNNEL point=price3.5 elig_stockdays=3778880 raw_cand=8082 burst_days=39 cand_days=1176 cand_total=6020
POINT point=price3.5 cost=0.0025 term_med=3.1015 p10=2.7698 p90=4.0588 dd_med=-0.2574 seg1_term=1.8849 seg2_term=1.7338 week_t=2.152 excess_t=2.000 seg1_alpha=0.1738 seg1_t=1.91 seg2_alpha=0.1508 seg2_t=1.45 legs_med=911 defer_med=17
POINT point=price3.5 cost=0.0050 term_med=2.3297 p10=2.0829 p90=3.0614 dd_med=-0.2848 seg1_term=1.6336 seg2_term=1.4984 week_t=1.607 excess_t=1.419 seg1_alpha=0.1290 seg1_t=1.42 seg2_alpha=0.1058 seg2_t=1.01 legs_med=911 defer_med=17
POINT point=price3.5 cost=0.0100 term_med=1.3197 p10=1.1769 p90=1.7379 dd_med=-0.3518 seg1_term=1.2261 seg2_term=1.1154 week_t=0.530 excess_t=0.269 seg1_alpha=0.0393 seg1_t=0.43 seg2_alpha=0.0175 seg2_t=0.17 legs_med=911 defer_med=17
FUNNEL point=price4.0 elig_stockdays=3639513 raw_cand=7688 burst_days=36 cand_days=1170 cand_total=5783
POINT point=price4.0 cost=0.0025 term_med=3.5068 p10=2.7939 p90=4.8467 dd_med=-0.2301 seg1_term=1.6859 seg2_term=2.0355 week_t=2.520 excess_t=2.289 seg1_alpha=0.1380 seg1_t=1.60 seg2_alpha=0.2334 seg2_t=2.28 legs_med=906 defer_med=16
POINT point=price4.0 cost=0.0050 term_med=2.6566 p10=2.1070 p90=3.6858 dd_med=-0.2481 seg1_term=1.4715 seg2_term=1.7610 week_t=1.960 excess_t=1.725 seg1_alpha=0.0952 seg1_t=1.11 seg2_alpha=0.1886 seg2_t=1.83 legs_med=906 defer_med=16
POINT point=price4.0 cost=0.0100 term_med=1.5231 p10=1.1974 p90=2.1308 dd_med=-0.2948 seg1_term=1.1206 seg2_term=1.3220 week_t=0.841 excess_t=0.598 seg1_alpha=0.0098 seg1_t=0.11 seg2_alpha=0.0985 seg2_t=0.95 legs_med=906 defer_med=16
FUNNEL point=fin_epsTTM elig_stockdays=3188121 raw_cand=7049 burst_days=33 cand_days=1141 cand_total=5347
POINT point=fin_epsTTM cost=0.0025 term_med=3.5528 p10=2.7992 p90=4.7465 dd_med=-0.1879 seg1_term=1.8434 seg2_term=1.8965 week_t=2.523 excess_t=2.367 seg1_alpha=0.1641 seg1_t=1.89 seg2_alpha=0.2071 seg2_t=2.08 legs_med=879 defer_med=8
POINT point=fin_epsTTM cost=0.0050 term_med=2.6975 p10=2.1328 p90=3.5819 dd_med=-0.1995 seg1_term=1.6130 seg2_term=1.6488 week_t=1.970 excess_t=1.790 seg1_alpha=0.1229 seg1_t=1.41 seg2_alpha=0.1622 seg2_t=1.61 legs_med=879 defer_med=8
POINT point=fin_epsTTM cost=0.0100 term_med=1.5541 p10=1.2378 p90=2.0389 dd_med=-0.2725 seg1_term=1.2332 seg2_term=1.2381 week_t=0.861 excess_t=0.649 seg1_alpha=0.0401 seg1_t=0.46 seg2_alpha=0.0723 seg2_t=0.69 legs_med=879 defer_med=8
FUNNEL point=fin_netProfit elig_stockdays=3279806 raw_cand=7190 burst_days=31 cand_days=1134 cand_total=5498
POINT point=fin_netProfit cost=0.0025 term_med=3.3283 p10=2.5832 p90=3.8255 dd_med=-0.2098 seg1_term=1.7764 seg2_term=1.8271 week_t=2.413 excess_t=2.221 seg1_alpha=0.1536 seg1_t=1.80 seg2_alpha=0.1972 seg2_t=1.98 legs_med=878 defer_med=3
POINT point=fin_netProfit cost=0.0050 term_med=2.5235 p10=1.9613 p90=2.9346 dd_med=-0.2357 seg1_term=1.5554 seg2_term=1.5835 week_t=1.846 excess_t=1.640 seg1_alpha=0.1123 seg1_t=1.32 seg2_alpha=0.1514 seg2_t=1.50 legs_med=878 defer_med=3
POINT point=fin_netProfit cost=0.0100 term_med=1.4556 p10=1.1302 p90=1.7091 dd_med=-0.3046 seg1_term=1.1931 seg2_term=1.1893 week_t=0.744 excess_t=0.503 seg1_alpha=0.0300 seg1_t=0.35 seg2_alpha=0.0612 seg2_t=0.59 legs_med=878 defer_med=3
FUNNEL point=fin_roeAvg elig_stockdays=3286905 raw_cand=7244 burst_days=32 cand_days=1137 cand_total=5530
POINT point=fin_roeAvg cost=0.0025 term_med=3.0055 p10=2.5064 p90=4.1211 dd_med=-0.2132 seg1_term=1.8252 seg2_term=1.6430 week_t=2.177 excess_t=1.959 seg1_alpha=0.1613 seg1_t=1.81 seg2_alpha=0.1527 seg2_t=1.54 legs_med=887 defer_med=4
POINT point=fin_roeAvg cost=0.0050 term_med=2.2879 p10=1.8992 p90=3.1249 dd_med=-0.2311 seg1_term=1.5942 seg2_term=1.4373 week_t=1.631 excess_t=1.392 seg1_alpha=0.1192 seg1_t=1.33 seg2_alpha=0.1093 seg2_t=1.09 legs_med=887 defer_med=4
POINT point=fin_roeAvg cost=0.0100 term_med=1.3112 p10=1.0900 p90=1.7951 dd_med=-0.2866 seg1_term=1.2139 seg2_term=1.0980 week_t=0.531 excess_t=0.255 seg1_alpha=0.0349 seg1_t=0.39 seg2_alpha=0.0193 seg2_t=0.19 legs_med=887 defer_med=4
FUNNEL point=seal_loose elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6257
POINT point=seal_loose cost=0.0025 term_med=3.4575 p10=2.9899 p90=4.5395 dd_med=-0.2557 seg1_term=1.7476 seg2_term=1.9906 week_t=2.297 excess_t=2.192 seg1_alpha=0.1465 seg1_t=1.60 seg2_alpha=0.2141 seg2_t=1.94 legs_med=911 defer_med=13
POINT point=seal_loose cost=0.0050 term_med=2.6051 p10=2.2595 p90=3.4109 dd_med=-0.2824 seg1_term=1.5217 seg2_term=1.7230 week_t=1.774 excess_t=1.626 seg1_alpha=0.1036 seg1_t=1.13 seg2_alpha=0.1687 seg2_t=1.52 legs_med=911 defer_med=13
POINT point=seal_loose cost=0.0100 term_med=1.4796 p10=1.2898 p90=1.9259 dd_med=-0.3614 seg1_term=1.1533 seg2_term=1.2907 week_t=0.725 excess_t=0.513 seg1_alpha=0.0176 seg1_t=0.19 seg2_alpha=0.0780 seg2_t=0.70 legs_med=911 defer_med=13
FUNNEL point=seal_strict elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1182 cand_total=6259
POINT point=seal_strict cost=0.0025 term_med=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1_term=1.7476 seg2_term=2.0519 week_t=2.327 excess_t=2.263 seg1_alpha=0.1465 seg1_t=1.60 seg2_alpha=0.2271 seg2_t=2.00 legs_med=911 defer_med=12
POINT point=seal_strict cost=0.0050 term_med=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_term=1.5217 seg2_term=1.7811 week_t=1.819 excess_t=1.713 seg1_alpha=0.1036 seg1_t=1.13 seg2_alpha=0.1843 seg2_t=1.61 legs_med=911 defer_med=12
POINT point=seal_strict cost=0.0100 term_med=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1_term=1.1533 seg2_term=1.3421 week_t=0.818 excess_t=0.641 seg1_alpha=0.0176 seg1_t=0.19 seg2_alpha=0.0986 seg2_t=0.85 legs_med=911 defer_med=12
FUNNEL point=seal_noseal elig_stockdays=3906323 raw_cand=8425 burst_days=42 cand_days=1184 cand_total=6382
POINT point=seal_noseal cost=0.0025 term_med=3.3786 p10=2.7576 p90=4.1493 dd_med=-0.2700 seg1_term=1.7918 seg2_term=1.9377 week_t=2.164 excess_t=2.102 seg1_alpha=0.1515 seg1_t=1.77 seg2_alpha=0.1968 seg2_t=1.62 legs_med=920 defer_med=1
POINT point=seal_noseal cost=0.0050 term_med=2.5338 p10=2.0667 p90=3.1193 dd_med=-0.3000 seg1_term=1.5591 seg2_term=1.6821 week_t=1.652 excess_t=1.546 seg1_alpha=0.1088 seg1_t=1.27 seg2_alpha=0.1499 seg2_t=1.24 legs_med=920 defer_med=1
POINT point=seal_noseal cost=0.0100 term_med=1.4239 p10=1.1599 p90=1.7611 dd_med=-0.3698 seg1_term=1.1765 seg2_term=1.2609 week_t=0.628 excess_t=0.428 seg1_alpha=0.0220 seg1_t=0.26 seg2_alpha=0.0573 seg2_t=0.47 legs_med=920 defer_med=1
REPLICA_OK base term_med_cost05=2.7307 cand=6258/1182 (4533)
TRIALS perturbation_points=9 (price3+fin3+seal3) + base_replica=1; each 30seeds x 3costs; no threshold scan, no adoption
NOTE fin filter absent in frozen engine; fin points ADD PIT filter at elig level (ranks recomputed), missing fin fail-closed; price points recompute ranks; bench control fixed >=3
formal_pass=0 (neighbourhood sensitivity audit only; no new parameter adopted, frozen 62 unchanged, paper 0/30)
```
