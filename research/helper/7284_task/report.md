# 7284 写者正文V6：gap-fill --apply 缺失修复（2026-12-23 05:17）

机制：7283 WRITER_BODY_V5 第1步只写「跑 ~/workspace/data-3y/daily_gap_fill.py 补当日增量」，未写解释器与 --apply；该脚本源码明写默认 dry-run（--apply 才落盘，data-unblock 执行记录亦写串行跑 daily_gap_fill.py --apply）。照 V5 字面执行只打印漏斗不写主文件，当日 isST/amount/turnover 留空，62 入账 formal_append_v3 将 partial_data REFUSE、当日新腿丢失且次日永不回填。另 2.2/2.3 共用固定 /tmp/cand548.csv，产出器在写文件前崩溃时昨日陈旧候选可被误追加（V5 靠执行者记得跳过 2.3，无文件级防线）。

交付 WRITER_BODY_V6.md：V5 逐字为底仅改三处命令——第1步改 `python3 ~/workspace/data-3y/daily_gap_fill.py --apply` 并注明禁止省略；2.2 先 `rm -f /tmp/cand548-<今日上海日期>.csv` 再产出、2.3 指向同日路径，失败或文件不存在跳过 2.3；第3步影子账写明 `python3 .../shadow_ledger.py`（无参即追加）。规则零改，加锁三写者路径保留、无锁旧名零残留。调度侧整段粘贴 V6，7283 V5 作废勿粘；632 两条定时规格不变。

验收 run.py 13/13：gap-fill 默认 dry-run 源码实证、V5 缺 --apply 实证、V6 三处改动计数精确、3 脚本 py_compile、settle_all_v4 干跑 changed_rows=18（entry_filled_now=18/waiting_entry=15/daily_maxdate=2026-12-22）、账本 33 行 sha256 前12=64e8619729c1 干跑前后不变，真实账未触碰。

状态：62 账本 33 候选全 pending_entry、入场价已填 0、闭合 0/30，无收益不判过线；548=0/30（下一窗口 2027-04）、632=0/30；影子与正式分离不转正；旧未勾 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到。formal_pass=0，无过线候选。剩余动作归调度侧：今日 17:40 前粘贴 V6 并排 632 两条定时，本轮不改其他 cron。
