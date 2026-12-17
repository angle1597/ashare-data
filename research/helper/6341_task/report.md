# HELPER 6341 548四月多次code跨度件数矩阵格占总盘构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2/3-5/≥6年×2/3/≥4件九格占总盘316为33.86/0.63/0.00、35.76/13.92/1.58、6.01/6.96/1.27合计99.99%对回6336列内占比未验收益,formal_pass=0（6341_task） |

可复跑：`python3 ~/workspace/6341_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
span_le2 codes 109 counts_2_3_ge4 [107, 2, 0]
span_3_5 codes 162 counts_2_3_ge4 [113, 44, 5]
span_ge6 codes 45 counts_2_3_ge4 [19, 22, 4]
span_le2 cell_share_of_total316_pct_2_3_ge4 [33.86, 0.63, 0.0] row_cell_sum 34.49
span_3_5 cell_share_of_total316_pct_2_3_ge4 [35.76, 13.92, 1.58] row_cell_sum 51.26
span_ge6 cell_share_of_total316_pct_2_3_ge4 [6.01, 6.96, 1.27] row_cell_sum 14.24
multi_codes 316 nine_cell_share_sum 99.99 col_totals [239, 68, 9]
note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
