# HELPER 6336 548四月多次code跨度三档列内占比总对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 跨度≤2/3-5/≥6年三档在2/3/≥4件各列内占比列合计均100.00%、行盘109/162/45对回总盘316未验收益,formal_pass=0（6336_task） |

可复跑：`python3 ~/workspace/6336_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/18w-work/data/fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e
span_le2 codes 109 counts_2_3_ge4 [107, 2, 0]
span_3_5 codes 162 counts_2_3_ge4 [113, 44, 5]
span_ge6 codes 45 counts_2_3_ge4 [19, 22, 4]
col_2 col_total 239 col_shares_pct_span_le2_3_5_ge6 [44.77, 47.28, 7.95] share_sum 100.0
col_3 col_total 68 col_shares_pct_span_le2_3_5_ge6 [2.94, 64.71, 32.35] share_sum 100.0
col_ge4 col_total 9 col_shares_pct_span_le2_3_5_ge6 [0.0, 55.56, 44.44] share_sum 100.0
multi_codes 316 row_totals [109, 162, 45] expected_109_162_45 True col_totals_2_3_ge4 [239, 68, 9]
note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted
formal_pass=0
```
formal_pass=0。
