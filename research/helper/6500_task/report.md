# HELPER 6500 W4晚段衰减判别进度实查

机制：首板低开次日反包买盘。口径同44号冻结版（信号日涨停≥9.5%、前一日未涨停、rp60≤0.5、信号收盘≥3、入场开盘比[0.96,0.97]）；信号日isST全缺失，fail-closed不计入判别笔数，价格口径数字仅作漏斗留痕。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定进度实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 92项W4判别进度0/50价格口径带内1笔因isST缺口不可计入距满50差50未满只报进度,formal_pass=0（6500_task） |

可复跑：`python3 ~/workspace/6500_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
input_sha256 9e631dc7f1d50cf3c9ae52674c5f8014c364096f860e569a3a10882ea531263e
rows 2325999 date_range 2023-12-12 2026-12-17
2026-12-14 rows 3191 cand_priceonly 20 band_priceonly 0 band_codes [] cand_signal_isST_missing 20
2026-12-15 rows 3191 cand_priceonly 13 band_priceonly 0 band_codes [] cand_signal_isST_missing 13
2026-12-16 rows 3189 cand_priceonly 11 band_priceonly 1 band_codes ['600403'] cand_signal_isST_missing 11
2026-12-17 rows 3190 cand_priceonly 11 band_priceonly 0 band_codes [] cand_signal_isST_missing 11
entry_window 2026-12-14..2026-12-17 (12-18 daily not on disk at 09:07)
total_cand_priceonly 55 total_band_priceonly 1
verifiable_signals 0 (signal-day isST missing for all candidates, fail-closed; price-only band hit not counted)
judge_threshold 50 remaining 50
verdict: 92项判别进度0/50,价格口径带内1笔(2026-12-16 600403)因isST缺口不可计入,未满只报进度不调参不报净均值
formal_pass=0
```
formal_pass=0。
