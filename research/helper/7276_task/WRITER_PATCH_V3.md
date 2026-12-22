# 17:40 写者指令 V3（7276，取代 7268 V2 的粘贴范围；V2 结算顺序不变、并入本版）

粘贴进 `daily-gap-fill-paper-append`（工作日 17:40）定义，替换原第 2 步「正式纸面账只追加当日新腿」一句，并新增第 2.6/3.5 步。原定义其余（补齐、披露增量、62 八槽、影子账、汇报口径）不变。

## 替换第 2 步追加口径

正式纸面账追加分线、不得手工追加：

- **62**：照旧（formal_append.py，当日候选全记账、八槽口径不变）。
- **548**：只经守卫追加——候选 CSV（line,signal_date=pubDate,code）跑
  `python3 research/helper/7275_task/formal_append_548_632_v3.py --candidates <csv> --apply`
  （本地账本/日线路径用脚本默认）。17:40 当晚入账为活记录（入场=次交易日开盘）；守卫 REJECT 一律照单记录、不绕过、不改 recorded_at 重跑。
- **632**：**17:40 禁止追加**。632 入场=signal_date 开盘，当晚入账即回填已发生开盘价（B 级永不转正，7269 守卫 late_recording 必拒）。17:40 只跑 ann632 漏斗记计数/pending；632 正式腿只由盘前 runner 在 signal 日 09:25 前活记录入账：
  `python3 research/helper/7275_task/runner632_schedule_v4.py --apply`（20:30 evening 只刷新+provisional、09:10 preopen 入账，两条定时 Asia/Shanghai，7272 SCHEDULE_SPEC 时点不变、命令指向 v4）。
  盘前定时未排上之前，632 正式腿记 0 并注明「盘前入账链未调度」，不得在 17:40 补记。

## 新增第 3.5 步：结算（无条件独立步，7265/7268 顺序）

影子账之后、写日志之前，无条件执行（爆量/守卫拦截日不得跳过存量结算）：

```text
python3 research/helper/7270_task/settle_all_v2.py --apply
python3 research/helper/7270_task/settle_all_v2.py   # 第二遍干跑，验收 changed_rows=0
```

第二遍 changed_rows≠0 或出现 HOLD/rejected，记入 paper-append-log 并按原汇报口径 (2) 报用户；不得手工改账本结算字段。

## 验收（一轮内自检）

- 账本 62 入场价在信号次日 17:40 后被填（12-21 信号 18 只应于 12-23 轮填 entry、status=open）。
- 632 当晚候选不出现在账本（出现即违规回填，须剔除不计 30 并记录）。
- 第二遍 settle changed_rows=0。
