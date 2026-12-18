# 6577 548/632同code同日双信号计数口径冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成信号（非交易样本） | 合成日期 | 不适用（只定口径） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 双线各自计数/冲突留痕/仓位不叠加口径冻结,合成校验7/7,未跑收益 |

可复跑命令: `python3 run.py`（合成校验，输出见 output.txt；不接真实公告源、不跑收益）

## 机制

548（季报 epsTTM 负转正披露×低位冷票）与 632（中标后31–365日内增持计划×低位冷票）均为公告催化线，同一 code 同一日可能双线齐中。若计数口径不事前定死，事后可按哪条收益好挑计数/归因/仓位，污染两线分母与合并统计。故本项只冻结口径，不跑收益、不改两线既有结论，纸面仍 0/30。

## 冻结口径（事前定死，禁事后挑）

- R1 双线各自计数：548/632 各有独立信号账本与分母；同 code 同日两线各计 1 笔信号（信号总数=2），但独立 code-日=1，合并口径不得算成 2 个独立样本。
- R2 同日冲突留痕：同 code 同日双线齐中必生成 1 行冲突留痕（date/code/lines/signal_ids/rule）；留痕缺失则该日合并统计无效。
- R3 单票仓位不叠加：合并资金账本单票上限=1.0 单位，双信号只开 1.0、禁 2.0；合并归因两线各 0.5 事前等分，禁按事后收益分配；各线信号账本仍各记 1 笔，资金账本只记 1 笔仓位。
- R4 不同日不冲突：同 code 不同日两线信号不生成冲突留痕，各按本线计数；前仓未平时后信号只计数不加仓（上限仍 1.0），记 overlap 不记 conflict，新增资金归因=0。
- R5 重复信号去重拒绝：去重键=(line, code, signal_date)；同键第二次到达一律拒绝（不论来源 id 是否相同），保留首条并生成拒绝留痕，计数与仓位不变。
- R6 优先级禁用：不设 548/632 谁优先，到达顺序不影响计数/留痕/仓位；禁事后改口径救活或剔除。

## 合成校验（run.py 真实运行，7/7）

- 同 code 同日双信号：548=1、632=1、信号总数=2、独立 code-日=1。
- 冲突留痕行生成：1 行，含 date/code/lines=548+632/signal_ids/rule。
- 仓位不叠加：position=1.0（上限 1.0），归因 548=0.5、632=0.5。
- 不同日不冲突：conflicts=0、overlaps=1、code-日=2、仓位仍 1.0。
- 重复信号去重拒绝：同键重复 2 条全拒，两线计数仍各 1，冲突仍 1 行，仓位不变。
- 附加：顺序无关（632 先到结果相同）；不同 code 同日互不影响、各开 1.0（上限为单票非全组合）。

## 边界

只定口径：未接真实公告源、未跑收益、未改 548/632 规则与纸面状态；真实双信号发生时按 R1–R6 记账，口径变更须事前另立项、不得回溯改已记账日。

## output.txt

```
PASS dual_signal_each_line_counts_1 548=1 632=1 signals=2 code_days=1
PASS conflict_trace_row_generated conflicts=1 row={'type': 'same_code_same_day_dual_signal', 'date': '2027-04-15', 'code': '600001', 'lines': '548+632', 'signal_ids': 'syn-548-a,syn-632-a', 'rule': 'R1_each_line_counts_1;R3_position_cap_1.0;attribution_0.5_each'}
PASS position_not_stacked_single_cap position=1.0 cap=1.0 attr548=0.5 attr632=0.5
PASS different_day_no_conflict conflicts=0 overlaps=1 code_days=2 position=1.0
PASS duplicate_signal_dedup_rejected 548=1 632=1 rejected=2 conflicts=1 position=1.0
PASS order_independent_no_priority 548=1 632=1 conflicts=1 position=1.0
PASS different_code_same_day_independent conflicts=0 positions={'600004': 1.0, '600005': 1.0}
synthetic_checks=7/7
returns_run=none scope=counting_rules_only
formal_pass=0
```

formal_pass=0
