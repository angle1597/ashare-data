# 4493 62同票重复入选审计（重复次数分布、间隔、贡献集中度、剔除重复后终值）

机制一句：若62终值主要靠少数票反复入槽贡献，同票只许首次入槽（其后永久剔除，预定规则、不扫间隔阈值）后终值应明显塌陷且贡献前10/前1%占比高；若剔重后终值大体保留、贡献分散，收益是候选池广度而非少数票重复收割。本项只判定、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选池6258（1182日、日均5.29、distinct 842票）；基线入槽腿中位911/种子（distinct中位549.5票、重复腿中位362、占0.3976）、30种子；剔重版腿中位712（distinct=腿数，重复腿0，assert）；新试1格（预定剔重变体，基线为对照组，不扫间隔阈值） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；另上市≥120日、bad60=0、价≥3（elig口径同4486） | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场，八槽；入场封涨停luS剔除可替补，离场收盘跌停封死dnS顺延；剔重版仅候选再剔历史上已入槽过的票（永久），空槽无合格候选闲置（占用率中位0.7984→0.6233） | 基线0.25%/0.5%/1%=3.5975/2.7307/1.5725；剔重版1.6715/1.3442/0.8737 | 基线扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现，候选6258/1182日/腿911一并assert）；剔重版1.3442 p10 1.2135 p90 1.6517（中位比0.4923，配对中位比0.5057） | 基线-0.2797；剔重版-0.3085 | 基线2021-23 1.5217/2024-26 1.7811；剔重版1.1838/1.1781（两段为日净值比中位，乘积不严格等于终值中位） | 基线y2021~2026=1.1985/1.1892/1.0966/1.1323/1.6752/0.9298；剔重版1.0980/1.1125/0.9608/1.0255/1.2249/0.9284（2026为至11-30，年因子中位） | 基线1.819；剔重版0.686（302周，中位净值曲线含空仓周） | 对照组=基线，剔重版配对种子log终值差t=-12.769（30种子，配对中位比0.5057） | 不适用（同一样本重复入选审计，无真样本外，滚动样本外未核实） | 62收益高度依赖同票重复入槽：重复腿仅占0.3976却贡献log总和中位0.7797，剔重后终值2.7307→1.3442（占用率仅降至0.7806倍、log终值降至0.2945倍），且前10票占净log贡献0.6607（占正贡献0.1850），冻结规则不变、剔重版不采纳，formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1957-1215/4493_topic && python3 run.py > output.txt`（已实跑exit=0，约10秒；只读本地18w-work面板） |

## 口径分清（候选池重复 ≠ 入槽腿重复）

- **候选池重复**：6258候选按票计数，distinct 842票，重复条目5416占0.8655，≥2次683票（0.8112）、≥3次583票、≥5次425票，单票最高92次（sh603709）、均值7.4323次/票、中位5.0次、p90 17.0次；分布k1/k2/k3/k4/k5票数159/100/84/74/46，k6-10 182票占条目0.2263、k11-20 152票占0.3602、k21+ 45票占0.2319。相邻入选间隔中位1日、p75 2日、p90 67.5日，≤10日占0.8663、>250日占0.0508——候选池重复绝大部分是冷票状态的**连续日持续**（连续段共2569段、每段2.4360条、单段票274票占0.3254），不是反复进出；只看6258/842会高估「重复收割」。
- **实际入槽腿重复**（30种子按种子统计取中位）：腿911、distinct 549.5票、重复腿362占0.3976；≥2次217票（0.3969）、≥3次79.5票、单票最高中位10次；分布k1 332.5票/k2 138.5/k3 49.0/k4 17.0/k5+ 14.0票（k5+占腿0.0956）。同票相邻入槽间隔每种子中位的中位140.5日、均值中位233.99日，≤10日占0.1557（持10日到期当日再入）、≤20日0.3067、≤60日0.3803、>250日0.3619——入槽重复一半是隔年再冷、一小半是到期紧接着再入。
- **贡献集中度**（每种子按票汇总扣0.5%腿log贡献/腿净收益，30种子中位）：log总和中位6.3154，前1票占0.1016、前10票占0.6607、前1%（6票）占0.4558；净收益总和中位9.8197，前1票0.0900、前10票0.5282、前1% 0.3749。分母含负贡献票的抵消，故净占比高；换正贡献分母，前10票占正log 0.1850、正净收益0.2035，前1%占0.1257/0.1432——头部集中真实存在，但不是「十票撑起全部正收益」，是「头部正贡献大、长尾正负相抵后净额靠头部」。
- **首次腿 vs 重复腿**（种子内按入场先后）：首次腿中位549.5条、平均净收益0.0055、中位-0.0010、胜率0.4968、平均log 0.0026、占log总和0.2203；重复腿362条、平均净收益0.0188、中位0.0036、胜率0.5301、平均log 0.0137、占log总和0.7797。重复状态在入场时已知（历史入槽记录），不是前视；但本项未测「只做重复腿」规则，不据此改冻结规则。

## 全结果（output.txt原样，扣0.5%为主报）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=1 (prespecified no-repeat audit variant, baseline=control, no gap-threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29 cand_per_day_med=4.0
CAND_REPEAT distinct_stocks=842 repeat_entries=5416 repeat_entry_share=0.8655 stocks_ge2=683 stocks_ge2_share=0.8112 stocks_ge3=583 stocks_ge5=425 max_count=92 mean_per_distinct=7.4323 med_per_distinct=5.0 p90_per_distinct=17.0
CAND_REPEAT_HIST k1_stocks=159(0.1888)_entries=159(0.0254) k2_stocks=100(0.1188)_entries=200(0.0320) k3_stocks=84(0.0998)_entries=252(0.0403) k4_stocks=74(0.0879)_entries=296(0.0473) k5_stocks=46(0.0546)_entries=230(0.0368) k6_10_stocks=182(0.2162)_entries=1416(0.2263) k11_20_stocks=152(0.1805)_entries=2254(0.3602) k21p_stocks=45(0.0534)_entries=1451(0.2319)
CAND_TOP10 sh603709:92 sz002963:76 sz000020:62 sz002105:61 sh600421:50 sz002830:43 sh603895:37 sh600847:36 sh605118:35 sz002976:35
CAND_GAP n_gaps=5416 mean=35.95 p10=1.0 p25=1.0 med=1.0 p75=2.0 p90=67.5 share_le10=0.8663 share_11_20=0.0131 share_21_60=0.0179 share_61_120=0.0181 share_121_250=0.0338 share_gt250=0.0508
CAND_EPISODE episodes_total=2569 episodes_per_distinct_med=2.0 episodes_per_distinct_mean=3.0511 entries_per_episode=2.4360 stocks_single_episode=274 stocks_single_episode_share=0.3254
CELL62 base term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
OCC62 base slot_occupancy_med=0.7984 banned_cand_entries_med=0
CELL62 norepeat_first_only term_c025=1.6715 term_c05=1.3442 term_c10=0.8737 p10=1.2135 p90=1.6517 dd_med=-0.3085 seg1_2021_23=1.1838 seg2_2024_26=1.1781 week_t=0.686 nweeks=302 legs_med=712 paired_logdiff_t_vs_base=-12.769 paired_med_ratio=0.5057 y2021=1.0980 y2022=1.1125 y2023=0.9608 y2024=1.0255 y2025=1.2249 y2026=0.9284
OCC62 norepeat_first_only slot_occupancy_med=0.6233 banned_cand_entries_med=2996
REPLICA_OK 62 baseline=2.7307 legs_med=911
SLOT_REPEAT legs med=911.0000 p10=908.9000 p90=914.1000 distinct_stocks med=549.5000 p10=540.0000 p90=557.1000 repeat_legs med=362.0000 p10=352.9000 p90=371.1000 repeat_leg_share med=0.3976 p10=0.3868 p90=0.4073 stocks_ge2 med=217.0000 p10=212.7000 p90=224.1000 stocks_ge2_share med=0.3969 p10=0.3825 p90=0.4149 stocks_ge3 med=79.5000 p10=74.9000 p90=87.2000 max_count med=10.0000 p10=9.0000 p90=11.1000
SLOT_REPEAT_HIST_MED k1_stocks_med=332.5 k2_stocks_med=138.5 k3_stocks_med=49.0 k4_stocks_med=17.0 k5p_stocks_med=14.0 k5p_entry_share med=0.0956 p10=0.0851 p90=0.1105
SLOT_GAP_POOLED30SEEDS n_gaps=10846 mean=232.69 p10=10.0 p25=15.0 med=140.0 p75=349.0 p90=656.5 share_le10=0.1532 share_11_20=0.1543 share_21_60=0.0722 share_61_120=0.0926 share_121_250=0.1679 share_gt250=0.3599
SLOT_GAP_PERSEED med_of_med=140.5 mean_med=233.99 share_le10 med=0.1557 p10=0.1341 p90=0.1676 share_le20 med=0.3067 p10=0.2910 p90=0.3286 share_le60 med=0.3803 p10=0.3597 p90=0.3980 share_gt250 med=0.3619 p10=0.3396 p90=0.3765
CONTRIB_LOG total med=6.3154 p10=4.8865 p90=7.8970 top1_share med=0.1016 p10=0.0791 p90=0.1364 top10_share med=0.6607 p10=0.5708 p90=0.8609 top1pct_share(n_med=6) med=0.4558 p10=0.3878 p90=0.5908 top10_of_positive med=0.1850 p10=0.1667 p90=0.1977 top1pct_of_positive med=0.1257 p10=0.1085 p90=0.1355
CONTRIB_NET total med=9.8197 p10=8.0570 p90=11.3277 top1_share med=0.0900 p10=0.0729 p90=0.1132 top10_share med=0.5282 p10=0.4768 p90=0.6424 top1pct_share(n_med=6) med=0.3749 p10=0.3359 p90=0.4636 top10_of_positive med=0.2035 p10=0.1817 p90=0.2234 top1pct_of_positive med=0.1432 p10=0.1218 p90=0.1622
LEG_FIRST n med=549.5000 p10=540.0000 p90=557.1000 mean_net med=0.0055 p10=0.0032 p90=0.0083 med_net med=-0.0010 p10=-0.0030 p90=0.0012 win med=0.4968 p10=0.4795 p90=0.5099 mean_log med=0.0026 p10=0.0004 p90=0.0053 log_share_of_total med=0.2203 p10=0.0443 p90=0.3959
LEG_REPEAT n med=362.0000 p10=352.9000 p90=371.1000 mean_net med=0.0188 p10=0.0130 p90=0.0222 med_net med=0.0036 p10=0.0011 p90=0.0068 win med=0.5301 p10=0.5120 p90=0.5392 mean_log med=0.0137 p10=0.0089 p90=0.0165 log_share_of_total med=0.7797 p10=0.6041 p90=0.9557
LEGS_BY_YEAR base y2021_med=126 y2022_med=168 y2023_med=160 y2024_med=146 y2025_med=184 y2026_med=128 distinct_med=550
LEGS_BY_YEAR norepeat_first_only y2021_med=117 y2022_med=157 y2023_med=129 y2024_med=107 y2025_med=122 y2026_med=82 distinct_med=712
NOREPEAT_CHECK repeat_legs=0 all seeds (assert)
EXPOSURE_RATIO norepeat_vs_base legs_ratio=0.7816 occupancy_ratio=0.7806 term_ratio=0.4923 logterm_ratio=0.2945
NOTE contribution shares use per-seed totals (log sum / net-return sum of legs, unweighted by slot capital path); pooled gap mixes 30 alternative seed paths, per-seed gap line is the primary read
NOTE norepeat permanent ban shrinks eligible pool over time (banned candidate entries / occupancy / legs-by-year printed); terminal diff mixes repeat-quality and exposure shrinkage, not pure quality
formal_pass=0 (repeat-selection audit only; frozen paper-only 62 unchanged, no-repeat variant not adopted)
```

读法：

1. **剔重塌陷远超暴露收缩。** 剔重版终值1.3442（配对中位比0.5057、配对t-12.769），两段1.1838/1.1781双正但远低于基线1.5217/1.7811，周t 1.819→0.686，成本1%档0.8737<1。永久禁入使被禁候选条目中位2996条、腿911→712（0.7816倍）、占用率0.7984→0.6233（0.7806倍），逐年腿数后段收缩更明显（2026年128→82）；但log终值降至0.2945倍，远超约两成的暴露收缩——塌陷主体是重复腿质量（平均log 0.0137 vs 首次0.0026），不只是少交易。注意剔重版同时改变了每槽的选票构成与时点，配对差不是纯「删重复腿」的会计分解。
2. **对62的含义**：62不是「842票冷池广度收益」，而是「少数票在冷状态持续/再冷时被反复收割」——候选池842票、入槽549.5票、真正≥2次入槽217票，重复腿四成贡献近八成净log。纸面跟踪须预期同一票多次入槽是规则的常态而非异常；若实盘因主观厌倦/单票限额跳过重复入槽，预期终值向剔重版1.3442靠拢而非基线2.7307。反过来，这也意味着62的有效独立样本远小于911条腿，头部10票净log占比0.6607（正贡献占比0.1850）是其集中度风险的量级，单票暴雷/退市对终值的打击大于腿数暗示。
3. **判定**：重复入选是62收益的结构性来源，剔除即塌陷；本项不采纳剔重版、也不反向采纳「只做重复腿」（未测、样本内挑格），冻结paper-only规则不变。

## 未核实与边界

- 贡献占比为腿log/净收益的无权重汇总（未按槽位资金路径加权），与终值log不是同一会计量；占比分母含负贡献抵消，正贡献分母占比已并列报告。入槽间隔pooled行混30条替代种子路径，以每种子行为主读。
- 剔重版终值差混入暴露收缩（占用率0.7806倍、被禁候选2996条）与选票构成变化，非纯重复质量效应；未做暴露匹配的对照（如随机禁入同等数量票），该分解未核实。
- 重复腿优势可能含存活者成分（退市/ST票无法再入选，面板含退市但再入选天然要求存活且再达标），未单独分解，未核实。
- 封涨/跌停为日线近似（luS/dnS），真封单/排队成交未核实；面板日收益连乘（|日收益|>25%置0），精确复权/分红未核实；成本三档为假设值，滑点真实值未核实（纸面0样本）。
- 本项1格为预定审计变体，无多重校正；未经五线+代码末位奇偶分半，按报告门槛不得报过线。正式主线仍0，62 paper-only冻结规则不变。

formal_pass=0
