# 2702 新浪快照253只缺席归因：退市203+无记录49+其他1、停牌0，缺席是宇宙结构差非拉取漏数，给每日落盘校验阈值

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | universe_n=3446、snapshot_rows=5222、snapshot_mainboard=3193、present_in_snapshot=3193、absent=253；network_calls=0（离线归因）、试验数=1个归因口径，回测0、参数0 |
| 区间 | 快照日2026-12-14（2697落盘）；证据窗：meta（baostock，outDate至2026-11-13）、9年缓存2018-01-02..2026-12-08共2167日、3年面板2023-12-12..2026-12-14共728日 |
| 宇宙与 ST/退市口径 | absent_prefix={'sh600': 105, 'sh601': 7, 'sh603': 9, 'sh605': 1, 'sz000': 75, 'sz002': 56}；meta_n=3397、meta_status={'1': 3194, '0': 203}；present_meta_status={'1': 3193}、absent_meta_status={'NOT_IN_META': 49, '0': 203, '1': 1}；snapshot_mainboard_not_in_universe=0 |
| 入场与离场时点 | 不适用（数据归因，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；分段对照：退市203只outDate年分布2018:6/2019:11/2020:10/2021:19/2022:35/2023:34/2024:46/2025:24/2026:18，面板有行88只末行年2024:46/2025:24/2026:18 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；一致性对照：meta_status1_total=3194 = present 3193 + C 1；meta_status0_total=203 all_absent=True；A_outDate_vs_panel_last n=88 last_lt_out=50 last_eq_out=38 last_gt_out=0 |
| 滚动样本外 | 未核实（本项未做；阈值仅单日基线） |
| 结论一句 | 253只缺席逐只拆清（output.txt逐只表）：A退市203只（meta status=0、outDate 2018-07-13..2026-11-13、9年缓存全有成交203/203）、B无记录49只（不在meta且2018-2026无有效收盘/成交0/49、3年面板无行0/49，未上市与2018前已退市本地不可分、未核实）、C其他1只（sz002717 *ST岭南，meta仍status=1但面板末行2026-12-08收0.45、末次有量2026-10-12、快照缺席，疑似近期摘牌未核实）、停牌归因0只（零量主板2只sh603213/sz002305仍在快照内，在市停牌不掉出节点表，n=2样本）；快照主板=当前在市集（meta status=1减1只近期移除）、3446宇宙是含退市与无记录码的历史超集，253是结构差不是拉取漏数，每日校验按下方阈值fail-closed，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py`（同目录，离线读2697快照+3446宇宙+meta.csv+3年面板+9年缓存，写output.txt/results.json，network_calls=0）

## 归因口径与漏斗（output.txt原样）

- 漏斗：universe_n=3446 → present_in_snapshot=3193 + absent=253；snapshot_mainboard_not_in_universe=0（快照主板无宇宙外新码）。
- A退市203：meta status=0且有outDate（delisted.json即此子集，见18w-work/03_align_bs.py由meta status=0生成）；ever_volume_pos_9y=203/203；面板with_rows=88、without=115（115只在2023-12-12前已退市，与面板「164只全程无行」对账：115+49=164）；absent_with_panel_rows=89（88退市+sz002717）、absent_without_panel_rows=164。
- B无记录49：不在meta（meta_n=3397，宇宙比meta多49只且全在缺席侧）；ever_valid_close_9y=0/49、ever_volume_pos_9y=0/49、panel_rows=0/49。本地证据只能判「2018-2026无交易记录」，未上市（预留码）与2018年前已退市不可分，未核实，不编造名称/退市日。
- C其他1：sz002717 *ST岭南 ipoDate=2014-02-19 status=1 outDate=''；panel n=724、last=2026-12-08、last_close=0.45、last_isST=1、last_volume为空（冻结/停牌段）；cache9y volume_pos_n=2120、last_volume_pos_day=2026-10-12。meta最新outDate仅到2026-11-13，疑似meta拉取后摘牌、meta未刷新，未核实；不归停牌（停牌在市样本仍在快照，见下）。
- 停牌0：snapshot_mainboard_zero_volume_in_snapshot=[('sh603213', '镇洋发展', '14.750'), ('sz002305', '*ST南置', '0.000')]，两只零量行仍在节点表内；缺席253只无一有「在市停牌」证据。n=2小样本，「所有停牌都不掉表」未核实，只作当前证据判定。
- 交叉校验：present 3193只全为meta status=1；退市203只全缺席（all_absent=True）；面板末行从不晚于outDate（last_gt_out=0）。

## 快照覆盖边界

- 快照节点表（sh_a+sz_a）主板段=当前在市股票集；3446宇宙=历史超集（含203退市+49无记录码）。两者差253为结构差，每日落盘不应以「宇宙全覆盖」为合格线，合格线是漏斗对平（计数=拉取=去重）+缺席集合稳定。
- 缺席数只应因新退市缓慢增加；宇宙重建前不应减少。新股上市表现为snapshot_mainboard_not_in_universe>0（本日=0），应排队更新宇宙、不得丢行。
- meta是滞后参照（最新outDate 2026-11-13，sz002717已显示滞后1只）：用meta校验缺席时容忍小量C类，C类变多先疑meta过期、再疑快照漏数。

## 每日落盘校验阈值（建议，单日基线、未核实，待多日校准）

- 硬失败（fail-closed，usable=False）：counts_sum!=fetched、dedup!=fetched、dup>0、stopped_403_429（承2697）；主板行数日环比Δ≤-10（基线3193）。
- 警告并逐只列名：任一present→absent（预期退市，逐只核）；任一absent→present（复牌/代码复用/宇宙错误，逐只核）；snapshot_mainboard_not_in_universe>0（新股，排队更新宇宙）。
- 警告阈值（未核实）：主板行数Δ在-9..-1；缺席数Δ不在[0,+5]（基线253）；零量主板>20只（基线2）；缺席∩meta status=1 >5只（基线1，疑meta过期）。
- 阈值只用2026-12-14单日基线，多日连续落盘后按实际Δ分布校准；校准前宁严勿松、异常只标usable=False不自动补数。

## 边界

- 只做253只缺席归因+覆盖边界+校验阈值；只新增research/helper/2702_topic/（report.md+run.py+output.txt，逐只253行在output.txt内），不改HELPER_TODO.md与已有文件；离线network_calls=0。
- 未核实项：B类49只未上市/2018前退市不可分、sz002717摘牌原因与日期、停牌不掉表的普遍性（n=2）、校验阈值的多日适用性、meta刷新时点。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
