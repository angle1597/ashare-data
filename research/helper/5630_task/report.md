# 5630 滑点采集落表实证：按 5625 字段建采集模板 CSV 并用历史代理填示例行（示例非实测）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 模板落表项，不新增实测样本。`slippage_template.csv` 字段 37（5625 原文 30＋附加 7），示例行 5（买 4/卖 1，含封板代理 1），全部 `EXAMPLE_NOT_MEASURED`、`count_in_30leg=0`；计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 示例信号/入场日 2026-12-07→2026-12-08（4 行）与 2026-10-30→2026-11-02（封板行 1）；价格源本地日线 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（只读） |
| 宇宙与 ST/退市口径 | 沿 5625：主板、PIT isST、含退市、入场日 ST/停牌/无快照/一档缺失记 invalid 不计分母。示例 5 行 isST_entry 全 0、suspended 全 0（有日线行）；isST/amount 缺口 HOLD 口径未在本项重查，沿既有记录 |
| 入场与离场时点 | 沿 5625 冻结：T 信号、T+1 收盘买（不改）、09:32:00±5s 影子快照测执行滑点、卖腿同构（entry_date=离场日）。示例无 09:32 数据：bench_mid 代理=入场日开盘价、sim_fill=一档 0.01 元占位，均已在 bench_source/sim_fill_source/note 标注非实测 |
| 成本 0.25%/0.5%/1% | n/a（模板项，不跑回测；5625 沿 5017 终值中位 3.5975/2.7307/1.5725 未重跑） |
| 终值中位 p10 p90 | n/a（无收益序列；示例占位滑点中位 0.000554、min 0.000007、max 0.000954，n=4，一档/价构造值，不与 kill 线判读） |
| 最大回撤 | n/a（同上） |
| 两段 2021–23/2024–26 | n/a（示例仅 2026 年 5 行；5625 代理漂移两段沿其报告，未重跑） |
| 逐年 | n/a（同上） |
| 按周等权 t | n/a（无收益序列；5625 漂移周 t 沿其报告） |
| 对照组及差值 t | n/a（无对照组；5625 同日全主板配对差沿其报告） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30，示例不产生 OOS 证据） |
| 结论一句 | 5625 的 30 字段已落成可 append 的采集模板（另加 notional/participation_rate/record_type/count_in_30leg/bench_source/sim_fill_source/valid_status 共 37 列防误计与溯源），5 行历史代理示例把真实日线漂移（drift_vs_sigclose 中位 +0.001383、含封板行 +0.100244）与一档占位执行滑点（中位 0.000554）分开记账且全部标 EXAMPLE_NOT_MEASURED 不计 30 腿，formal_pass=0 |

可复跑命令：`cd research/helper/5630_task && python3 run.py > output.txt`（本地实跑 exit=0、复跑 output 与 CSV 逐字一致；只读 `~/workspace/data-3y/` 日线 gz，写同目录 `slippage_template.csv`；父级推仓库后路径以 research/helper/5630_task/ 为准，数据文件路径在 run.py 内为绝对路径）。

formal_pass=0（模板落表项，不过线、不下单、不动真钱、不改冻结规则、纸面 0/30 不变）。

## 模板字段（37 列，数字/清单原样出自 output.txt）

- **5625 原文 30 列（顺序照抄）**：`leg_id, code, side, signal_date, entry_date, cand_count_prev, burst_skip, sig_close, open_px, open_vol, snap_time, last_px, bid1, ask1, bid1_vol, ask1_vol, cum_vol, cum_amt, bench_mid, sim_fill, slip_exec, drift_vs_sigclose, drift_vs_open, day_close, drift_close_vs_bench, sealed_open, suspended, isST_entry, amount_day, note`。覆盖任务要求的日期（signal_date/entry_date/snap_time）、代码、方向（side）、信号价（sig_close）、次日开盘价（open_px）、09:32 价（snap_time/last_px/bid1/ask1/bench_mid）、实际成交价（sim_fill，实测为 ask1/bid1 模拟成交）、执行滑点（slip_exec）、时点漂移（drift_vs_sigclose/drift_vs_open/drift_close_vs_bench）、是否封板买不进（sealed_open）。
- **附加 7 列（防误计/溯源，5625 正文有据）**：`notional, participation_rate`（5625 仓位口径：单槽名义额与参与率 notional/cum_amt，>5% 单独标记）；`record_type, count_in_30leg`（示例/实测/invalid 区分与判读计数开关，示例恒 EXAMPLE_NOT_MEASURED/0）；`bench_source, sim_fill_source, valid_status`（基准与成交价来源、有效性状态，实测行应填 09:32 中间价/一档价来源，invalid 行写原因）。
- **公式（沿 5625，run.py 自检复算）**：买腿 slip_exec=sim_fill/bench_mid−1，卖腿=1−sim_fill/bench_mid，bench_mid=(bid1+ask1)/2；drift_vs_sigclose=bench_mid/sig_close−1，drift_vs_open=bench_mid/open_px−1，drift_close_vs_bench=day_close/bench_mid−1。执行滑点与时点漂移分开记账：前者是 kill 线判读对象（≥30 腿且买/卖各 ≥10，中位单边 >0.15% 降级），后者只作时点诊断（5625 实证漂移 sd 为 kill 线 7–16 倍）。

## 示例行（5 行，历史代理，全部示例非实测）

| leg_id | code/side | signal→entry | sig_close | open=bench代理 | sim_fill占位 | slip占位 | drift_vs_sigclose | drift_close_vs_bench | sealed |
|---|---|---|---|---|---|---|---|---|---|
| EXAMPLE-01 | 600000 buy | 2026-12-07→12-08 | 10.4200 | 10.4800 | 10.4900 | 0.000954 | +0.005758 | -0.020038 | 0 |
| EXAMPLE-02 | 000001 buy | 2026-12-07→12-08 | 12.1800 | 12.1600 | 12.1700 | 0.000822 | -0.001642 | +0.002467 | 0 |
| EXAMPLE-03 | 002415 sell | 2026-12-07→12-08 | 34.9400 | 34.9800 | 34.9700 | 0.000286 | +0.001145 | +0.003145 | 0 |
| EXAMPLE-04 | 600519 buy | 2026-12-07→12-08 | 1532.8800 | 1535.0000 | 1535.0100 | 0.000007 | +0.001383 | -0.021498 | 0 |
| EXAMPLE-05 | 600261 buy | 2026-10-30→11-02 | 4.0900 | 4.5000 | NA（留空） | NA（留空） | +0.100244 | 0.000000 | 1 |

- 来源：sig_close/open_px/day_close/amount_day/isST_entry 全部实读本地日线（signal_date 取该股上一交易行，5 行 prev_close 与 sig_close 一致）；示例选股为演示用途（普通买/卖/高价/封板各一类），不是 62 候选、不是选股信号。
- 占位口径：bench_mid 代理=入场开盘价（非 09:32 中间价），故 drift_vs_open 恒 0.000000 是代理构造产物、非实测；drift_vs_sigclose 即 5625 的 gap、drift_close_vs_bench 即 intra，为真实日线漂移。sim_fill 占位=bench±一档 0.01 元，slip_exec 占位=0.01/bench（高价股 600519 仅 0.000007、低价股 600000 为 0.000954，演示一档滑点随价格倒数变化），不是实测一档价差，不与 0.15% kill 线判读。
- 封板行：600261 入场日 O=H=L=C=4.5000、开盘涨幅 +10.02%（日线代理判定 sealed_open=1），sim_fill/slip_exec 留空、单独统计买不进率（沿 5625）；当日 amount_day=84230184.00 有成交，排队能否买进未核实。
- 留空字段（日线无数据，missing 不补不前填，沿 5625 fail-closed）：snap_time、last_px、bid1、ask1、bid1_vol、ask1_vol、cum_vol、cum_amt、open_vol、cand_count_prev、burst_skip、notional、participation_rate。实测启动后这些列由 09:25 竞价/09:32 快照/15:05 回填填入；取不到标 missing/invalid，不以收盘价冒充 09:32 价。
- 防误计：5 行 record_type=EXAMPLE_NOT_MEASURED、count_in_30leg=0、note 含「EXAMPLE_NOT_MEASURED 示例非实测」，run.py 断言校验；判读时只数 count_in_30leg=1 的实测行。正式采集文件建议以本模板表头起新文件 append，示例行不带入（或保留但靠 record_type 过滤）。

## 未核实清单

- 09:32 真实一档价差/深度/可成交量未核实（本地无分钟/盘口数据，本项未联网抓取）；一档占位滑点与真实 slip_exec 的差距未核实。
- 封板行排队买进可能性未核实（日线代理判定，当日有成交量）；竞价量（open_vol）可得性未核实（沿 5625）。
- 示例代码的 62 候选资格未核实（演示选股，非信号复算）；cand_count_prev/burst_skip/notional 待实测按冻结规则填。
- isST/amount 缺口 HOLD 是否已解未在本项重查（沿既有记录纸面 0/30）；数据门未解期间影子采集标 pre_hold、不自动计入判读（沿 5625）。
- 本项未推仓库、未改 HELPER_TODO、未改冻结；只建模板不下单、不动真钱。
