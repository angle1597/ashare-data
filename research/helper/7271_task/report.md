# 7271 632 前一晚 provisional 漏斗（7270 剩余缺口，首腿活记录路径补齐）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 01:17 CST 轮次（output.txt 同轮复算，含同轮 EM 刷新实跑） |
| 决策问题 | 7270 后 632 全链只剩「前一晚 provisional 漏斗产候选」：冻结漏斗 ann632_daily.funnel 只判 signal_date 已入日线日历的触发，盘中/盘后披露 signal=次交易日、当晚 signal_pending=1 被打印为 pending 不产候选；等信号日日线入仓（当晚）再入账=回填开盘价，被 7269 守卫拒。无 provisional 步，632 首腿永远无法活记录 |
| 交付 | funnel632_provisional.py：判 pending 增持 plan 触发，冻结口径不变——序列（前置中标 signal 31–365 日）/180 日去重/低位冷票 pos60≤0.40 且 ret20≤0。低位冷票冻结公式只用 signal-1 及以前收盘，provisional 时 signal-1=披露日（含）前最后交易日、收盘已齐，故数值与事后漏斗逐字相同而非近似（回放验收见下）。信号日确切日期不在本地日历文件内，序列/去重按信号日 ∈[最早, 披露+16 日] 全区间稳健判定，区间内翻转=boundary_hold 永不作候选。--confirm-date 确认信号交易日后产 7269 入账候选 CSV，迟到/日期不一致拒。入场可买门仍归 7270 settle_all_v2 结算时判，不在此臆造 |
| 输入刷新实锤 | 只读增量表时 pending 触发=0；同轮 EM 刷新 notice_date=2026-12-23（830 行→classified 21）抓到 2 条当晚增持 plan 触发不在增量表内：000404 长虹华意（12-22 16:54 披露）、600530 ST交昂（12-22 18:10 披露），信号均为次交易日。16:54 披露连 17:40 前的爬取都未覆盖——provisional 步必须自带晚间/盘前 EM 刷新（--em-notice-date，403/429 停手），只读增量表等于漏触发 |
| 真实判定 | 2 条均 drop_sequence：两代码历史 classified 中无任何 contract 行、前置中标为空，独立复核一致。今晚候选=0，无腿可入账，真实账未触碰 |
| 合成验收 | 6 例全对：candidate/drop_lowcold/boundary_hold_sequence/drop_sequence/drop_dedup180/盘前 pre candidate；confirm 正常产行、09:30 整迟到双拒 |
| 回放等价 | 2026 年历史 keep 22 条逐条 provisional 低位冷票 vs 冻结漏斗公式 pos60/ret20 差 <1e-12 全等，其中低位冷票通过 9 条（非平凡样本） |
| 真实账 | 33 行全 62、全 pending_entry、入场价 0，sha256=64e8619729c1 未变、未触碰；本轮不改其他 cron |
| 接入要求 | 632 活记录全链现为：晚间或盘前跑 funnel632_provisional.py --em-notice-date <次日 notice>（盘前另加当日 notice 抓 pre 披露）→ candidate 经 --confirm-date 确认信号日 → 7269 formal_append_548_632.py --apply（须 signal 日 09:30 前）→ 17:40 按 7268 V2 顺序跑 settle_all_v2.py。剩余缺口只剩调度：尚无 cron 在晚间/盘前执行前两步，首个真候选出现前须排上，否则仍靠人工轮次撞上 |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7271_task/run.py（本地路径见 output.txt）；真实刷新：funnel632_provisional.py --em-notice-date <YYYY-MM-DD>
