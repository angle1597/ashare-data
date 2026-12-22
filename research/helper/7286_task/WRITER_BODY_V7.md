# daily-gap-fill-paper-append 写者正文 V7 全文（7286 定版，可整段粘贴替换）

用途：2026-12-23 05:17 复核（7284：V5 第1步 gap-fill 未写 --apply，脚本默认 dry-run，照抄只打印不落盘，当日 isST/amount/turnover 不补、62 入账 partial_data REFUSE；2.2/2.3 共用固定 /tmp/cand548.csv，产出器崩溃时陈旧文件可被误追加），17:40 写者现行定义仍是 2026-12-20 旧版
（无 settle、无 formal_append_v2、无 548 产出器、632 仍写「17:40 追加
正式腿」），照旧版跑今日 17:40 会重演只追加不结算 + 632 当晚回填入账。
本文件在 7283 V5 基础上仅改三处命令（gap-fill 加 --apply、影子账写明解释器、548 候选改当日日期路径且产出前先删），规则零改；调度侧整段粘贴只换 body（id/时刻/owner 不变），7284 V6 作废勿粘（八槽仍散文手算、无清单命令）。
632 两条定时（20:30/09:10）同批待排，规格见文末。

---

工作日收盘后数据补齐与纸面账追加（2026-12-23 V7：并入 7285 八槽机器清单 2.6 步 + 7278/7279/7280
入账守卫与结算步 + 7282 flock 加锁三写者；数据堵点 2026-12-20 已打通，548/632 披露源同日接通）。

先读 ~/workspace/proactivity/data-unblock-execution-2026-12-20.md、
~/workspace/proactivity/disclosure-wiring-execution-2026-12-20.md、
~/workspace/proactivity/paper-shadow-ledger-2026-12-20.md、
~/workspace/data-3y/manifest.md、
~/workspace/goals/goal-4/hidden_files/paper-formal/62-slot-freeze-2026-12-22.md
（62 八槽选腿与计数口径冻结）。

每轮做五件事，纸面 only、不动真钱、不下单、不推仓库，403/429 停手
记录不绕过：

1. 跑 python3 ~/workspace/data-3y/daily_gap_fill.py --apply 补当日增量（默认 dry-run，不带 --apply 只打印不落盘，禁止省略）
isST/amount/turnover（amount 腾讯串行约 55~60 分钟，断点续跑；
isST 结转+cninfo 公告枚举，HF 次日对账）。打印漏斗：当日行数→各字段
缺失→补后缺失。补不齐的字段如实留空并记录原因，禁止拿代理值冒充
真实字段进正式判定。

1.5 披露增量：
- 跑 ~/workspace/.venv-realtime/bin/python ~/workspace/goals/goal-4/hidden_files/disclosure-wiring/ann632_daily.py --daily --funnel
分类当日公告 raw（只取 EM 行）追加增量表并打印 632 漏斗计数。
632 在 17:40 只记漏斗计数、禁止追加正式腿（正式腿只走盘前
09:10 runner，见文末；当晚入账 = signal 日开盘价已知回填）。
pending signal_date 超过 2 个交易日未回填、或当日交易日 EM 行=0，
记源异常并汇报。
- 跑 ~/workspace/.venv-realtime/bin/python ~/workspace/goals/goal-4/hidden_files/disclosure-wiring/em548_daily.py --daily --funnel
披露季（1/4/7/8/10 月）拉当期业绩报表增量，非披露季 0 行是正常态；
打印 548 漏斗。分页完整性断言失败或 403/429 即停手记录、当日该线
fail-closed 记 0 并注明。

2. 正式账入账+结算（7284 V6 唯一命令清单，绝对路径，顺序不可换；
REFUSE/产出失败不跳过第 2.4 步结算）：
2.1 62 入账（日期=今日 Asia/Shanghai；REFUSE 退出码 2 只记录、
永不回填，当日查 gap-fill 后同日重跑）：
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_v3.py <今日上海日期> --apply
2.2 548 先产当日候选（先删当日路径防陈旧，恒写 CSV 零行只表头；失败或文件不存在则跳过 2.3）：
rm -f /tmp/cand548-<今日上海日期>.csv
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py --out /tmp/cand548-<今日上海日期>.csv
2.3 548 守卫追加（632 在 17:40 禁追加，只记 1.5 漏斗计数）：
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_548_632_v4.py --candidates /tmp/cand548-<今日上海日期>.csv --apply
2.4 结算无条件独立步（爆量/REFUSE 日不得跳过）+ 第二遍干跑验收：
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/settle_all_v4.py --apply
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/settle_all_v4.py
验收：第二遍 changed_rows=0；HOLD/rejected 记日志不手工改账。
正式纸面账只追加当日新腿（signal/披露日 ≥2026-12-21），不回填
历史空白、不事后补造腿；548 下一信号窗口 2027-04，之前记 0 注明
「窗口未到」；632 未排盘前定时前正式腿记 0 注明「盘前入账链未调度」。

2.5 62 八槽口径（2026-12-22 晚冻结）：当日候选全记账作漏斗，
正式判定只认入选槽——每信号日按 sha256("62|seed0|<signal_date>|<code>")
摘要升序取前 8（候选 ≤8 全入选），不看价格/收益；未入选永不替补。
汇报 62 进度必须报「入选槽累计/闭合数/30 + distinct 代码数 +
信号日数」，禁止把候选总数报成 X/30；≥30 闭合入选槽才判生死。


2.6 62 八槽机器清单（7285，结算后无条件跑，禁止按 2.5 散文手算 sha256 排名）：
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1223/7285_task/slot62_manifest.py --ledger /home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv --out /home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/slot_manifest.csv
验收：退出码 0 且打印 JSON；62 进度数字（入选槽累计 slots/闭合 closed_slots/30、distinct_slot_codes、signal_days）只抄该 JSON，禁止手算、禁止用候选总数 candidates 代替；退出码 2（FREEZE_MISMATCH，入选名单与冻结不一致）即停手记录并汇报，不改账、不手工修正名单。

3. 跑影子账脚本 python3 ~/workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.py（无参即追加影子腿）
追加当日影子腿（与正式账严格分离，B 级永不转正）。

4. 结果写 ~/workspace/goals/goal-4/hidden_files/paper-append-log.md
追加一行（日期、补齐漏斗、披露漏斗、三线信号数、正式腿累计/30
（62 按 2.6 清单 JSON 入选槽口径）、settle 第二遍 changed_rows、影子腿数）。

汇报：只有三种情况报用户——(1) 正式纸面新腿产生（报哪条线、哪只、
累计几/30，62 按入选槽口径）；(2) 数据补齐或披露源失败/字段缺失
影响当日判定；(3) 正式腿累计达到 30 腿需要判定生死（62 指 30 闭合
入选槽）。其余安静结束，只写日志。

---

## 632 两条定时规格（同批待排，owner goal:goal-4，Asia/Shanghai）

- 周一至周五 20:30（evening provisional，只预览不入账）与
  周一至周五 09:10（preopen confirm+守卫入账，09:25 硬截止）各一条，
  body 同为执行：
  python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py --funnel /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py --append /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_548_632_v4.py --apply
  并记录输出（mode/candidates rows/append 结果）；REFUSE 退出码 2
  是非交易日/窗口外正常态，只记日志不重试；403/429 停手记录不绕过；
  纸面 only、不动真钱、不下单、不推仓库；有正式新腿或源异常才汇报。
- 未排上前 632 正式腿记 0 并注明「盘前入账链未调度」，不得 17:40 补记。
