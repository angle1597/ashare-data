# HELPER 6226 548四月多次code最近年中间队列构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 多次最近年2023-2024为98/316占31.01%(2023:37/2024:61)与6221两端166+52对回316未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6226_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 latest_year_dist {2020: 1, 2021: 23, 2022: 28, 2023: 37, 2024: 61, 2025: 74, 2026: 92}
mid2023_2024 codes 98 share_of_316 0.3101 by_year {2023: 37, 2024: 61}
compare_6221 ge2025 166 le2022 52
reconcile True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
