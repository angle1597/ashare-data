# 459 记录器v2字段修正（按454冲突清单修449模板）

## P2 固定表（历史背景沿用454/449/442，其源438；本项无新回测，合成样本仅自测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周；纸面主判读EXACT满50笔成交（单仓计数，见下） |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08；纸面自预注册日后首个交易日起，两臂起点净值均=1.0000 |
| 宇宙与ST/退市口径 | 主板3446口径；PIT非ST（t-1判定）；前收≥3元；退市股保留面板，退出无价/跌停顺延 |
| 入场与离场时点 | t-1精确涨停（EXACT）/R≥9.5%（A95，含历史W4标注行）、t-2无同定义涨停、rp60≤0.5；t开盘∈[0.96,0.97]×前收买入；en+1收盘卖（T+1可执行），无价/跌停R≤-9.5%顺延；1万、100股整手、顺序free=exit+1 |
| 成本0.25%/0.5%/1%终值中位（历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423） |
| 最大回撤（中位，0.25%/0.5%/1%） | -0.2839/-0.3045/-0.3821 |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013 |
| 逐年 | 未核实（438/442未报逐年） |
| 按周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周） |
| 对照组（主板等权+同期随机）及差值t | 主板等权终值1.338、MDD -0.3055；同期随机对照终值/差值t未核实，纸面期同期记录 |
| 滚动样本外 | 无真滚动样本外；满50笔判读才是EXACT样本外判据 |
| 判别标准（满50笔，442为准） | 维持：净均值（0.5%）≥+0.40%且周t≥1.00→扩至100笔复判；退役：净均值≤0.00%或周t≤0.00；其余延长至100笔，100笔仍未达维持线则退役；不沿用A95终值3.6591 |
| 结论一句 | v2定版：逐笔核心28字段（449自称29作废）+11扩展=39、周账13、判别20，状态映射/W4=A95/事件与单仓计数分离均经合成自测，判别仍对齐442。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0717/459_ledger_v2 && python3 run.py > output.txt 2>&1`

表内历史数字沿用454 report（源449/442/438，本地原文已核）；v2字段数与自测数字由 run.py 输出原样复制，见同目录 output.txt。449/442原文：`helper-20261212-0657/449_exact_ledger/`、`helper-0647/442_exact_prereg/`；454冲突清单：`helper-20261212-0707/454_ledger_align/report.md`。

## v2修正（逐项对454）

- **C01字段数**：449逐笔核心实测28（自称29作废），核心列序不变；扩展11列追加其后并升版`schema_version=v2`，逐笔共39。周账核心10+扩展3=13，判别核心16+扩展4=20。`run.py`生成三模板后回读表头实测计数，output.txt：`trades_core=28 trades_ext=11 trades_v2=39 weekly_v2=13 judge_v2=20`。
- **扩展列（G01/C03/C08/C10/C11）**：`lu_date,name,planned_exit_date,in_band,raw_status,raw_source,legacy_strategy,signal_close,ledger_layer,count_for_judge,schema_version`。合并键一律`entry_date`，`lu_date`另存；冷门`signal_close`禁混入`prev_close`；`in_band`与`selected`禁互相推导；顺延天数=实际-计划交易日差（`planned_exit_date`保留）。名称永不作键。
- **C06状态枚举**：v2统一`candidate/selected/open/closed/skipped_busy/not_selected`；418/437映射`closed→closed、pending_exit→open、pending_entry→candidate、not_in_band→candidate（in_band=0，进漏斗表）、unfilled→candidate+skip_reason`，原状态保留`raw_status`。自测5个旧状态全映射通过。
- **C02 W4=A95标注**：新增`legacy_strategy`列；`legacy_strategy=W4`强制`arm=A95、lu_def=A95_R>=9.5%、ledger_layer=event、count_for_judge=0`，W4标EXACT直接报错拒绝；`COLD62`行`arm`空、永不进442判别。自测`w4_exact_rejected=1 cold62_excluded=1`。
- **C04事件层与单仓计数分离**：新增`ledger_layer∈{event,single}`与`count_for_judge`；仅`single+EXACT+selected=1+closed`计1，其余（事件层全行、A95单仓、not_selected/skipped_busy/open）计0，校验器逐行核对`count_for_judge`与推导值一致、事件层计1即报错。周账加`n_event_cum/n_single_closed_cum`分开累计，判别表加`n_exact_event_cum/n_a95_event_cum/count_basis=single_selected_closed_only`。合成自测：事件13行+单仓6行，`judge_n=3`（仅3笔EXACT selected closed），事件层不虚增满50计数。
- **C07候选豁免**：`candidate`漏斗行豁免开盘带/整手校验（418的not_in_band预候选可入账），`selected/open/closed`单仓行仍严查开盘带[0.96,0.97]/rp60≤0.5/前收≥3/t-1非ST/100股整手/notional≤1万。自测候选0错、改selected即报`open_ratio_band,lot100`。
- **R01/R02/R03**：`code`canonical带sh/sz前缀，`signal_id=entry_date_带前缀code`（自测`2026-12-02_sz001318`）；数值/日期空=NULL+status说明（未核实只留备注）；净收益由entry/exit价全精度重算校验，禁对4位小数再平均。

## 判别对齐442（自测，output.txt原样）

- `TEST judge_442 PASS branches=12/12 maintain=net>=+0.40%&t>=1.00 retire=net<=0|t<=0 boundary_inclusive=1`：含满50维持/延长、净或t任一≤0退役、满100维持/退役、未满RECORD_ONLY、缺失INSUFFICIENT_DATA_NO_READ，边界含等号（+0.40%/1.00维持，0退役）。
- 合成满50端到端：`SYNTH50 n=50 net_mean_05=+0.5000% weekly_t=2.2151 verdict=MAINTAIN_TO_100 synthetic_only=1`。合成数字仅验函数，禁当市场结果引用。
- `ALL_TESTS PASS synthetic_only=1 paper_only=1 no_orders=1 no_repo_push=1`。

## 交付文件

- `trades_v2_template.csv`（39字段）、`weekly_v2_template.csv`（13字段）、`judge_snapshot_v2_template.csv`（20字段）：run.py生成，表头即定版。
- `run.py`：模板生成+映射/校验/判别函数+合成自测；`output.txt`：自测输出。

## 未核实与边界

1. 抽选种子尚未登记（442/449），登记前不起跑；本项未登记、未起跑、未推仓库、未改HELPER_TODO。
2. 449核心28与自称29的差额字段原文未指明，未核实；v2不擅自补进核心，新增一律走扩展列+升版。
3. 竞价开盘带内真实成交价/滑点、EXACT官方涨停价、逐年、同期随机对照终值/差值t未核实（沿用454）。
4. 418/437历史行判别资格仍为0（454结论），v2只给其映射与标注，不回填种子/抽选、不带入净值。

试验计数：本项0新回测、0参数搜索；字段修正4类（字段数/状态/W4标注/计数分离）+合成自测6组（判别12分支）。纸面研究，不构成投资建议。
