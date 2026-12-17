# HELPER 6146 548最近年2024单次/多次构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 最近年2024单次104/758占13.72%多次61/316占19.30%队列165单次占63.03%对2025队列186未验收益，formal_pass=0 |

可复跑：`python3 ~/workspace/6146_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
last2024 single 104 share_of_single 0.1372 multi 61 share_of_multi 0.193 total 165 single_share_of_cohort 0.6303 multi_share 0.3697
last2025 single 112 share_of_single 0.1478 multi 74 share_of_multi 0.2342 total 186 single_share_of_cohort 0.6022 multi_share 0.3978
single_codes 758 multi_codes 316
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
