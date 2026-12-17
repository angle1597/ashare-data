# HELPER 6331 548四月多次code跨度三档行内占比总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2/3-5/≥6年三档行内2/3/≥4件占比行合计均100.00%、列合计239/68/9对回总盘316未验收益,formal_pass=0（6331_task） |

可复跑：`python3 ~/workspace/6331_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
span_le2 codes 109 counts_2_3_ge4 [107, 2, 0] row_sum 109 row_shares_pct [98.17, 1.83, 0.0] share_sum 100.0
span_3_5 codes 162 counts_2_3_ge4 [113, 44, 5] row_sum 162 row_shares_pct [69.75, 27.16, 3.09] share_sum 100.0
span_ge6 codes 45 counts_2_3_ge4 [19, 22, 4] row_sum 45 row_shares_pct [42.22, 48.89, 8.89] share_sum 100.0
multi_codes 316 band_total 316 col_totals_2_3_ge4 [239, 68, 9] expected_239_68_9 True
note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
