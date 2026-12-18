# HELPER 6702 日线16:30爬取未落本地诊断

formal_pass=0（诊断项，无策略结论）。检查时点 2026-12-18 16:54–16:57 CST。
只诊断：未改定时任务、未 push、未改 TODO。403/429：无（PAT status 200，Sina failures 空）。

## 结论（一句）

不是失败，是还没跑完：本地 Sina 增量 16:39 启动、检查时已完成 1535/3446 只
（44.5%）、fail=0，主文件自然仍停在 12-17；6698 在约 16:47 的快照落在
爬取中段，「无 12-18 行」是预期中间态。

## 证据

### 本地增量（16:30 那条，落 data-3y 的是它）
- 进程存活：PID 3688 `daily_increment_20261218.py`，08:39 UTC=16:39 CST 启动，
  tee 日志 `~/workspace/goals/goal/hidden_files/daily-increment-2026-12-18.log`。
- 漏斗：universe=3446 already_done=0 todo=3446；progress 1400/3446
  ok=1400 fail=0 rows=1309（全 2026-12-18）elapsed=980s。
- 检查时点文件：`gap_20261218.csv` 1444 行（含表头）、
  `gap_20261218_done.txt` 1535 行、failures 0 行，mtime 16:57 CST 持续刷新。
- 主文件 `ashare_mainboard_daily_20231212_20261211.csv.gz` mtime
  2026-12-17 17:28:57 CST、88,177,328 字节；`zcat|tail` 末行 2026-12-17
  sh605599；manifest 最新记录 12-17（2,325,999 行）。
- 追加步未启动且不该启动：`append_daily_20261218.py` 已备（16:32），
  断言 gap>3000 行，`.bak-20261217` 不存在，证明 append 未跑。
- 历史落盘时刻对照：gap 完成 12-14 17:31 / 12-15 17:26 / 12-16 17:18 /
  12-17 17:27 CST。16:47 本就早于任何一天的落盘时刻。
- 速率 1400 只/980s≈0.70s/只，剩余约 1900 只 ≈22 分钟，无中断约 17:20
  跑完（估计，未核实）。风险：12-14/15/17 三天都在约 2900–3000 只处
  连续 3 只 ReadTimeout 停手、冷却断点续跑（12-16 干净跑完）；若重演，
  落盘推迟到约 17:35 后，需续跑同一脚本（checkpoint 在 gap/done 文件），
  不要从头重跑。

### GitHub fetch-daily（另一条，别混）
- PAT `list-runs angle1597 ashare-data` status 200，最新 5 条中 fetch-daily
  仅 1 条：id 50105841889，created 2026-12-17T16:49:39Z，
  completed/success 2026-12-17T20:57:27Z（=12-18 04:57 CST）。
- 本地克隆 `.github/workflows/fetch-daily.yml`：schedule cron `30 10 * * 1-5`
  UTC = 北京 18:30，产出 release 资产 daily_bs.parquet，不写本地 data-3y。
  今日 18:30 的运行检查时尚未到期，最新 5 条无今日 fetch-daily 属正常。
  （yml 为本地克隆，未与远端逐字核对，标未核实。）

### isST 缺口 22336 不变的原因
- 增量脚本设计即 amount/isST/turnover 留空（Sina K线接口无此字段，
  脚本 docstring 与 append 写行均为空串），manifest 12-14~12-17 每日同注。
- 故 12-18 即使今晚落盘，缺口只会再增约 3190 行（估计，未核实）至约
  25526，不会自愈；62/548/632 paper HOLD 的 fail-closed 状态不变，
  与今日爬取是否落盘无关。

## 建议（未执行，待主控）
1. 17:35 后复查：done=3446 且主文件 mtime 更新、manifest 有 12-18 记录
   才算落盘；只看 gap 行数不算。
2. 若日志出现 `STOP consec_fail>=3`：冷却后原样续跑
   `daily_increment_20261218.py`（断点续跑），再跑 append 脚本。
3. 若进程消失且 done<3446 且无 STOP 行：按运行时重启中断处理，同上续跑。
4. 不改 16:30 定时；启动 16:39、落盘约 17:20–17:35 是现行节奏，
   6698 类检查应排在 17:40 后，否则必报假阴性。

产物：/tmp/helper6702/report.md + run.py + output.txt（formal_pass=0）。
