# 4172 62纸面信号复核（续）

- 编号：4172
- 题目：62纸面信号复核（续）：按4141台账口径复核信号门（isST/爆发日/候选数）fail-closed记账不下单
- 日期：2026-12-15
- formal_pass=0
- 结论一句：12-15三门复核正式候选0、NO_GO fail-closed（isST 12-09后4日全缺＋今日行情未到），影子3只未核实、爆发门未触发（余量17），纸面扣0.5%收益0.000000、净值1.000000、0/30不下单，formal_pass=0。

## 方法

按4141台账口径逐项复核三道信号门：GATE1 isST（PIT完整性，缺失不得启用信号）、GATE2 爆发日（候选数>20不进槽）、GATE3 候选数（正式/影子）。本地 data-3y 全量扫描逐日 rows/isST_nonnull；影子候选与爆发门沿用4137（未核实，不在本项重导）；任一 blocker 存在即 fail-closed 记0，不回填、不代理冒充正式信号、不下单不动真钱。试验计数=1，无参数搜索。数字复制自 output.txt。

## 漏斗

影子候选3（未核实）→ 爆发门通过（burst_gt20=False，余量17）→ isST门不通过（FAIL_CLOSED_isST_missing，2026-12-14 isST_nonnull=0/3191）→ 正式候选0 → 正式进槽0。拦截原因是 isST 缺失＋今日行情未到（today_rows=0，gap_20261215.csv MISSING_UNVERIFIED），非爆发日。data3y max_date=2026-12-14 rows=2316429 days=728；isST last_full_day=2026-12-08，missing_days=2026-12-09,2026-12-10,2026-12-11,2026-12-14 n_missing=4。

## 结果表

| 日期 | 正式候选数 | 影子候选(未核实) | 爆发门>20 | isST门 | 正式进槽 | 扣0.5%纸面收益 | 净值 | 纸面腿 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-15 | 0 | 3(sh603380、sz001234、sz001368_UNVERIFIED) | False(余量17) | FAIL_CLOSED_isST_missing | 0 | 0.000000 | 1.000000 | 0/30 |

PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000；blockers=today_bars_missing_unverified,prev_day_isST_missing。

## 未核实

影子3只与爆发门余量17未核实（沿用4137，isST为2026-12-08代理）；62爆发日变体为in-sample候选、真实滑点未核实、无真OOS，paper-only；今日（2026-12-15）行情未到未核实。解除条件：isST 回填 2026-12-09 起 PIT 状态、引擎延伸至信号日后，次一信号日起恢复正式判定，已 fail-closed 日不回填。

## 可复跑命令

`cd ~/workspace/goals/goal-4/hidden_files/helper-4172-1215 && python3 run.py > output.txt`

formal_pass=0
