# HELPER 6251 548四月多次code跨度按件数构成

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 多次316中2件239跨度中位3年均值3.0795、3件68中位5年均值4.7941、≥4件9中位5年均值5.2222对总中位3年未验收益,formal_pass=0 |

可复跑：`python3 ~/workspace/6251_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
multi_codes 316 span_median_all 3.0 span_mean_all 3.5095
count2 codes 239 share 0.7563 span_median 3 span_mean 3.0795 span_min 1 span_max 7
count3 codes 68 share 0.2152 span_median 5.0 span_mean 4.7941 span_min 2 span_max 7
count_ge4 codes 9 share 0.0285 span_median 5 span_mean 5.2222 span_min 4 span_max 6
reconcile True
note: composition only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
