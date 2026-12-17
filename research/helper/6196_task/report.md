# HELPER 6196 548四月多次code事件数分布

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 多次316中2件239占75.63%事件66.57%、3件68、≥4件9占2.85%事件5.01%未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6196_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
events2 codes 239 75.6329% events 478 66.5738%
events3 codes 68 21.5190% events 204 28.4123%
events_ge4 codes 9 2.8481% events 36 5.0139%
multi_codes 316 multi_events 718 max_events_per_code 4 dist {2: 239, 3: 68, 4: 9}
reconcile codes/events vs 6191 multi 316/718 True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
