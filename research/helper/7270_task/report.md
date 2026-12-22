# 7270 632 结算入场可买门（7267 settle_all 会把封板/ST/低价腿按可买填价）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 01:07 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7269 守卫要求 632 腿在 signal_date 09:30 前活记录，即记录时信号日开盘尚不存在，冻结漏斗 ann632_daily.funnel 的可买门（isST 未知/1 剔、prev_close<3 剔、open>=1.095*prev_close 封板剔）在记录时无法判定；7267 settle_all.py 入场填价无任何门（日线只载 date/code/open/close，连 isST 都不读），封板/ST/低价腿会被按可买填入场价并计入正式 30 腿，违反冻结规格与可执行性 |
| 交付 | settle_all_v2.py（7267 全量保留 + 632 入场门）：填价前按漏斗逐字口径判定，不合格 status=rejected_sealed/rejected_st/rejected_lowprice、入场字段留空、永不计正式腿、重跑跳过幂等；isST 列/值缺失或 prev_close 缺失 = HOLD fail-closed 不填价。62/548 冻结漏斗无入场门，不臆造、不改 |
| 合成验收 | 4 例全对：封板 open11/prev10→rejected_sealed、信号日 ST→rejected_st、prev_close2.5→rejected_lowprice、正常腿→closed；rejected 腿 entry_price 全空；二跑逐值不变 rejected=0；删 isST 列 4 腿全 HOLD pending 不填 |
| 真实账干跑 | 33 行全 62 pending、主文件 maxdate=2026-12-22 含 isST 列；干跑 entry_filled18/waiting15/rejected0，与 7267 口径一致，账本 sha256=64e8619729c1 未变未触碰 |
| 接入要求 | 17:40 写者按 7268 WRITER_PATCH_V2 接入时命令须指向本 settle_all_v2.py（7267 版作废，548/632 入账走 7269 脚本）；632 候选产出仍缺前一晚 provisional 漏斗（盘中/盘后披露 signal=次交易日，前一晚低位冷票已可判、只差信号日门，现 funnel 因信号日无行判 unjudgeable 不产候选），首腿前须补，否则守卫下无候选可入。盘前披露（signal=当日）仍须盘前扫描 |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7270_task/run.py（本地路径见 output.txt，账本/主文件为脚本内默认路径）
