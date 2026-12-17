# HELPER 6201 548四月≥4件code年份构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | ≥4件9code/36件事件年2019-2026各3-6件最近年2026占4/9、2025占3/9未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6201_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
ge4_codes 9 ge4_events 36
event_year_dist {2019: 4, 2020: 5, 2021: 5, 2022: 4, 2023: 5, 2024: 6, 2025: 3, 2026: 4}
latest_year_dist {2023: 1, 2024: 1, 2025: 3, 2026: 4}
first_year_dist {2019: 4, 2020: 3, 2021: 1, 2022: 1}
code sh.600100 years [2020, 2021, 2023, 2025] latest 2025
code sh.600397 years [2019, 2020, 2022, 2023] latest 2023
code sh.600590 years [2021, 2023, 2024, 2026] latest 2026
code sh.600759 years [2019, 2020, 2021, 2024] latest 2024
code sh.601212 years [2019, 2021, 2023, 2025] latest 2025
code sz.002178 years [2020, 2022, 2024, 2026] latest 2026
code sz.002196 years [2020, 2022, 2024, 2026] latest 2026
code sz.002599 years [2022, 2023, 2024, 2026] latest 2026
code sz.002689 years [2019, 2021, 2024, 2025] latest 2025
reconcile vs 6196 ge4 9 codes/36 events True True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
