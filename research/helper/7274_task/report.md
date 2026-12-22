# 7274 632 周末入账洞修复（7272 规格「周末跑也无害」不成立，12-26/27 在即）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-23 02:17 CST 轮次（output.txt 同轮复算） |
| 决策问题 | 7272 SCHEDULE_SPEC 称两条定时「周末跑也无害」，但周六 preopen confirm-date=周六：周五晚披露候选 signal_date=周六，7269 守卫 deadline=周六 09:30 照样放行入账；该腿无周六日线、settle 永 HOLD 污染账本，周一真腿 leg_id 不同、去重救不了。且周一 preopen 只刷当日 EM notice，周五晚披露 notice=周六、周末披露 notice=周日/周一，增量表已实证滞后（7271），首腿可能整批漏掉。12-25 周五、12-26/27 周末、12-28 周一，洞在本周末即触发 |
| 旧链实证 | 合成周五晚披露候选 signal_date=2026-12-26（周六）09:10 入账：7269 judge new=1、rejects=[]，周六腿照入（output.txt old_7269_books_saturday_leg） |
| 交付 | runner632_schedule_v3.py 取代 7273 v2：周六/周日 preopen 硬 REFUSE（evening provisional 预览仍可跑）；preopen EM notice 回看 today-3..today 共 4 日（funnel 按 art_code 去重，403/429 停手不重试）；append 默认指向同目录 formal_append_548_632_v2.py。append v2 取代 7269：632 signal_date 周末拒 weekend_signal、signal_date 已在日线拒 signal_already_in_daily（真盘前入账时信号日无日线，有日线=开盘价已可知、与 recorded_at 戳无关）、548 entry 已在日线拒 entry_already_in_daily；548 周末 pubDate 合法不误拒。7273 时区/陈旧候选/回填戳修复与 7269 时点守卫全保留 |
| 残余风险 | 工作日假期本地无未来交易日历、runner 判不出：假期 preopen 仍可能入假期 signal 腿，该腿永不入日线、settle 永 HOLD，须人工剔除、永不计入 30 腿；append v2 的 already_in_daily 栅栏只防事后补录，不防假期当日入账。未核实假期日历源，不臆造 |
| 验收 | 12/12：旧链周六腿入账实证；v2 拒周末/已入日线、放行周一盘前与 548 周末 pubDate、拒 548 entry 已入日线；runner 周六/周日 preopen REFUSE、周一回看 12-25..28 四个 notice 日且 append 指向 v2、周三正常、周六 evening 预览放行 |
| 真实账 | 33 行全 62、全 pending_entry、入场价 0，sha256=64e8619729c1 未变、未触碰 |
| 接入要求 | 632 定时须指向本 v3（7273 v2 作废）：20:30/09:10 Asia/Shanghai 跑 `python3 research/helper/7274_task/runner632_schedule_v3.py --apply`；17:40 结算仍按 7268 V2 跑 settle_all_v2.py（7270）。本轮不改其他 cron |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 判定 | formal_pass=0，无过线候选；62 闭合 0/30、548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正 |

可复跑命令：python3 research/helper/7274_task/run.py（本地账本路径见 output.txt）
