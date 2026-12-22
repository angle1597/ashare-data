# 632 调度规格（7272，可粘贴；本轮不改其他 cron）

两条定时任务，Asia/Shanghai，交易日（周末跑也无害：evening 只刷 provisional、preopen confirm 无候选则 append 空转，守卫仍生效）：

1. 晚间 20:30：`python3 research/helper/7272_task/runner632_schedule.py --apply`
   （EM 刷新次日 notice + provisional 漏斗，只看 candidate 预告，永不入账）
2. 盘前 09:10：`python3 research/helper/7272_task/runner632_schedule.py --apply`
   （刷新当日 notice 抓盘前披露 + confirm 当日信号日 + 7269 守卫入账；09:25 后 runner 硬拒，迟到腿宁丢不回填）

17:40 写者仍按 7268 V2 顺序跑 settle_all_v2.py（7270）结算，不变。
失败语义：任一步非零（含 EM 403/429）立即停、不重试、当轮记录；次日照常。
验收：首个真 candidate 日，账本出现 632 pending_entry 行且 recorded_at<signal 日 09:30；重跑盘前步 duplicate 拒、账本不增行。
