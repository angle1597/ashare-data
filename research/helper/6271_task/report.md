# HELPER 6271 548四月多次code跨度三队列总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 2/3/≥4件三队列跨度逐年合计与多次316跨度分布全对回中位3年未验收益,formal_pass=0（6271_task） |

可复跑：`python3 ~/workspace/6271_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
count2 codes 239 span_dist {1: 24, 2: 83, 3: 49, 4: 37, 5: 27, 6: 17, 7: 2}
count3 codes 68 span_dist {2: 2, 3: 11, 4: 14, 5: 19, 6: 16, 7: 6}
count_ge4 codes 9 span_dist {4: 2, 5: 3, 6: 4}
multi316_codes 316 span_dist {1: 24, 2: 85, 3: 60, 4: 53, 5: 49, 6: 37, 7: 8} span_median 3.0
summed_dist {1: 24, 2: 85, 3: 60, 4: 53, 5: 49, 6: 37, 7: 8}
reconcile True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
