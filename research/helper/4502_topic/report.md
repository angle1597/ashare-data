# 4502 62槽位满错过候选审计（错过候选后续腿 vs 实际入槽腿）

机制一句：62入槽是候选池内随机抽取、无排序技能，若八槽约束只是截断供给，错过腿与入槽腿应同分布、机会成本只在数量不在质量；若错过腿系统性更好/更差，则满槽的时点/状态与候选质量相关，约束有真实质量机会成本或反而起过滤作用。本项只判定、不改冻结规则、不测槽位数变体，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）逐条归类、30种子取中位：入槽914（闭仓腿911+窗口末未平3）、槽满错过1716、溢出未抽中1344、错过合计3060、已持同票重复2284；同日配对322日/158周；新试0格（审计，无规则变体、不扫阈值） | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；另上市≥120日、bad60=0、价≥3 | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除可替补），8槽等权随机抽取；错过候选假设腿同入场/离场/成本口径，**非可执行组合**（无资金槽位、重叠、同票跨日重复） | 基线62终值3.5975/2.7307/1.5725；腿均值净收益入槽0.0134/0.0109/0.0059、错过合计0.0159/0.0134/0.0084（槽满0.0170/0.0145/0.0095、溢出0.0148/0.0123/0.0073） | 基线扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现，闭仓腿中位911）；腿净收益p10/p90入槽-0.0789/0.1027、错过-0.0692/0.1005 | 基线-0.2797（中位） | 基线终值1.5217/1.7811；腿均值净（扣0.5%）入槽0.0088→0.0124、错过0.0144→0.0127，差（入-错）-0.0055→-0.0010；错过占入+错0.7801→0.7588 | 基线年因子1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；入-错腿均值差逐年+0.0022/-0.0139/+0.0009/-0.0007/+0.0086/-0.0091（2021~2026，符号反复） | 基线净值1.819（302周）；同日配对差按周等权t中位-0.136（158周，周均差-0.0009）；入槽-EW周t 2.667（263周）、错过-EW周t 3.504（200周） | 主板合格池等权腿（同1182日、日均池2789.1）均值净扣0.5% -0.0009（日均口径-0.0007）；同期同量随机入槽量0.0007、错过量0.0037；入槽-EW +0.0117、错过-EW +0.0142，入槽-随机+0.0105、错过-随机+0.0099 | 不适用（同一样本槽位审计，无真样本外，滚动样本外未核实） | 供给浪费在数量不在质量：错过占可行动候选（入+错）0.7698、每入槽1条错过3.3443条且错过池对等权/随机同样有正差，但同日配对入-错差≈0（日均+0.0007、周t-0.136），聚合错过均值高0.0027/腿来自满槽日的时点构成而非抽取漏掉好票，八槽的机会成本是容量/暴露上限、不是选票质量损失；formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2017-1215/4502_topic && python3 run.py > output.txt`（已实跑exit=0，约14秒；只读本地18w-work面板）

## 口径分清（四类命运 + 爆发弃权单列）

- **入槽 entered 914**（占候选0.1461）：闭仓腿911 + 窗口末10日内入场未平3（引擎原口径，净值按市价计；假设腿收益截断至窗口末，错过腿同口径）。入槽闭仓腿假设收益与引擎腿乘数逐条assert一致。
- **槽满错过 missed_full 1716**（0.2743）：候选日空槽=0，整日候选（扣除已持同票）全错过；满槽日中位370日，占候选日0.3135。
- **溢出未抽中 missed_overflow 1344**（0.2148）：0<空槽<候选数、随机抽取未中；溢出日中位322日，占候选日0.2720。任一错过日691日，占候选日0.5846。
- **已持同票 held_dup 2284**（0.3651）：候选票已在槽内持有，引擎剔除——这是持仓重复、不是槽位错过，单列不计入错过（其假设腿均值净0.0109，与入槽相同量级）。
- **爆发日弃权单列**：42日、raw合计2035（未过滤计数），按冻结规则整日弃权，不入候选6258、不计槽位错过——与槽满错过是两种完全不同的供给损失，勿混加。
- 四类合计=6258/种子（assert）。错过假设腿：t收盘入场、t+10收盘离场（跌停封死/停牌顺延）、同成本；**非可执行组合**——无资金约束下重叠持有、同票跨日重复计数，sum_net（错过41.1089 vs 入槽9.9973，扣0.5%无权重求和）只是供给量级示意，不能换算终值、不能读作「多开槽能赚4倍」。

## 判定

1. **数量浪费大**：错过3060条占可行动候选（入槽+错过3974条）的0.7698，每入槽1条错过3.3443条、每候选日错过2.5884条；两段错过占比0.7801→0.7588、逐年0.6851~0.8244，始终是供给的大头。错过池含+50%腿中位11.0条（入槽3.0条），hit50率0.0036 vs 入槽0.0033——大涨腿多数也落在错过池，但这是数量基数效应（率基本相同），不是漏检。
2. **质量不浪费（同日配对为准）**：聚合均值错过0.0134 > 入槽0.0109（差-0.0027/腿，30种子仅0.1333份额入槽更好），但同日同池配对（322日、入槽与溢出错过并存）日均差+0.0007、t中位0.142、按周等权t-0.136——纯随机未抽中与抽中无质量差，符合机制零假设。聚合差来自构成：槽满错过均值0.0145最高，满槽日（此前入槽密集、候选供给旺盛的时点）候选本身质量偏好，而这些日子没有入槽腿可比；溢出错过0.0123亦略高于入槽。逐年入-错差符号反复（2022 -0.0139、2025 +0.0086、2026 -0.0091），无稳定方向。
3. **错过池是真供给、不是垃圾**：错过腿对主板合格池等权差+0.0142/腿、周t 3.504，对同期同量随机差+0.0099，与入槽（+0.0117、周t 2.667、随机差+0.0105）同量级——62候选池的正差分布在全部可行动候选上，八槽只收割其中约23%的条数。机会成本因此是**容量/暴露**问题：约束绑定的是能同时持有几条，而不是从池里挑错了票；但扩槽的真实收益涉及资金摊薄、腿间相关与占用率变化，本项未测槽位数变体（不扫参数），扩槽终值未核实，不得由本审计外推。
4. **胜率/分布**：错过胜率0.5239 > 入槽0.5118、中位净0.0031 > 0.0014、p10更浅（-0.0692 vs -0.0789），与均值差同向，同样是时点构成效应而非同日质量差（槽满胜率0.5254、溢出0.5274）；成本三档下排序不变（成本对差值抵消）。
5. 冻结规则不变，formal_pass=0；本项不涉及过线候选报告。

## 未核实与边界

- 错过假设腿为无资金约束的逐条收益，腿间重叠/同票重复/相关性未建模；「供给浪费」是条数与逐条质量口径，不是可回收收益口径，扩槽或改抽取规则的终值未核实（且按纪律不在本项扫槽位数）。
- 30种子共享同一数据，种子间份额/分位是抽取不确定性、不是独立样本显著性；显著性只看同日配对t与周等权t。
- 满槽日候选质量偏好的成因（供给旺盛期状态 vs 此前入槽腿的时点选择）未分解，未核实；爆发日2035条raw候选的假设收益不在本项口径（弃权审计另题）。
- 封涨/跌停为日线近似（luS/dnS），真封单/排队成交未核实；面板日收益连乘（|日收益|>25%置0），精确复权/分红未核实；成本三档为假设值，滑点真实值未核实（纸面0样本）。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=0 (slot-missed audit only, no rule variant, no threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 entry_days=1430 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29 cand_per_day_med=4.0
BASE62 term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
REPLICA_OK 62 baseline=2.7307 legs_med=911
FATE_CHECK entered+missed_full+missed_overflow+held_dup=6258 per seed; entered closed-leg gross-cost matches engine mult (assert); open_at_e_med=3 entered within 10d of window end still open in engine, hypothetical gross truncated at e same basis for missed
BURST_SEPARATE burst_days=42 burst_raw_total=2035 (>20 abstention by frozen rule, excluded from slot-missed; raw unfiltered, not fate-counted)
FATE entered n_med=914 n_p10=912 n_p90=917 share_cand_med=0.1461 mean_net_c025_med=0.0134 mean_net_c05_med=0.0109 mean_net_c10_med=0.0059 med_net_c05_med=0.0014 win_med=0.5118 hit50_med=0.0033 hit50_n_med=3.0 p10_net_med=-0.0789 p90_net_med=0.1027 meanlog_c05_med=0.0071 sum_net_c05_med=9.9973
FATE missed_full n_med=1716 n_p10=1668 n_p90=1738 share_cand_med=0.2743 mean_net_c025_med=0.0170 mean_net_c05_med=0.0145 mean_net_c10_med=0.0095 med_net_c05_med=0.0039 win_med=0.5254 hit50_med=0.0030 hit50_n_med=5.0 p10_net_med=-0.0679 p90_net_med=0.1011 meanlog_c05_med=0.0109 sum_net_c05_med=25.0225
FATE missed_overflow n_med=1344 n_p10=1301 n_p90=1399 share_cand_med=0.2148 mean_net_c025_med=0.0148 mean_net_c05_med=0.0123 mean_net_c10_med=0.0073 med_net_c05_med=0.0029 win_med=0.5274 hit50_med=0.0041 hit50_n_med=5.5 p10_net_med=-0.0698 p90_net_med=0.0996 meanlog_c05_med=0.0087 sum_net_c05_med=16.5803
FATE missed_all n_med=3060 n_p10=3014 n_p90=3094 share_cand_med=0.4889 mean_net_c025_med=0.0159 mean_net_c05_med=0.0134 mean_net_c10_med=0.0084 med_net_c05_med=0.0031 win_med=0.5239 hit50_med=0.0036 hit50_n_med=11.0 p10_net_med=-0.0692 p90_net_med=0.1005 meanlog_c05_med=0.0099 sum_net_c05_med=41.1089
FATE held_dup n_med=2284 n_p10=2249 n_p90=2330 share_cand_med=0.3651 mean_net_c025_med=0.0134 mean_net_c05_med=0.0109 mean_net_c10_med=0.0059 med_net_c05_med=0.0007 win_med=0.5067 hit50_med=0.0020 hit50_n_med=4.5 p10_net_med=-0.0719 p90_net_med=0.0984 meanlog_c05_med=0.0076 sum_net_c05_med=25.0947
WASTE missed_share_of_entered_plus_missed_med=0.7698 missed_per_entered_med=3.3443 missed_per_candday_med=2.5884
DAYS full_days_med=370 share_canddays_med=0.3135 share_entrydays_med=0.2591
DAYS overflow_days_med=322 share_canddays_med=0.2720 share_entrydays_med=0.2248
DAYS any_missed_days_med=691 share_canddays_med=0.5846 share_entrydays_med=0.4832
DIFF entered_minus_missed mean_net_diff_med=-0.0027 diff_p10=-0.0063 diff_p90=0.0000 share_seeds_entered_better=0.1333 (30 seeds share same data, descriptive not independent-sample t)
SAMEDAY_PAIR days_both_med=322 daily_mean_gross_diff_mean_med=0.0007 daily_diff_median_med=-0.0055 daily_diff_t_med=0.142 share_days_entered_better_med=0.4578
WEEK_PAIR nweeks_med=158 weekly_eqwt_diff_mean_med=-0.0009 weekly_diff_t_med=-0.136 weekly_t_p10=-1.091 weekly_t_p90=1.406
SLICE seg1_2021_23 entered_n_med=454 entered_mean_net_c05_med=0.0088 entered_win_med=0.5083 entered_hit50_med=0.0022 missed_n_med=1606 missed_mean_net_c05_med=0.0144 missed_win_med=0.5388 missed_hit50_med=0.0006 diff_mean_med=-0.0055 missed_share_med=0.7801
SLICE seg2_2024_26 entered_n_med=460 entered_mean_net_c05_med=0.0124 entered_win_med=0.5141 entered_hit50_med=0.0054 missed_n_med=1450 missed_mean_net_c05_med=0.0127 missed_win_med=0.5112 missed_hit50_med=0.0068 diff_mean_med=-0.0010 missed_share_med=0.7588
SLICE y2021 entered_n_med=126 entered_mean_net_c05_med=0.0148 entered_win_med=0.5238 entered_hit50_med=0.0000 missed_n_med=274 missed_mean_net_c05_med=0.0136 missed_win_med=0.5193 missed_hit50_med=0.0000 diff_mean_med=0.0022 missed_share_med=0.6851
SLICE y2022 entered_n_med=168 entered_mean_net_c05_med=0.0077 entered_win_med=0.5118 entered_hit50_med=0.0000 missed_n_med=794 missed_mean_net_c05_med=0.0216 missed_win_med=0.6008 missed_hit50_med=0.0000 diff_mean_med=-0.0139 missed_share_med=0.8244
SLICE y2023 entered_n_med=160 entered_mean_net_c05_med=0.0051 entered_win_med=0.5016 entered_hit50_med=0.0062 missed_n_med=542 missed_mean_net_c05_med=0.0042 missed_win_med=0.4594 missed_hit50_med=0.0018 diff_mean_med=0.0009 missed_share_med=0.7715
SLICE y2024 entered_n_med=146 entered_mean_net_c05_med=0.0099 entered_win_med=0.4863 entered_hit50_med=0.0000 missed_n_med=434 missed_mean_net_c05_med=0.0103 missed_win_med=0.4921 missed_hit50_med=0.0046 diff_mean_med=-0.0007 missed_share_med=0.7485
SLICE y2025 entered_n_med=184 entered_mean_net_c05_med=0.0277 entered_win_med=0.5870 entered_hit50_med=0.0082 missed_n_med=614 missed_mean_net_c05_med=0.0196 missed_win_med=0.5463 missed_hit50_med=0.0083 diff_mean_med=0.0086 missed_share_med=0.7693
SLICE y2026 entered_n_med=131 entered_mean_net_c05_med=-0.0045 entered_win_med=0.4462 entered_hit50_med=0.0077 missed_n_med=400 missed_mean_net_c05_med=0.0055 missed_win_med=0.4866 missed_hit50_med=0.0049 diff_mean_med=-0.0091 missed_share_med=0.7540
CTRL_EW mainboard_elig_EW_leg n_stockdays=3296743 cand_days=1182 pool_per_day_mean=2789.1 mean_net_c025=0.0016 mean_net_c05=-0.0009 mean_net_c10=-0.0059 daymean_net_c05=-0.0007 med_net_c05=-0.0073 win=0.4523 hit50=0.0020
CTRL_RAND matched_random_enteredcount n_med=914 mean_net_c05_med=0.0007 win_med=0.4628 hit50_med=0.0022
CTRL_RAND matched_random_missedcount n_med=3060 mean_net_c05_med=0.0037 win_med=0.4627 hit50_med=0.0019
CTRL_DIFF entered_minus_EWdaymean=0.0117 missed_minus_EWdaymean=0.0142 entered_minus_random_med=0.0105 missed_minus_random_med=0.0099
WEEK_CTRL entered_minus_EW nweeks_med=263 weekly_diff_mean_med=0.0080 weekly_t_med=2.667
WEEK_CTRL missed_all_minus_EW nweeks_med=200 weekly_diff_mean_med=0.0114 weekly_t_med=3.504
NOTE missed hypothetical legs use identical t close entry, t+10 close exit with dnS/nontraded deferral, same cost; they are NOT an executable portfolio (no capital/slot, overlapping, same stock may repeat across days/seeds)
NOTE entered vs missed within same candidate pool is random-draw vs not-drawn/full-slot: ex-ante no selection skill in engine, so mean diff near 0 is the mechanism null; full-slot days differ by timing/state, overflow days are pure random non-draw
NOTE 2026 partial to 2026-11-30; rolling OOS not applicable to same-sample audit
formal_pass=0 (slot-missed opportunity-cost audit only; frozen paper-only 62 unchanged, no slot-count variant tested)
```
