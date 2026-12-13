# 1653 纸面首周预演 MOCK（2026-12-13）

**全程 MOCK**：以 2026-12-11 数据 mock 填 1648 的 12-14 执行单四时点字段，演练填表流程。**不判定、不生成真实信号名单作推荐**（candidate_codes/预选主动不生成，逐只价格不列）、不下单、不发邮件。数据源：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（run.py 实读 12-10/12-11 两日）＋1638 已有数字（gate/漏斗计数）。可复跑：`cd ~/workspace/1653_task && python3 run.py > output.txt 2>&1`。

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（MOCK预演，前瞻样本0，新增试次0） | mock日2026-12-11，演练对象12-14执行单（1648） | 未核实（主板3446 v2；12-11行3191，isST/amount/turnover全空白3191/3191，run.py实测） | 不适用（MOCK不入场不离场；时点口径沿1648） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（mock日等权+0.5327%、n=3191仅作基准字段演练，非对照判定） | 未核实（真OOS自12-14纸面起，样本0） | MOCK填表完成：59字段可填20（含近似9）、缺失39，缺口集中在09:25/09:32与收盘成交类 |

## MOCK填表结果（output.txt FIELD/COUNT/SUMMARY行）

| 时点 | 字段总数 | FILLED_MOCK | APPROX_MOCK | MISSING |
|---|---|---|---|---|
| 盘前 | 22 | 9 | 8 | 5 |
| 09:25 | 7 | 0 | 0 | 7 |
| 09:32 | 6 | 0 | 0 | 6 |
| 收盘 | 24 | 2 | 1 | 21 |
| **合计** | **59** | **11** | **9** | **39** |

- 盘前可填（MOCK）：8空槽/每槽0.125、双轨slot_free、prev_close齐全3191/3191（仅聚合计数）、limit_price公式0.97×prev_close（不列逐只值）、data_status=MOCK_PROVISIONAL、missing_reason、notes。近似填（标APPROX_MOCK）：gate above=True、lvl/MA20-1=+2.6414%（1638近似口径，待面板复核）、62漏斗n_elig≈2908/n_mask≈4（isST未知近似，代码不列）、W4暂定候选数20（漏斗3191→56→41→21→20）、strict_flag全1、rp60可算20/20、涨停标记56只（不复权≥9.5%近似）。
- 盘前缺失5：candidate_codes与preselected_limit/preselect_hash（主动不生成，非数据缺失）、shuffle_order（1630冻结json本地缺失）、candidate_frozen（isST/amount空白，只能PROVISIONAL）。
- 09:25全缺7：auction_open/open_ratio/open_class/limit_event_fill/limit_fill_price/print_inband/snapshot_status——mock日无竞价快照源，**不用日线open冒充auction_open**，不假设成交。
- 09:32全缺6：first_min_price/time/source、print_event_fill/fill_price/slippage——首分钟价源未落实（1638），不用日线价冒充，不假设成交。
- 收盘可填3：daily_open齐全3191/3191（聚合计数）、mock日主板等权收益+0.5327%（run.py实算，与1638一致）、n_strict≈20（暂定近似）。其余21缺失：snapshot_dev_pct/anomaly_count（无快照）、n_candidates_frozen与带内/漏入/带上计数（无竞价）、elig入场日复核、封死替补、入场价（原始/前复权均无——不生成标的且3年日线不复权）、计划离场日、三成本槽位资金、组合净值、exit三字段、gross/net三成本/cum因子（MOCK无成交）。

## 缺字段清单（与1648/1638一致，本项未新增证据）

name（无源）、is_st/amount/turnover（12-09~11全空白，run.py复核12-10/11）、官方preclose（prev_close=上一交易日close）、first_min_source（未落实）、竞价快照源状态（未核实）、1630冻结json（本地缺失）、elig[入场日]（入场日才可知）、前复权价（3年日线不复权）。

## 未核实

gate近似口径精确值、竞价快照与首分钟价12-14可用性、isST/amount补齐后漏斗计数变化、限价竞价成交优先级——均沿1638/1648未核实；本项MOCK数字不构成任何收益证据，不触发1644/1631判定线。

## 结论

MOCK预演完成：1648执行单59字段以12-11数据可填20（实填11＋近似9，集中盘前）、缺失39（09:25/09:32全缺、收盘成交类全缺），全程标MOCK、不判定、不生成信号名单，12-14真填前须先补竞价快照/首分钟价/isST/amount四源。
