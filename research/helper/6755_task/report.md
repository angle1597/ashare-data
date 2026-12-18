# HELPER 6755 本地日线主文件完整性复核

- 日期：2026-12-18（Asia/Shanghai）
- 机制：12-21 判定分母依赖主文件未被改动；本项只做完整性复核，非策略过线判定，`formal_pass=0`。
- 主文件：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（只读，未改、未推送）
- 对照源：`~/workspace/data-3y/manifest.md`「增量记录 2026-12-18」段（脚本内正则抽取并与任务给定值互核）

## 漏斗（实测，见 output.txt）

| 阶段 | 实测 | 期望（manifest 12-18 记录） | 一致 |
|---|---|---|---|
| 文件存在 | 1 | 1 | ✅ |
| 大小（字节） | 88247206 | 88247206 | ✅ |
| sha256 | `7d4c768e3b040808f6fa9e8f7ea1f95221f19a52c98b712362ee4461f96a0b53` | `7d4c768e3b040808f6fa9e8f7ea1f95221f19a52c98b712362ee4461f96a0b53` | ✅ |
| manifest 抽取 vs 任务给定 | size/sha256/total_rows 三项全同 | — | ✅ |
| 总行数（流式 csv 计数，不含表头） | 2329189 | 2329189 | ✅ |
| 2026-12-18 行数 | 3190 | 3190（新增行/有行股票） | ✅ |
| (date,symbol) 唯一数 | 2329189 | = 总行数 | ✅ |
| (date,symbol) 重复数 | 0 | 0 | ✅ |
| 日期范围 | 2023-12-12..2026-12-18 | 至 2026-12-18 | ✅ |

表头：`date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source`（脚本校验 date=列0、symbol=列2 后才计数）。

## 结论

PASS：主文件大小、sha256、总行数、12-18 行数、重复数与 manifest 2026-12-18 增量记录逐项一致，无被改动迹象；12-21 判定分母可按此文件计（总行 2329189、12-18 行 3190）。`integrity_ok=1`，`formal_pass=0`（完整性复核不产生策略过线结论）。

## 未核实 / 边界

- 只核文件级完整性与行级计数，未核 OHLC/isST/amount 等字段内容正确性（沿 manifest 既有口径，未在本项复核）。
- 12-18 无行 256 只的逐只原因未核实（manifest 原注）。
- 本地文件 mtime 等元数据未作判定依据，仅以大小+sha256+计数为准。

## 复现

```bash
python3 ~/workspace/goals/goal-4/hidden_files/helper-1847-1218/6755_task/run.py
```

产物：本目录 `report.md`、`run.py`、`output.txt`（实际运行输出，退出码 0）。
