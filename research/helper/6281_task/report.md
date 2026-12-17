# HELPER 6281 548四月多次code跨度≤2年队列按件数构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2年109个code中2件107占98.17%、3件2占1.83%、≥4件0占0.00%对回6276的109/316占34.49%及件数总盘239/68/9未验收益,formal_pass=0（6281_task） |

可复跑：`python3 ~/workspace/6281_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 count_dist {2: 239, 3: 68, 4: 9}
total_2 239 total_3 68 total_ge4 9 sum 316
span_le2_codes 109 share_of_multi 0.3449
span_le2_count_dist {2: 107, 3: 2}
span_le2_2 107 share_of_109 0.9817
span_le2_3 2 share_of_109 0.0183
span_le2_ge4 0 share_of_109 0.0
reconcile_6276 True True True
reconcile_total_counts True True True True
reconcile_le2_sum True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
