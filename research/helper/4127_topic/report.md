# 4127 62纸面夜间信号复核

| 样本数 | 区间 | 宇宙与ST口径 | 入场与离场 | 成本三列 | 终值中位p10p90 | 回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 纸面0/30,今日正式信号0,影子候选3(未核实) | data-3y至2026-12-14,引擎止2026-12-08(4122口径未核实),复核2026-12-15 10:49:56 CST(phase=intraday,今日盘中行情本地无数据未核实) | 主板elig(PIT isST<0.5,价≥3,nhist≥120,近61日无\|单日收益\|>25%);isST最后非空日2026-12-08,2026-12-09/10/11/14共4日全缺失 | 3079冻结:信号t-1,入场t收盘,持10日T+1,8槽字典序,爆发日候选>20不进槽;今日fail-closed不进槽不下单 | N/A(门状态复核,无交易) | N/A | N/A(净值1.000000) | N/A | N/A | N/A | N/A(门复核,差值t不适用) | 纸面真样本外0/30未启动 | 今日正式信号0 NO_GO fail-closed,影子候选3只未核实爆发门未触发,与4122零变化,formal_pass=0 |

机制：3079冻结规格要求信号日 PIT isST 完整，缺失即 fail-closed，宁可空仓记账也不用代理 ST 状态冒充正式信号；本项按4122口径复核今日2026-12-15信号门（isST/爆发日/候选数/数据最新日），只记账、不改规则、不下单、不动真钱。试验计数=1次门状态复核，无参数搜索、无阈值扫描。注：运行时点10:49:56 CST为盘中（夜间复核项提前执行，如实标注）（phase=intraday），本地 today_rows=0、gap_20261215.csv MISSING_UNVERIFIED，今日盘中行情无可核实数据、标未核实，不造数；信号门判定只依赖 t-1=2026-12-14 数据。

## 门状态实测（数字复制自 output.txt）

| 项 | 实测 | 判定 |
|---|---|---|
| 复核时点 | RUN_AT_CST 2026-12-15 10:49:56,phase=intraday,today_rows=0,gap_20261215.csv MISSING_UNVERIFIED | 盘中,但今日行情本地未到,未核实 |
| data-3y 最新日 | max_date=2026-12-14,rows=2316429,days=728,syms=3282,mtime_cst=2026-12-14 17:31:54 | 行情到12-14,无新增日 |
| data-3y isST 缺失 | 2026-12-09 isST_nonnull=0/3192、12-10 0/3192、12-11 0/3191、12-14 0/3191,last_nonnull_day=2026-12-08,n_missing=4 | 全缺失,blocking |
| isST 完整段末日 | 2026-12-07 isST_nonnull=3193/3193、2026-12-08 3192/3192 | 12-08及之前完整 |
| 影子信号日 2026-12-14（沿用4122,未核实） | shadow_elig1214=2836,shadow_cand1214=3(sh603380、sz001234、sz001368),burst_gt20=False,burst_margin=17,isST=proxy_2026-12-08_UNVERIFIED,engine_end=2026-12-08 | isST代理未核实,不进槽;爆发门未触发 |
| 今日 2026-12-15 正式判定 | prev_day=2026-12-14,prev_isST_nonnull=0/3191,blockers=prev_day_isST_missing,today_bars_missing_unverified,engine_cache_not_extended_to_signal_day,formal_signal=0,formal_entries=0,verdict=NO_GO_FAIL_CLOSED | NO_GO fail-closed |
| 与4122对比 | ref_run=2026-12-15_10:41:43,delta formal=+0,shadow_cand=+0 | 零变化,结论延续 |
| 纸面记账 | PAPER 0/30,nav=1.000000,cash_slots=8/8,orders=0,real_money=0 | 如实记账,不下单,无新腿 |

漏斗（信号门）：候选数影子口径3（未核实）≤爆发门阈值20，burst_gt20=False、余量17，爆发门未触发；拦截原因是 isST 缺失（2026-12-09起4日全缺失）＋引擎 cache 止2026-12-08 未延伸至信号日＋今日行情未到，而非爆发日。

解除条件（未核实前不启用）：isST 数据源恢复并回填 2026-12-09 起 PIT 状态、引擎 cache 延伸至信号日、影子口径与 3079 对齐复核；补齐后自次一信号日起恢复正式判定，已 fail-closed 日不回填。真实滑点未核实（纸面 0/30，须≥30 有效腿后判）；财报不亏未核实（冻结引擎无字段）。

结论一句：今日正式信号0、NO_GO fail-closed（isST 2026-12-09后4日全缺失＋引擎止2026-12-08＋数据最新2026-12-14，10:49盘中复核、今日盘中行情未核实），影子候选3只（sh603380、sz001234、sz001368）未核实、爆发门未触发（余量17），与4122零变化，纸面0/30不下单，formal_pass=0。

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1047/4127_task && python3 run.py > output.txt`（仓库内：`python3 research/helper/4127_topic/run.py`，需本地 data-3y，路径见脚本）

formal_pass=0
