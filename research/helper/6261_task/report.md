# HELPER 6261 548四月多次code三件队列跨度分布构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 3件68跨度≤4年27占39.71%、5年19占27.94%、≥6年22占32.35%中位5年未验收益,formal_pass=0（6261_task） |

可复跑：`python3 ~/workspace/6261_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
count3_codes 68 span_median 5.0 span_mean 4.7941
span 2 codes 2 share 0.0294
span 3 codes 11 share 0.1618
span 4 codes 14 share 0.2059
span 5 codes 19 share 0.2794
span 6 codes 16 share 0.2353
span 7 codes 6 share 0.0882
span_le4 27 share 0.3971 span_5 19 share 0.2794 span_ge6 22 share 0.3235
reconcile True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
