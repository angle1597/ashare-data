# HELPER 6296 548四月多次code跨度三档件数总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2/3-5/≥6年三档列合计2件239/3件68/≥4件9全对回件数总盘行109/162/45=316未验收益,formal_pass=0（6296_task） |

可复跑：`python3 ~/workspace/6296_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 count_dist {2: 239, 3: 68, 4: 9}
total_2 239 total_3 68 total_ge4 9 sum 316
span_le2 codes 109 2 107 3 2 ge4 0 row_sum 109
span_3_5 codes 162 2 113 3 44 ge4 5 row_sum 162
span_ge6 codes 45 2 19 3 22 ge4 4 row_sum 45
col_totals 2 239 3 68 ge4 9 grand 316
reconcile_cols_vs_total True True True
reconcile_rows True True True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
