# 7149 12-21日线增量断点续跑完成+追加主文件入账核验

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-21 17:29:40 CST（output.txt同刻复算） |
| 断点续跑 | 7148停机后单写者续跑：already_done=3000、todo=446（含3只超时失败重试），requests=446、ok=446、fail=0、新增366行、elapsed_s=453、stopped=null；failures文件仍留3行历史记录 |
| gap落盘 | gap_20261221.csv共3188行（2822+366）、日期全2026-12-21、symbol重复0；done=3446/3446 |
| 主文件追加 | 独立复算主gz：总2332377行（较12-18的2329189行+3188）、maxdate=2026-12-21、12-21共3188行、(date,symbol)重复0、size=88552946；追加进程17:28已退出、tmp文件已替换消失 |
| 字段缺口 | 12-21新行amount/isST/turnover三字段全空（各3188/3188），OHLCV/prev_close齐；三字段待17:40 gap-fill补齐，补齐前不判数据链全齐、正式纸面信号须fail-closed口径未核实 |
| 与7148对照 | 7148「停机待冷却、主文件未追加」标签已被续跑完成+追加推翻；剩余未拉0只 |
| 正式纸面 | 62/548/632各0/30，待17:40首跑（三字段补齐为前提）；影子37条不转正 |
| 旧未勾 | 11项：3/5/17/39/41/51/92/94/96/99/100，条件未到 |
| 过线候选 | 无，formal_pass=0 |

结论：日线增量断点续跑完成并已追加主文件，只入账OHLCV完成状态；amount/isST/turnover三字段全空待17:40补齐，不提前判首日正式记录前提全满足。不凑批。纸面only，不动真钱、不下单。

可复跑命令：python research/helper/7149_task/run.py <gap_20261221.csv> <gap_20261221_done.txt> <gap_20261221_failures.txt> <daily_increment_20261221.log> <ashare_mainboard_daily gz> <DAILY_2026-12-21.md> <HELPER_TODO.md>
