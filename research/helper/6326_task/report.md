# HELPER 6326 548四月多次code跨度≥6年队列行内件数占比构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≥6年45个code行内2件19占42.22%、3件22占48.89%、≥4件4占8.89%合计100.00%对6321跨度3-5年行内69.75%/27.16%/3.09%未验收益,formal_pass=0（6326_task） |

可复跑：`python3 ~/workspace/6326_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 span_ge6_codes 45
row_counts 2 19 3 22 ge4 4 row_sum 45
row_shares_pct 2 42.22 3 48.89 ge4 8.89 sum 100.0
reconcile_6321_span_3_5_row_shares 69.75/27.16/3.09 of 162; this row n 45
reconcile_totals True True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
