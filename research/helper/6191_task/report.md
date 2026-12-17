# HELPER 6191 548四月事件数单次/多次构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 04月事件1476件单次code事件758占51.36%多次code事件718占48.64%未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6191_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
apr_events_total 1476 apr_codes 1074
single_codes 758 single_events 758 51.3550%
multi_codes 316 multi_events 718 48.6450% avg_events_per_multi_code 2.2722
reconcile single+multi events 1476 codes 1074
note: event composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
