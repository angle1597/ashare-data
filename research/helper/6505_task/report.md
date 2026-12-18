# HELPER 6505 W4判别计数器接线验收

机制：首板低开次日反包买盘、判别须可复算计数；isST齐全历史日干跑漏斗，缺失日必须计0。
| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为判定链路实查，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | W4计数器验收通过历史漏斗可复算isST缺失日计0判别0/50,formal_pass=0（6505_task） |

可复跑：`python3 ~/workspace/6505_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
input_sha256 9e631dc7f1d50cf3c9ae52674c5f8014c364096f860e569a3a10882ea531263e
2026-12-07 rows 3193 cand_priceonly 3 band_priceonly 0 band_codes [] cand_signal_isST_missing 0 counted_failclosed 0
2026-12-08 rows 3192 cand_priceonly 16 band_priceonly 0 band_codes [] cand_signal_isST_missing 0 counted_failclosed 0
2026-12-14 rows 3191 cand_priceonly 20 band_priceonly 0 band_codes [] cand_signal_isST_missing 20 counted_failclosed 0
2026-12-15 rows 3191 cand_priceonly 13 band_priceonly 0 band_codes [] cand_signal_isST_missing 13 counted_failclosed 0
2026-12-16 rows 3189 cand_priceonly 11 band_priceonly 1 band_codes ['600403'] cand_signal_isST_missing 11 counted_failclosed 0
2026-12-17 rows 3190 cand_priceonly 11 band_priceonly 0 band_codes [] cand_signal_isST_missing 11 counted_failclosed 0
acceptance: historical funnel reproducible; gap days counted=0 even when band hit (2026-12-16 600403) => fail-closed switch works
verdict: W4计数器验收通过,历史日漏斗可复算、isST缺失日计0(12-16带内1笔不计),判别进度维持0/50
formal_pass=0
```
formal_pass=0。
