# 7269 548/632 正式入账时点守卫（手工入账无守卫，632 当晚入账=回填开盘价）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 01:00 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7267/7268 补齐了 548/632 的结算步，但入账步仍是 formal_append.py 文档明写的「appended manually if a formal candidate appears」，且该脚本只写 62 行。手工入账无时点守卫：632 入场=signal_date 开盘（signal_date 已由 ann632_daily.bucket 按披露时段映射：盘前当日、盘中/盘后次交易日，口径本身无前视），17:40 当晚入账等于回填已发生的开盘价，是事后记录不是活纸面；paper-shadow/SPEC.md 明写此情形为 B 级、永不转正。548 入场=pubDate 后首交易日开盘，pubDate 当晚入账是活记录，但同样无代码守卫防迟到回填 |
| 交付 | formal_append_548_632.py：候选 CSV（line,signal_date,code）→ 只追加 pending_entry 行（formal_ledger 同列、leg_id 幂等、绝不填价，填价归 settle_all）；fail-closed 守卫：632 须 recorded_at<signal_date 09:30、548 须 recorded_at<入场日 09:30（入场日超日历时 recorded 须在 signal+3 日内且 note 标 entry unknown）、signal<2026-12-21 拒、未知线拒、重复拒；拒因逐条打印不静默。默认 dry-run，--apply 才写 |
| 合成验收 | 9 例全对：632 盘前 08:00 入账✓/17:40 拒 late/09:30 整拒；548 pubDate 当晚✓/入场日 09:31 拒/入场超日历当晚✓、+4 日拒；接通前信号拒；未知线拒；批内重复只入 1。CLI：真实账零候选 dry new=0；副本 apply 入 548 一行（33→34、原 33 行逐值不变）、重跑 duplicate 拒 |
| 真实账 | 33 行全 62、全 pending_entry、入场价 0，sha256=64e8619729c1 未变、未触碰；本轮不改其他 cron、不代填真实账。548/632 当前正式候选均为 0，守卫在首腿出现前就绪 |
| 接入要求 | 632 首腿出现前须有盘前公告扫描在 signal_date 09:30 前产出候选并跑本脚本 --apply，否则该腿按守卫被拒、只记分布不进正式 30 腿（与 SPEC B 级口径一致）；548 在 pubDate 当晚 17:40 漏斗后跑本脚本即可。17:40 写者接入 settle_all（7268 V2）时应一并写明 548 入账步，632 入账步不得放 17:40 |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7269_task/run.py（本地路径见 output.txt，账本/主文件为脚本内默认路径）
