# HELPER 4912：data-3y source 字段与缺失交叉审计（续 4907 逐年覆盖）

## 机制先行：isST 缺口为何污染选股

- **ST 误入**：isST 是点时状态，选股池靠它在当日排除 ST/*ST。若缺失行默认非 ST 放行，实际 ST 票（涨跌停幅、退市风险、流动性均不同）混入本应排除的池子；反之用现名/当前 ST 状态删历史，会把后来变 ST/退市的票从过去删掉，制造幸存者偏差（旧 2.363x 即因此作废）。两种处理都使回测池与当时可交易池不一致，收益数字不可信。
- **fail-closed 整段不可用**：唯一不污染的处理是缺失整行不可用。缺口若集中成段（本项实测为连续 5 个交易日整段），该段所有依赖 isST/amount/turnover 过滤的选股与纸面台账整段停摆——不是少几只票，而是整段日期不能判。amount/turnover 同缺时流动性门槛亦无法核，成交假设无据。
- **纸面 HOLD**：故缺口未清前，依赖该段数据的 62/548/632 纸面继续 HOLD（0/30 不推进），不默认非 ST、不拿旧值冒充、不补数。本项只核 source×缺失覆盖，不补数、不测收益、不扫参（试次：1 个冻结审计）。

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数 | N/A（覆盖审计，无交易/无收益样本）；全文件 2319620 行，source 仅 2 个实测值（local_v2_cache 2303663 行 / sina_kline 15957 行，脚本输出原样） |
| 区间 | 2023-12-12..2026-12-15；local_v2_cache 2023-12-12..2026-12-08（724 交易日），sina_kline 2026-12-09..2026-12-15（5 交易日），两段日期不重叠、拼成全区间 |
| 宇宙与 ST/退市口径 | 主板文件宇宙（源文件行内代码；local 唯一代码 3282、sina 3192）；点时 isST 为准、不得用现名删历史（幸存者偏差）；isST 缺失行 fail-closed 整行不可用，不默认非 ST |
| 入场离场 | N/A/HOLD：只核覆盖、不补数、不测收益，无入场/离场；T+1 执行口径本项不适用（无交易） |
| 成本三列（0.25%/0.5%/1%） | N/A/HOLD：未测收益，三列均不适用 |
| 终值中位 p10 p90 | N/A/HOLD：未测收益 |
| 最大回撤 | N/A/HOLD：未测收益 |
| 两段 | N/A/HOLD：无收益序列，不分段判定（source 两段为覆盖切分，非收益分段） |
| 逐年 | 逐年覆盖见 4907（本项改按 source 切分，见下表）；收益逐年 N/A/HOLD |
| 按周 t | N/A/HOLD：无收益序列 |
| 对照组 | 无收益对照组；覆盖对照为 local_v2_cache（isST 缺失 0）vs sina_kline（isST 缺失 15957，率 100.0000%） |
| 滚动样本外 | N/A/HOLD：无策略、无真 OOS；62/548/632 纸面继续 HOLD |
| 结论一句 | 15957 行 isST 缺口与单一 source（sina_kline）完全重合、缺口未清，62/548/632 纸面继续 HOLD，formal_pass=0。 |

可复跑命令（在本目录）：

```bash
python3 run.py > output.txt 2>&1
```

## 源与口径

- 源：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`，bytes=88038092，sha256=64e1b1694c28490b6a6f72112ba4a1d6ea826df81d35f464fe195be243c8caa1（脚本输出原样，与 4907 一致，文件未变）。
- 列：date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source；total_rows=2319620，date_range=2023-12-12..2026-12-15，dup_date_symbol=0。
- 缺失定义同 4907：空串或 NA/nan/none/null/n/a/-- 等占位（脚本 `MISS` 集合）。数字全部取自 `output.txt`（exit=0，ALL_ASSERTIONS=PASS，trials=1）。

## 按 source 覆盖（脚本输出原样）

| source | 行数 | 占比% | 唯一代码 | 交易日 | 日期范围 | isST 缺失（%） | amount 缺失（%） | turnover 缺失（%） | close 缺失 | volume 缺失 | isST=1 行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| local_v2_cache | 2303663 | 99.3121 | 3282 | 724 | 2023-12-12..2026-12-08 | 0 (0.0000) | 2128 (0.0924) | 2128 (0.0924) | 0 | 2114 | 87416 |
| sina_kline | 15957 | 0.6879 | 3192 | 5 | 2026-12-09..2026-12-15 | 15957 (100.0000) | 15957 (100.0000) | 15957 (100.0000) | 0 | 0 | 0 |
| ALL | 2319620 | 100.0000 | — | — | 2023-12-12..2026-12-15 | 15957 (0.6879) | 18085 (0.7797) | 18085 (0.7797) | 0 | 2114 | 87416 |

## 交叉判定：15957 是否与单一 source 完全重合

- **是，完全重合（双向）**：`isST_missing_in_single_source=True`，`sources_with_isST_missing={'sina_kline': 15957}`；且 sina_kline 全部 15957 行 isST 皆缺失（率 100.0000%），`isST_gap_exactly_equals_single_source_rows=True`。即 isST 缺失集合 = sina_kline 行集合，无一例外、无部分重合。
- 缺口逐日：2026-12-09: 3192、2026-12-10: 3192、2026-12-11: 3191、2026-12-14: 3191、2026-12-15: 3191，合计 15957；miss_isST_date_range=2026-12-09..2026-12-15。local_v2_cache 止于 2026-12-08，说明缺口是增量源切换段（sina_kline 不带 isST/amount/turnover），非随机散缺。
- 缺失组合全文件仅 3 种（combo 原样）：local 三字段全有 2301535 行；local 仅 amount+turnover 同缺 2128 行；sina 三字段全缺 15957 行。无 isST 单缺、无 amount/turnover 单缺的散行。
- amount/turnover 全文件各缺 18085 = sina 段 15957 + local 段 2128（`miss_amount_outside_gap_source=2128`，turnover 同）；local 段这 2128 行 isST 不缺、close 不缺，volume 缺 2114 行亦全在 local 段。miss_amount/turnover_date_range 均为 2023-12-22..2026-12-15。
- close 两 source 均缺失 0；OHLC 本身完整，污染只在 isST/amount/turnover 三字段。

## 判定

- gap_cleared=False → 缺口未清，62/548/632 纸面继续 HOLD（fail-closed）；formal_pass=0，不报过线，纸面 only，不动真钱、不下单。
- 修复指向（只指认、不执行补数）：回填对象已精确锁定为 sina_kline 段 2026-12-09..2026-12-15 共 15957 行的 isST/amount/turnover 三字段；回填后以本脚本复跑，isST 缺失归零才算清。local 段 2128 行 amount/turnover 缺失为另一独立小缺口，不阻塞 isST 判定但阻塞流动性过滤的逐行核验。
- 未核实：缺口段真实 ST 只数、回填源可得时间、local 段 2128 行 amount/turnover 缺失的逐行原因——本项不补数、不爬新源，无 403/429。
