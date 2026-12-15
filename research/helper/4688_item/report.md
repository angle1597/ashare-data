# 4688 62纸面双门复核

| 项目 | 内容 |
|---|---|
| 题目 | 62纸面双门复核：isST缺口（12-09至12-15共15957行）与缩放价过滤（4683）双门未清则HOLD，纸面0/30不入账 |
| 日期 | 2026-12-16 |
| 数据 | `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`；`~/workspace/data-3y/gap_20261214.csv`；`~/workspace/data-3y/gap_20261215.csv` |
| 口径 | 窗口2026-12-09至2026-12-15；主板面板逐日计数，isST缺失/空值fail-closed；缩放价行定义为close<3且amount/volume>=3（volume>0）；任一门未清则HOLD、booked=0、纸面0/30；数字只从`output.txt`复制 |
| 试验数 | 1 |
| formal_pass | 0 |

## 主面板窗口漏斗（脚本输出）

主面板表头：`date, code, symbol, open, high, low, close, volume, amount, prev_close, isST, turnover, source`；`main_total_rows=2319620`，`main_max_date=2026-12-15`（文件名止于20261211，但内容已合并至2026-12-15，以脚本输出为准）。

| 日期 | rows | isST缺失/空值 | close<3 | 缩放价行（可算口径） | amount/volume可算 | 不可算 |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-09 | 3192 | 3192 | 285 | 0 | 0 | 3192 |
| 2026-12-10 | 3192 | 3192 | 274 | 0 | 0 | 3192 |
| 2026-12-11 | 3191 | 3191 | 274 | 0 | 0 | 3191 |
| 2026-12-12 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-13 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-12-14 | 3191 | 3191 | 263 | 0 | 0 | 3191 |
| 2026-12-15 | 3191 | 3191 | 273 | 0 | 0 | 3191 |
| 合计 | 15957 | 15957 | 1369 | 0 | 0 | 15957 |

- 15957复现：`reproduce_15957_main_isst_missing_eq_15957=True`，且`reproduce_15957_main_window_rows_eq_15957=True`。即15957既是窗口总行数，也是isST缺失/空值行数，来源为主面板`ashare_mainboard_daily_20231212_20261211.csv.gz`窗口内`source_sina_kline`行（逐日detail中source计数与当日rows相等）。
- 窗口内amount全缺：逐日detail的`amount_missing`与当日rows相等，合计不可算15957行；2026-12-15另有`volume_missing_or_zero=1`。
- 因此缩放价行脚本值0不是「无缩放价」的证据：`vwap_computable=0`，close<3的1369行实际价（amount/volume）未核实，缩放价过滤在该窗口无法执行/无法证明已清。

## gap文件（脚本输出）

- `gap_20261214.csv`表头：`date, symbol, open, high, low, close, volume_shares, prev_close`；无isST列、无amount列；2026-12-14共3191行，close<3为263行，amount/volume不可算3191行。
- `gap_20261215.csv`表头同上；无isST列、无amount列；2026-12-15共3191行，close<3为273行，amount/volume不可算3191行，`volume_missing_or_zero=1`。
- gap合计：rows=6382，isST缺失或无列=6382，close<3为536，缩放价可算行中为0，amount/volume不可算=6382。gap文件不能补isST，也不能算缩放价。

## 双门判定

- 门1 isST：`gate1_isST_clear=False`。主面板窗口15957行isST全缺失/空值，gap两文件无isST列，fail-closed，未清。
- 门2 缩放价过滤：`gate2_scaled_price_clear=False`。窗口amount全缺、amount/volume可算0行，close<3的1369行是否属缩放价未核实，过滤无法证明已清。
- 判定：`dual_gate_verdict=HOLD`；`booked=0`；纸面0/30，不入账；formal_pass=0。

## 结论

双门均未清，HOLD。isST补齐且窗口amount（或等价实际价口径）补齐、缩放价过滤可执行并复核前，62纸面不入账，维持0/30。未核实项：窗口内1369行close<3的实际价及其中缩放价行数。
