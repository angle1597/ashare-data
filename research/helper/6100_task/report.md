# HELPER 6100 评分榜下一交易日补采清单

机制：低分(<60)首板后续买盘弱、排除避坑；评分只作排除不作买信号。

| P2 固定表 | 内容 |
|---|---|
| 实查-本地最新版 | 2026-12-16盘前版42行、<60共28/主板26（4880采集件）；12-17/12-18版文件0个 |
| 补采字段 | code/name/score/board/is_first_board/edition_date/premarket_to，缺一不落盘启用 |
| 行数对账 | rows_total=<60+≥60、dup_codes=0、score降序校验、<60主板按600/601/603/605/000/001/002/003计数 |
| 旧版禁用判定 | edition_date≠当日交易日即过期，选股与排除双禁用；补到当日版且对账全过才解除HOLD |
| 结论一句 | 补采清单已定、本地仍无当日版，排除线HOLD，formal_pass=0 |

可复跑：`python3 ~/workspace/6100_task/run.py`（exit=0，output.txt为实跑输出）。
formal_pass=0（只查/预注册，不立过滤、不报过线）。
