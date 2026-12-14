# 4033 isST当日截面快照落盘脚本：新浪名称快照逐日存档格式与校验干跑

**结论一句：2026-12-15 盘前全量快照落盘成功——覆盖 3191/3191（coverage=1.0000）、name_has_ST=1 共 139 只、与 2026-12-08 锚点对照 compared=3190 一致 3190 不一致 0，40 次请求（80 只/批、间隔 0.6 秒）未触发 403/429；但这只是当日截面、非 PIT 历史、不回填 12-09..14，名称口径与 baostock isST 等价性未核实，formal_pass=0。**

- 日期：2026-12-15。任务：写新浪名称快照逐日存档脚本（只存当日截面、明确非 PIT 历史不回填，403/429 停），实跑今日全量并校验。
- 数据/产物：宇宙取本地面板 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 最新日 2026-12-14 的 3191 只 symbol；快照落盘 `snapshot_2026-12-15.csv`（3191 行 + 表头）；锚点 2026-12-08 isST（anchor_rows=3192、anchor_isST1=140、anchor_isST0=3052）。

## 固定表头（数字复制自 output.txt）

| 项 | 内容 |
|---|---|
| 样本数 | 快照宇宙 3191 只（面板最新日 2026-12-14 有行股）、落盘 3191 行、name 非空 3191；锚点对照 compared=3190；新回测 trials=0 |
| 区间 | 快照日 2026-12-15（盘前 06:37:15..06:38:30 +08:00 逐批 fetch_ts）；宇宙日 2026-12-14；锚点 2026-12-08（差 7 天）；不覆盖、不回填 2026-12-09..14 |
| 宇宙与 ST 口径 | 主板面板 2026-12-14 有行股 3191 只；当日名称含「ST」记 name_has_ST=1（139 只）、不含记 0（3052 只）；名称口径与 baostock isST 等价性未核实，不冒充 PIT isST |
| 入场离场时点 | 不适用：本项为数据落盘脚本、无交易、无信号 |
| 成本三列 | 不适用：无进槽无平仓、无净值 |
| 终值中位 p10 p90 | 不适用：非回测、无种子分布 |
| 最大回撤 | 不适用：无净值序列 |
| 两段 | 不适用：数据落盘无分段收益样本 |
| 逐年 | 不适用：同上 |
| 按周 t | 不适用：无周收益样本 |
| 对照组 | 2026-12-08 锚点 isST 对照：compared=3190、match=3190、mismatch=0、match_rate=1.0000；covered_without_anchor=1、anchor_not_in_universe=2；锚点差 7 天含真实戴帽/摘帽可能，一致性计数不能据此判名称口径与 baostock isST 等价（未核实） |
| 滚动样本外 | 不适用：本项不产生信号；逐日留存当日截面可自 2026-12-15 起积累当日 PIT 截面，但等价性验证前不得作正式 isST 源、不得回填已缺失日 |
| 结论一句 | 当日截面快照全量落盘 3191/3191、ST 139、锚点不一致 0、无 403/429；非 PIT 历史、不回填、等价性未核实；formal_pass=0 |

## 存档格式（写死）与脚本行为

- 文件名：`snapshot_YYYY-MM-DD.csv`（本次 `snapshot_2026-12-15.csv`，3192 行含表头）；字段写死 `date,symbol,name,name_has_ST,fetch_ts,source`，`source=sina_hq_name_snapshot`，`fetch_ts` 为逐批请求时刻（Asia/Shanghai，带 +08:00），`name_has_ST` 名称为空时留空（本次无空名）。
- 取数：宇宙默认面板最新日 symbol（`--universe-date` 可指定，`--date` 指定快照日，`--limit` 干跑截断）；分批 ≤80 只/请求（脚本断言 batch≤80、sleep≥0.5），本次 batch=80、sleep=0.6；新浪 hq 接口 `https://hq.sinajs.cn/list=...` 带 Referer 头（4027 探针同源写法）。
- 403/429 立刻停并记录已完成批次，不绕验证、不重试风暴；其它 HTTP/网络错误同样停并记录 `stop_reason`，已取部分照常落盘并标注覆盖率。
- 断点续跑支持：同日 snapshot 已存且 name 非空的 symbol 跳过、只补缺口（`resume_supported=1 skip_stored_symbols=1`）；落盘合并后按 symbol 去重压实（优先保留 name 非空行）、按 symbol 排序。注意：续跑会覆盖 output.txt 为该次运行记录，快照 csv 本身累积补齐。

## 实跑校验（复制自 output.txt）

- 请求：`FETCH_SUMMARY requests_made=40 batches_total=40 batches_done=40 fetched_rows=3191 stop_reason=none triggered_403_429=0`（39 批×80 + 末批 71，逐批 status=200、name_nonempty 与 requested 相等）。
- 覆盖与完整性：`VALIDATE universe_total=3191 snapshot_rows=3191 rows_in_universe=3191 covered_name_nonempty=3191 coverage=3191/3191=1.0000 name_empty=0 missing_symbols=0 duplicate_symbol=0 name_has_ST1=139 name_has_ST0=3052`。
- 锚点对照：`ANCHOR_COMPARE anchor_date=2026-12-08 snapshot_date=2026-12-15 compared=3190 match=3190 mismatch=0 match_rate=1.0000 covered_without_anchor=1 anchor_not_in_universe=2`；不一致逐只清单为空（无 MISMATCH 行）。期间戴帽/摘帽可能真实变化，本次计数为 0 亦不判对错、不据此判等价——7 天内无净变化与口径等价是两回事，未核实。
- 汇总行：`SUMMARY snapshot_date=2026-12-15 covered=3191/3191 name_has_ST1=139 anchor_mismatch=0 requests=40 triggered_403_429=0 stop_reason=none formal_pass=0`。

## 边界与未核实

1. 当日截面、非 PIT 历史：快照只证明 2026-12-15 盘前这一时点的名称 ST 标记；不回填 2026-12-09..14（4027 已验该段 isST 非空 0/12766），用现名回填历史即现名删改历史，不采。
2. 等价性未核实：名称含 ST 与 baostock isST 是否逐只等价（退市整理等边缘情形）未核实；本次全宇宙对照锚点差 7 天、含真实变更可能，match_rate=1.0000 不能据此判等价，更不能直接作正式 isST 源。等价性须同日口径对照（如与 baostock 当日 isST 逐只比）另行验证。
3. 宇宙边界：宇宙 = 面板 2026-12-14 有行股 3191 只；锚点有 2 只不在宇宙、快照有 1 只无锚点（covered_without_anchor=1），逐只原因未核实（停牌/退市/新上市等不臆测）。
4. 前瞻用法（未核实、供后续项）：自 2026-12-15 起每日盘前跑本脚本留存当日截面，可逐日积累当日 PIT 名称截面；正式启用前须先过等价性验证，且已缺失的 12-09..14 永久不回填。
5. 本项不做五线/分半判定、不报过线候选：**formal_pass=0**。试验计数=0（只落盘校验，不测新规则、不扫阈值）；paper only，不动真钱、不下单。
- 机制一句：把「当日名称截面」钉成可复跑的 3191/3191 覆盖与 3190/3190 锚点一致两个数并逐批留 fetch_ts，同时把非 PIT、不回填、等价性未核实写死在脚本与报告里，防止快照被误用成历史 isST 绕开 fail-closed。
- 可复跑命令：`cd ~/workspace/4033_task && python3 run.py`（默认快照日=今日、宇宙=面板最新日；输出打印并写入同目录 output.txt，快照写入 `snapshot_YYYY-MM-DD.csv`；含 40 次新浪 hq 请求、403/429 即停；同日重跑自动断点续跑跳过已存 symbol）。

formal_pass=0
