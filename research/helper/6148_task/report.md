# HELPER 6148 62/632账本12-18 HOLD行落账执行判定

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 见 output.txt 原样输出；本项为实查/分母/构成，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 12-18行未到期62末行12-16缺口不回填632模板纸面HOLD 0/30，formal_pass=0 |

可复跑：`python3 ~/workspace/6148_task/run.py`（exit=0），输出存同目录 output.txt。

```text
62 file /home/hatch/workspace/5611_task/paper_ledger.csv exists True sha256 119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c
62 data_rows 7 dates ['2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15', '2026-12-16'] counted_legs 0 paper=0/30 has_2026-12-17_row False has_2026-12-18_row False
62 last_row {'日期': '2026-12-16', '信号日': '', '代码': '', '名称': '', '入场价': '', '是否涨停买不进': '未核实', '状态': 'HOLD_isST_amount缺口', '计入纸面计数': '0', '备注': '缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30'}
632 file /home/hatch/workspace/5631_task/paper_ledger_632.csv exists True sha256 eb49544162335609c1787f7cbc6649497b68a4955f41bf7d2c2dcfa8aaf4c97c
632 data_rows 1 dates [''] counted_legs 0 paper=0/30 has_2026-12-17_row False has_2026-12-18_row False
632 last_row {'candidate_id': '632', 'code': '', 'signal_date': '', 'disclosure_time': '', 'entry_date': '', 'entry_price': '', 'exit_rule': 'A持5日:入场日为第1日,第5个交易日收盘卖;跌停/停牌/无价顺延至下一可卖日收盘记顺延天数,上限60交易日超限exit_void未核实', 'exit_date': '', 'exit_price': '', 'exit_defer_days': '', 'buy_slippage_pct': '', 'sell_slippage_pct': '', 'slippage_kill_line_pct': '0.15', 'slippage_warning_line': '中位单边>0.035%或仅买入中位>0.070%只标记警告不kill(5626§4)', 'skip_or_hold_reason': 'HOLD:本项未核实当日新信号与公告披露时点,fail-closed不入纸面仓(5626§6);不回填历史信号', 'status': 'HOLD', 'counted_in_paper': '0', 'gross_return_pct': '', 'net_return_pct_cost0p5': '', 'note': '示例行(5631模板):纸面0/30,不回填历史信号,不计入计数;真实信号须记披露时点,若披露在开盘后记不可执行-时点只入信号台账'}
verdict: at 2026-12-17 21:27, 12-18 HOLD rows not yet due (execution check on 12-18) for either ledger; 62 last row 2026-12-16 with 12-17 gap recorded not backfilled; 632 template only; paper HOLD 0/30 both, no backfill
formal_pass=0
```
formal_pass=0。
