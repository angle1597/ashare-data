# 7150 12-21 17:40 gap-fill首跑进行中入账核验

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-21 17:47:58 CST（output.txt同刻复算） |
| 与7149对照 | 7149「三字段全空待17:40补齐」标签已被首跑启动推翻：gap_fill.log首行 blank rows 5317 dates 2023-12-22..2026-12-21 isST blank 3188 amount blank 5317 turnover blank 5317 |
| 腾讯拉取进度 | tencent_20261221.csv 6825行、done=273只（重复0）、日期2023-11-16..2026-12-21、其中12-21行264；拉取进行中，未完成不判 |
| 主文件 | 独立复算总2332377行、maxdate=2026-12-21、12-21共3188行、amount/isST/turnover仍各缺3188（补齐未落主文件）、size=88552946 |
| 正式纸面 | 62/548/632各0/30，首日正式记录待gap-fill完成+append，未核实不判；影子37条不转正 |
| 旧未勾 | 11项：3/5/17/39/41/51/92/94/96/99/100，条件未到 |
| 过线候选 | 无，formal_pass=0 |

结论：17:40首跑已启动、腾讯amount/turnover拉取进行中（done=273只），主文件三字段尚未补齐；只入账进行中状态，不续拉不回填（单写者），不提前判首日正式记录。不凑批。纸面only，不动真钱、不下单。

可复跑命令：python research/helper/7150_task/run.py <tencent_20261221.csv> <tencent_20261221_done.txt> <gap_fill.log> <ashare_mainboard_daily gz> <DAILY_2026-12-21.md> <HELPER_TODO.md>
