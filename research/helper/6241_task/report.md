# HELPER 6241 548四月多次code首件年中间队列构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 多次首件年2021-2022为92/316占29.11%(2021:55/2022:37)与6236两端174+50对回316未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6241_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 first_year_dist {2019: 59, 2020: 115, 2021: 55, 2022: 37, 2023: 27, 2024: 19, 2025: 4}
first_mid2021_2022 92 share 0.2911 by_year {2021: 55, 2022: 37}
ends_6236 le2020 174 ge2023 50 ends_total 224
reconcile True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
