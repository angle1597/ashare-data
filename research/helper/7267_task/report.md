# 7267 三线统一结算补丁（7263 settle 只结算 62，548/632 腿入账后将永不结算）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 00:37 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7263 settle.py 对非 62 行直接 skip（skipped_non62）；548/632 披露漏斗已接通、候选出现后手动入账，若结算步仍只认 62，这两条线的腿将重演 7262 的「只追加不结算」。须在首条 548/632 腿出现前补齐 |
| 冻结口径 | 沿 paper-shadow/SPEC.md 与 shadow_ledger.py 偏移：62 入场 signal+1 收盘、离场 signal+11 收盘；548 signal_date=pubDate（可非交易日）、入场 pubDate 后首个全局交易日开盘（该股当日无行=HOLD 不顺延）、离场入场行+5 收盘；632 入场 signal_date 开盘、离场 signal 行+5 收盘；三线成本 0.5%，只改六结算字段 |
| 交付 | settle_all.py（7263 settle.py 的三线版，默认 dry-run、--apply 写、幂等、缺行 HOLD、未知线跳过并报告） |
| 合成验收 | 62/548/632 各 1 腿入场离场价与日期全对并 closed；548 入场日停牌腿 HOLD 不填；未知线 999 跳过计数 1；62 最新行 waiting_entry=1；重跑幂等；非结算字段不变 |
| 真实账干跑 | 账本 33 行全 62、主文件 maxdate=2026-12-22；dry-run entry_filled_now=18、waiting_entry=15、waiting_exit=18、hold=0，与 7263/7266 预期一致；真实账 sha256=64e8619729c1 未变、未触碰 |
| 结论 | 17:40 写者接入时应执行 settle_all.py 而非 7263 settle.py（接入位置约束同 7265 WRITER_PATCH：formal_append 进程后无条件独立步、第二遍 changed_rows=0 验收）。本轮不改其他 cron、不代填真实账 |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7267_task/run.py（本地路径见 output.txt，账本/主文件为脚本内默认路径）
