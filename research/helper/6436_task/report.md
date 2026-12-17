# HELPER 6436 548四月多次code九格第一格对第七格比值构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 九格第一格113对第七格4比值28.2500差值109占总盘316的34.49%对6431第一对第六比值22.6000未验收益,formal_pass=0（6436_task） |

可复跑：`python3 ~/workspace/6436_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
span_le2 codes 109 counts_2_3_ge4 [107, 2, 0]
span_3_5 codes 162 counts_2_3_ge4 [113, 44, 5]
span_ge6 codes 45 counts_2_3_ge4 [19, 22, 4]
span_le2 cell_share_of_total316_pct_2_3_ge4 [33.86, 0.63, 0.0] row_cell_sum 34.49
span_3_5 cell_share_of_total316_pct_2_3_ge4 [35.76, 13.92, 1.58] row_cell_sum 51.26
span_ge6 cell_share_of_total316_pct_2_3_ge4 [6.01, 6.96, 1.27] row_cell_sum 14.24
multi_codes 316 nine_cell_share_sum 99.99 col_totals [239, 68, 9]
rank 1 span_3_5 count_band 2 codes 113 share_of_total316_pct 35.76 cum_codes 113 cum_share_pct 35.76
rank 2 span_le2 count_band 2 codes 107 share_of_total316_pct 33.86 cum_codes 220 cum_share_pct 69.62
rank 3 span_3_5 count_band 3 codes 44 share_of_total316_pct 13.92 cum_codes 264 cum_share_pct 83.54
rank 4 span_ge6 count_band 3 codes 22 share_of_total316_pct 6.96 cum_codes 286 cum_share_pct 90.51
rank 5 span_ge6 count_band 2 codes 19 share_of_total316_pct 6.01 cum_codes 305 cum_share_pct 96.52
rank 6 span_3_5 count_band ge4 codes 5 share_of_total316_pct 1.58 cum_codes 310 cum_share_pct 98.1
rank 7 span_ge6 count_band ge4 codes 4 share_of_total316_pct 1.27 cum_codes 314 cum_share_pct 99.37
rank 8 span_le2 count_band 3 codes 2 share_of_total316_pct 0.63 cum_codes 316 cum_share_pct 100.0
rank 9 span_le2 count_band ge4 codes 0 share_of_total316_pct 0.0 cum_codes 316 cum_share_pct 100.0
top3_cum_codes_6346 264 top3_cum_share_pct_6346 83.54
top5_cum_codes_6351 305 top5_cum_share_pct_6351 96.52
top7_cum_codes 314 top7_cum_share_pct 99.37 rank6_7_added_codes 9
last5_codes 30 last5_share_pct 9.49 last5_cells [('span_ge6', '2', 19), ('span_3_5', 'ge4', 5), ('span_ge6', 'ge4', 4), ('span_le2', '3', 2), ('span_le2', 'ge4', 0)]
last4_codes_6371 11 last4_share_pct 3.48 last4_cells [('span_3_5', 'ge4', 5), ('span_ge6', 'ge4', 4), ('span_le2', '3', 2), ('span_le2', 'ge4', 0)]
last3_codes_6366 6 last3_share_pct_6366 1.9
last6_codes 52 last6_share_pct 16.46 last6_cells [('span_ge6', '3', 22), ('span_ge6', '2', 19), ('span_3_5', 'ge4', 5), ('span_ge6', 'ge4', 4), ('span_le2', '3', 2), ('span_le2', 'ge4', 0)]
last5_codes_6376 30 last5_share_pct_6376 9.49
last7_codes 96 last7_share_pct 30.38 last7_cells [('span_3_5', '3', 44), ('span_ge6', '3', 22), ('span_ge6', '2', 19), ('span_3_5', 'ge4', 5), ('span_ge6', 'ge4', 4), ('span_le2', '3', 2), ('span_le2', 'ge4', 0)]
last6_codes_6381 52 last6_share_pct_6381 16.46
first_cell_codes 113 first_share_pct 35.76 last8_codes 203 last8_share_pct 64.24 first_to_last8_ratio 0.5567 last8_to_first_ratio 1.7965 diff_last8_minus_first_6401 90 diff_share_pct_6401 28.48 sum_check 316
first_cell_codes 113 seventh_cell_codes 4 first_to_seventh_ratio 28.25 seventh_to_first_ratio 0.0354 diff_first_minus_seventh 109 diff_share_pct 34.49 first_to_sixth_ratio_6431 22.6 sixth_cell_codes 5
note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
