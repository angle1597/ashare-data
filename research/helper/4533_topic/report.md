# 4533 62种子段间持续性成本稳健审计（续4528：30种子段1-段2 alpha/终值相关在0.25/0.5/1%三档与Spearman）

机制一句：4528在扣0.5%档得段1-段2 alpha相关+0.011判定种子好坏无跨段持续性；本项复用4528的62引擎（K=8冻结、30种子、段分割2023-12-29），在0.25/0.5/1%三档成本下逐档算段1 vs 段2的alpha年化/t_alpha/段终值（段内复利）跨30种子Pearson+Spearman相关，附置换p（20000次、固定种子4533、同一置换联合9组合族wise）与解析t p（df=28，n=30），判定"无持续性"是否成本档一致；样本内敏感性不采纳，formal_pass=0，不改冻结。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）；8槽30种子×三档成本逐种子段回归，周收益302周（段1 151周/段2 151周）；闭仓腿中位911（assert三档腿数/占用逐种子完全相同）；相关9组合（3档×alpha/t/段终值）Pearson+Spearman，置换20000次（种子4533，联合置换），无新规则搜索 | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年；段1=2021-23、段2=2024-26，段分割2023-12-29 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0、价≥3；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除），8槽等权随机抽取、单槽权重1/8、空槽现金收益0，爆发日raw>20弃权、已持同票剔除，其余冻结；成本=每腿往返扣减（离场槽资本×(毛因子−cost)），alpha对同档成本基准 | 8槽终值中位3.5975/2.7307/1.5725；段间alpha Pearson −0.0026/+0.0110/+0.0379、Spearman +0.0505/+0.0518/+0.0505（见下表） | 扣0.5%终值中位2.7307（p10 2.1614/p90 3.7849）；0.25%档3.5975（2.8639/5.0041）、1%档1.5725（1.2294/2.1569），assert复现4528 | 中位-0.2471/-0.2797/-0.3617（0.25/0.5/1%档） | 段终值中位段1 1.7476/1.5217/1.1533、段2 2.0519/1.7811/1.3421；段alpha年化中位段1 0.1450/0.1022/0.0164、段2 0.2275/0.1829/0.0937；段t中位段1 1.55/1.08/0.17、段2 1.79/1.43/0.72 | 年因子中位（0.5%档）2021~2026：1.1985/1.1892/1.0966/1.1323/1.6752/0.9298（0.25%档1.2443/1.2546/1.1531/1.1812/1.7703/0.9718；1%档1.1121/1.0682/0.9917/1.0416/1.4998/0.8501） | 中位曲线周t 2.327/1.819/0.818（0.25/0.5/1%档，302周，描述性） | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434 assert复现；三档终值1.2898/1.2434/1.1554）；周超额差值t 2.263/1.713/0.641；同期随机=候选内30种子分布，持续性零分布=段2种子标签置换 | 不适用（同一样本段间持续性审计，段1→段2无重叠但非滚动样本外，滚动样本外未核实） | 无持续性三档一致：9组合Pearson全在−0.047~+0.038、Spearman全在+0.013~+0.076，置换p双侧全≥0.68、族wise p=0.96（Pearson）/0.88（Spearman），4528的+0.011精确复现（+0.0110）且非0.5%档特例；但n=30的Fisher 95%CI宽约±0.36，中等真实持续性（ρ≈0.3）未核实、无法排除，样本内敏感性不采纳、冻结8槽不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-2117/4533_topic && python3 run.py > output.txt`（已实跑exit=0，约19~29秒；只读本地18w-work面板；置换固定种子4533）

对账（4528）：REPLICA_OK三行——基准毛1.3380/0.5%档1.2434；8槽终值中位三档3.5975/2.7307/1.5725；0.5%档段间alpha Pearson=+0.0110，四舍五入+0.011，与4528 SEG1SEG2一致（assert |r−0.011|<0.0005）。脚本assert全部复现，无不符。

## 段间相关结果（n=30种子；段1=2021-23、段2=2024-26；alpha/t为周OLS对同档成本基准、段151/151周；段终值段2=全期/段1）

| 成本档 | 指标 | Pearson r | 置换p双侧 | 解析p（t,df=28） | Fisher 95%CI | Spearman ρ | 置换p双侧 | 解析p |
|---|---|---|---|---|---|---|---|---|
| 0.25% | alpha年化 | −0.0026 | 0.9873 | 0.9891 | [−0.363,+0.358] | +0.0505 | 0.7873 | 0.7910 |
| 0.25% | t_alpha | +0.0276 | 0.8848 | 0.8847 | [−0.336,+0.384] | +0.0759 | 0.6836 | 0.6903 |
| 0.25% | 段终值 | −0.0468 | 0.8111 | 0.8061 | [−0.400,+0.319] | +0.0194 | 0.9173 | 0.9191 |
| 0.5% | alpha年化 | +0.0110 | 0.9541 | 0.9539 | [−0.351,+0.370] | +0.0518 | 0.7812 | 0.7856 |
| 0.5% | t_alpha | +0.0209 | 0.9152 | 0.9125 | [−0.342,+0.378] | +0.0260 | 0.8901 | 0.8914 |
| 0.5% | 段终值 | −0.0326 | 0.8689 | 0.8641 | [−0.388,+0.332] | +0.0340 | 0.8553 | 0.8583 |
| 1% | alpha年化 | +0.0379 | 0.8459 | 0.8424 | [−0.327,+0.393] | +0.0505 | 0.7864 | 0.7910 |
| 1% | t_alpha | +0.0167 | 0.9318 | 0.9302 | [−0.346,+0.375] | +0.0127 | 0.9483 | 0.9470 |
| 1% | 段终值 | −0.0042 | 0.9828 | 0.9824 | [−0.364,+0.357] | +0.0443 | 0.8142 | 0.8163 |

补充：log段终值Pearson三档−0.0102/+0.0037/+0.0314（解析p≥0.87），Spearman与段终值相同（单调变换）；置换p与解析p逐格接近（最大差约0.007），零分布近似无争议。族wise（同一置换联合9组合、max|r|）：Pearson最大|r|=0.0468（0.25%段终值）、p=0.9647，置换max中位0.1750/p90 0.3450；Spearman最大|ρ|=0.0759（0.25% t）、p=0.8811，置换max中位0.1755/p90 0.3491——观测最大值甚至低于零分布下max的中位。n=30零分布Pearson标准差≈0.186、双侧5%临界|r|=0.361，9组合无一接近。

成本档一致性：alpha Pearson三档−0.0026/+0.0110/+0.0379（极差0.041）、Spearman +0.0505/+0.0518/+0.0505（极差0.001）；t Pearson +0.0276/+0.0209/+0.0167（极差0.011）、Spearman +0.0759/+0.0260/+0.0127（极差0.063）；段终值Pearson −0.0468/−0.0326/−0.0042（极差0.043）、Spearman +0.0194/+0.0340/+0.0443（极差0.025）。符号小幅翻转（alpha/段终值Pearson）但量级全在零附近，翻转本身即零相关噪声特征。描述性四分位核对：段1 alpha顶8 vs 底8的段2 alpha中位三档0.2467 vs 0.2275/0.2032 vs 0.1829/0.1161 vs 0.0937（顶8略高约0.02），段1顶8∩段2顶8重叠3/3/2个（独立期望2.13）——方向与Spearman小正值一致，量级在置换噪声内，不作持续性证据。

关键限定——三档不是三次独立复现：同一30种子同一选股（assert腿数/占用逐种子三档完全相同），成本只改每腿拖累与同档基准；逐种子指标跨档相关极高（alpha段1/段2的0.25% vs 1% Pearson +0.998/+0.995、t +0.973/+0.971、段终值 +0.998/+0.993，Spearman≥0.966）。故"三档一致"证明的是结论对成本拖累的机械扰动稳健、非0.5%档的偶然对齐（成本拖累的种子间异质性——腿数/时点差异——未制造或掩盖持续性），但不增加独立样本量，证据强度仍是n=30一段间相关。

## 判定

1. **无持续性成本档一致**：0.25/0.5/1%三档×alpha/t/段终值9组合Pearson |r|≤0.047、Spearman |ρ|≤0.076，置换p双侧全≥0.68，族wise p=0.96/0.88；4528的0.5%档+0.011不是该档特例，低成本档（alpha水平最高、t中位段1/段2达1.55/1.79）与高成本档（alpha近零）同样无段间相关。种子段1好坏对段2无可测预测力，与4523"左尾是选票运气"、4528"事前不可识别"一致，成本口径不改变判定。
2. **不据此做任何种子挑选/加权**：段1顶8的段2微弱优势（alpha中位+约0.02、顶8重叠3/8）与ρ≈+0.05同量级、远在噪声内；按段1表现选种子在本样本无依据。不改规则、不改冻结8槽，样本内敏感性不采纳，formal_pass=0，本项不涉及过线候选报告。
3. **功效边界**：n=30下Fisher 95%CI半宽约0.36，真实ρ=0.3量级的中等持续性未核实、无法排除；"无持续性"应读作"无可测持续性、点估计全贴零"，非证明ρ严格为0。多种子（>30）或多段切分可收窄CI，本项未做（任务限定30种子两段）。

## 未核实与边界

- 同一样本敏感性：全部数字样本内，样本外未核实；爆发日变体样本内启发、无真样本外。段切分仅2023年末一刀，其他切分点未核实（未扫切分点，避免事后挑选）。
- 三档同种子同选股、指标跨档相关≥0.97：三档一致为机械稳健性而非独立复现（见上）。置换零假设=段2种子标签可交换；解析p/Fisher CI假设近似二元正态（Spearman解析p为t近似），与置换p接近故结论不依赖该假设。
- OLS t未做自相关/异方差修正；成本模型每腿固定往返扣减，真实滑点/封单排队未核实。段终值Pearson对右偏敏感，已附log段终值核对（结论相同）。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 K=8 frozen seeds=30 costs=0.25/0.5/1% (persistence cost-robustness audit, no new rule search)
WINDOW 2021-01-04..2026-11-30 days=1431 entry_days=1430 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
BENCH_FUNNEL elig_stockdays=4093668 per_day_mean=2860.7 min=2571 max=2996
BENCH_TURNOVER total_oneway=14.6553 months=71 method=monthly_oneway_4473
BENCH rate=0.0000 term=1.3380 dd=-0.3055 seg1=1.2009 seg2=1.1141
BENCH rate=0.0025 term=1.2898 dd=-0.3088 seg1=1.1793 seg2=1.0938
BENCH rate=0.0050 term=1.2434 dd=-0.3120 seg1=1.1580 seg2=1.0738
BENCH rate=0.0100 term=1.1554 dd=-0.3185 seg1=1.1165 seg2=1.0348
REPLICA_OK bench gross=1.3380 cost05=1.2434
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29
WEEKS n_nav=303 n_ret=302 seg1_weeks=151 seg2_weeks=151 first_end=2021-01-08 last_end=2026-11-30
WEEKT cost=0.0025 medcurve_week_t=2.327 excess_t_vs_bench=2.263 n_weeks=302 y2021=1.2443 y2022=1.2546 y2023=1.1531 y2024=1.1812 y2025=1.7703 y2026=0.9718
CELL K=8 cost=0.0025 term_med=3.5975 p10=2.8639 p90=5.0041 dd_med=-0.2471 seg1_term_med=1.7476 seg2_term_med=2.0519 medcurve_alpha_ann=0.1874 medcurve_t_alpha=2.58 legs_med=911
SEGMED cost=0.0025 metric=alpha_ann seg1_med=0.1450 seg1_p10p90=[0.1183,0.2112] seg2_med=0.2275 seg2_p10p90=[0.1479,0.3002]
SEGMED cost=0.0025 metric=t_alpha seg1_med=1.5470 seg1_p10p90=[1.2224,2.0677] seg2_med=1.7942 seg2_p10p90=[1.3099,2.3402]
SEGMED cost=0.0025 metric=seg_term seg1_med=1.7476 seg1_p10p90=[1.6144,2.1205] seg2_med=2.0519 seg2_p10p90=[1.6298,2.5514]
WEEKT cost=0.0050 medcurve_week_t=1.819 excess_t_vs_bench=1.713 n_weeks=302 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
CELL K=8 cost=0.0050 term_med=2.7307 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_term_med=1.5217 seg2_term_med=1.7811 medcurve_alpha_ann=0.1444 medcurve_t_alpha=1.97 legs_med=911
SEGMED cost=0.0050 metric=alpha_ann seg1_med=0.1022 seg1_p10p90=[0.0753,0.1676] seg2_med=0.1829 seg2_p10p90=[0.1024,0.2545]
SEGMED cost=0.0050 metric=t_alpha seg1_med=1.0806 seg1_p10p90=[0.7798,1.6525] seg2_med=1.4341 seg2_p10p90=[0.9147,1.9851]
SEGMED cost=0.0050 metric=seg_term seg1_med=1.5217 seg1_p10p90=[1.4058,1.8486] seg2_med=1.7811 seg2_p10p90=[1.4109,2.2048]
WEEKT cost=0.0100 medcurve_week_t=0.818 excess_t_vs_bench=0.641 n_weeks=302 y2021=1.1121 y2022=1.0682 y2023=0.9917 y2024=1.0416 y2025=1.4998 y2026=0.8501
CELL K=8 cost=0.0100 term_med=1.5725 p10=1.2294 p90=2.1569 dd_med=-0.3617 seg1_term_med=1.1533 seg2_term_med=1.3421 medcurve_alpha_ann=0.0585 medcurve_t_alpha=0.79 legs_med=911
SEGMED cost=0.0100 metric=alpha_ann seg1_med=0.0164 seg1_p10p90=[-0.0108,0.0808] seg2_med=0.0937 seg2_p10p90=[0.0115,0.1629]
SEGMED cost=0.0100 metric=t_alpha seg1_med=0.1706 seg1_p10p90=[-0.1115,0.8246] seg2_med=0.7229 seg2_p10p90=[0.1033,1.2722]
SEGMED cost=0.0100 metric=seg_term seg1_med=1.1533 seg1_p10p90=[1.0656,1.3939] seg2_med=1.3421 seg2_p10p90=[1.0574,1.6461]
REPLICA_OK K8 term_med 0.25%=3.5975 0.5%=2.7307 1%=1.5725 (4528) legs_identical_across_costs=1
REPLICA_OK cost=0.0050 alpha_ann seg1-seg2 pearson=+0.0110 rounds_to=+0.011 (4528 SEG1SEG2)
PERSIST cost=0.0025 metric=alpha_ann n=30 pearson=-0.0026 p_perm_two=0.9873 p_analytic_t_df28=0.9891 fisher95CI=[-0.363,+0.358] spearman=+0.0505 p_perm_two=0.7873 p_analytic_t_df28=0.7910
PERSIST cost=0.0025 metric=t_alpha n=30 pearson=+0.0276 p_perm_two=0.8848 p_analytic_t_df28=0.8847 fisher95CI=[-0.336,+0.384] spearman=+0.0759 p_perm_two=0.6836 p_analytic_t_df28=0.6903
PERSIST cost=0.0025 metric=seg_term n=30 pearson=-0.0468 p_perm_two=0.8111 p_analytic_t_df28=0.8061 fisher95CI=[-0.400,+0.319] spearman=+0.0194 p_perm_two=0.9173 p_analytic_t_df28=0.9191
PERSIST cost=0.0050 metric=alpha_ann n=30 pearson=+0.0110 p_perm_two=0.9541 p_analytic_t_df28=0.9539 fisher95CI=[-0.351,+0.370] spearman=+0.0518 p_perm_two=0.7812 p_analytic_t_df28=0.7856
PERSIST cost=0.0050 metric=t_alpha n=30 pearson=+0.0209 p_perm_two=0.9152 p_analytic_t_df28=0.9125 fisher95CI=[-0.342,+0.378] spearman=+0.0260 p_perm_two=0.8901 p_analytic_t_df28=0.8914
PERSIST cost=0.0050 metric=seg_term n=30 pearson=-0.0326 p_perm_two=0.8689 p_analytic_t_df28=0.8641 fisher95CI=[-0.388,+0.332] spearman=+0.0340 p_perm_two=0.8553 p_analytic_t_df28=0.8583
PERSIST cost=0.0100 metric=alpha_ann n=30 pearson=+0.0379 p_perm_two=0.8459 p_analytic_t_df28=0.8424 fisher95CI=[-0.327,+0.393] spearman=+0.0505 p_perm_two=0.7864 p_analytic_t_df28=0.7910
PERSIST cost=0.0100 metric=t_alpha n=30 pearson=+0.0167 p_perm_two=0.9318 p_analytic_t_df28=0.9302 fisher95CI=[-0.346,+0.375] spearman=+0.0127 p_perm_two=0.9483 p_analytic_t_df28=0.9470
PERSIST cost=0.0100 metric=seg_term n=30 pearson=-0.0042 p_perm_two=0.9828 p_analytic_t_df28=0.9824 fisher95CI=[-0.364,+0.357] spearman=+0.0443 p_perm_two=0.8142 p_analytic_t_df28=0.8163
PERSIST_LOGTERM cost=0.0025 metric=log_seg_term n=30 pearson=-0.0102 p_analytic_t_df28=0.9574 spearman=+0.0194 [spearman identical to seg_term by monotonicity]
PERSIST_LOGTERM cost=0.0050 metric=log_seg_term n=30 pearson=+0.0037 p_analytic_t_df28=0.9846 spearman=+0.0340 [spearman identical to seg_term by monotonicity]
PERSIST_LOGTERM cost=0.0100 metric=log_seg_term n=30 pearson=+0.0314 p_analytic_t_df28=0.8693 spearman=+0.0443 [spearman identical to seg_term by monotonicity]
FAMILY combos=9 (3costs x alpha/t/seg_term) nperm=20000 perm_seed=4533 joint_shuffle=1 max_abs_pearson=0.0468 at cost=0.0025/seg_term p_familywise=0.9647 perm_max_median=0.1750 perm_max_p90=0.3450
FAMILY max_abs_spearman=0.0759 at cost=0.0025/t_alpha p_familywise=0.8811 perm_max_median=0.1755 perm_max_p90=0.3491
CONSIST metric=alpha_ann pearson_by_cost025_05_10=-0.0026 +0.0110 +0.0379 range=0.0405 spearman_by_cost=+0.0505 +0.0518 +0.0505 range=0.0013
CONSIST metric=t_alpha pearson_by_cost025_05_10=+0.0276 +0.0209 +0.0167 range=0.0109 spearman_by_cost=+0.0759 +0.0260 +0.0127 range=0.0632
CONSIST metric=seg_term pearson_by_cost025_05_10=-0.0468 -0.0326 -0.0042 range=0.0426 spearman_by_cost=+0.0194 +0.0340 +0.0443 range=0.0249
XCOST metric=alpha_ann seg1 corr_025_vs_05=+0.9998 corr_05_vs_10=+0.9991 corr_025_vs_10=+0.9980 spearman_025_vs_10=+0.9947
XCOST metric=alpha_ann seg2 corr_025_vs_05=+0.9994 corr_05_vs_10=+0.9977 corr_025_vs_10=+0.9949 spearman_025_vs_10=+0.9853
XCOST metric=t_alpha seg1 corr_025_vs_05=+0.9968 corr_05_vs_10=+0.9885 corr_025_vs_10=+0.9732 spearman_025_vs_10=+0.9657
XCOST metric=t_alpha seg2 corr_025_vs_05=+0.9964 corr_05_vs_10=+0.9875 corr_025_vs_10=+0.9707 spearman_025_vs_10=+0.9742
XCOST metric=seg_term seg1 corr_025_vs_05=+0.9997 corr_05_vs_10=+0.9989 corr_025_vs_10=+0.9976 spearman_025_vs_10=+0.9938
XCOST metric=seg_term seg2 corr_025_vs_05=+0.9992 corr_05_vs_10=+0.9968 corr_025_vs_10=+0.9927 spearman_025_vs_10=+0.9849
QUART cost=0.0025 alpha seg1_bottom8_seg2_alpha_med=0.2275 seg1_top8_seg2_alpha_med=0.2467 seg1_bottom8_seg2_term_med=2.0519 seg1_top8_seg2_term_med=2.1798 overlap_seg1top8_seg2top8=3/8 expected_under_indep=2.13
QUART cost=0.0050 alpha seg1_bottom8_seg2_alpha_med=0.1829 seg1_top8_seg2_alpha_med=0.2032 seg1_bottom8_seg2_term_med=1.7811 seg1_top8_seg2_term_med=1.8965 overlap_seg1top8_seg2top8=3/8 expected_under_indep=2.13
QUART cost=0.0100 alpha seg1_bottom8_seg2_alpha_med=0.0937 seg1_top8_seg2_alpha_med=0.1161 seg1_bottom8_seg2_term_med=1.3421 seg1_top8_seg2_term_med=1.4355 overlap_seg1top8_seg2top8=2/8 expected_under_indep=2.13
NULLSCALE n=30 pearson_null_sd_approx=0.1857 two_sided_5pct_crit_abs_r=0.3610 power_note=moderate_true_rho_0.3_not_excludable_at_n30
NOTE same 30 seeds/picks at all 3 costs (legs/occ identical, asserted): tiers differ only by per-leg cost drag + same-tier bench; cross-cost agreement is NOT 3 independent replications
NOTE seg_term seg2=full/seg1 (segment-internal compounding); alpha/t from weekly OLS vs same-tier-cost bench, seg weeks 151/151; OLS t descriptive (autocorr/non-normal/in-sample rule)
NOTE permutation null = seg2 seed labels exchangeable vs seg1 (no persistence); analytic p assumes bivariate normal (spearman analytic is t-approx); fisher CI likewise
formal_pass=0 (segment-persistence cost-robustness audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)
```
