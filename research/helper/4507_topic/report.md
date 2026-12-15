# 4507 62扩槽容量敏感性审计（续4502：预注册12/16槽）

机制一句：4502显示错过占可行动候选0.7698且同日配对质量差≈0、机会成本在容量不在选票，若容量真是绑定约束，扩槽（单槽权重1/K等比缩放、总资金=1、其余冻结）应提高暴露与终值；若候选供给跟不上槽数，闲置现金与单槽摊薄反而压低终值、只换回撤变浅。本项只测预注册12/16两格，样本内敏感性不采纳为新规则，formal_pass=0。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258条（1182候选日）30种子取中位；闭仓腿8槽911/12槽1238/16槽1484，入槽914/1242/1486；新试2格（仅预注册K=12/16，不扫其它槽数/阈值） | 2021-01-04~2026-11-30（1431日，入场日1430）；面板2020-09-28~2026-12-08；2026至11-30部分年 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；另上市≥120日、bad60=0、价≥3 | 信号u=t-1收盘已知，t收盘入场→(t+10)收盘离场（跌停封死/停牌顺延，入场封涨停剔除可替补），K槽等权随机抽取、单槽权重1/K、空槽现金收益0，爆发日raw>20弃权、已持同票剔除，其余冻结 | 终值8槽3.5975/2.7307/1.5725、12槽3.4749/2.6968/1.6280、16槽3.0992/2.4702/1.5782 | 扣0.5%终值中位8槽2.7307（p10 2.1614/p90 3.7849，assert复现）/12槽2.6968（2.2134/3.2807）/16槽2.4702（2.2692/2.8005） | 中位8槽-0.2797/12槽-0.2436/16槽-0.2289 | 8槽1.5217/1.7811；12槽1.5616/1.6258（对8槽比1.0262/0.9128）；16槽1.4779/1.6639（0.9712/0.9342） | 12槽年因子1.1175/1.2614/1.1113/1.0705/1.6145/0.9489；16槽1.1222/1.2286/1.0696/1.0871/1.5217/1.0192（2021~2026；8槽1.1985/1.1892/1.0966/1.1323/1.6752/0.9298） | 净值周t（302周）8槽1.819/12槽2.078/16槽2.049 | 主板合格池等权腿（同1182日、日均池2789.1）均值净扣0.5%-0.0009（日均口径-0.0007）；入槽腿均值净8/12/16槽0.0108/0.0105/0.0118，对等权差+0.0115/+0.0112/+0.0126，对同日同量随机差+0.0104/+0.0091/+0.0096，入槽-等权周t 2.667/2.401/2.669 | 不适用（同一样本容量敏感性，无真样本外，滚动样本外未核实） | 容量上限不值得改：扩槽多收腿（12槽+328腿/16槽+572腿）且回撤变浅、周t升高，但占用率0.7984→0.7230→0.6495、暴露0.7992→0.7146→0.6572被闲置现金摊薄，扣0.5%终值2.7307→2.6968→2.4702不升反降，冻结8槽不变，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2027-1215/4507_topic && python3 run.py > output.txt`（已实跑exit=0，约27秒；只读本地18w-work面板）

## 占用率与命运（30种子中位，扣0.5%腿口径）

- **8槽（冻结基线）**：平均占用6.3871槽、占用率0.7984、满槽日占比0.5874、暴露0.7992、闲置现金0.2008；入槽914、槽满错过1716、溢出未抽中1344、已持同票2284，错过占入+错0.7701；腿均值净0.0108、胜率0.5102、hit50率0.0033。
- **12槽**：平均占用8.6765槽、占用率0.7230、满槽日0.4210、暴露0.7146、闲置0.2854；入槽1242、槽满错过944、溢出1015、已持同票3050，错过占比0.6122；腿均值净0.0105、胜率0.5131、hit50率0.0032。
- **16槽**：平均占用10.3920槽、占用率0.6495、满槽日0.2687、暴露0.6572、闲置0.3428；入槽1486、槽满错过440、溢出768、已持同票3564，错过占比0.4485；腿均值净0.0118、胜率0.5174、hit50率0.0040。
- 四类命运每种子每K合计=6258（assert）；各中位之和可与合计中位差1条（中位不可加），不影响判定。占用率=每日入场后占用槽数/K的均值，暴露=占用槽市值/净值的均值。

## 判定

1. **终值不升反降**：扣0.5%终值中位12槽2.6968（对8槽比0.9876、差-0.0339）、16槽2.4702（比0.9046、差-0.2605）；扣0.25%同样更低（3.4749/3.0992 vs 3.5975），扣1%时12槽1.6280略高、16槽1.5782与8槽1.5725基本持平——高成本下多腿摊薄单腿成本占比的效应只够抵消暴露损失，不构成扩槽理由。两段上12槽前段比1.0262、后段0.9128，16槽两段0.9712/0.9342，均无稳定增益。
2. **病根是暴露摊薄、不是边际腿变差**：候选日均仅5.29条、持有10日，槽数翻倍后平均占用只从6.3871升到10.3920槽，已持同票从2284涨到3564——供给与同票重复先饱和，占用率与暴露反而下降、闲置现金0.2008→0.3428。边际腿质量没坏：腿均值净0.0108→0.0105→0.0118，对等权/随机差三档同量级（见表），与4502「错过池质量不差」一致；赚不到扩槽的钱是因为钱没投出去，不是投错了。
3. **换来的是平滑、不是收益**：最大回撤中位-0.2797→-0.2436→-0.2289（同种子配对回撤变浅份额12槽0.8333、16槽1.0000），终值p10抬升（2.1614→2.2134→2.2692）、p90压低，周t 1.819→2.078→2.049——这是分散+降暴露的机械结果，等价于把一部分资金放现金，不需要改容量上限去实现，更不能读作策略变强。
4. **种子不确定性大**：同种子序号配对终值比中位12槽1.0351（p10 0.6398/p90 1.3146、胜8槽份额0.5333）、16槽0.9173（0.6683/1.2224、0.3667）；配对中位与中位之比方向不一致（12槽），说明抽取噪声量级盖过容量效应本身，样本内更无从采纳（配对种子间rng流因抽取量不同而不同，仅描述性）。
5. **结论**：容量上限不值得改，冻结8槽不变；12/16不采纳为新规则，formal_pass=0，本项不涉及过线候选报告。若未来要重议容量，须预注册样本外/纸面证据，且应先解决暴露摊薄（如空槽资金再配置）——那是另一个规则、须另行预注册，本项未测、未核实。

## 未核实与边界

- 同一样本敏感性：12/16的全部数字为样本内，未核实样本外；不换槽数重扫、不扫阈值救活。
- 空槽现金收益按0计；现金理财/再配置、单槽权重非等比（如按空槽数动态加权）未测，未核实。
- 封涨/跌停为日线近似（luS/dnS），真封单/排队成交未核实；面板日收益连乘（|日收益|>25%置0），精确复权/分红未核实；成本三档为假设值，滑点真实值未核实（纸面0样本）。
- 30种子共享同一数据，种子份额/分位是抽取不确定性、不是独立样本显著性。

## 全结果（output.txt原样）

```
DATA panel T=1500 N=3446 2020-09-28..2026-12-08 trials_new=2 (preregistered K=12,16 only; no other slot count, no threshold scan)
WINDOW 2021-01-04..2026-11-30 days=1431 entry_days=1430 seg_split=2023-12-29 universe=mainboard PIT_isST<0.5 incl_delisted_in_panel
CAND62 total=6258 cand_days=1182 cand_per_day_mean=5.29
K8 w0=0.1250 term_c025=3.5975 term_c05=2.7307 term_c10=1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg1_2021_23=1.5217 seg2_2024_26=1.7811 week_t=1.819 nweeks=302 legs_med=911 y2021=1.1985 y2022=1.1892 y2023=1.0966 y2024=1.1323 y2025=1.6752 y2026=0.9298
K8_OCC occ_slots_mean_med=6.3871 occ_rate_med=0.7984 full_day_share_med=0.5874 expo_mean_med=0.7992 idle_cash_share_med=0.2008 entered_med=914 missed_full_med=1716 missed_overflow_med=1344 missed_all_med=3061 held_dup_med=2284 missed_share_entered_plus_missed_med=0.7701 leg_mean_net_c05_med=0.0108 leg_win_med=0.5102 leg_hit50_med=0.0033
K12 w0=0.0833 term_c025=3.4749 term_c05=2.6968 term_c10=1.6280 p10=2.2134 p90=3.2807 dd_med=-0.2436 seg1_2021_23=1.5616 seg2_2024_26=1.6258 week_t=2.078 nweeks=302 legs_med=1238 y2021=1.1175 y2022=1.2614 y2023=1.1113 y2024=1.0705 y2025=1.6145 y2026=0.9489
K12_OCC occ_slots_mean_med=8.6765 occ_rate_med=0.7230 full_day_share_med=0.4210 expo_mean_med=0.7146 idle_cash_share_med=0.2854 entered_med=1242 missed_full_med=944 missed_overflow_med=1015 missed_all_med=1960 held_dup_med=3050 missed_share_entered_plus_missed_med=0.6122 leg_mean_net_c05_med=0.0105 leg_win_med=0.5131 leg_hit50_med=0.0032
K16 w0=0.0625 term_c025=3.0992 term_c05=2.4702 term_c10=1.5782 p10=2.2692 p90=2.8005 dd_med=-0.2289 seg1_2021_23=1.4779 seg2_2024_26=1.6639 week_t=2.049 nweeks=302 legs_med=1484 y2021=1.1222 y2022=1.2286 y2023=1.0696 y2024=1.0871 y2025=1.5217 y2026=1.0192
K16_OCC occ_slots_mean_med=10.3920 occ_rate_med=0.6495 full_day_share_med=0.2687 expo_mean_med=0.6572 idle_cash_share_med=0.3428 entered_med=1486 missed_full_med=440 missed_overflow_med=768 missed_all_med=1209 held_dup_med=3564 missed_share_entered_plus_missed_med=0.4485 leg_mean_net_c05_med=0.0118 leg_win_med=0.5174 leg_hit50_med=0.0040
REPLICA_OK 62 baseline K8 term_c05=2.7307 legs_med=911
DIFF K12_vs_K8 term_ratio_med=0.9876 term_diff=-0.0339 dd_diff=+0.0362 seg1_ratio=1.0262 seg2_ratio=0.9128 week_t_diff=+0.259 legs_diff=+328 occ_rate_diff=-0.0754 expo_diff=-0.0846 paired_seed_term_ratio_med=1.0351 paired_seed_ratio_p10=0.6398 paired_seed_ratio_p90=1.3146 share_seeds_K_beats_K8=0.5333 share_seeds_dd_shallower=0.8333 (same seed index, rng stream differs by draw size; descriptive)
DIFF K16_vs_K8 term_ratio_med=0.9046 term_diff=-0.2605 dd_diff=+0.0508 seg1_ratio=0.9712 seg2_ratio=0.9342 week_t_diff=+0.229 legs_diff=+572 occ_rate_diff=-0.1489 expo_diff=-0.1420 paired_seed_term_ratio_med=0.9173 paired_seed_ratio_p10=0.6683 paired_seed_ratio_p90=1.2224 share_seeds_K_beats_K8=0.3667 share_seeds_dd_shallower=1.0000 (same seed index, rng stream differs by draw size; descriptive)
CTRL_EW mainboard_elig_EW_leg n_stockdays=3296743 cand_days=1182 pool_per_day_mean=2789.1 mean_net_c025=0.0016 mean_net_c05=-0.0009 mean_net_c10=-0.0059 daymean_net_c05=-0.0007 med_net_c05=-0.0073 win=0.4523 hit50=0.0020
CTRL K8 entered_leg_mean_net_c05_med=0.0108 minus_EWdaymean=+0.0115 matched_random_mean_net_c05_med=0.0002 entered_minus_random_med=+0.0104 weekly_entered_minus_EW nweeks_med=263 weekly_diff_mean_med=0.0080 weekly_t_med=2.667
CTRL K12 entered_leg_mean_net_c05_med=0.0105 minus_EWdaymean=+0.0112 matched_random_mean_net_c05_med=0.0016 entered_minus_random_med=+0.0091 weekly_entered_minus_EW nweeks_med=267 weekly_diff_mean_med=0.0072 weekly_t_med=2.401
CTRL K16 entered_leg_mean_net_c05_med=0.0118 minus_EWdaymean=+0.0126 matched_random_mean_net_c05_med=0.0020 entered_minus_random_med=+0.0096 weekly_entered_minus_EW nweeks_med=268 weekly_diff_mean_med=0.0077 weekly_t_med=2.669
NOTE K variants: total capital=1, w0=1/K, idle slot cash earns 0, all other rules frozen; entered fate partitions sum to 6258 per seed per K (assert)
NOTE in-sample capacity sensitivity only; adopting 12/16 would need preregistered OOS/paper evidence, not this run
NOTE 2026 partial to 2026-11-30; rolling OOS not applicable to same-sample sensitivity
formal_pass=0 (capacity sensitivity audit only; frozen paper-only 62 K=8 unchanged, 12/16 not adopted as new rule)
```
