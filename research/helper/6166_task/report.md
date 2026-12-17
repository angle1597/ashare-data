# HELPER 6166 548最近年2020单次/多次构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 最近年2020单次109/758占14.38%多次1/316占0.32%队列110单次占99.09%对2021队列161未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6166_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
last2020 single 109 share_of_single 0.1438 multi 1 share_of_multi 0.0032 total 110 single_share_of_cohort 0.9909 multi_share 0.0091
last2021 single 138 share_of_single 0.1821 multi 23 share_of_multi 0.0728 total 161 single_share_of_cohort 0.8571 multi_share 0.1429
single_codes 758 multi_codes 316
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
