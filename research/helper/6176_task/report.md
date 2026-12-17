# HELPER 6176 548最近年分布总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 最近年各队列合计单次758/多次316/总1074全对回未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6176_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
last_year 2019 single 40 multi 0 total 40
last_year 2020 single 109 multi 1 total 110
last_year 2021 single 138 multi 23 total 161
last_year 2022 single 71 multi 28 total 99
last_year 2023 single 93 multi 37 total 130
last_year 2024 single 104 multi 61 total 165
last_year 2025 single 112 multi 74 total 186
last_year 2026 single 91 multi 92 total 183
sum_single 758 expect 758 match True
sum_multi 316 expect 316 match True
sum_total 1074 expect 1074 match True
single_codes 758 multi_codes 316 apr_codes 1074
note: reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
