# research/helper/paper/ 纸面跟踪日志说明(第340项)

纸面 only,不下单、不动真钱。本目录是 62 策略(D+门 lag1 冻结口径)纸面跟踪的落点:
286 脚本的每日 `paper62_<信号日>_0932.log` 写到这里;287 的候选/每日 CSV 是行级权威记录;
本 README 定义**每日一页日志**的字段、填写时序与状态机,是人读入口,不替代 287 CSV。

## 与 286/287 的分工(增量说明)

| 项 | 交付 | 本 README 的增量 |
|---|---|---|
| 286 | 选股脚本+09:32 文本日志(候选+暂定门),无台账定义 | 定义日志页字段与门暂定→确认两段状态 |
| 287 | CSV 模板(候选52字段+每日21字段)+校验器 | 压缩为每日一页 31 字段(下表),逐字段映射回 287 列名;新增异常栏与槽位权重口径 |

## 每日字段定义(31 字段,六组)

| 组 | 字段 | 类型/枚举 | 填写时点 | 来源/映射 |
|---|---|---|---|---|
| A日头 | `log_date` | YYYY-MM-DD(信号日T) | T收盘后 | 287 signal_date |
| A日头 | `data_asof` | YYYY-MM-DD | T收盘后 | 286 PANEL data_asof; 287 data_asof |
| A日头 | `strategy_version` | 文本(如62 D+门lag1冻结版) | T收盘后 | 口径变更须新开版本,旧行不改 |
| A日头 | `run_time` | HH:MM(目标09:32记录/收盘后回填) | 填写时 | 286 run_time_target |
| A日头 | `paper_only` | 是(固定) | T收盘后 | 纸面only,不下单 |
| B门与漏斗 | `gate_provisional` | 开/关/未核实(T收盘暂定) | T收盘后 | 286 GATE provisional_signal_close |
| B门与漏斗 | `gate_provisional_margin_pct` | %(等权净值/MA20-1) | T收盘后 | 286 +0.8871%示例 |
| B门与漏斗 | `gate_entry_confirmed` | 开/关/未核实(T+1收盘确认) | T+1收盘后 | 287 gate_entry; 与暂定不一致须记翻转 |
| B门与漏斗 | `funnel_counts` | 文本链(主板→…→候选) | T收盘后 | 286 FUNNEL; 287 daily漏斗列 |
| B门与漏斗 | `candidates_n` | 整数(过滤前) | T收盘后 | 287 candidates_n |
| B门与漏斗 | `after_fin_filter_n` | 整数(epsTTM>=0后) | T收盘后 | 287 after_fin_filter_n |
| B门与漏斗 | `selected_n` | 整数(<=空槽数) | T收盘后 | 287 selected_n; 超槽记seed |
| B门与漏斗 | `zero_candidate_yn` | 是/否(零候选日也填本页) | T收盘后 | 287 zero_candidate_yn |
| C候选行 | `code_name` | 代码+名称 | T收盘后 | 287 code/name |
| C候选行 | `signal_close` | 元 | T收盘后 | 287 signal_close; <3不合格 |
| C候选行 | `features_pct` | r20/amt20/off60及分位 | T收盘后 | 286 CAND; 287 ret20/amt20/dd60列 |
| C候选行 | `eps_ttm_disclose` | epsTTM+披露日 | T收盘后 | 287 eps_ttm/fin_disclose_date |
| C候选行 | `eligible_selected` | 合格是/否+选中是/否+槽号 | T收盘后 | 287 eligible_yn/selected_yn/slot_no |
| C候选行 | `exclude_reason` | 枚举/空(财报亏损/ST/价<3/未选中…) | T收盘后 | 287 exclude_reason; 被过滤不补位 |
| D入场 | `entry_date_planned_actual` | 计划T+1 / 实际(顺延填实际) | T+1收盘后 | 287 entry_date_planned/actual_entry_date |
| D入场 | `entry_close_price` | 元(T+1收盘纸面买价) | T+1收盘后 | 287 entry_close/actual_entry_price |
| D入场 | `buyable_yn_reason` | 是/否+原因(封涨停/停牌/ST/门关/无成交/价<3) | T+1收盘后 | 287 buyable_yn/unbuyable_reason |
| D入场 | `slot_weight` | 1/8每槽(等权);现金槽单列 | T+1收盘后 | 287 slot_no; 本项定权重口径 |
| E退出 | `exit_date_planned` | 入场+10交易日 | T+1收盘后 | 287 exit_date_planned |
| E退出 | `exit_actual_price` | 实际卖出日+收盘价(封跌停/停牌顺延) | 卖出日收盘后 | 287 actual_exit_date/price |
| E退出 | `gross_ret` | actual_exit/actual_entry-1 | 卖出日收盘后 | 287 gross_ret |
| E退出 | `net_ret_cost005` | (1+gross)*(1-0.005)-1 | 卖出日收盘后 | 287 net_ret_cost005; 固定扣0.5% |
| E退出 | `benchmark_excess` | 主板等权同窗收益/超额 | 卖出日收盘后 | 287 benchmark_ret_same_window/excess_ret |
| F签核 | `anomalies` | 文本(门翻转/顺延/数据缺口/未核实项) | 当日 | 本项新增:异常集中一栏,不散落notes |
| F签核 | `data_source` | 文本(脚本日志/CSV/报告路径) | 当日 | 287 data_source |
| F签核 | `backfill_verified` | 回填日+已核对是/否 | 回填时 | 287 backfill_date/verified_yn |

## 填写时序(防事后改口)

1. **T 收盘后**:填 A/B/C 组。门只填暂定(`gate_provisional`),不得预填确认门与未来价格;被过滤/未选中者保留行、不补位;零候选日也填一页。
2. **T+1 收盘后**:回填 `gate_entry_confirmed` 与 D 组。暂定与确认不一致记入 `anomalies`(门翻转);买不进必须写原因枚举;封涨停顺延填实际入场日并注明顺延天数,连续涨停跳过该笔。
3. **卖出日(入场+10 交易日)收盘后**:填 E 组。封跌停/停牌顺延填实际值,计划日不改;净收益固定扣 0.5%:`net=(exit/entry)*(1-0.005)-1`。
4. 每页填 F 组;数字不确定留空并在 `anomalies` 写「未核实」,禁止手算组合终值(另项按 8 槽等权复算)。

## 状态机(每只候选)

`候选 -> 合格/被过滤(终) -> 选中/未选中(终) -> 可买入场/买不进(终,写原因) -> 持仓中 -> 已卖出结算(毛/扣0.5%净/超额)`
任一终态不得回改;纠错新开一行并在 `anomalies` 注明更正关系。

## 试填一日:2026-12-08 信号日(数字引 286/287,未到期留空)

- 日头:log_date=2026-12-08,data_asof=2026-12-08,strategy=62 D+门lag1冻结版,paper_only=是
- 门与漏斗:gate_provisional=开(+0.8871%),gate_entry_confirmed=开(2026-12-09);
  funnel=3446→3191→3182→3182→2904→2822→2822→2822→3;candidates_n=3,after_fin_filter_n=2,selected_n=2,zero_candidate=否
- 候选行:
  - 001234 泰慕士 signal_close=19.96 epsTTM=0.4494 合格=是 选中=是 entry(2026-12-09)=19.72 buyable=是 exit_planned=2026-12-23 net=未到期(未核实)
  - 002999 天禾股份 signal_close=5.24 epsTTM=0.1744 合格=是 选中=是 entry(2026-12-09)=5.11 buyable=是 exit_planned=2026-12-23 net=未到期(未核实)
  - 603900 莱绅通灵 signal_close=5.05 epsTTM=-0.0393 合格=否 选中=否 exclude=财报亏损(不补位)
- 槽位:2/8 槽已填,每槽权重 1/8,已投权重 25%,现金 6 槽 75%
- 异常:无;卖出未到期,结算字段留空=未核实。data_source=286日志+287示例CSV;backfill_verified=是(与286/287交叉核对)
