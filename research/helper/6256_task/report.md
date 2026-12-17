# HELPER 6256 548四月多次code两件队列跨度分布构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 2件239跨度≤2年107占44.77%、3-4年86占35.98%、≥5年46占19.25%中位3年未验收益,formal_pass=0（6256_task） |

可复跑：`python3 ~/workspace/6256_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
count2_codes 239 span_median 3 span_mean 3.0795
span 1 codes 24 share 0.1004
span 2 codes 83 share 0.3473
span 3 codes 49 share 0.205
span 4 codes 37 share 0.1548
span 5 codes 27 share 0.113
span 6 codes 17 share 0.0711
span 7 codes 2 share 0.0084
span_le2 107 share 0.4477 span_3_4 86 share 0.3598 span_ge5 46 share 0.1925
reconcile True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
