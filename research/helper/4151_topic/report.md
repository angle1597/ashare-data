# 4151 62候选容量测算（日成交额5%上限）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 候选6258例、唯一交易3126笔（已平仓3123）、30种子pooled 27432笔；独立周数未核实（本项不算收益周t） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，上市≥120日，PIT isST<0.5，价≥3，bad60=0，含面板内退市股（3446股） | 62冻结：信号t-1、入场t收盘、持10日T+1、8槽、爆发日候选>20不进槽、30种子0-29 | 不适用（容量算术审计；基线复现扣0.5%中位2.7307） | 基线复现2.7307（assert通过，非新结果）；p10/p90未核实（本项未算） | 未核实（本项未算） | 未核实（本项未算分段收益） | 唯一交易入场日成交额中位逐年见下（2021年19312887元→2026年46321260元） | 不适用，未核实 | 不适用（无对照组收益比较） | 不适用（无定参，5%为任务预定上限） | 按单槽≤日成交额5%、8槽等权，唯一交易入场日口径可承载总资金中位12891910元、p10口径5752071元（90%入场不超限），min(入场,离场)保守口径中位10741209元、p10口径4790637元；100万元总资金下超限入场占比0.0000、1000万元下0.3461（保守口径0.4541），formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4151_topic && python3 run.py > output.txt`（只读本地 `~/workspace/18w-work/data/cache_full5_v2.npz`+`~/workspace/18w-work/bs_aligned_v2.npz`；62引擎沿4136/4103冻结口径；表内数字从 output.txt 复制；已实跑）

## 口径（写死）

- 容量定义：单槽仓位 ≤ 当日成交额5%；8槽等权 ⇒ 总资金 X ≤ 0.4×当日成交额。分位读法：p10口径 X 表示90%入场单槽不超5%上限，p25→75%，中位→50%。
- 成交额金额一律用 `bs_aligned_v2.npz` 的 `amt`（元）；引擎内 `AMT=Cf*V` 量级约真实成交额1/100、仅作分位排序，不可作金额（本项已避开）。`amt` 与交易所成交额逐笔一致性未核实。
- 三口径并报：入场日 amt、信号日20日均 amt（bs amt）、min(入场日,离场日) amt（保守，买卖两端都受限）。唯一交易入场日 amt 缺失/为零 0/3126。
- 试验计数：1个预定容量审计配置（5%为任务预定），无阈值扫描、无选优。formal_pass=0写死：容量算术界不是可交易性证明，5%参与率下市场冲击/滑点未核实（纸面0/30）。

## 结果（output.txt原样节选，金额单位元）

```
FUNNEL62 candidate_instances_post_burst_entry_eligible=6258 entry_days=1182
REPLICA62 median_term=2.7307 target=2.7307 entries_per_seed_median=914
AMT unique_trades_entry_day n=3126 amt_yuan p10=14380176 p25=20551783 median=32229774 p75=52264383 p90=88555580
CAPACITY unique_trades_entry_day total_8slot_yuan(=0.4*amt) p10=5752071 p25=8220713 median=12891910 p75=20905753 p90=35422232
CAPACITY unique_trades_entry_day total_capital=1000000 slot=125000 share_entries_slot_gt_5pct_amt=0.0000 median_participation=0.0039
CAPACITY unique_trades_entry_day total_capital=10000000 slot=1250000 share_entries_slot_gt_5pct_amt=0.3461 median_participation=0.0388
AMT unique_trades_min_entry_exit_day n=3123 amt_yuan p10=11976593 p25=17245551 median=26853022 p75=41062900 p90=60214597
CAPACITY unique_trades_min_entry_exit_day total_8slot_yuan(=0.4*amt) p10=4790637 p25=6898220 median=10741209 p75=16425160 p90=24085839
CAPACITY unique_trades_min_entry_exit_day total_capital=10000000 slot=1250000 share_entries_slot_gt_5pct_amt=0.4541 median_participation=0.0465
AMT candidates_entry_day n=6258 amt_yuan p10=13296106 p25=19306191 median=30817760 p75=48788635 p90=83278358
CAPACITY candidates_entry_day total_8slot_yuan(=0.4*amt) p10=5318443 p25=7722476 median=12327104 p75=19515454 p90=33311343
YEAR 2021 unique_entries=268 entry_amt_median_yuan=19312887 p10=9790118 total_8slot_at_median_yuan=7725155 total_8slot_at_p10_yuan=3916047
YEAR 2025 unique_entries=735 entry_amt_median_yuan=50217840 p10=28811048 total_8slot_at_median_yuan=20087136 total_8slot_at_p10_yuan=11524419
YEAR 2026 unique_entries=435 entry_amt_median_yuan=46321260 p10=26267286 total_8slot_at_median_yuan=18528504 total_8slot_at_p10_yuan=10506915
formal_pass=0 (capacity descriptive audit only; no new strategy, no threshold scan, downgrade observation)
```

读法：①冷门候选成交额并不极小——唯一交易入场日成交额中位32229774元、p10 14380176元，5%单槽上限中位1611489元（output.txt `per_slot_5pct` 行），8槽总资金中位口径12891910元。②保守口径（买卖两端取小）把中位压到10741209元、p10口径4790637元，应以此为容量主读数：约480万元总资金可使90%入场买卖两端单槽都不超5%，约1074万元为中位界（半数入场超限）。③纸面1万元、10万元、100万元三档超限占比均为0.0000，容量在纸面/小资金量级不是约束；1000万元档入场日口径超限0.3461、保守口径0.4541，中位参与率0.0388/0.0465，逼近5%上限、冲击未核实。④逐年成交额中位2021年19312887元升至2025年50217840元、2026年46321260元，近年容量界高于早期，全期分位被早期低成交额年份拉低，未来容量未核实。

## 未核实与边界

- `amt`（BaoStock）与交易所成交额一致性、复权/分红精确口径、真封单均未核实（沿4136边界）；封涨/跌停为近似。
- 5%参与率下市场冲击与真实滑点未核实（纸面0/30）；容量界是算术上限，不是「该资金量下终值不变」的证据，62真实滑点仍为第一优先待验项。
- 8槽等权假设：实际槽位资金随净值漂移（引擎 cap 逐槽复利），大资金下单槽占比偏离1/8的程度未核实。
- 本项为容量描述审计，不构成买入信号；formal_pass=0，未过线只写文件、降级观察，不报过线候选。

formal_pass=0
