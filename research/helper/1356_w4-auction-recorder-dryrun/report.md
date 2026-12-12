# 1356 W4竞价落带记录器干跑（1350的20只候选+历史开盘代理；纸面only，不下单、不推仓库、不改TODO）

## P2 固定表（数字原样复制 output.txt；本项为记录器干跑/字段核对，0新参数、0搜索、0回测）

| 项 | 值 |
|---|---|
| 样本数 | 1350 W4候选20只（信号日2026-12-11、计划入场2026-12-14）；代理判定分布 lt096=0、band096_097=1、gt097_le100=11、gt100=8、no_open=0，proxy_fill=1/20=0.0500；真纸面样本仍0日/0笔 |
| 区间 | 信号日2026-12-11（面板末日，signal_idx=1502）；代理开盘比取O[2026-12-11]/Cf[2026-12-10]；入场计划2026-12-14（交易日历未核实）；历史参照1340填充率93/3764=0.0247（伪OOS，不计入） |
| 宇宙与 ST/退市口径 | 主板3446只含退市、PIT isST剔除、价≥3（1350原样）；2026-12-09..11 isST占位False未核实，20只非ST状态带占位风险；退市崩跌段完整性未核实 |
| 入场与离场时点 | W4：前日涨停且涨停前一日无涨停（引擎LU[en-1] & ~LU[en-2]，任务文「前2日无涨停」字面口径未跑、未核实）、rp60≤0.5，次日09:25竞价开盘比落[0.960,0.970]（含端点）才开盘买、次日收盘卖（跌停/停牌顺延）；本项代理非真实竞价、非预测 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（干跑0成交、入场价未发生），未核实；历史参照W4 2026 fresh 0.9956/0.8920/0.7154（1340） |
| 终值中位 p10 p90（0.5%） | 不适用，未核实 |
| 最大回撤中位（0.5%） | 不适用，未核实 |
| 两段 2021–23/2024–26（0.5%） | 不适用，未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实 |
| 按周 t 中位（0.5%） | 不适用（0周），未核实 |
| 对照组及差值 t | 不适用，未核实；历史2026等权因子0.8507（1340） |
| 判别线 | W4自2026-12-14起满50笔判别，当前累计0/50（事件/组合双层，计数层未核实）；代理落带1只不计入 |
| 结论一句 | 记录器干跑可跑通：20只代理判定仅sh603991落带（proxy_ratio=0.9673）且恰为f=0占槽不成交型，边界判定7个合成用例全对，真缺口是竞价专属字段（时刻/量/时间戳）无数据源、rng_seed未冻结、name无源、isST占位，无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0617-1213/1356_w4-auction-recorder-dryrun && python3 run.py > output.txt 2>&1`（读1350 ledger_signals_dryrun.csv+helper942面板ext+1345三模板表头，不联网，实测约1.2秒；同跑重写recorder_template.csv与recorder_dryrun_proxy.csv，输出原样见output.txt）

交付文件：`report.md`、`run.py`、`output.txt`、`recorder_template.csv`（24列×20行，竞价字段留空待09:25填）、`recorder_dryrun_proxy.csv`（同表代理填值，source=DRYRUN_PROXY_hist_open_2026-12-11，严禁写入真台账）。未推送仓库、未改HELPER_TODO。

## 1. 干跑方法（代理口径，明确标注）

- 输入真实读取1350 `ledger_signals_dryrun.csv`（sha256见output.txt INPUT1356行）：21行中W4候选20只，断言其open_price/open_ratio/pass_open_band/selected在1350中20/20全空；逐只断言prev_close与面板Cf[2026-12-11]逐数一致。
- 代理注入：入场日2026-12-14未发生、无真实竞价价，故每只取其最近历史开盘比O[2026-12-11]/Cf[2026-12-10]为模拟竞价比，proxy_open_price=proxy_ratio×prev_close（1350前收）。**这只是练记录器算术与落账流程，不是真实竞价、不是对12-14开盘的预测**，分布不可外推（信号日是涨停日，其开盘比分布与涨停次日开盘比不是同一分布）。
- 判定照1345/引擎原样：ratio=auction_price/prev_close，[0.960,0.970]含端点落带；缺价/零价→reject_reason=no_open_price；带外→open_out_of_band。落带者按1万元名义本金算lots/shares/fill_fraction_f（价>100元f=0）。

## 2. 20只代理判定分布（REC1356/DIST1356行）

- 分布：lt096=0、band096_097=1、gt097_le100=11、gt100=8、no_open=0；proxy_fill=1/20=0.0500（1340历史填充率0.0247仅作量级参照，代理分布不可比、未核实）。
- 唯一落带：sh603991，prev_close=125.0900，proxy_ratio=0.9673，proxy_open=120.9981，lots=0、f=0.0000——正是1350预警的「1万元买不进1整手、f=0占槽不成交」型。记录器必须照引擎记f=0并单独标注（1345§1.2），不得因f=0跳过或改选（实盘应否跳过未核实）。
- 选笔步：代理落带1只→selected=1、无需抽签（SELECT1356行）；若真日≥2只落带，rng_seed未冻结前记录器必须**阻塞报错**而非临场 临场选笔（1345§4：事后定种子即污染选笔）。
- 带宽粒度：band_tick_prices（0.01元tick假设、未核实）从sz002162的4个到sh603991的125个，低价股带内只有4–7个可成交价位；判定必须用原始竞价价算ratio，不得用四舍五入到4位的open_ratio反推（边界可翻转）。

## 3. 边界单元核对（UNIT1356行，合成用例）

0.9599→带外、0.9600→落带、0.9650→落带、0.9700→落带、0.9701→带外、缺价→no_open_price、零价→no_open_price，7/7与预期一致。端点含入与引擎`0.96<=op<=0.97`一致。

## 4. 字段缺口清单（GAP1356行，共12项）

09:25当场可派生（前提是竞价价抓得到）：signals.open_price/open_ratio/pass_open_band、reject_reason、trades.entry_price/entry_ratio/lots/shares/fill_fraction_f、daily.w4_band_events_today/w4_signal_day、trades.selection_rank/candidates_that_day/chosen_flag。

真缺口（无数据源或未冻结，12-14开盘前须处置）：
1. **竞价专属字段全缺**：面板只有日线OHLCV（keys=O/C/H/L/V/days/syms，bs=isST/amt/days/syms），无auction_time/auction_volume/买卖盘/未匹配量/fetched_at；source_snapshot命名未冻结（1345§7）。记录器模板已预留auction_time/auction_volume/fetched_at/source/data_status列，真日无源只能留空+标注，不得用日线open冒充竞价打印时刻。
2. **rng_seed未冻结**：≥2只落带时selected阻塞（见§2）。
3. **name无源**（1350：0/21，面板与data-3y均无名称列）。
4. **isST占位**：2026-12-09..11占位False，pass_pit_nonst=1带占位风险，未核实。
5. **入场日停牌标志缺失**：无open价时只能记no_open_price，分不清停牌与抓取失败；封死涨停/跌停状态09:25亦无字段。
6. **exit_due_date需交易日历**（入场次一交易日），未核实。
7. **daily.w4_position_code_eod空值歧义**（待填vs无仓，1350已标），需1345补枚举，本项不改规格。
8. **抓取失败处置**：403/429停手记录规则已有，但09:25竞价价来源、失败处置人未冻结；无新数据时记录器只能整行留空+data_status标注，不得前填。

## 未核实清单

真实竞价价与窄带可成交性/排队、代理分布外推、0.01元tick假设、交易日历、2026-12-09..11真实isST、name来源、rng_seed、竞价数据源与快照命名、停牌标志、f=0应否跳过、W4计数层——均未核实，已逐项标注，未编。试次：0新参数、0搜索、0回测，仅冻结规则记录器干跑。纸面only；未推送仓库、未改HELPER_TODO。
