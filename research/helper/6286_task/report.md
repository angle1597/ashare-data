# HELPER 6286 548四月多次code跨度3-5年队列按件数构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度3-5年162个code中2件113占69.75%、3件44占27.16%、≥4件5占3.09%对回6281跨度≤2年109及三档109+162+45=316未验收益,formal_pass=0（6286_task） |

可复跑：`python3 ~/workspace/6286_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 count_dist {2: 239, 3: 68, 4: 9}
total_2 239 total_3 68 total_ge4 9 sum 316
span_3_5_codes 162 share_of_multi 0.5127
span_3_5_count_dist {2: 113, 3: 44, 4: 5}
span_3_5_2 113 share_of_162 0.6975
span_3_5_3 44 share_of_162 0.2716
span_3_5_ge4 5 share_of_162 0.0309
reconcile_6276_6281 True True True
span_le2_codes_6281 109 span_ge6_codes 45 sum_three_bands 316
reconcile_bands True True True
reconcile_total_counts True True True True
reconcile_3_5_sum True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
