# HELPER 6085 评分榜排除线数据新鲜度

机制：低分(<60)首板后续买盘弱、排除可避坑；评分只作排除不作买信号，旧版不选股。Workbuddy评分榜 sharecode MIJLZYVWFW 约09:00更新（记忆口径，本轮未联网核实页面）。

## P2 固定表

| 项 | 内容 |
|---|---|
| 项 | HELPER 6085 评分榜排除线数据新鲜度 |
| 机制 | 低分(<60)首板后续买盘弱、排除可避坑；评分只作排除不作买信号，旧版不选股 |
| 实查-最新本地采集 | /home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/output.txt；T=2026-12-15 T+1=2026-12-16 premarket_to=2026-12-16_08:37 stale=0；rows_total=42；lt60_total=28；lt60_mainboard=26 |
| 实查-2026-12-17新版 | scoreboard命名文件12-17后修改数=0；DAILY_2026-12-17.md评分相关行=0；12-17版(约09:00更新,sharecode MIJLZYVWFW)本地未找到=未核实 |
| 实查-新鲜度判定 | 最新本地为2026-12-16盘前版(T=2026-12-15)，至2026-12-17已过期一版，不得用于12-17选股/排除，须先补采当日版 |
| 结论 | 本地评分榜停在12-16首采42行(<60主板26)，12-17新版未核实，旧版不选股、排除线今日HOLD。 |
| formal_pass | formal_pass=0 |

实查路径：最新原始台账 `~/workspace/goals/goal-4/hidden_files/helper-20261216-0917/4880_scoreboard/{report.md,output.txt,run.py}`（2026-12-16 09:08–09:09首采，T=2026-12-15、T+1=2026-12-16盘前版，42行、<60共28行/主板26行）；顶层 `~/workspace/DAILY_2026-12-16.md` 同数；`~/workspace/DAILY_2026-12-17.md` 无评分相关行，workspace顶层及goal-4 hidden_files无12-17后修改的scoreboard命名文件。12-17当日版是否已在页面更新：未核实（本地无采集件）。
可复跑：`python3 ~/workspace/6085_task/run.py`
结论一句：本地评分榜停在12-16首采42行(<60主板26)，12-17新版未核实，旧版不选股、排除线今日HOLD，formal_pass=0。
