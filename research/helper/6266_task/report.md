# HELPER 6266 548四月多次code≥4件队列跨度分布构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4件9跨度4年2占22.22%、5年3占33.33%、6年4占44.44%中位5年均值5.2222未验收益,formal_pass=0（6266_task） |

可复跑：`python3 ~/workspace/6266_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
count_ge4_codes 9 span_median 5 span_mean 5.2222
span 4 codes 2 share 0.2222
span 5 codes 3 share 0.3333
span 6 codes 4 share 0.4444
span_le4 2 share 0.2222 span_5 3 share 0.3333 span_ge6 4 share 0.4444
events_per_code [(4, 4), (4, 4), (4, 5), (4, 5), (4, 5), (4, 6), (4, 6), (4, 6), (4, 6)]
reconcile True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
