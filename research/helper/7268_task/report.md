# 7268 写者指令 V2（7265 版指向 62-only settle.py，与 7267 三线版冲突）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 00:47 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7265 WRITER_PATCH 可粘贴指令命令是 7263_task/settle.py --apply 且明写「只结算 62 行；548/632 不得套用」；7267 已交付三线 settle_all.py 并称接入应执行它，但可粘贴指令本身未更新。17:40 写者若照 7265 版粘贴，548/632 腿入账后永不结算，重演 7262。须交付取代版指令 |
| 冲突实锤 | run.py 文本核验：old_patch_cmd_7263_settle_py=True、old_patch_says_62_only=True；V2 命令为 7267_task/settle_all.py --apply、无 7263 命令、保留无条件独立步（FORMAL_GUARD_BLOCKED/BURST_DAY 不得跳过）与第二遍 changed_rows=0 验收 |
| 副本全流程演练 | 真实账副本照 V2 顺序：--apply changed_rows=18（entry_filled_now=18、waiting_entry=15、waiting_exit=18、hold=0、status open18/pending_entry15、daily_maxdate=2026-12-22）→ 不带 --apply 第二遍 changed_rows=0 幂等；非结算字段不变=True |
| 环境 | 系统 python3 pandas 2.1.4、~/workspace/.venv-realtime/bin/python pandas 3.1.2，均可导入，V2 命令解释器无阻塞 |
| 真实账 | 33 行全 62、全 pending_entry、入场价 0，sha256=64e8619729c1 未变、未触碰；本轮不改其他 cron、不代填真实账 |
| 交付 | WRITER_PATCH_V2.md（取代 7265 版）+ run.py + output.txt |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7268_task/run.py（本地路径见 output.txt，账本/主文件为脚本内默认路径）
