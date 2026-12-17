# HELPER 6291 548四月多次code跨度≥6年队列按件数构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≥6年45个code中2件19占42.22%、3件22占48.89%、≥4件4占8.89%对回6281/6286两队列109+162+45=316及件数总盘239/68/9未验收益,formal_pass=0（6291_task） |

可复跑：`python3 ~/workspace/6291_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 count_dist {2: 239, 3: 68, 4: 9}
total_2 239 total_3 68 total_ge4 9 sum 316
span_ge6_codes 45 share_of_multi 0.1424
span_ge6_count_dist {2: 19, 3: 22, 4: 4}
span_ge6_2 19 share_of_45 0.4222
span_ge6_3 22 share_of_45 0.4889
span_ge6_ge4 4 share_of_45 0.0889
reconcile_6276_6281 True True True
span_3_5_codes_6286 162
span_le2_codes_6281 109 span_ge6_codes 45 sum_three_bands 316
reconcile_bands True True True
reconcile_total_counts True True True True
reconcile_ge6_sum True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
