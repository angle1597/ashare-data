# 第1189项：zt_pool 12-11 未发布原因只读核对（1184 skip publish 路径与 crawl-zt schedule 证据）

| P2 固定表 | 值 |
|---|---|
| 类型 | 原因只读核对（非回测，不 dispatch、不推送、不改 HELPER_TODO/SUMMARY、不下单） |
| 样本数（笔数／独立周数） | 不适用（核对项）；本地 zt_2026.parquet 153 行（12-10 共 79、12-11 共 74），Release ztpool 资产 1 个，list-runs 最近 5 条中 crawl-zt 1 条 |
| 区间 | 核对时点 2026-12-13（周日）；目标日 2026-12-11（周五）；schedule 档 2026-12-11 08:00Z＝北京 16:00 |
| 宇宙与 ST/退市口径 | 不适用（核对项）；crawl/zt.py 主板过滤（common.py MAIN 前缀）未改，本项不重算信号 |
| 入场与离场时点 | 不适用（核对项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（核对项） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | 0 组（未调参、未改规则） |
| 结论一句 | 12-11 未发布是双因叠加且均已证实到代码/运行层：本地跑按设计 skip publish（无 GITHUB_ACTIONS 环境变量永不发布），而唯一发布路径 crawl-zt 的周五 16:00 北京档没有按时运行、迟到至周六 08:59 北京的 schedule 运行又因代码取执行日日期判非交易日 3 秒退出，12-11 因此无人发布；schedule 为何迟到未核实。 |

可复跑命令：`~/workspace/venv-paper/bin/python run.py > output.txt`（本目录；PAT 只读 get-file/get-release/list-runs/run-jobs＋本地日志/parquet，stdout 原样存 output.txt；403/429 即停不重试，本轮未触发）

## 已证实（output.txt 原样证据）

1. **skip publish 是本地运行的按设计行为，不是故障。** `crawl/common.py:8` `ON_GH = bool(os.environ.get("GITHUB_ACTIONS"))`；`publish()` 第 69–70 行 `if not ON_GH: print("local run, skip publish:", files); return`。`crawl/zt.py:55` 无条件调用 `publish(TAG, out, ...)`，所以本地 12-11 跑抓到 `{'zt': 53, 'zb': 15, 'dt': 6}`、写出 `zt_2026.parquet: 153 rows` 后必然打印 `local run, skip publish: ['data/zt_2026.parquet']` 并返回（本地日志与本地 parquet 计数一致：max_date=2026-12-11）。本地路径没有任何发布出口（`fetch_asset` 下载已有资产同样只在 ON_GH 时执行，common.py:60–61）。
2. **唯一发布路径是 Actions crawl-zt。** `.github/workflows/crawl-zt.yml`：`schedule: cron "0 8 * * 1-5"`（UTC 08:00＝北京 16:00，周一至周五）；另有 `workflow_dispatch`（inputs date/force/backfill）；`permissions: contents: write`，env 注入 `GH_TOKEN: ${{ github.token }}` 与 DATE/FORCE/BACKFILL，`cd crawl && python zt.py`。Actions 环境自带 GITHUB_ACTIONS，故 ON_GH=True 才会 `gh release upload --clobber`（common.py:71–80）。
3. **12-11 周五 16:00 北京档没有 crawl-zt 运行。** list-runs 最近 5 条覆盖 2026-12-11T05:35:21Z 至 2026-12-12T03:51:05Z，其中 crawl-zt 仅 1 条：#2，event=schedule，conclusion=success，created_at=2026-12-12T00:59:08Z（北京周六 08:59），id=48909681713。若 12-11 08:00Z 有运行创建，必落在此窗口内并出现在最近 5 条中——没有。故该档缺失或迟到（见未核实）。
4. **迟到的 #2 运行没有补抓 12-11，且结构上不可能补。** #2 的 `cd crawl && python zt.py` 步骤 00:59:53Z→00:59:56Z 仅 3 秒 success，Release 资产未动。代码路径：schedule 触发时 inputs 为空 → DATE="" → `target_date()` 取 `today_cn()`＝执行日 2026-12-12（周六）→ `exit_if_not_trading` 在抓取前 `SystemExit(0)`（zt.py:39、common.py:20–22/45–50）；本地 12-12 日志同为「2026-12-12 不是交易日，退出」。即代码用执行日而非计划日定目标日，schedule 一旦迟到跨过北京午夜，当日数据即被跳过；且非 BACKFILL 且资产已存在时 `days=[d]` 只抓目标日一天（zt.py:41–43），无自动回补。
5. **Release 侧至今未发布 12-11。** `ztpool` 仅 1 资产 `zt_2026.parquet` size=131348，created_at=2026-12-10T19:06:35Z、updated_at=2026-12-10T19:06:36Z（北京 12-11 03:06，早于 12-11 收盘，内容不可能含 12-11）。

## 未核实（缺失写证据，不编）

- **schedule 为何未在 12-11 08:00Z 触发、#2 为何迟至 12-12 00:59:08Z（晚约 16 小时 59 分）**：未核实。helper 只有 list-runs 最近 5 条与 run-jobs 步骤时间，无 workflow 启用时刻、GitHub schedule 延迟/丢弃记录；「GitHub 定时延迟」与证据相容但无直接证据，不作结论。
- **#2 运行的日志原文**：未核实（helper 无日志下载）；「非交易日退出」是由 3 秒步骤时长＋上述代码路径＋本地同日日志推断，非日志实证。
- **crawl-zt #1 及 12-10 19:06Z 那次发布的触发方式**：未核实（不在最近 5 条内）。
- **Release 资产内容 max_date**：未核实（本项未下载资产）；仅以 updated_at 证明其不可能含 12-11。

## 补齐路径（仅记录，本项未执行、未 dispatch）

按现有代码，dispatch crawl-zt 且 `date=20261211` 即可补：target_date=12-11（交易日）→ 下载已有资产 → 只抓 12-11 三池 → upsert 去重 → ON_GH 发布；源站保留约 1 个月（zt.py 文件头注）。或 `backfill=1` 回抓最近 40 天。代码层防再犯（未改，仅建议）：schedule 迟到跨日时目标日应回退到最近交易日或默认带 BACKFILL，否则迟到即丢日且 success 掩盖缺失。

无过线候选（核对项不产生候选）；未 dispatch、未推送、未改 HELPER_TODO/SUMMARY，不下单不动真钱。
