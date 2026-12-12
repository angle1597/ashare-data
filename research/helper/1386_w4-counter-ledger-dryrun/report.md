# 1386 W4合并计数器接入台账干跑（1381计数器+1371三表串联，correction/终局注记落表校验；纸面only）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 合成干跑11校验：场景A首日落带3（含f=0一笔）+带外1+离场未决1→计数4；场景B合成50笔→correction回退49→补笔50→终局；真实纸面仍0笔、正式计数0/50（未拉行情，未核实新信号） |
| 区间 | 不适用（干跑项）；合成入场日自2026-12-14起构造，真实区间未开始，未核实 |
| 宇宙与 ST/退市口径 | 不适用（干跑项）；correction以isST更正为合成例，宇宙/PIT isST沿冻结口径不改 |
| 入场与离场时点 | 不适用（干跑项）；沿1381：entry_date≥2026-12-14、pass_open_band=1、离场已决才计数、PENDING仅correction窗口、终局只注记 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（干跑项） |
| 终值中位 p10 p90（0.5%） | 不适用（干跑项） |
| 最大回撤中位（0.5%） | 不适用（干跑项） |
| 两段 2021–23/2024–26（0.5%） | 不适用（干跑项） |
| 逐年 2021–2026（0.5%） | 不适用（干跑项） |
| 按周 t 中位（0.5%） | 不适用（干跑项） |
| 对照组及差值 t | 不适用（干跑项）；对照为三方对账：trades计数位之和＝计数器count＝daily累计字段 |
| 滚动样本外 | 不适用（干跑项） |
| 结论一句 | 1381合并计数器与1371三表已真实串联干跑11/11 PASS（correction回退与终局注记均落表对账一致），真实计数仍0/50，无过线候选。 |

可复跑命令：`cd research/helper/1386_w4-counter-ledger-dryrun && python3 run.py > output.txt 2>&1`（纯合成，不联网、不读行情，exit=0；路径解析兼容research/helper同级布局与本地hidden_files布局）

交付文件：`report.md`、`run.py`、`output.txt`，推送至 `research/helper/1386_w4-counter-ledger-dryrun/`；未改HELPER_TODO与research/已有文件。

## 1. 串联方式（与1377的区别）

1377断点B5为「台账W4计数与计数器入账无代码直连、靠人工join」，B6计数器时序未定；1381已定当刻判定，本项补直连：

- 计数器：`import` 1381 `run.py` 的 `W4Counter/Event` 原类（指纹含 `judge-immediate-1375`），不重写计数/判定逻辑，0新参数。
- 台账：读1371 `daily/trades/signals.csv` 三表CSV为底表（45/37/30字段、基日2026-12-11净值1.0、seed=0、eps候选sz001234预填行原样保留），W4行按原表头落行，未知字段断言拦截。
- 落行映射：每候选一行signals（pass_open_band/open_ratio/selected/reject_reason）；落带事件一行trades（line=w4、fill_fraction_f、gross/net_ret_primary、cost_rate_primary=0.005、discrimination_layer=event，event_id存source_snapshot供回查）；带外不建trade行；daily同日更新（含首日预填行原地更新不重复建行）、新日追加行，`w4_candidates_today/w4_band_events_today/w4_cum_events_since_20261214` 随批更新。
- 计数位 `counts_toward_discrimination` 以计数器active集为准同步；每步三方对账：trades计数位之和＝计数器count＝daily累计字段，不一致即FAIL。

## 2. 干跑校验（output.txt原样，11/11 PASS）

| 组 | 校验点 |
|---|---|
| 装载 | 三表45/37/30、各1预填行、净值1.0/seed=0/eps行完整；计数器0/50 COUNTING_50 |
| 场景A首日 | 落带3（含f=0照计）+带外1（只落signals、无trade行）→计数3三方一致；离场未决计数0、resolve后计数4落表 |
| 场景B满50 | 10周×5合成net=0→PENDING_JUDGE，trades w4行50、signals51、daily50行，三方=50 |
| correction回退落表 | PENDING窗口剔1笔→effective_rollback、49/COUNTING_50；该trade行计数位落0、notes记correction、daily.correction_of指向该event_id、累计49 |
| 补笔+终局 | 补1笔回50 PENDING；finalize→RETIRED（n=50、net_mean=0.0合成值），daily.notes记judge@50=RETIRED |
| 终局注记落表 | 终局后correction→note_only_no_reversal，计数50/快照不变，被注记trade行计数位保持1且notes记terminal_note_only，daily同步注记；终局后新批次拒绝且不新增trade行 |
| 完整性 | eps预填行全程未动；trade_id/signal_id各52个无重复；终表daily51/trades52/signals52行 |

合成序列为构造值，只证明计数器↔台账串联与correction/终局注记落表按1381/1371走，不证明W4边际存在与否。

## 3. 未核实与边界

真实首批事件与竞价落带执行、isST更正实际到达时序、真实记账时daily净值/W4袖套收益字段的收盘更新、12-14 09:25前生效确认——均未核实。本项台账为内存干跑表，未写回1371三表CSV、未生成新的台账文件。纸面only，不下单、不动真钱；只新增`research/helper/1386_w4-counter-ledger-dryrun/`三文件。无过线候选，不打扰用户。
