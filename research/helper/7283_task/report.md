# 7283 写者正文V5合并定版（2026-12-23 05:07）

机制：7281 交付 WRITER_BODY_V4 全文、7282 交付 V5 路径增补（flock
加锁三写者），调度侧粘贴时须手工把 V5 三处路径 + runner --append
拼进 V4，拼错一处即回退无锁写者或 632 入账无锁。本轮 05:07 复核
cron 定义：daily-gap-fill-paper-append 正文仍 2026-12-20 旧版
（无 settle 步、第 2 步仍写 632 当晚追加正式腿），632 两条定时
20:30/09:10 仍未排（cron.list 无对应 id）。今日 17:40 前的粘贴
动作只剩一次机会，交付合并定版消除手工拼装。

交付 WRITER_BODY_V5.md：7281 V4 全文逐字为底，仅四处替换——
2.1 formal_append_v2→7282 formal_append_v3（加锁）、2.3
formal_append_548_632_v3→v4（加锁）、2.4 settle_all_v3→v4（加锁，
两处）、632 runner 命令加 --append 加锁版；规则零改动。
调度侧整段粘贴只换 body，不得再手工拼 V4+V5；632 两条定时
命令已含 --append，照文末规格排。

验收 run.py 17/17：四处替换计数精确（1/1/2/1）、旧路径名
formal_append_v2.py/formal_append_548_632_v3.py/settle_all_v3.py
在定版中零残留、正文引用 6 个脚本全部存在且 py_compile 通过、
settle_all_v4 对真实账干跑 changed_rows=18（entry_filled_now=18/
waiting_entry=15/hold=0，daily_maxdate=2026-12-22）、账本
33 行 sha256 前12=64e8619729c1 干跑前后不变，真实账未触碰。

状态：62 账本 33 候选全 pending_entry、入场价已填 0、闭合 0/30，
无收益不判过线；548=0/30（下一窗口 2027-04）、632=0/30；
影子与正式分离不转正；旧未勾 11 项（3/5/17/39/41/51 数据阻塞，
92/94/96/99 样本积累，100 周期）条件未到。formal_pass=0，
无过线候选。剩余动作归调度侧：今日 17:40 前粘贴 V5 并排 632
两条定时，本轮不改其他 cron。
