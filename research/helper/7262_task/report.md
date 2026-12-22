# 7262 入场价未填根因诊断（只读干跑，不改真实账本）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-22 22:49 CST 起（output.txt同轮复算） |
| 决策问题 | 7245–7261 连续记录「入场价已填0、待17:40单写者修复」——等下去会不会自愈？阈值：若单写者代码根本没有结算路径，则等待无效，必须在 12-23 17:40 结算前给写者补结算逻辑，否则 12-22 信号15条同样卡死、且所有腿永不关闭 |
| 根因 | `formal_append.py`（sha256 82de3f9e…）对 entry_date/entry_price/exit_date/exit_price/net_ret 的唯一赋值全是空字符串，status 字面量只有 `pending_entry`，无 settle/fill/状态转移逻辑。它只追加新 pending 行，永远不填入场价、更不填离场价与 net_ret。等待不自愈 |
| 账本现状 | 33行全62/pending_entry（12-21信号18+12-22信号15）、entry_filled=0、ledger sha256 64e86197…、mtime 18:46:10 未变 |
| 主文件 | maxdate=2026-12-22，末四交易日 12-17/12-18/12-21/12-22；12-21 信号的 T+1=12-22 收盘价齐 |
| 副本干跑 | 内存副本结算：filled=18（逐腿价见 output.txt）、waiting_next_td=15（12-22信号待12-23）、missing_close=0；第二遍 fillable=0（幂等）；与原账差异字段仅 entry_date/entry_price/status 各18，其余字段零变化；真实账本 entry_filled 仍0，未触碰 |
| 修复验收标准（给17:40单写者） | 补结算步：pending_entry 且 T+1 交易日收盘价存在 → 填 entry_date/entry_price、status→open（SPEC 状态机 pending_entry/open/closed）；open 且满 hold10d → 填 exit_date/exit_price/net_ret（扣0.5%）、status→closed；缺行=HOLD 不顶替；重跑幂等；除结算字段外原行不变。验收数：entry_filled=18、open=18、pending_entry=15 |
| 旧未勾 | 11项（3/5/17/39/41/51数据阻塞，92/94/96/99样本积累，100周期）条件未到 |
| 过线候选 | 无，formal_pass=0；完成腿0，无收益不判过线 |

结论：入场价未填不是数据问题、不是时点问题，是写者缺结算代码；7262 后不再立无新输入复查项，队列暂停待 17:40 写者补结算（验收数如上）或 12-23 收盘数据到达。纸面only，不动真钱、不下单、本轮不改账。

可复跑命令：python research/helper/7262_task/run.py [main_csv_gz] [formal_ledger_csv] [formal_append.py] [HELPER_TODO.md]

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 正式33条pending/完成0 | 2026-12-22收盘后 | 主板maxdate12-22 | T+1收盘入场未填（写者无结算代码） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 根因=写者缺结算逻辑，干跑18条可填，formal_pass=0 |
