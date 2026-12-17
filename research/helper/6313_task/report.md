# HELPER 6313 isST缺口12-18日更与账本HOLD行实查

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 日线最新12-17无12-18行isST缺口22336行不变两账本无12-18行HOLD 0/30不回填,formal_pass=0（6313_task） |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261218-0237/6313_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
asof 2026-12-18 02:42 Asia/Shanghai
2026-12-08 rows 3192 isST_gap 0
2026-12-09 rows 3192 isST_gap 3192
2026-12-10 rows 3192 isST_gap 3192
2026-12-11 rows 3191 isST_gap 3191
2026-12-14 rows 3191 isST_gap 3191
2026-12-15 rows 3191 isST_gap 3191
2026-12-16 rows 3189 isST_gap 3189
2026-12-17 rows 3190 isST_gap 3190
max_date 2026-12-17 has_2026-12-18 False total_gap_from_1209 22336
62 rows 7 dates ['2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15', '2026-12-16'] counted 0 paper 0/30 has_1218 False sha256 119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c
632 rows 1 dates [''] counted 0 paper 0/30 has_1218 False sha256 eb49544162335609c1787f7cbc6649497b68a4955f41bf7d2c2dcfa8aaf4c97c
verdict: 2026-12-18 daily not on disk at 2026-12-18 02:42+, isST gap 22336 rows from 2026-12-09, ledgers no 12-18 HOLD row yet due, HOLD 0/30, no backfill
formal_pass=0
```
formal_pass=0。
