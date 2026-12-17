# HELPER 6186 548最近年中间队列构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 最近年2023-2024单次197/758占25.99%多次98/316占31.01%队列295单次占66.78%与6181两端对回758/316未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6186_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
ge2025 single 203 26.7810% multi 166 52.5316% total 369 34.3575% single_share_in_band 55.0136%
le2022 single 358 47.2296% multi 52 16.4557% total 410 38.1750% single_share_in_band 87.3171%
2023_2024 single 197 25.9894% multi 98 31.0127% total 295 27.4674% single_share_in_band 66.7797%
totals single 758 multi 316 apr_codes 1074
reconcile ge2025+2023_2024+le2022 single 758 multi 316
note: cumulative composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
