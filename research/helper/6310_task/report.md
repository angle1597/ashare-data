# HELPER 6310 评分榜12-18版09:00后补采执行与对账

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 12-18版未到09:00补采时点无落盘仅12-16版42行<60主板26、12-17缺版排除线HOLD旧版禁用缺版不补,formal_pass=0（6310_task） |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261218-0237/6310_task/run.py`（exit=0），输出存同目录 output.txt。

```text
now_context 2026-12-18 02:42+ Asia/Shanghai; 2026-12-18 edition collectable only after 2026-12-18 09:00
collection_4880_exists True
board T=2026-12-15 T+1=2026-12-16 premarket_to=2026-12-16_08:37 stale=0
rows_total 42
lt60_total 28 lt60_mainboard 26 lt60_non_mainboard 2
ge60_total 14 ge60_mainboard 13
excl_flag_mismatch 0
dup_codes 0
score_desc_ok True
must_avoid_lt60_bottom5 春兰股份600854,大连热电600719,法尔胜000890,电子城600658,*ST美丽000010
formal_pass=0 exclusion_only_not_buy_signal
input_sha256 74fbd6b0b316880c3e7dbdfe2a4e28972b2dbee9dda4a04e03e6d559f4f8fb5a
dated_named 20261217 []
dated_named 20261218 []
dated_named 1217 []
dated_named 1218 []
editions_on_disk [('2026-12-16', 42)]
has_2026-12-18_edition False has_2026-12-17_edition False
verdict: 12-18 edition not yet due (before 09:00), no 12-18 file on disk, 12-17 missing, only editions_on_disk=[('2026-12-16', 42)] rows=42 lt60_mainboard=26; HOLD, old edition banned for picking and exclusion, gaps not backfilled
formal_pass=0
```
formal_pass=0。
