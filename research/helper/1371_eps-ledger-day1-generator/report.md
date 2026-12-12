# 1371 eps台账首日空表生成器（2026-12-14首日预填；纸面only，不下单、不动真钱）

## P2 固定表（本项为生成器交付，非回测、无新收益数字）

| 项 | 值 |
|---|---|
| 样本数 | 首日空表3张、各1行预填（daily/trades/signals）；真纸面样本0日/0笔已成交，未核实后续 |
| 区间 | 首日2026-12-14（周一）；净值基日2026-12-11=1.0（1353冻结） |
| 宇宙与 ST/退市口径 | 继承1345：主板3446只含退市、PIT isST剔除、信号日价≥3；首日isst_pit_status=unknown，未核实 |
| 入场与离场时点 | 继承1345 eps冷门：候选t-1、门above[t-1]开、t收盘买、持10日收盘卖；首日行仅占位、未成交，门状态未核实留空 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（生成器非回测），未核实；daily三档净值预填基日1.0，trades主档cost_rate_primary=0.005 |
| 终值中位 p10 p90（0.5%） | 不适用，未核实 |
| 最大回撤中位（0.5%） | 不适用，未核实 |
| 两段 2021–23/2024–26（0.5%） | 不适用，未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实 |
| 按周 t 中位（0.5%） | 不适用，未核实 |
| 对照组及差值 t | ew_nav_close预填基日1.0；差值t不适用，未核实 |
| 判别线 | 不适用本项；继承1345/1353冻结（seed=0双流），判别计数自2026-12-14起、当前0 |
| 结论一句 | 按1345模板生成12-14三张首日表（45/37/30字段、冻结值预填、校验PASS），无过线候选。 |

可复跑命令：`cd research/helper/1371_eps-ledger-day1-generator && python3 run.py > output.txt 2>&1`（生成daily.csv/trades.csv/signals.csv并校验，退出码0=PASS；输出原样见同目录output.txt）

交付文件：`report.md`、`run.py`、`output.txt`、`daily.csv`、`trades.csv`、`signals.csv`。

## 1. 字段来源（已核实）

PAT get-file拉取`research/helper/1345_paper-ledger-spec/report.md`及同目录`template_daily.csv`（45字段）、`template_trades.csv`（37字段）、`template_signals.csv`（30字段），表头逐字抄入run.py的SCHEMA，非占位构造；1345校验15条规则PASS（其output.txt）。

## 2. 首日预填（冻结值）

- daily（1行）：date=2026-12-14、is_trading_day=1、data_status=missing（首日收盘数据未到，不以ok冒充）、isst_pit_status=unknown；eps_candidates_tminus1=1（1350预演候选1只）；eps/恐慌袖套权重各0.5、两袖套与combo三档及ew与W4三档净值全预填基日1.0、日收益留空待收盘；槽位占用/进出/W4累计计数全0。
- trades（1行占位）：trade_id=20261214-eps_cold-sz001234-1、line=eps_cold、code=sz001234（1350预演候选）、name留空（1353冻结）、entry_date=2026-12-14、entry_timepoint=close、slot_id=1、cost_rate_primary=0.005、rng_seed=0（1353冻结双流）、selection_rank=1、candidates_that_day=1；entry_price/status/chosen_flag/signal_date未核实留空，未成交不冒充open。
- signals（1行占位）：signal_id=20261214-eps_cold-sz001234、date=2026-12-14、line=eps_cold、code=sz001234、name留空；eps_ttm分数槽位留空待填，pass_*/selected/价格/门状态未核实全留空（不填0冒充，遵1345）。

## 3. 校验（output.txt）

run.py生成后回读三表：字段数45/37/30、表头与1345模板逐字一致、无重复字段、各1数据行；冻结值断言（日期、9个净值=1.0、权重0.5+0.5、seed=0、name空、eps_ttm槽位空、成本0.005）；未核实字段（门/nDN/信号日/价格）断言为空。结果RESULT PASS，fails=0。

## 未核实清单

sz001234的name/eps_ttm值/信号日价/门above状态、12-14当日nDN与isST PIT状态、首日是否真成交（chosen_flag/status待收盘后按1345流程定稿）——均未核实，已留空标注，未编。试次：0新参数、0搜索、0回测。纸面only；未改HELPER_TODO。
