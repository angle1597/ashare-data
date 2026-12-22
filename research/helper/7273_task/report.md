# 7273 632 调度 runner 时区/陈旧候选/回填戳修复（7272 按规格排上也永不运行）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 01:47 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7272 runner 用 naive 本地时判窗，本机时区 Etc/UTC：调度按 SCHEDULE_SPEC 在 09:10/20:30 Asia/Shanghai 触发时 runner 看到 01:10/12:30 UTC，两窗全 REFUSE，632 活链排上定时也永不运行。另两处同链缺陷：funnel 零行时不写 candidates 文件，陈旧 candidates632.csv 会被下一轮以新 recorded_at 入账；recorded_at 在计划时点盖戳，EM 刷新拖过 09:25 仍以早戳入账=变相回填 |
| 交付 | runner632_schedule_v2.py 取代 7272 版：时钟恒 Asia/Shanghai（zoneinfo，--now=上海墙钟/--now-utc=UTC 时刻）；preopen 先把 candidates 截断为仅表头、零行跳过 append；recorded_at 改 append 实际启动时盖戳、启动≥09:25 硬 ABORT 宁丢腿；每步超时上限 600s、失败/超时停手不重试（含 EM 403/429）。窗语义不变：evening[19:00,24:00) 只 provisional 永不入账、preopen[08:30,09:25) 刷新+confirm+7269 入账、其余 REFUSE exit2 |
| 验收 | 8/8：UTC01:10→上海09:10 preopen、UTC12:30→上海20:30 evening、UTC01:25→上海09:25 REFUSE、上海17:40 REFUSE；陈旧候选文件+零行 funnel→清表头且 append 未调用；慢 funnel（09:24:58 起睡 3s）跨 09:25→ABORT 且 append 未调用；正常 preopen append 戳为启动时点；evening 永不 append。旧版窗函数喂 UTC 本地时两触发点均 None（同轮实证） |
| 真实账 | 33 行全 62、全 pending_entry、入场价 0，sha256=64e8619729c1 未变、未触碰 |
| 接入要求 | 排定时须指向本 v2（7272 版作废）：20:30/09:10 Asia/Shanghai 跑 `python3 research/helper/7273_task/runner632_schedule_v2.py --apply`；17:40 结算仍按 7268 V2 跑 settle_all_v2.py（7270）。本轮不改其他 cron |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7273_task/run.py（本地账本路径见 output.txt）
