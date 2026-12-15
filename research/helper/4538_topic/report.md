# 4538 62种子段间持续性功效审计（续4533：n=30下可检出相关阈值与段1顶8/底8段2表现差置换分布）

机制一句：4533得9组合段间相关全贴零（0.5%档alpha Pearson +0.0110）判定无持续性，但n=30功效未量化；本项复用4528/4533的62引擎（K=8冻结、30种子、段分割2023-12-29）先复现锚点，再算n=30可检出|r|阈值（解析t/Fisher/实际向量置换零分布）、真实ρ网格功效（Fisher/非中心t/二元正态模拟20000次，种子4538）、MDE与所需种子数、TOST等价界，并算段1顶8/底8的段2均值/中位差及置换分布（20000次），判定"无持续性"的功效边界；样本内敏感性不采纳，formal_pass=0，不改冻结。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）；8槽30种子×三档成本逐种子段回归，周收益302周（段1 151周/段2 151周）；闭仓腿中位911（assert三档腿数/占用逐种子完全相同）；相关9组合复现4533；功效模拟20000次、置换20000次（种子4538），无新规则搜索 | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年；段1=2021-23、段2=2024-26，段分割2023-12-29 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0、价≥3；基准elig=主板&前日有效非ST价≥3&当日有效，日等权再平衡（日均2860.7股） | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除），8槽等权随机抽取、单槽权重1/8、空槽现金收益0，爆发日raw>20弃权、已持同票剔除，其余冻结；成本=每腿往返扣减（离场槽资本×(毛因子−cost)），alpha对同档成本基准 | 8槽终值中位3.5975/2.7307/1.5725；段间alpha Pearson −0.0026/+0.0110/+0.0379复现4533；n=30双侧5%临界\|r\|=0.361、80%功效MDE ρ=0.492（见下） | 扣0.5%终值中位2.7307（p10 2.1614/p90 3.7849）；0.25%档3.5975（2.8639/5.0041）、1%档1.5725（1.2294/2.1569），assert复现4528/4533 | 中位-0.2471/-0.2797/-0.3617（0.25/0.5/1%档） | 段终值中位段1 1.7476/1.5217/1.1533、段2 2.0519/1.7811/1.3421；段alpha年化中位段1 0.1450/0.1022/0.0164、段2 0.2275/0.1829/0.0937；段t中位段1 1.55/1.08/0.17、段2 1.79/1.43/0.72 | 年因子中位（0.5%档）2021~2026：1.1985/1.1892/1.0966/1.1323/1.6752/0.9298（0.25%档1.2443/1.2546/1.1531/1.1812/1.7703/0.9718；1%档1.1121/1.0682/0.9917/1.0416/1.4998/0.8501） | 中位曲线周t 2.327/1.819/0.818（0.25/0.5/1%档，302周，描述性） | 对照=PIT主板等权同档成本（毛1.3380/0.5%档1.2434 assert复现；三档终值1.2898/1.2434/1.1554）；周超额差值t 2.263/1.713/0.641；同期随机=候选内30种子分布，持续性零分布=段2种子标签置换 | 不适用（同一样本段间持续性功效审计，功效模拟为设计计算非样本外证据，滚动样本外未核实） | 功效边界明确：n=30双侧5%临界\|r\|=0.361（置换q95 0.358~0.360）、50%/80%/90%功效MDE ρ=0.360/0.492/0.554，真实ρ=0.3功效仅0.36（Fisher/模拟0.363/0.370）、ρ=0.2仅0.18，80%功效检出ρ=0.3需85种子；段1顶8−底8段2 alpha均值差三档+0.0008/−0.0024/+0.0105（置换p双侧0.98/0.95/0.78，中位差+0.019/+0.020/+0.022、p≈0.71），远低于95%临界差0.069与80%MDE 0.099（0.5%档，1.40个段2 sd）；故"无持续性"只能读作点估计贴零且大持续性（ρ≳0.5）被排除，中等持续性ρ≈0.2~0.4未核实、无法排除，样本内敏感性不采纳、冻结8槽不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2127-1215/4538_topic && python3 run.py > output.txt`（已实跑exit=0，约24秒；只读本地18w-work面板；置换/模拟固定种子4538）

对账（4528/4533）：REPLICA_OK三行——基准毛1.3380/0.5%档1.2434；8槽终值中位三档3.5975/2.7307/1.5725；0.5%档段间alpha Pearson=+0.0110，与4528/4533一致（assert |r−0.011|<0.0005）；9组合Pearson/Spearman逐格复现4533。脚本assert全部复现，无不符。

## 1) n=30可检出相关阈值（解析+Fisher+置换，三法一致）

| α（双侧） | 解析t临界\|r\|（df=28） | Fisher临界\|r\| | 单侧临界r（t） | 实际向量置换q（9组合范围） |
|---|---|---|---|---|
| 0.10 | 0.3061 | 0.3064 | 0.2407 | q90\|r\| 0.303~0.306 |
| 0.05 | 0.3610 | 0.3603 | 0.3061 | q95\|r\| 0.358~0.360 |
| 0.01 | 0.4629 | 0.4587 | 0.4226 | q99\|r\| 0.460~0.464 |

置换零分布sd约0.185（解析近似1/√29=0.1857）；观测9组合最大|r|=0.0468，仅为5%临界的13%。即：任何真实持续性要在此设计下"显著"，样本相关须先跨过0.36——中等持续性即使存在，样本r也大概率落在临界内（见功效表）。

## 2) 功效曲线与MDE（α=0.05双侧，n=30；Fisher/非中心t/二元正态模拟20000次）

| 真实ρ | Fisher功效 | 非中心t功效 | 模拟功效 | 模拟r中位 | 模拟r p10~p90 |
|---|---|---|---|---|---|
| 0.00 | 0.050 | 0.050 | 0.048 | −0.001 | −0.238~+0.236 |
| 0.10 | 0.082 | 0.081 | 0.078 | +0.101 | −0.140~+0.330 |
| 0.20 | 0.184 | 0.181 | 0.179 | +0.202 | −0.035~+0.421 |
| 0.30 | 0.363 | 0.362 | 0.370 | +0.304 | +0.073~+0.506 |
| 0.36 | 0.499 | 0.505 | 0.508 | +0.365 | +0.140~+0.555 |
| 0.40 | 0.595 | 0.606 | 0.610 | +0.404 | +0.187~+0.588 |
| 0.50 | 0.814 | 0.839 | 0.828 | +0.506 | +0.306~+0.665 |
| 0.60 | 0.950 | 0.969 | 0.956 | +0.607 | +0.430~+0.738 |
| 0.70 | 0.995 | 0.999 | 0.996 | +0.706 | +0.561~+0.808 |

三法接近（最大差约0.02，ρ=0.6处非中心t略高），结论不依赖近似选择。Spearman功效略低（高斯copula模拟5000次）：ρ=0.3时0.333（Pearson模拟0.370）、ρ=0.5时0.777（0.828），总体Spearman量级6/π·asin(ρ/2)=0.288/0.483。

MDE（Fisher反解，模拟核对）：50%功效ρ=0.360（模拟0.509）、80%功效ρ=0.492（模拟0.815）、90%功效ρ=0.554（模拟0.910）。
80%功效所需种子数（Fisher）：ρ=0.2需194、ρ=0.3需85、ρ=0.4需47、ρ=0.5需30——即当前30种子恰好只够检出大持续性ρ≈0.5。

等价/排除界（TOST读法）：9组合Fisher 90%CI等价界（max|CI端|）0.309~0.348，95%CI上端最高+0.393（1%档alpha）、下端最低−0.400（0.25%档段终值）。故数据在5%水平排除的只是|ρ|≳0.36~0.40以上的持续性；ρ=0.3落在全部9组合95%CI内、ρ=0.2更在其内——"无持续性"不是等价性证明（等价界±0.31~0.35远宽于通常"可忽略"界±0.1~0.2）。

## 3) 段1顶8/底8段2表现差与置换分布（组按段1同指标定，置换段2标签20000次）

alpha口径（三档）：

| 成本档 | 顶8段2 alpha均值 | 底8段2 alpha均值 | 均值差 | 置换p双侧（均值） | 中位差 | 置换p双侧（中位） | 置换均值差95%区间 | 顶8重叠（期望2.13） |
|---|---|---|---|---|---|---|---|---|
| 0.25% | 0.2278 | 0.2270 | +0.0008 | 0.983 | +0.0192 | 0.712 | [−0.068,+0.067] | 3/8（超几何p≥3为0.355） |
| 0.5% | 0.1791 | 0.1815 | −0.0024 | 0.945 | +0.0203 | 0.711 | [−0.068,+0.069] | 3/8（0.355） |
| 1% | 0.1008 | 0.0903 | +0.0105 | 0.776 | +0.0224 | 0.706 | [−0.070,+0.070] | 2/8（0.712） |

其余指标同结论：t_alpha均值差三档+0.003/+0.029/+0.051（置换p 0.99/0.90/0.85）、段终值均值差−0.045/−0.026/+0.013（p 0.85/0.90/0.94，中位差+0.128/+0.115/+0.093、p 0.68/0.68/0.69）、log段终值均值差+0.003/+0.009/+0.031（p 0.98/0.94/0.77）；Mann-Whitney p全≥0.65。标准化均值差（/段2 sd）12格全在−0.10~+0.15。注意均值差与中位差符号可不一致（0.5%档alpha均值差为负、中位差为正；段终值均值差为负、中位差为正）——4533的"顶8中位略高约0.02"在均值口径下消失，属分布形状噪声而非持续性信号。alpha分组→段2段终值（4533 QUART复现）：中位差+0.128/+0.115/+0.093（置换p 0.68/0.68/0.69）、均值差−0.045/−0.049/+0.013（p 0.85/0.81/0.94）。

顶底差功效尺度（0.5%档alpha）：置换均值差sd=0.0352（段2 sd=0.0705，比值0.499≈√(1/8+1/8)=0.5）；95%临界|差|=0.069（0.98个段2 sd）、80%功效MDE=0.099（1.40个段2 sd）；观测均值差−0.0024仅为临界的3%。二元正态模拟（标准化段2单位，临界≈0.98）：真实ρ=0.2/0.3/0.5/0.7时顶底差期望0.48/0.72/1.19/1.67 sd、功效0.15/0.29/0.68/0.95、差>0概率0.83/0.93/1.00/1.00——顶底检验比相关检验更费样本（ρ=0.3功效0.29<相关0.36；ρ=0.5功效0.68<0.81），只作描述性交叉核对，不作主判定。

## 判定

1. **功效边界（本项主结论）**：n=30设计只能可靠检出大持续性——双侧5%临界|r|=0.361、80%功效MDE ρ=0.492；真实ρ=0.3（中等持续性）功效仅约0.36、ρ=0.2仅约0.18，即"测不出"在中等持续性存在时是多数结果（64%/82%概率不显著）。4533的"无持续性"应严格读作：点估计全贴零（9组合|r|≤0.047、顶底均值差≈0）+ 大持续性（ρ≳0.5，功效≥0.81）与数据不符；ρ≈0.2~0.4的中等持续性未核实、无法排除，等价界±0.31~0.35不支持"ρ可忽略"的等价性宣称。
2. **顶底差无信号且口径不稳**：段1顶8段2优势在中位口径约+0.02 alpha（p≈0.71）、均值口径≈0或为负（p 0.78~0.98），远低于临界差0.069/MDE 0.099；按段1表现选种子无依据，结论与4533一致且更强（均值口径连方向都不稳）。
3. **若要收窄**：80%功效检出ρ=0.3需85种子（约3倍）、ρ=0.2需194种子；或多段切分增加段对（但段对间不独立、且切分点须事前冻结）。本项未做（任务限定30种子两段），不据功效不足反推"其实有持续性"——点估计贴零本身在ρ=0.3下亦不常见（模拟r p10=+0.073，观测+0.011低于其p10），只是不足以在5%水平排除。
4. 不改规则、不改冻结8槽，样本内敏感性不采纳，formal_pass=0，本项不涉及过线候选报告。

## 未核实与边界

- 功效模拟假设种子段指标二元正态；实际指标可能厚尾（段终值右偏已附log口径，结论相同），模拟功效为近似；置换零分布/临界对实际向量无分布假设，三法一致故边界量级稳健。非中心t功效为近似（δ=ρ√(n−2)/√(1−ρ²)）。
- 同一样本敏感性：全部观测数字样本内，样本外未核实；爆发日变体样本内启发、无真样本外。段切分仅2023年末一刀，其他切分点未核实（未扫切分点，避免事后挑选）。三档同种子同选股、非独立复现（4533已证跨档相关≥0.97）；12格顶底差指标间相关，不作多重检验救活。
- OLS t未做自相关/异方差修正；成本模型每腿固定往返扣减，真实滑点/封单排队未核实。种子间独立性假设：30种子同候选池抽取、持仓重叠，段指标跨种子相关可能使有效n<30、真实功效更低——此方向只会加宽功效边界，未核实量化。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 K=8 frozen seeds=30 costs=0.25/0.5/1% (persistence power audit, no new rule search)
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
REPLICA_OK cost=0.0050 alpha_ann seg1-seg2 pearson=+0.0110 rounds_to=+0.011 (4528/4533)
PERSIST cost=0.0025 metric=alpha_ann n=30 pearson=-0.0026 p_analytic=0.9891 fisher95CI=[-0.363,+0.358] spearman=+0.0505 p_analytic=0.7910
PERSIST cost=0.0025 metric=t_alpha n=30 pearson=+0.0276 p_analytic=0.8847 fisher95CI=[-0.336,+0.384] spearman=+0.0759 p_analytic=0.6903
PERSIST cost=0.0025 metric=seg_term n=30 pearson=-0.0468 p_analytic=0.8061 fisher95CI=[-0.400,+0.319] spearman=+0.0194 p_analytic=0.9191
PERSIST cost=0.0050 metric=alpha_ann n=30 pearson=+0.0110 p_analytic=0.9539 fisher95CI=[-0.351,+0.370] spearman=+0.0518 p_analytic=0.7856
PERSIST cost=0.0050 metric=t_alpha n=30 pearson=+0.0209 p_analytic=0.9125 fisher95CI=[-0.342,+0.378] spearman=+0.0260 p_analytic=0.8914
PERSIST cost=0.0050 metric=seg_term n=30 pearson=-0.0326 p_analytic=0.8641 fisher95CI=[-0.388,+0.332] spearman=+0.0340 p_analytic=0.8583
PERSIST cost=0.0100 metric=alpha_ann n=30 pearson=+0.0379 p_analytic=0.8424 fisher95CI=[-0.327,+0.393] spearman=+0.0505 p_analytic=0.7910
PERSIST cost=0.0100 metric=t_alpha n=30 pearson=+0.0167 p_analytic=0.9302 fisher95CI=[-0.346,+0.375] spearman=+0.0127 p_analytic=0.9470
PERSIST cost=0.0100 metric=seg_term n=30 pearson=-0.0042 p_analytic=0.9824 fisher95CI=[-0.364,+0.357] spearman=+0.0443 p_analytic=0.8163
CRIT n=30 alpha=0.10 two_sided_crit_abs_r_t=0.3061 fisher=0.3064 one_sided_crit_r_t=0.2407 null_sd_approx=0.1857
CRIT n=30 alpha=0.05 two_sided_crit_abs_r_t=0.3610 fisher=0.3603 one_sided_crit_r_t=0.3061 null_sd_approx=0.1857
CRIT n=30 alpha=0.01 two_sided_crit_abs_r_t=0.4629 fisher=0.4587 one_sided_crit_r_t=0.4226 null_sd_approx=0.1857
PERMNULL_R cost=0.0025 metric=alpha_ann sd=0.1849 q90_abs=0.3038 q95_abs=0.3599 q99_abs=0.4618 obs_abs_r=0.0026
PERMNULL_R cost=0.0025 metric=t_alpha sd=0.1854 q90_abs=0.3058 q95_abs=0.3600 q99_abs=0.4630 obs_abs_r=0.0276
PERMNULL_R cost=0.0025 metric=seg_term sd=0.1847 q90_abs=0.3031 q95_abs=0.3576 q99_abs=0.4614 obs_abs_r=0.0468
PERMNULL_R cost=0.0050 metric=alpha_ann sd=0.1849 q90_abs=0.3041 q95_abs=0.3595 q99_abs=0.4618 obs_abs_r=0.0110
PERMNULL_R cost=0.0050 metric=t_alpha sd=0.1853 q90_abs=0.3058 q95_abs=0.3596 q99_abs=0.4644 obs_abs_r=0.0209
PERMNULL_R cost=0.0050 metric=seg_term sd=0.1847 q90_abs=0.3041 q95_abs=0.3579 q99_abs=0.4602 obs_abs_r=0.0326
PERMNULL_R cost=0.0100 metric=alpha_ann sd=0.1849 q90_abs=0.3045 q95_abs=0.3602 q99_abs=0.4624 obs_abs_r=0.0379
PERMNULL_R cost=0.0100 metric=t_alpha sd=0.1851 q90_abs=0.3046 q95_abs=0.3603 q99_abs=0.4642 obs_abs_r=0.0167
PERMNULL_R cost=0.0100 metric=seg_term sd=0.1847 q90_abs=0.3041 q95_abs=0.3580 q99_abs=0.4631 obs_abs_r=0.0042
POWER n=30 alpha=0.05_two rho=0.00 fisher_power=0.0500 nct_power=0.0500 sim_power=0.0484 sim_r_med=-0.0011 sim_r_p10p90=[-0.2380,0.2355] nsim=20000
POWER n=30 alpha=0.05_two rho=0.10 fisher_power=0.0817 nct_power=0.0808 sim_power=0.0783 sim_r_med=0.1012 sim_r_p10p90=[-0.1401,0.3302] nsim=20000
POWER n=30 alpha=0.05_two rho=0.20 fisher_power=0.1836 nct_power=0.1810 sim_power=0.1790 sim_r_med=0.2018 sim_r_p10p90=[-0.0351,0.4208] nsim=20000
POWER n=30 alpha=0.05_two rho=0.30 fisher_power=0.3627 nct_power=0.3623 sim_power=0.3697 sim_r_med=0.3036 sim_r_p10p90=[0.0733,0.5058] nsim=20000
POWER n=30 alpha=0.05_two rho=0.36 fisher_power=0.4994 nct_power=0.5047 sim_power=0.5083 sim_r_med=0.3645 sim_r_p10p90=[0.1399,0.5549] nsim=20000
POWER n=30 alpha=0.05_two rho=0.40 fisher_power=0.5954 nct_power=0.6063 sim_power=0.6095 sim_r_med=0.4044 sim_r_p10p90=[0.1865,0.5875] nsim=20000
POWER n=30 alpha=0.05_two rho=0.50 fisher_power=0.8144 nct_power=0.8386 sim_power=0.8284 sim_r_med=0.5057 sim_r_p10p90=[0.3056,0.6648] nsim=20000
POWER n=30 alpha=0.05_two rho=0.60 fisher_power=0.9497 nct_power=0.9692 sim_power=0.9556 sim_r_med=0.6071 sim_r_p10p90=[0.4299,0.7382] nsim=20000
POWER n=30 alpha=0.05_two rho=0.70 fisher_power=0.9946 nct_power=0.9988 sim_power=0.9958 sim_r_med=0.7063 sim_r_p10p90=[0.5605,0.8084] nsim=20000
POWER_SPEARMAN n=30 rho=0.30 sim_power_tcrit=0.3328 sim_rho_med=0.2845 nsim=5000 note=gaussian_copula_spearman_pop=6/pi*asin(rho/2)=0.2876
POWER_SPEARMAN n=30 rho=0.50 sim_power_tcrit=0.7772 sim_rho_med=0.4794 nsim=5000 note=gaussian_copula_spearman_pop=6/pi*asin(rho/2)=0.4826
MDE n=30 alpha=0.05_two target_power=0.50 fisher_mde_rho=0.3603 nct_power_at_mde=0.5053 sim_power_at_mde=0.5089
MDE n=30 alpha=0.05_two target_power=0.80 fisher_mde_rho=0.4924 nct_power_at_mde=0.8236 sim_power_at_mde=0.8154
MDE n=30 alpha=0.05_two target_power=0.90 fisher_mde_rho=0.5538 nct_power_at_mde=0.9245 sim_power_at_mde=0.9101
REQN rho=0.20 target_power=0.80 alpha=0.05_two fisher_required_n=194 fisher_power_at_n=0.8001 power_at_n30=0.1836
REQN rho=0.30 target_power=0.80 alpha=0.05_two fisher_required_n=85 fisher_power_at_n=0.8003 power_at_n30=0.3627
REQN rho=0.40 target_power=0.80 alpha=0.05_two fisher_required_n=47 fisher_power_at_n=0.8024 power_at_n30=0.5954
REQN rho=0.50 target_power=0.80 alpha=0.05_two fisher_required_n=30 fisher_power_at_n=0.8144 power_at_n30=0.8144
EXCLUDE cost=0.0025 metric=alpha_ann r=-0.0026 fisher90CI=[-0.309,+0.304] fisher95CI=[-0.363,+0.358] tost_equiv_margin90=0.3088 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0025 metric=t_alpha r=+0.0276 fisher90CI=[-0.281,+0.331] fisher95CI=[-0.336,+0.384] tost_equiv_margin90=0.3312 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0025 metric=seg_term r=-0.0468 fisher90CI=[-0.348,+0.263] fisher95CI=[-0.400,+0.319] tost_equiv_margin90=0.3482 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0050 metric=alpha_ann r=+0.0110 fisher90CI=[-0.296,+0.316] fisher95CI=[-0.351,+0.370] tost_equiv_margin90=0.3163 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0050 metric=t_alpha r=+0.0209 fisher90CI=[-0.287,+0.325] fisher95CI=[-0.342,+0.378] tost_equiv_margin90=0.3252 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0050 metric=seg_term r=-0.0326 fisher90CI=[-0.336,+0.277] fisher95CI=[-0.388,+0.332] tost_equiv_margin90=0.3357 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0100 metric=alpha_ann r=+0.0379 fisher90CI=[-0.272,+0.340] fisher95CI=[-0.327,+0.393] tost_equiv_margin90=0.3403 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0100 metric=t_alpha r=+0.0167 fisher90CI=[-0.291,+0.321] fisher95CI=[-0.346,+0.375] tost_equiv_margin90=0.3214 note=rho_outside_95CI_excluded_at_5pct_only
EXCLUDE cost=0.0100 metric=seg_term r=-0.0042 fisher90CI=[-0.310,+0.303] fisher95CI=[-0.364,+0.357] tost_equiv_margin90=0.3102 note=rho_outside_95CI_excluded_at_5pct_only
TOPBOT cost=0.0025 metric=alpha_ann seg1_top8_seg2_mean=0.2278 seg1_bot8_seg2_mean=0.2270 diff_mean=+0.0008 diff_med=+0.0192 std_diff_mean_pooled=+0.0103 seg2_sd_all30=0.0700 diff_mean_over_seg2sd=+0.0109 perm_p_mean_two=0.9827 perm_p_mean_one_top_gt_bot=0.4873 perm_p_med_two=0.7117 mw_p_two=0.6454 perm_diffmean_sd=0.0348 perm_diffmean_q025q975=[-0.0677,+0.0674] perm_diffmed_sd=0.0447 perm_diffmed_q025q975=[-0.0811,+0.0814] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0025 metric=t_alpha seg1_top8_seg2_mean=1.7522 seg1_bot8_seg2_mean=1.7492 diff_mean=+0.0030 diff_med=-0.0101 std_diff_mean_pooled=+0.0058 seg2_sd_all30=0.4642 diff_mean_over_seg2sd=+0.0065 perm_p_mean_two=0.9894 perm_p_mean_one_top_gt_bot=0.4871 perm_p_med_two=0.9808 mw_p_two=0.6454 perm_diffmean_sd=0.2312 perm_diffmean_q025q975=[-0.4511,+0.4440] perm_diffmed_sd=0.3517 perm_diffmed_q025q975=[-0.6540,+0.6503] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT cost=0.0025 metric=seg_term seg1_top8_seg2_mean=2.0771 seg1_bot8_seg2_mean=2.1220 diff_mean=-0.0449 diff_med=+0.1279 std_diff_mean_pooled=-0.0942 seg2_sd_all30=0.4527 diff_mean_over_seg2sd=-0.0992 perm_p_mean_two=0.8483 perm_p_mean_one_top_gt_bot=0.5714 perm_p_med_two=0.6763 mw_p_two=0.6454 perm_diffmean_sd=0.2251 perm_diffmean_q025q975=[-0.4351,+0.4342] perm_diffmed_sd=0.2643 perm_diffmed_q025q975=[-0.4797,+0.4780] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0025 metric=log_seg_term seg1_top8_seg2_mean=0.7226 seg1_bot8_seg2_mean=0.7192 diff_mean=+0.0033 diff_med=+0.0601 std_diff_mean_pooled=+0.0155 seg2_sd_all30=0.2046 diff_mean_over_seg2sd=+0.0163 perm_p_mean_two=0.9755 perm_p_mean_one_top_gt_bot=0.4837 perm_p_med_two=0.6907 mw_p_two=0.6454 perm_diffmean_sd=0.1018 perm_diffmean_q025q975=[-0.1978,+0.1970] perm_diffmed_sd=0.1314 perm_diffmed_q025q975=[-0.2386,+0.2384] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0050 metric=alpha_ann seg1_top8_seg2_mean=0.1791 seg1_bot8_seg2_mean=0.1815 diff_mean=-0.0024 diff_med=+0.0203 std_diff_mean_pooled=-0.0319 seg2_sd_all30=0.0705 diff_mean_over_seg2sd=-0.0341 perm_p_mean_two=0.9450 perm_p_mean_one_top_gt_bot=0.5253 perm_p_med_two=0.7107 mw_p_two=0.7984 perm_diffmean_sd=0.0352 perm_diffmean_q025q975=[-0.0683,+0.0686] perm_diffmed_sd=0.0466 perm_diffmed_q025q975=[-0.0841,+0.0841] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0050 metric=t_alpha seg1_top8_seg2_mean=1.4044 seg1_bot8_seg2_mean=1.3751 diff_mean=+0.0293 diff_med=-0.0292 std_diff_mean_pooled=+0.0558 seg2_sd_all30=0.4787 diff_mean_over_seg2sd=+0.0612 perm_p_mean_two=0.9043 perm_p_mean_one_top_gt_bot=0.4456 perm_p_med_two=0.9472 mw_p_two=0.7209 perm_diffmean_sd=0.2383 perm_diffmean_q025q975=[-0.4672,+0.4600] perm_diffmed_sd=0.3530 perm_diffmed_q025q975=[-0.6460,+0.6438] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT cost=0.0050 metric=seg_term seg1_top8_seg2_mean=1.8077 seg1_bot8_seg2_mean=1.8339 diff_mean=-0.0263 diff_med=+0.1154 std_diff_mean_pooled=-0.0647 seg2_sd_all30=0.3935 diff_mean_over_seg2sd=-0.0667 perm_p_mean_two=0.8966 perm_p_mean_one_top_gt_bot=0.5473 perm_p_med_two=0.6818 mw_p_two=0.7209 perm_diffmean_sd=0.1957 perm_diffmean_q025q975=[-0.3786,+0.3770] perm_diffmed_sd=0.2383 perm_diffmed_q025q975=[-0.4282,+0.4290] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0050 metric=log_seg_term seg1_top8_seg2_mean=0.5833 seg1_bot8_seg2_mean=0.5746 diff_mean=+0.0088 diff_med=+0.0623 std_diff_mean_pooled=+0.0410 seg2_sd_all30=0.2058 diff_mean_over_seg2sd=+0.0425 perm_p_mean_two=0.9360 perm_p_mean_one_top_gt_bot=0.4642 perm_p_med_two=0.6973 mw_p_two=0.7209 perm_diffmean_sd=0.1024 perm_diffmean_q025q975=[-0.2002,+0.1982] perm_diffmed_sd=0.1363 perm_diffmed_q025q975=[-0.2464,+0.2467] overlap_top8=3/8 expected_indep=2.13 hypergeom_p_ge=0.3553
TOPBOT cost=0.0100 metric=alpha_ann seg1_top8_seg2_mean=0.1008 seg1_bot8_seg2_mean=0.0903 diff_mean=+0.0105 diff_med=+0.0224 std_diff_mean_pooled=+0.1475 seg2_sd_all30=0.0718 diff_mean_over_seg2sd=+0.1463 perm_p_mean_two=0.7763 perm_p_mean_one_top_gt_bot=0.3847 perm_p_med_two=0.7056 mw_p_two=0.7209 perm_diffmean_sd=0.0359 perm_diffmean_q025q975=[-0.0702,+0.0697] perm_diffmed_sd=0.0498 perm_diffmed_q025q975=[-0.0896,+0.0905] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT cost=0.0100 metric=t_alpha seg1_top8_seg2_mean=0.7488 seg1_bot8_seg2_mean=0.6980 diff_mean=+0.0508 diff_med=-0.0900 std_diff_mean_pooled=+0.0968 seg2_sd_all30=0.5150 diff_mean_over_seg2sd=+0.0986 perm_p_mean_two=0.8480 perm_p_mean_one_top_gt_bot=0.4205 perm_p_med_two=0.8330 mw_p_two=0.9591 perm_diffmean_sd=0.2577 perm_diffmean_q025q975=[-0.5019,+0.4966] perm_diffmed_sd=0.3637 perm_diffmed_q025q975=[-0.6734,+0.6716] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT cost=0.0100 metric=seg_term seg1_top8_seg2_mean=1.3828 seg1_bot8_seg2_mean=1.3700 diff_mean=+0.0127 diff_med=+0.0934 std_diff_mean_pooled=+0.0437 seg2_sd_all30=0.2990 diff_mean_over_seg2sd=+0.0426 perm_p_mean_two=0.9361 perm_p_mean_one_top_gt_bot=0.4657 perm_p_med_two=0.6861 mw_p_two=0.7209 perm_diffmean_sd=0.1494 perm_diffmean_q025q975=[-0.2914,+0.2908] perm_diffmed_sd=0.1918 perm_diffmed_q025q975=[-0.3457,+0.3467] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT cost=0.0100 metric=log_seg_term seg1_top8_seg2_mean=0.3158 seg1_bot8_seg2_mean=0.2851 diff_mean=+0.0308 diff_med=+0.0667 std_diff_mean_pooled=+0.1484 seg2_sd_all30=0.2090 diff_mean_over_seg2sd=+0.1472 perm_p_mean_two=0.7748 perm_p_mean_one_top_gt_bot=0.3836 perm_p_med_two=0.6993 mw_p_two=0.7209 perm_diffmean_sd=0.1045 perm_diffmean_q025q975=[-0.2044,+0.2028] perm_diffmed_sd=0.1451 perm_diffmed_q025q975=[-0.2622,+0.2641] overlap_top8=2/8 expected_indep=2.13 hypergeom_p_ge=0.7123
TOPBOT_X cost=0.0025 group_by=seg1_alpha outcome=seg2_seg_term top8_med=2.1798 bot8_med=2.0519 diff_med=+0.1279 diff_mean=-0.0449 perm_p_mean_two=0.8483 perm_p_med_two=0.6763 perm_diffmed_q025q975=[-0.4797,+0.4780]
TOPBOT_X cost=0.0050 group_by=seg1_alpha outcome=seg2_seg_term top8_med=1.8965 bot8_med=1.7811 diff_med=+0.1154 diff_mean=-0.0491 perm_p_mean_two=0.8070 perm_p_med_two=0.6849 perm_diffmed_q025q975=[-0.4284,+0.4298]
TOPBOT_X cost=0.0100 group_by=seg1_alpha outcome=seg2_seg_term top8_med=1.4355 bot8_med=1.3421 diff_med=+0.0934 diff_mean=+0.0127 perm_p_mean_two=0.9361 perm_p_med_two=0.6861 perm_diffmed_q025q975=[-0.3457,+0.3467]
TOPBOT_SCALE cost=0.0050 metric=alpha_ann perm_diffmean_sd=0.0352 seg2_sd=0.0705 sd_ratio=0.4989 crit95_abs_diffmean=0.0690 (0.9778_seg2sd) mde80_abs_diffmean=0.0986 (1.3976_seg2sd) obs_diffmean=-0.0024
TOPBOT_POWER rho=0.00 sim_diff_mean=-0.0038 sim_diff_sd=0.4955 sim_p_diff_gt0=0.4951 sim_power_absdiff_gt_0.98=0.0469 note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98
TOPBOT_POWER rho=0.20 sim_diff_mean=0.4754 sim_diff_sd=0.4892 sim_p_diff_gt0=0.8333 sim_power_absdiff_gt_0.98=0.1542 note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98
TOPBOT_POWER rho=0.30 sim_diff_mean=0.7151 sim_diff_sd=0.4816 sim_p_diff_gt0=0.9333 sim_power_absdiff_gt_0.98=0.2930 note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98
TOPBOT_POWER rho=0.50 sim_diff_mean=1.1946 sim_diff_sd=0.4571 sim_p_diff_gt0=0.9953 sim_power_absdiff_gt_0.98=0.6780 note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98
TOPBOT_POWER rho=0.70 sim_diff_mean=1.6743 sim_diff_sd=0.4182 sim_p_diff_gt0=1.0000 sim_power_absdiff_gt_0.98=0.9534 note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98
NOTE power/MDE/reqn are design calculations (Fisher/nct/bivariate-normal sim, seed4538), not new backtest evidence; sim assumes bivariate normal seed metrics - actual seg metrics may be heavier-tailed, perm nulls above are distribution-free for observed vectors
NOTE top8/bot8 groups fixed by seg1, permutation shuffles seg2 labels (20000, joint perms seed4538); 3 costs same seeds/picks, not independent replications; metrics within cost correlated, no multiplicity rescue
NOTE no-persistence reading: point estimates near zero AND low power - rho~0.3 (power~0.36) and top-bot diffs below ~1.4 seg2-sd (80% MDE) cannot be excluded at n=30; only large persistence rho>=~0.5 is well powered
formal_pass=0 (persistence power audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)
```
