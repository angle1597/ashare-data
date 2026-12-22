# 7286 写者正文V7:八槽机器清单接入(2026-12-23 06:37)

## 机制/决策问题
7285 已交付 slot62_manifest.py 机器清单并判「判生死只认清单 closed_slots」,
但 17:40 粘贴物 7284 WRITER_BODY_V6 定版于 7285 之前:第 2.5 步只有散文
口径(sha256 摘要升序取前 8),全文无 slot62_manifest 命令。照 V6 执行,
写者每晚须手算/心算 33+ 只候选的 sha256 排名再报入选槽/闭合/distinct,
正是 7285 要消灭的手工计数面;算错一位,闭合槽计数与 30 腿判生死门槛全错,
且无冻结名单对账(FREEZE_MISMATCH 退出码 2)兜底。

## 交付
- WRITER_BODY_V7.md:V6 整段为底,仅三处改动——新增 2.6 步(结算后无条件跑
  slot62_manifest.py 绝对路径,--out 写 paper-formal/slot_manifest.csv,
  62 进度数字只抄打印 JSON 的 slots/closed_slots/distinct_slot_codes/
  signal_days,禁止手算、禁止 candidates 代替;退出码 2 停手记录汇报、
  不改账不手工修正名单)、标题/版本行改 V7 并注明 V6 作废、日志行口径
  改「2.6 清单 JSON」。入账四命令、flock 加锁路径、632 定时规格零改。
- run.py/output.txt:12/12 验收。manifest 对真实账只读运行退出 0,
  JSON=candidates33/slots16/distinct13/signal_days2/closed_slots0,
  真实账 sha256 未变(64e8619729c12ea0…);slot_manifest.csv 为本次只读产物。

## 判定
- 调度侧今日 17:40 前粘贴物收口为 WRITER_BODY_V7.md 一份,7284 V6 作废勿粘;
  632 两条定时 20:30/09:10 照 V7 文末排(runner v4+--funnel/--append 绝对路径)。
- 验收不变:12-21 信号 18 只入场价填入 open+第二遍 changed_rows=0+632 当晚
  候选不入账+62 新腿 recorded 同日,新增 2.6 清单 JSON 数字入日志。
- 62 候选33/入选16槽/distinct13/闭合0/30,无收益不判过线;548=0/30
  (下一窗口2027-04)、632=0/30;影子与正式分离不转正。
- formal_pass=0,无过线候选。纸面 only,不动真钱、不下单。
