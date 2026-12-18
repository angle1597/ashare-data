# 6756 gap增量与主文件2026-12-18行逐字段对账

机制：增量落盘须与原始增量一致，防追加错位/字段错位/重复遗漏；对账不一致即增量追加不可信。

## 方法
- gap：`~/workspace/data-3y/gap_20261218.csv`（date,symbol,open,high,low,close,volume_shares,prev_close）
- 主文件：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 取 date=2026-12-18 行（date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source）
- 按 symbol 对账；OHLC/prev_close/volume_shares↔volume 浮点容差 1e-9；脚本 `run.py`，实际输出 `output.txt`。

## 漏斗（实测）
- gap_rows=3190，全部 date=2026-12-18，unique symbol=3190，重复=0
- main_total_rows=2329189，main 2026-12-18 rows=3190，unique symbol=3190，重复=0
- 交集 both=3190，only_gap=0，only_main=0（集合完全一致）
- main 12-18 source分布：sina_kline=3190（100%）
- main code 与 symbol 后6位不一致=0/3190

## 逐字段不一致（/3190，容差1e-9）
| 字段 | mismatch | missing |
|---|---|---|
| open | 0 | 0 |
| high | 0 | 0 |
| low | 0 | 0 |
| close | 0 | 0 |
| prev_close | 0 | 0 |
| volume_shares↔volume | 0 | 0 |

total_field_mismatch=0。

## 附带发现（主文件独有字段）
- amount / isST / turnover 在 12-18 行 missing=3190/3190（全缺）——与已知 12-09~12-17 isST/amount/turnover 缺口同类，增量源 sina_kline 未带这三字段；对账本身不判定其可否回填，未核实回填源。

## 结论
12-18 增量追加无错位、无重复、无遗漏、逐字段与 gap 原始增量完全一致；唯一缺口是 amount/isST/turnover 全缺（沿用已知 fail-closed 约束）。对账类任务，非策略候选，formal_pass=0。
