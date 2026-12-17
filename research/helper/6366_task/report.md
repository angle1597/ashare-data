# HELPER 6366 548四月多次code跨度件数矩阵九格排序末三格构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 九格降序末三格跨度≥6年≥4件4占1.27%+跨度≤2年3件2占0.63%+≥4件0占0.00%合计6占总盘316的1.90%对6361末二格2占0.63%未验收益,formal_pass=0（6366_task） |

可复跑：`python3 ~/workspace/6366_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
span_le2 codes 109 counts_2_3_ge4 [107, 2, 0]
span_3_5 codes 162 counts_2_3_ge4 [113, 44, 5]
span_ge6 codes 45 counts_2_3_ge4 [19, 22, 4]
rank 1 span_3_5 count_band 2 codes 113 share_of_total316_pct 35.76 cum_codes 113 cum_share_pct 35.76
rank 2 span_le2 count_band 2 codes 107 share_of_total316_pct 33.86 cum_codes 220 cum_share_pct 69.62
rank 3 span_3_5 count_band 3 codes 44 share_of_total316_pct 13.92 cum_codes 264 cum_share_pct 83.54
rank 4 span_ge6 count_band 3 codes 22 share_of_total316_pct 6.96 cum_codes 286 cum_share_pct 90.51
rank 5 span_ge6 count_band 2 codes 19 share_of_total316_pct 6.01 cum_codes 305 cum_share_pct 96.52
rank 6 span_3_5 count_band ge4 codes 5 share_of_total316_pct 1.58 cum_codes 310 cum_share_pct 98.1
rank 7 span_ge6 count_band ge4 codes 4 share_of_total316_pct 1.27 cum_codes 314 cum_share_pct 99.37
rank 8 span_le2 count_band 3 codes 2 share_of_total316_pct 0.63 cum_codes 316 cum_share_pct 100.0
rank 9 span_le2 count_band ge4 codes 0 share_of_total316_pct 0.0 cum_codes 316 cum_share_pct 100.0
top7_cum_codes_6356 314 top7_cum_share_pct_6356 99.37
last2_cells [('span_le2', '3', 2, 0.63), ('span_le2', 'ge4', 0, 0.0)] last2_codes 2 last2_share_of_total316_pct 0.63
top7_plus_last2_codes 316 multi_codes 316
last3_cells [('span_ge6', 'ge4', 4, 1.27), ('span_le2', '3', 2, 0.63), ('span_le2', 'ge4', 0, 0.0)] last3_codes 6 last3_share_of_total316_pct 1.9 last2_codes_6361 2 last2_share_pct_6361 0.63
note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
