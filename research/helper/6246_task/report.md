# HELPER 6246 548四月多次code首末年跨度构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 多次316首末年跨度中位3年均值3.5095跨度3-5年162占51.27%未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6246_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 span_dist_years {1: 24, 2: 85, 3: 60, 4: 53, 5: 49, 6: 37, 7: 8}
span_median 3.0 mean 3.5095 min 1 max 7
span0 0 share 0.0
span1_2 109 share 0.3449
span3_5 162 share 0.5127
span_ge6 45 share 0.1424
reconcile True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
