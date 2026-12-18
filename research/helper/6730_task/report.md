# HELPER 6730：12-18 日线落盘数据质量实查

- 数据：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（列 date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source）
- 机制：12-21 判定分母依赖落盘质量；本项只查落盘质量，不做策略回测，不改数据文件，不推仓库。
- 复跑：`cd ~/workspace/6730_task && python3 run.py`（读绝对路径数据，写 `output.txt`）
- formal_pass=0

## 漏斗（实测）

- 全文件 2,329,189 行，date 范围 2023-12-12 .. 2026-12-18。
- 2026-12-17：3,190 行 → 唯一 code 3,190 → OHLC 违规 any 0 → volume<=0 为 0 → amount 空 3,190 / turnover 空 3,190 / isST 空 3,190 / prev_close 空 0。
- 2026-12-18：3,190 行 → 唯一 code 3,190 → OHLC 违规 any 0 → volume<=0 为 0 → amount 空 3,190 / turnover 空 3,190 / isST 空 3,190 / prev_close 空 0。

## 对照表（2026-12-17 vs 2026-12-18，实测）

| 指标 | 2026-12-17 | 2026-12-18 | 差（18-17） |
|---|---:|---:|---:|
| 行数 rows | 3190 | 3190 | +0 |
| 唯一 code | 3190 | 3190 | +0 |
| code 重复行数（keep=False） | 0 | 0 | +0 |
| 重复 code 个数 | 0 | 0 | +0 |
| 超出首行的重复行 | 0 | 0 | +0 |
| high < max(open,close) | 0 | 0 | +0 |
| low > min(open,close) | 0 | 0 | +0 |
| high < low | 0 | 0 | +0 |
| 价格 <=0（OHLC 任一） | 0 | 0 | +0 |
| open/high/low/close 各自 <=0 | 0/0/0/0 | 0/0/0/0 | +0 |
| open/high/low/close 空值 | 0/0/0/0 | 0/0/0/0 | +0 |
| OHLC 违规 any | 0 | 0 | +0 |
| volume <=0 | 0 | 0 | +0 |
| volume 空值 | 0 | 0 | +0 |
| amount 空值 | 3190 | 3190 | +0 |
| amount <=0（非空行中） | 0 | 0 | +0 |
| turnover 空值 | 3190 | 3190 | +0 |
| isST 空值 | 3190 | 3190 | +0 |
| prev_close 空值 | 0 | 0 | +0 |
| prev_close <=0 | 0 | 0 | +0 |
| source 构成 | sina_kline 3190 | sina_kline 3190 | 无变化 |
| isST 构成 | <空> 3190 | <空> 3190 | 无变化 |

- code 集合：12-17 共 3,190，12-18 共 3,190，交集 3,190，仅 12-17 为 0，仅 12-18 为 0。
- OHLC 违规或 volume<=0 样本：两日均为 0 行，无样本可列。

## 判定

- 价格/volume/prev_close 维度：12-18 与 12-17 同等干净（行数、code 集合完全一致，零重复、零 OHLC 违规、零 volume<=0、prev_close 零空值），可作 12-21 价格类判定的分母。
- amount/turnover/isST 维度：两日均 100% 空值（各 3,190/3,190），缺口未修复；凡 12-21 判定依赖 amount、turnover 或 point-in-time isST 过滤，分母不可用，须 fail-closed，不得以空值当非 ST / 零成交额放行。
- 本项为数据质量实查，无策略收益结论；未核实项：与交易所官方逐笔/逐股对账未跑，停牌股是否应缺行未核实（两日 code 集合一致仅证明落盘内一致，不证明应上市集合完整）。

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（数据质量实查，12-17/12-18 各3190行） | 2026-12-17..2026-12-18 | 主板落盘文件；isST两日全空，ST/退市口径未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 12-18价格/volume落盘干净但amount/turnover/isST全空，依赖后三者的12-21分母须fail-closed，formal_pass=0 |
