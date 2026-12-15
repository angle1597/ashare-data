# 4578 62纸面滑点/可执行性台账更新（续4568）

机制一句：62纸面候选须先过4576五门（isST PIT完整、带isST增量表、引擎延至信号日、影子对齐）才产生正式入账腿，逐腿按4028十三字段记ref/fill/evidence实测一侧滑点，满30腿且买卖各≥10才判kill（中位单边>0.15%降级）；无新腿则HOLD不造滑点数，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 已入账腿0/30（买0/10、卖0/10），滑点实测样本0，影子3只（未核实），正式候选0；trial_count=1 | 台账核查至2026-12-15T22:30:43+0800；4576面板至2026-12-15、npz止2026-12-08 | 主板、含退市、剔真实ST点时fail-closed（4576：isST缺2026-12-09至12-15共5日15957行，五门1/5）；退市口径本轮未核实 | 未入场未离场，booked_entries=0、booked_exits=0、orders=0（T+1/涨跌停无成交未触发，未核实） | 0.25%/0.5%/1%均未成交、未核实 | nav=1.000000；中位/p10/p90未核实（0成交） | 未核实（0成交） | 未核实（记账类） | 未核实 | 未核实（无成交不可算） | 影子3只未核实，差值t未核实 | 未核实（无真OOS，paper-only） | 无新腿、滑点样本0、kill不可判（NOT_JUDGEABLE），继续HOLD 0行不造数，纸面0/30，formal_pass=0 | `cd ~/workspace/4578_task && python3 run.py > output.txt`（已实跑exit=0；只读本地台账/影子文件） |

## 口径与时点（防前视）

- kill判据沿用4028 S1-S3：≥30有效腿且买≥10且卖≥10才判；单边滑点中位>0.0015（0.15%）降级；未测写未核实、不填数、不计有效腿。买滑点=fill/ref-1、卖=1-fill/ref（不利为正）。
- 新鲜核查：扫描~/workspace深度≤3（排除agents/self_improvement/proactivity/.git）ledger/paper/shadow/slippage文件48个，逐个打印路径/行数/bytes/mtime；4576 output之后更新者0个；近期45xx任务纸面标记含4561、4566、4568、4571、4576且均为booked_entries=0、paper=0/30，无新腿证据。
- 62台账本体：本地无独立62逐腿台账文件（未核实之外不造）；权威状态取4576 output（53行，mtime_utc=2026-12-15T14:30:29Z）与4028 output（36行，REAL legs=0/30）。ashare-data/research/paper_tracking.md仅6行、v3.0冷门池旧表、2026-12-09空仓行，非62台账、无62腿。helper2376/helper-06滑点表为回测滑点扫描、helper763为W4 paper_log，均非62纸面逐腿实测，不计入滑点样本。
- 本项记账类非策略过线判定，不涉及奇偶分半；不扫阈值、不改冻结规则、不下单不动真钱。数字复制自output.txt。

## 漏斗

影子候选3（未核实，elig=2836未核实）→ 4576五门1/5 fail-closed → 正式候选0 → 已入账腿0/30（买0/10、卖0/10）→ 滑点实测样本0、中位未核实 → kill NOT_JUDGEABLE → HOLD → orders=0。

## 结果表（数字复制自output.txt）

| 项 | 实测 | 判定 |
|---|---|---|
| 已入账腿 | booked_entries=0，booked_exits=0，legs_total=0/30，buy=0/10，sell=0/10，paper=0/30 | 无新腿 |
| 影子候选 | shadow_cand=3_UNVERIFIED，4576五门1/5，isST缺5日15957行，npz止2026-12-08，formal_candidates=0 | HOLD_fail_closed |
| 滑点样本 | measured_samples=0，median_one_side=未核实，kill_line=0.15% | 不造数 |
| kill规则 | 满30腿且买卖各≥10才判，中位单边>0.15%降级；applicable_now=False，downgrade=False | NOT_JUDGEABLE |
| 新鲜度 | 扫描48文件，files_newer_than_4576_output=0，recent45xx标记均为0腿 | 无新腿证据 |
| 台账 | status=HOLD，nav=1.000000，cash_slots=8/8，orders=0，real_money=0，no_backfill=1 | HOLD |

## 未核实

- 影子3只身份/elig=2836/正式候选数未核实；62爆发日变体in-sample、无真OOS、paper-only，真实滑点未核实。
- 成本三档/周t/两段/对照差值t/T+1涨跌停成交限制均因0成交未核实。
- 解除/判kill条件：五门全过后次一信号日起逐腿入账（4028十三字段、ref/fill/evidence齐全才计有效腿），累计满30腿且买卖各≥10后以中位单边滑点判>0.15%降级；已fail-closed日不回填。

formal_pass=0
