# HELPER 6758 今日全部 workflow 运行清单对账

- 机制：晚间收口前确认今日各定时链路有无新运行/失败，防只盯 fetch-daily 漏记。
- 方法：PAT helper 只读两调用——`list-runs angle1597 ashare-data`（最新 5 条）+ `get-release angle1597 ashare-data data-latest`；未推送、未手动触发任何 workflow。两调用均 status=200，无 403/429。
- 窗口：>=2026-12-18T10:30Z（北京 18:30）。复现：`python3 run.py`（同目录，重新只读调用）；实际输出见 `output.txt`。

## 最新 5 条运行

| # | name | created_at (UTC) | created_at (北京) | status | conclusion |
|---|---|---|---|---|---|
| 1 | auction-0930 | 2026-12-18T06:53:06Z | 2026-12-18 14:53:06 | completed | success |
| 2 | crawl-auction | 2026-12-18T06:52:18Z | 2026-12-18 14:52:18 | completed | success |
| 3 | crawl-ann | 2026-12-17T16:59:26Z | 2026-12-18 00:59:26 | completed | success |
| 4 | fetch-daily | 2026-12-17T16:49:39Z | 2026-12-18 00:49:39 | completed | success |
| 5 | crawl-auction | 2026-12-17T15:19:09Z | 2026-12-17 23:19:09 | completed | failure |

全部 event=schedule。run id 依次：50243565866、50243461402、50107888961、50105841889、50086698531。

## 判定

- 窗口内新运行：0 条。最新一条为北京 14:53:06 的 auction-0930，早于窗口起点 18:30；latest 5 全部早于窗口，故窗口内确无新运行（非样本截断问题）。
- fetch-daily：北京 12-18 00:49:39 创建 1 条 completed/success，但按 6740/6750 口径这是上一轮（12-17 18:30 排期）延迟运行，不算今日 18:30 排期运行；晚间窗口内无新的 fetch-daily，6712/6725 判定未满足。
- 今日链路失败：北京今日 4 条（auction-0930、crawl-auction、crawl-ann、fetch-daily）全部 success；清单内唯一 failure 是昨日北京 23:19:09 的 crawl-auction，不属今日。
- data-latest / daily_bs.parquet：size=195219878 B，与预期 195219878 B 一致，未变化（size_unchanged=1）；asset updated_at=2026-12-17T20:57:23Z（北京 2026-12-18 04:57:23）。release 共 3 个 asset。

## 结论

晚间窗口（北京 18:30 后）无任何新 workflow 运行，今日四条链路全部 success，fetch-daily 仅上一轮延迟运行于今日凌晨完成、今日 18:30 排期晚间未出现，daily_bs.parquet 大小仍为 195219878 B 未变。

formal_pass=0
