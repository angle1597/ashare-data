# HELPER 6750 fetch-daily 18:37 中间复查

- 时间:2026-12-18 18:37 后复查(实际只读调用约 18:40-18:44 北京时间),本地产出,不推送、不改 HELPER_TODO/DAILY,协调者统一推送。
- 方法:PAT helper 只读 `list-runs angle1597 ashare-data` + `get-release angle1597 ashare-data data-latest`,均 status 200,无 403/429。`run.py` 重新只读调用即可复现核心判定(非解析存档)。

## 机制/决策

- 若今日 fetch-daily 已提前出现并完成(且 daily_bs 资产变厚),可提前打勾 6712/6725;未出现则 21:00 的 6745 不变。
- 今日窗口定义:北京 2026-12-18 18:30 = `2026-12-18T10:30:00Z` 之后创建的 fetch-daily 运行。最新一条 `2026-12-17T16:49:39Z`(北京 12-18 00:49)是上一轮延迟运行,不算今日,避免误判。
- 延迟不等于失败,不手动触发。

## 漏斗/计数

| 阶段 | 计数 |
|---|---|
| list-runs total_count | 47 |
| 返回运行 | 5 |
| 其中 fetch-daily | 1 |
| 今日窗口(>=2026-12-18T10:30Z)fetch-daily | 0 |
| 今日完成 success | 0 |

最新 5 条:auction-0930 2026-12-18T06:53:06Z success;crawl-auction 2026-12-18T06:52:18Z success;crawl-ann 2026-12-17T16:59:26Z success;fetch-daily 2026-12-17T16:49:39Z completed success(id 50105841889);crawl-auction 2026-12-17T15:19:09Z failure。

## daily_bs 资产

- release `data-latest` updated `2026-12-17T20:57:23Z`(北京 12-18 04:57:23),资产 3 项。
- `daily_bs.parquet` 195219878 B,updated `2026-12-17T20:57:23Z`,digest `sha256:63350721291bfbcb1fe001b78f443f82db6691e3814235a5de6a4dbd2e75efb7`。
- 与 18:31 基线 195219878 B 相比 delta=0,未变厚。

## 结论

今日 fetch-daily 截至本次复查仍未出现,daily_bs 资产未变厚;6712/6725 不提前打勾,21:00 的 6745 晚间复查不变,延迟不判失败、不手动触发。

formal_pass=0
