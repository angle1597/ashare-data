# 7148 12-21日线增量三连超时停机入账核验

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-21 17:18:00 CST（output.txt同刻复算） |
| 增量停机 | universe=3446，done=3000，gap_20261221.csv已落2822行、日期全2026-12-21、symbol重复0；sz002797/sz002798/sz002799三连ReadTimeout（money.finance.sina.com.cn，read timeout=15），日志STOP 3 consecutive failures，final stopped=consec_fail>=3、requests=3003、ok=3000、fail=3、elapsed_s=2073 |
| 与7147对照 | 7147快照done=2486/failures=0「进行中零失败」标签已被停机推翻；剩余446只未拉（3446-3000，含3只失败待重试口径未核实） |
| 主文件 | ashare_mainboard_daily gz mtime仍2026-12-20，12-21尚未追加入主文件，完成/对账未核实 |
| 处置边界 | 超时停机不重试源站、不续拉不追加（单写者冷却中）；待冷却后断点续跑/完成报告再判 |
| 正式纸面 | 62/548/632各0/30，17:40首跑前提（日线增量完成）未核实；影子37条不转正 |
| 旧未勾 | 11项：3/5/17/39/41/51/92/94/96/99/100，条件未到 |
| 过线候选 | 无，formal_pass=0 |

结论：日线增量在3000/3446处三连超时停机，只入账停机状态；不判完成、不凑批。纸面only，不动真钱、不下单。

可复跑命令：python research/helper/7148_task/run.py <gap_20261221.csv> <gap_20261221_done.txt> <gap_20261221_failures.txt> <daily_increment_20261221.log> <DAILY_2026-12-21.md> <HELPER_TODO.md>
