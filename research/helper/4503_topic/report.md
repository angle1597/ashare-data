# 4503 548事件后逐日收益曲线（入场后第1–10日）

机制一句：若548收益是披露后数日内的信息扩散漂移，累计净收益应逐步兑现并在某日后增量趋零（平台）；若第1日即兑现大部，5日持有主要承担噪声；若第6–10日增量仍显著为正，冻结5日可能截断漂移。本项只描述曲线、判定兑现时点与持有5日是否平台，**不扫持有期选最优**：事后按曲线改持有期＝新试验，须另计试验并过五线＋代码末位奇偶分半；冻结规则不变，formal_pass=0，纸面候选标签不变。

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组（主板等权＋同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 548事件153笔（69事件日，独立入场周38，入场2021-05-06~2026-11-02；曲线每k均n=153、无缺失）；冻结组合基线30种子腿中位29；新试0（描述性曲线，k=1..10事先写明） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板（548事件构造同4486/4492/4498），点时isST<0.5剔真实ST，含面板内退市股（3446股） | pubDate后首交易日t开盘入场；第k日＝t+k-1收盘（第5日＝t+4＝冻结离场日，assert与冻结腿收益逐笔相等），跌停顺延至首个可卖日（上限+60；顺延笔数k1=2、k10=2、其余0），封涨停不可买、昨收≥3；曲线为事件层（153笔全取、允许重叠），非顺序单槽组合 | 冻结终值扣0.25%/0.5%/1%＝2.0577/1.9259/1.6865；事件累计净收益均值/中位（k5）0.0322/0.0150、0.0297/0.0125、0.0247/0.0075，（k10）0.0401/0.0285、0.0376/0.0260、0.0326/0.0210 | 冻结基线扣0.5%终值中位1.9259、p10 1.7610、p90 2.4331（assert复现） | -0.0914（冻结基线种子中位） | 冻结终值1.3065/1.4433；曲线k5净均值/中位：2021-23（n=86）0.0416/0.0230、2024-26（n=67）0.0143/0.0034；k10：0.0433/0.0332、0.0302/0.0158；第6-10日增量均值0.0017 vs 0.0159 | 冻结年因子中位y2021~2026＝1.1823/1.0574/1.0107/1.1193/1.1096/1.1661；曲线k5净均值逐年（n=14/26/46/18/15/34）0.0169/0.1071/0.0122/0.0164/0.0066/0.0166，k10净均值0.0306/0.0846/0.0239/0.0104/0.0526/0.0308 | 冻结组合周t=2.217（302周）；曲线累计净收益周t（入场周等权，38周）k5=3.009、k7=3.790、k10=2.985；第2-5日增量周t=3.025，第6-10日增量周t=1.568 | 同入场日主板等权（合格股均值2850只/事件，同顺延规则）累计均值k5=0.0207、k10=0.0284；同期随机（每事件同日合格股抽一，2000种子）种子均值中位k5=0.0205、k10=0.0281；配对差（事件-等权）均值k5=0.0140（周t=2.274）、k6峰值0.0166、k10=0.0142（周t=2.052），第6-10日差值增量均值0.0003（周t=1.015） | 未核实（同一样本描述性曲线，无真样本外） | 超额收益（对同日主板等权）第5日已兑现至第10日的0.982、第6-10日差值增量≈0，超额口径持有5日基本平台；但绝对收益第6日还有+0.0079一跳、均值/中位峰值在第7日，且两段兑现时点相反（前段第5日后回吐、后段第5日后才兑现），平台时点不稳定，不据此改持有期；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2017-1215/4503_topic && python3 run.py > output.txt`（已实跑exit=0，约5秒；只读本地18w-work面板+fin_bs）

## 逐日曲线（扣0.5%累计净收益；增量为毛收益百分点差，成本只在离场扣一次）

| k | 累计均值 | 累计中位 | p10 | p90 | 胜率 | 逐日增量均值 | 增量中位 | 增量周t | 同日等权均值 | 随机种子均值中位 | 差值均值 | 差值周t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.0019 | 0.0014 | -0.0326 | 0.0382 | 0.542 | 0.0069 | 0.0064 | 1.242 | 0.0034 | 0.0033 | 0.0035 | 0.299 |
| 2 | 0.0110 | 0.0051 | -0.0316 | 0.0640 | 0.523 | 0.0091 | 0.0070 | 2.189 | 0.0074 | 0.0072 | 0.0086 | 1.589 |
| 3 | 0.0187 | 0.0112 | -0.0275 | 0.0813 | 0.621 | 0.0077 | 0.0049 | 3.118 | 0.0137 | 0.0135 | 0.0100 | 2.659 |
| 4 | 0.0246 | 0.0108 | -0.0347 | 0.1038 | 0.660 | 0.0060 | 0.0026 | 2.061 | 0.0174 | 0.0172 | 0.0122 | 2.637 |
| 5 | 0.0297 | 0.0125 | -0.0302 | 0.1086 | 0.634 | 0.0050 | 0.0030 | 0.384 | 0.0207 | 0.0205 | 0.0140 | 2.274 |
| 6 | 0.0375 | 0.0238 | -0.0277 | 0.1095 | 0.673 | 0.0079 | 0.0087 | 2.006 | 0.0259 | 0.0257 | 0.0166 | 2.448 |
| 7 | 0.0392 | 0.0307 | -0.0286 | 0.1226 | 0.712 | 0.0017 | 0.0017 | 0.796 | 0.0282 | 0.0279 | 0.0160 | 2.662 |
| 8 | 0.0388 | 0.0244 | -0.0322 | 0.1228 | 0.680 | -0.0005 | 0.0000 | 0.206 | 0.0301 | 0.0298 | 0.0137 | 2.216 |
| 9 | 0.0376 | 0.0256 | -0.0390 | 0.1120 | 0.719 | -0.0012 | -0.0019 | 0.156 | 0.0294 | 0.0292 | 0.0132 | 2.105 |
| 10 | 0.0376 | 0.0260 | -0.0392 | 0.1123 | 0.719 | 0.0000 | -0.0009 | 0.757 | 0.0284 | 0.0281 | 0.0142 | 2.052 |

## 读法

1. **兑现时点：第2–6日，不是第1日、也不是拖到第10日。** 第1日累计净均值仅0.0019（占第10日均值份额0.051、差值周t=0.299），披露后首日几乎没兑现；第2–5日增量合计均值0.0277（中位0.0141、周t=3.025）是主兑现段，第6日再增0.0079（中位0.0087、周t=2.006）；第7日增0.0017后第8–10日增量均值-0.0005/-0.0012/0.0000，绝对曲线峰值在第7日（均值0.0392、中位0.0307、胜率0.712），第10日0.0376/0.0260。第5日累计占第10日均值份额0.789、占峰值0.756——绝对口径5日未完全平台，平台约在第6–7日。
2. **但第6日后的绝对增量大半是市场漂移、不是事件超额。** 同日主板等权累计均值k5=0.0207→k10=0.0284，同期随机种子均值中位0.0205→0.0281，与等权几乎重合（对照构造自洽）；配对差均值k5=0.0140、k6峰值0.0166、k10=0.0142，第6–10日差值增量均值0.0003（中位0.0003、周t=1.015），第5日差值已是第10日的0.982。即超额口径持有5日基本平台、第6日差值小峰后走平；绝对口径的第6日一跳与等权同日上行同步。注意周等权口径下第6–10日增量周均值0.0187（差值0.0113），远大于事件均值0.0079（差值0.0003）——38个入场周、周内事件数悬殊，周等权估计不稳定，周t（1.568/1.015）均不显著为正，平台判定只能说「未检出显著延续」，不能说「证明为零」。
3. **两段兑现时点相反，平台时点不稳定。** 2021-23（n=86）k5净均值0.0416、差值0.0215，第6–10日增量仅0.0017、差值回落到k10的0.0142（第5日后回吐）；2024-26（n=67）k5净均值0.0143、差值仅0.0043，第6–10日增量0.0159、差值升到0.0142（第5日后才兑现）。逐年第6–10日增量均值从2022年-0.0225到2025年+0.0460符号翻转。全样本「超额5日平台」是两段平均的结果，不是各段共同规律；据此延长或缩短持有期都是事后选持有期＝新试验，须另计试验并过五线＋代码末位奇偶分半，本项不改冻结5日。
4. **均值远高于中位、靠右尾。** k5累计净均值0.0297 vs 中位0.0125（p10 -0.0302、p90 0.1086、胜率0.634），k10均值0.0376 vs 中位0.0260；差值中位k5仅0.0013、k10 0.0044，远小于差值均值0.0140/0.0142。曲线形状是少数大赢家拉动的平均漂移，典型一笔的兑现更慢更弱，与4498取舍运气结论一致。

## 未核实与边界

- 曲线为事件层全取153笔（允许重叠、同日多事件全计），不是顺序单槽组合；组合层终值/回撤/两段/逐年见P2表冻结基线行（assert复现1.9259），两者不可混读。
- 对照组等权/随机用同入场日合格股（PIT非ST、昨收≥3、开盘未封涨停）与同一跌停顺延规则；等权为分数等权，整手取整/滑点未核实。事件股本身未从对照池剔除（占比约1/2850，影响可忽略但未做剔除版）。
- pubDate盘中披露时刻、财报重述回写泄露、封涨/跌停日线近似、精确复权/分红均未核实（沿用4486/4492/4498边界）；滚动样本外未核实。独立入场周仅38，周t自由度小。
- 本项为描述性审计、无新策略格、新试0；任何据曲线改持有期的动作须另计试验并过五线＋分半后才可报候选。正式主线仍0，548 paper-only冻结不变。

formal_pass=0

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 descriptive curve k=1..10 prespecified, no holding-period scanning/selection
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard(via 548 event construction as 4486/4492/4498) PIT_isST<0.5 incl_delisted_in_panel
EVENTS548 total=153 days=69 events_per_day_max=13
ENTRY_WEEKS independent_entry_weeks=38 entry_span=2021-05-06..2026-11-02
CELL frozen_baseline30 term_c025=2.0577 term_c05=1.9259 term_c10=1.6865 p10=1.7610 p90=2.4331 dd_med=-0.0914 seg1_2021_23=1.3065 seg2_2024_26=1.4433 week_t=2.217 nweeks=302 legs_med=29 y2021=1.1823 y2022=1.0574 y2023=1.0107 y2024=1.1193 y2025=1.1096 y2026=1.1661
REPLICA_OK 548 baseline30 term_c05=1.9259
CURVE_SETUP day5_equals_frozen_leg_r=1 elig_per_event_mean=2850 min=2665 max=2938 n_by_k=153/153/153/153/153/153/153/153/153/153 deferred_by_k=2/0/0/0/0/0/0/0/0/2 missing_by_k=0/0/0/0/0/0/0/0/0/0
CURVE k=1 n=153 cum_net05_mean=0.0019 cum_net05_med=0.0014 cum_gross_mean=0.0069 cum_gross_med=0.0064 p10_net05=-0.0326 p90_net05=0.0382 win_net05=0.542 inc_mean=0.0069 inc_med=0.0064 inc_week_t=1.242 cum_week_t=-0.103 nweeks=38 ew_mean=0.0034 ew_med=0.0064 rand_seedmean_med=0.0033 rand_seedmean_p10=0.0008 rand_seedmean_p90=0.0059 diff_vs_ew_mean=0.0035 diff_vs_ew_med=0.0047 diff_week_t=0.299 diff_event_t=1.940
CURVE k=2 n=153 cum_net05_mean=0.0110 cum_net05_med=0.0051 cum_gross_mean=0.0160 cum_gross_med=0.0101 p10_net05=-0.0316 p90_net05=0.0640 win_net05=0.523 inc_mean=0.0091 inc_med=0.0070 inc_week_t=2.189 cum_week_t=1.697 nweeks=38 ew_mean=0.0074 ew_med=0.0055 rand_seedmean_med=0.0072 rand_seedmean_p10=0.0035 rand_seedmean_p90=0.0111 diff_vs_ew_mean=0.0086 diff_vs_ew_med=0.0017 diff_week_t=1.589 diff_event_t=3.150
CURVE k=3 n=153 cum_net05_mean=0.0187 cum_net05_med=0.0112 cum_gross_mean=0.0237 cum_gross_med=0.0162 p10_net05=-0.0275 p90_net05=0.0813 win_net05=0.621 inc_mean=0.0077 inc_med=0.0049 inc_week_t=3.118 cum_week_t=3.394 nweeks=38 ew_mean=0.0137 ew_med=0.0109 rand_seedmean_med=0.0135 rand_seedmean_p10=0.0092 rand_seedmean_p90=0.0182 diff_vs_ew_mean=0.0100 diff_vs_ew_med=0.0032 diff_week_t=2.659 diff_event_t=3.224
CURVE k=4 n=153 cum_net05_mean=0.0246 cum_net05_med=0.0108 cum_gross_mean=0.0296 cum_gross_med=0.0158 p10_net05=-0.0347 p90_net05=0.1038 win_net05=0.660 inc_mean=0.0060 inc_med=0.0026 inc_week_t=2.061 cum_week_t=3.517 nweeks=38 ew_mean=0.0174 ew_med=0.0177 rand_seedmean_med=0.0172 rand_seedmean_p10=0.0122 rand_seedmean_p90=0.0226 diff_vs_ew_mean=0.0122 diff_vs_ew_med=0.0040 diff_week_t=2.637 diff_event_t=3.108
CURVE k=5 n=153 cum_net05_mean=0.0297 cum_net05_med=0.0125 cum_gross_mean=0.0347 cum_gross_med=0.0175 p10_net05=-0.0302 p90_net05=0.1086 win_net05=0.634 inc_mean=0.0050 inc_med=0.0030 inc_week_t=0.384 cum_week_t=3.009 nweeks=38 ew_mean=0.0207 ew_med=0.0219 rand_seedmean_med=0.0205 rand_seedmean_p10=0.0147 rand_seedmean_p90=0.0264 diff_vs_ew_mean=0.0140 diff_vs_ew_med=0.0013 diff_week_t=2.274 diff_event_t=2.891
CURVE k=6 n=153 cum_net05_mean=0.0375 cum_net05_med=0.0238 cum_gross_mean=0.0425 cum_gross_med=0.0288 p10_net05=-0.0277 p90_net05=0.1095 win_net05=0.673 inc_mean=0.0079 inc_med=0.0087 inc_week_t=2.006 cum_week_t=3.320 nweeks=38 ew_mean=0.0259 ew_med=0.0253 rand_seedmean_med=0.0257 rand_seedmean_p10=0.0194 rand_seedmean_p90=0.0323 diff_vs_ew_mean=0.0166 diff_vs_ew_med=0.0071 diff_week_t=2.448 diff_event_t=3.216
CURVE k=7 n=153 cum_net05_mean=0.0392 cum_net05_med=0.0307 cum_gross_mean=0.0442 cum_gross_med=0.0357 p10_net05=-0.0286 p90_net05=0.1226 win_net05=0.712 inc_mean=0.0017 inc_med=0.0017 inc_week_t=0.796 cum_week_t=3.790 nweeks=38 ew_mean=0.0282 ew_med=0.0293 rand_seedmean_med=0.0279 rand_seedmean_p10=0.0215 rand_seedmean_p90=0.0353 diff_vs_ew_mean=0.0160 diff_vs_ew_med=0.0060 diff_week_t=2.662 diff_event_t=3.216
CURVE k=8 n=153 cum_net05_mean=0.0388 cum_net05_med=0.0244 cum_gross_mean=0.0438 cum_gross_med=0.0294 p10_net05=-0.0322 p90_net05=0.1228 win_net05=0.680 inc_mean=-0.0005 inc_med=0.0000 inc_week_t=0.206 cum_week_t=3.292 nweeks=38 ew_mean=0.0301 ew_med=0.0278 rand_seedmean_med=0.0298 rand_seedmean_p10=0.0228 rand_seedmean_p90=0.0375 diff_vs_ew_mean=0.0137 diff_vs_ew_med=0.0038 diff_week_t=2.216 diff_event_t=2.687
CURVE k=9 n=153 cum_net05_mean=0.0376 cum_net05_med=0.0256 cum_gross_mean=0.0426 cum_gross_med=0.0306 p10_net05=-0.0390 p90_net05=0.1120 win_net05=0.719 inc_mean=-0.0012 inc_med=-0.0019 inc_week_t=0.156 cum_week_t=3.326 nweeks=38 ew_mean=0.0294 ew_med=0.0269 rand_seedmean_med=0.0292 rand_seedmean_p10=0.0217 rand_seedmean_p90=0.0370 diff_vs_ew_mean=0.0132 diff_vs_ew_med=0.0031 diff_week_t=2.105 diff_event_t=2.432
CURVE k=10 n=153 cum_net05_mean=0.0376 cum_net05_med=0.0260 cum_gross_mean=0.0426 cum_gross_med=0.0310 p10_net05=-0.0392 p90_net05=0.1123 win_net05=0.719 inc_mean=0.0000 inc_med=-0.0009 inc_week_t=0.757 cum_week_t=2.985 nweeks=38 ew_mean=0.0284 ew_med=0.0260 rand_seedmean_med=0.0281 rand_seedmean_p10=0.0204 rand_seedmean_p90=0.0365 diff_vs_ew_mean=0.0142 diff_vs_ew_med=0.0044 diff_week_t=2.052 diff_event_t=2.369
COST_CURVE cost=0.0025 k1_mean=0.0044/med=0.0039 k3_mean=0.0212/med=0.0137 k5_mean=0.0322/med=0.0150 k7_mean=0.0417/med=0.0332 k10_mean=0.0401/med=0.0285
COST_CURVE cost=0.0050 k1_mean=0.0019/med=0.0014 k3_mean=0.0187/med=0.0112 k5_mean=0.0297/med=0.0125 k7_mean=0.0392/med=0.0307 k10_mean=0.0376/med=0.0260
COST_CURVE cost=0.0100 k1_mean=-0.0031/med=-0.0036 k3_mean=0.0137/med=0.0062 k5_mean=0.0247/med=0.0075 k7_mean=0.0342/med=0.0257 k10_mean=0.0326/med=0.0210
PLATEAU inc_k1 mean=0.0069 med=0.0064 week_t=1.242 nweeks=38
PLATEAU inc_k2_5 mean=0.0277 med=0.0141 week_t=3.025 nweeks=38
PLATEAU inc_k6_10 mean=0.0079 med=0.0095 week_t=1.568 nweeks=38
PLATEAU inc_k2_10 mean=0.0357 med=0.0230 week_t=2.971 nweeks=38
PLATEAU diff_share_k5_of_k10_mean=0.982 diff_peak_k=6 diff_peak_mean=0.0166 inc6_10_weekmean=0.0187 diff_inc6_10_weekmean=0.0113 (weekmean=mean of weekly means, may differ in sign from event mean under weekly equal weighting)
PLATEAU peak_k_mean=7 peak_mean_net05=0.0392 peak_k_med=7 peak_med_net05=0.0307 k5_mean_net05=0.0297 k10_mean_net05=0.0376 k5_med_net05=0.0125 k10_med_net05=0.0260 share_k1_of_k10_mean=0.051 share_k5_of_k10_mean=0.789 share_k5_of_peak_mean=0.756
PLATEAU diff_inc_k6_10 mean=0.0003 med=0.0003 week_t=1.015 nweeks=38
PLATEAU diff_cum_k5 mean=0.0140 med=0.0013 week_t=2.274 nweeks=38
PLATEAU diff_cum_k10 mean=0.0142 med=0.0044 week_t=2.052 nweeks=38
SEG_CURVE seg1_2021_23 n=86 k1_mean_net05=0.0014/med=0.0008 k3_mean_net05=0.0226/med=0.0113 k5_mean_net05=0.0416/med=0.0230 k7_mean_net05=0.0492/med=0.0384 k10_mean_net05=0.0433/med=0.0332 inc6_10_mean=0.0017 diff_k5_mean=0.0215 diff_k10_mean=0.0142
SEG_CURVE seg2_2024_26 n=67 k1_mean_net05=0.0025/med=0.0014 k3_mean_net05=0.0137/med=0.0100 k5_mean_net05=0.0143/med=0.0034 k7_mean_net05=0.0265/med=0.0152 k10_mean_net05=0.0302/med=0.0158 inc6_10_mean=0.0159 diff_k5_mean=0.0043 diff_k10_mean=0.0142
YEAR_CURVE y2021 n=14 k1_mean_net05=-0.0104 k5_mean_net05=0.0169 k5_med_net05=0.0060 k10_mean_net05=0.0306 k10_med_net05=0.0309 inc6_10_mean=0.0137
YEAR_CURVE y2022 n=26 k1_mean_net05=0.0100 k5_mean_net05=0.1071 k5_med_net05=0.0897 k10_mean_net05=0.0846 k10_med_net05=0.0834 inc6_10_mean=-0.0225
YEAR_CURVE y2023 n=46 k1_mean_net05=0.0002 k5_mean_net05=0.0122 k5_med_net05=0.0068 k10_mean_net05=0.0239 k10_med_net05=0.0226 inc6_10_mean=0.0118
YEAR_CURVE y2024 n=18 k1_mean_net05=0.0053 k5_mean_net05=0.0164 k5_med_net05=0.0101 k10_mean_net05=0.0104 k10_med_net05=0.0109 inc6_10_mean=-0.0060
YEAR_CURVE y2025 n=15 k1_mean_net05=0.0058 k5_mean_net05=0.0066 k5_med_net05=0.0027 k10_mean_net05=0.0526 k10_med_net05=0.0180 inc6_10_mean=0.0460
YEAR_CURVE y2026 n=34 k1_mean_net05=-0.0004 k5_mean_net05=0.0166 k5_med_net05=-0.0067 k10_mean_net05=0.0308 k10_med_net05=0.0204 inc6_10_mean=0.0142
NOTE curve is event-level (all 153 events, overlapping allowed), not the sequential single-slot portfolio; frozen portfolio numbers are CELL frozen_baseline30
NOTE increments are gross pp differences (cost deducted once at exit); cum_net at each k assumes exit at k paying full cost
NOTE control EW/random use same entry-day eligibility and same exit_k deferral rule; EW is fractional equal weight, lot rounding/slippage unverified
NOTE ex-post choice of holding period from this curve = new trial, requires five-line + odd/even split-half before any candidate claim; frozen 5-day rule unchanged
NOTE pubDate intraday time unverified; restatement write-back leakage unverified (4486 boundary); rolling OOS unverified
formal_pass=0 (descriptive post-event curve audit only; frozen paper-only 548 unchanged)
```
