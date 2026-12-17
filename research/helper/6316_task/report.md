# HELPER 6316 548四月多次code跨度≤2年队列行内件数占比构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2年109个code行内2件107占98.17%、3件2占1.83%、≥4件0占0.00%合计100.00%对6311的≥4件列占比0.00%/55.56%/44.44%未验收益,formal_pass=0（6316_task） |

可复跑：`python3 ~/workspace/6316_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 span_le2_codes 109
row_counts 2 107 3 2 ge4 0 row_sum 109
row_shares_pct 2 98.17 3 1.83 ge4 0.0 sum 100.0
reconcile_6311_ge4_col_shares span_le2/3_5/ge6 0.00/55.56/44.44 of ge4_total 9; this row ge4 0
reconcile_totals True True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
