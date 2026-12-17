# HELPER 6216 548四月多次code最近年总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 2/3/≥4件三队列最近年合计与多次316分布逐年全对回(2026:92/2025:74/2024:61)未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6216_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
eq2 codes 239 events 478 latest_year_dist {2020: 1, 2021: 23, 2022: 24, 2023: 28, 2024: 48, 2025: 53, 2026: 62}
eq3 codes 68 events 204 latest_year_dist {2022: 4, 2023: 8, 2024: 12, 2025: 18, 2026: 26}
ge4 codes 9 events 36 latest_year_dist {2023: 1, 2024: 1, 2025: 3, 2026: 4}
summed_latest_year_dist {2020: 1, 2021: 23, 2022: 28, 2023: 37, 2024: 61, 2025: 74, 2026: 92} total 316
direct_multi_latest_year_dist {2020: 1, 2021: 23, 2022: 28, 2023: 37, 2024: 61, 2025: 74, 2026: 92} total 316
reconcile_latest_dist True reconcile_codes True
year 2020 eq2 1 eq3 0 ge4 0 sum 1 direct 1
year 2021 eq2 23 eq3 0 ge4 0 sum 23 direct 23
year 2022 eq2 24 eq3 4 ge4 0 sum 28 direct 28
year 2023 eq2 28 eq3 8 ge4 1 sum 37 direct 37
year 2024 eq2 48 eq3 12 ge4 1 sum 61 direct 61
year 2025 eq2 53 eq3 18 ge4 3 sum 74 direct 74
year 2026 eq2 62 eq3 26 ge4 4 sum 92 direct 92
note: reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
