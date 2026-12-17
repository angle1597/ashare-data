# HELPER 6321 548四月多次code跨度3-5年队列行内件数占比构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度3-5年162个code行内2件113占69.75%、3件44占27.16%、≥4件5占3.09%合计100.00%对6316跨度≤2年行内98.17%/1.83%/0.00%未验收益,formal_pass=0（6321_task） |

可复跑：`python3 ~/workspace/6321_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 span_3_5_codes 162
row_counts 2 113 3 44 ge4 5 row_sum 162
row_shares_pct 2 69.75 3 27.16 ge4 3.09 sum 100.0
reconcile_6316_span_le2_row_shares 98.17/1.83/0.00 of 109; this row n 162
reconcile_totals True True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
