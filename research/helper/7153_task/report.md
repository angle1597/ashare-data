# 7153 12-21 17:40 gap-fill三连失败STOP+部分回填+续跑启动入账核验

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-21 18:18:18 CST（output.txt同刻复算） |
| 停机 | 腾讯拉取done=1699只、已落42475行（12-21行1678）；sh600661 ProxyError后sh605389/605398/605399三连ReadTimeout，日志STOP 3 consecutive failures，推翻7152「无STOP/FAIL」标签 |
| 部分回填 | 日志filled isST 3188 amount 1678 turnover 1678；主文件独立复算总2332377行、12-21共3188行，miss_isST=0、miss_amount=1510、miss_turnover=1510，mtime 18:14:10 |
| 续跑 | gap_fill_resume.log 18:18:17仍在更新（7425字节快照），续跑进行中，完成未核实 |
| 处置边界 | 只读复算，不重试源站、不续拉不回填（单写者续跑中）；完成判定（剩余1510行amount/turnover补齐+首日正式纸面记录）未核实 |
| 正式纸面 | 62/548/632各0/30，影子37条不转正，548下一窗口2027-04 |
| 旧未勾 | 11项：3/5/17/39/41/51/92/94/96/99/100，条件未到 |
| 过线候选 | 无，formal_pass=0 |

结论：gap-fill首跑三连超时停机后已部分回填（isST补齐、amount/turnover各剩1510），续跑进行中；只入账停机与部分回填事实，不判完成、不凑批。纸面only，不动真钱、不下单。

可复跑命令：python research/helper/7153_task/run.py
