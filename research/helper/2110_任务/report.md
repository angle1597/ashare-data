# 2110 W4真实滑点预注册执行准备：12-14起竞价快照采集清单与判停线（2026-12-14）

## P2固定表（口径：按1665预注册执行准备、无新回测、只读核查不真抓取不下单；W4单独分层、不并入62主判中位）

| 格 | 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周t | 对照组差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 本项执行准备（W4层） | 纸面样本0笔（12-14起逐腿累积）；1665判定门槛为62主判有效腿≥30且买腿≥10且卖腿≥10，W4自身门槛1665未给、未核实 | 2026-12-14起 | 主板；逐日真实isST剔除沿1665证据口径，采集层helper-02不过滤ST（原始快照全量存）、回测/判定层再剔，退市覆盖未核实 | 逐腿记信号价（前收）/竞价价09:25/首分钟价09:31/收盘价四价；W4入场带[0.96,0.97]沿1648记录 | 不适用（无新回测）/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实（1665对照为62证据带：单边0.1%分半全过、0.2%奇半挂） | 纸面样本即真OOS采集，未核实 | 竞价价两条代码路线在、但实时09:25工作流未装入本地仓库副本、首分钟抽取与W4逐腿记录器缺失，完整W4滑点记录未就绪，只记录不判定、不宣称过线 |

可复跑命令：`cd ~/workspace/2110_task && python3 run.py > output.txt 2>&1`（只读机检：1665预注册token、采集脚本存在/语法/字段token、工作流安装状态、首分钟/记录器缺口、12-11测试json数字；不联网、不抓取）

机检结果（output.txt原样）：`SUMMARY checks=33 pass=33 fail=0`；`READINESS auction_price_routes=code_present(helper02_sina+tdx_postclose) live_0925_workflow_installed=NO first_min_extractor=NO w4_leg_recorder=NO w4_own_kill_line_in_1665=NO`。

## 口径纠正（先写死，防借线）

- 1665主判层是**62单票纸面腿**；原文：「W4腿同字段单独分层记录、不并入主判中位」。1665判死线「中位>0.15%候选降级」是62主判线（位于0.1%过/0.2%不过证据带中点，未回测不插值）。
- **W4没有1665给定的自身判死线与样本门槛（未核实/缺口）**：W4腿只同字段、同公式单独记录汇总，不许借0.15%对W4判死或判过；要给W4定线须新编号新预注册，在看到W4滑点数据前固定。本项只列采集判停线（下节），不新设判定阈值。
- 滑点公式沿1665：买 `slippage_pct = (first_min_price - auction_price) / auction_price * 100`；卖 `slippage_pct = (auction_price - first_min_price) / auction_price * 100`。带符号、不取绝对值判死；隔夜跳空（信号价→竞价价）与日内漂移（首分钟→收盘）只记录、不作判死指标。纸面代理不测自身冲击/排队成交，真实滑点仍未核实。

## 12-14起竞价快照采集清单（逐腿一行，20字段沿1665）

字段表头（1665原样）：`trade_id,leg_id,strategy_id,signal_date,leg_date,side,code,signal_price,auction_price,auction_source,first_min_price,first_min_source,close_price,price_source,dev_auction_signal_pct,dev_close_first_pct,slippage_pct,valid_flag,missing_reason,notes`（strategy_id=W4单独分层）。

| 时点 | 必采项 | 来源/标注要求 | 缺失处置 |
|---|---|---|---|
| 盘前（09:25前） | 候选冻结：code、side、signal_date、leg_date、signal_price=前一交易日收盘价（原始价不复权）、price_source、trade_id/leg_id | 候选与限价/入场带盘前定死不可换（沿1648）；官方preclose与昨收除权日差异未核实，写明实际来源、禁用前复权价冒充 | 候选未冻结则当日W4腿不记为有效观测，notes写明，不事后补选 |
| 09:25集合竞价 | auction_price=09:25撮合价、auction_source（含快照时刻）、竞价量/笔数（有则记：通达信auc_vol_lots/auc_orders；新浪spot为volume_at_snapshot/amount_at_snapshot，含09:30后秒级连续成交、只是近似） | 两条路线字段口径不同（通达信auc_price vs 新浪今开open），逐腿写明实际所用一条；不用日线open冒充无快照的竞价价 | 无成交/无快照：auction_price留空、valid_flag=0、missing_reason=missing_auction，不插补 |
| 09:31首分钟 | first_min_price=09:31首根1分钟bar收盘价（或09:31:00前最后一笔，二选一预先固定、同一样本不混用不标注）、first_min_source（含bar_close/last_trade定义） | **当前无抽取脚本（缺口，见就绪表）**；补脚本前此项必然缺失 | 缺失：valid_flag=0、missing_reason=missing_first_min，该腿不计入中位 |
| 收盘后 | close_price=当日收盘价（原始价）、dev_auction_signal_pct、dev_close_first_pct、slippage_pct（全精度、报告4位小数）、valid_flag、missing_reason（valid填none）、notes | 通达信auction.py收盘后可回补auc_price（16:30工作流），与盘中快照不一致时两值都留痕、notes说明以哪条为auction_price，不静默覆盖 | 价格≤0/来源异常：valid_flag=0、missing_reason=anomaly_price，不静默修正 |
| 每期汇总 | 有效腿数、买/卖腿数、缺失腿数与缺失率、滑点中位/p75/p90/均值、>0.10%占比、>0.20%占比、买腿中位、卖腿中位、绝对值中位（沿1665，全报不挑） | W4层单独汇总，与62主判分开报；中位=标准中位数、p75/p90=线性插值分位数（沿1665不换算法） | 未满门槛只记录不判定（见判停线） |

## 判停线（采集/判定停止条件，逐条注明出处；不新设W4判定阈值）

| 判停线 | 内容 | 出处 |
|---|---|---|
| 限流停采 | 403/429：停采并记录，不绕过、不重试风暴；停采期间腿记missing并注明原因 | 1665 |
| 缺价停判 | auction_price或first_min_price任一缺失：valid_flag=0、不计入中位、不插补、不用日线open/close冒充 | 1665 |
| 封死/停牌 | 纸面未成交腿不是滑点观测：valid_flag=0、missing_reason=sealed_limit/suspended，单独计数，不当0滑点 | 1665 |
| 样本门槛 | 62主判有效腿满30且买≥10、卖≥10才判定；此前10/20腿只记录不判定、不提前降级/通过。W4自身门槛1665未给，未核实——W4在新预注册定线前一律只记录不判定 | 1665（W4缺口为本项核查结论） |
| 缺失率停判 | 判定门槛满足时缺失率>30%：不判定，顺延至有效腿满30且缺失率≤30%，或第180个交易日上限（届时标未判定） | 1665 |
| 时间上限 | 180个交易日仍不满30腿：报实际中位与腿数并标未判定，不降门槛凑判定 | 1665 |
| 62判死线（非W4） | 62主判中位>0.15%候选降级；恰等于0.15%不降级；≤0.10%仅与过线假设档一致、不升级候选。**此线不适用于W4判定** | 1665 |
| 禁止事后 | 禁改判死线/门槛/公式、禁挑笔、禁扫阈值救活、禁提前判定、禁把W4腿并入62主判或按本金重复计数；改任一项=新编号新试验 | 1665 |

## 采集脚本就绪状态（只读核查，2026-12-14 01:37，未真抓取）

| 组件 | 状态 | 证据（数字原样） | 缺口 |
|---|---|---|---|
| helper-02新浪spot采集 `~/workspace/helper-02-auction/collect_auction_0930.py` | 代码在、语法过；字段open（今开）/preclose（昨收）/auction_gap_pct/volume_at_snapshot/amount_at_snapshot/last_at_snapshot | 12-11管道测试（test_mode=True、snapshot_time=13:29:15、非09:25快照）：rows_main_board=3191、rows_before_filter=3194、gap_pct_median=-1.2975、gap_pct_mean=-1.3675、n_gap_gt_5pct=18、n_gap_lt_minus_5pct=41、n_open_eq_limit_up=5、n_open_eq_limit_down=5 | ①工作流副本`auction-0930.yml`（cron `30 1 * * 1-5`=09:30北京）只在helper-02目录，**本地仓库副本`.github/workflows/`下无auction-0930.yml**（机检gap_installed_0930_workflow_absent=PASS），实时09:25/09:30定时采集未装；远程仓库是否已装未核实（本项不拉远程）。②脚本09:30才触发、全市场拉取耗时下snapshot_time逐行不一，open虽为竞价价但volume_at_snapshot混入连续竞价秒级量（脚本自注近似）。③无403/429处理token、无重试/停采记录逻辑。④无换手/未匹配量（脚本自注unverified） |
| 通达信竞价 `~/workspace/ashare-data/crawl/auction.py` + `crawl-auction.yml` | 代码在、语法过；opening_match_history→auc_price/auc_vol_lots/auc_orders，另有竞价过程series（未匹配量，2025-07-22起） | 工作流cron `30 8 * * 1-5`（北京16:30收盘后）、timeout-minutes=120 | 收盘后回补路线，**不是09:25实时决策快照**（W4入场带判断须在09:25~09:30完成，此路线只能事后补记auction_price）；通达信7709在沙箱曾连接重置（既往记录），12-14可达性未核实；publish仅GitHub Actions环境生效 |
| HF历史1分钟 `~/workspace/ashare-data/crawl/hf_backfill.py` | 代码在、语法过；只抽09:30 bar（hm=="09:30"） | 数据集区间2010-01-04~2026-08-06/07（脚本docstring） | 历史回填、止于2026-08，不覆盖12-14；不抽09:31首分钟价 |
| 首分钟价抽取（09:31） | **缺失** | 机检gap_no_first_min_extractor_in_collect_scripts=PASS（helper-02+crawl脚本内first_min_price/09:31 token均无） | 无脚本=每腿missing_first_min、valid_flag=0、滑点算不出；这是完整记录的硬缺口，须在采集前补抽取脚本并预先固定bar_close/last_trade定义 |
| W4逐腿记录器（20字段CSV+滑点计算+valid/missing判定） | **缺失** | 机检gap_no_slippage_leg_recorder_in_collect_scripts=PASS（采集脚本内slippage_pct/valid_flag token均无） | 现有脚本只产全市场快照/竞价表，无把W4候选腿与四价拼成1665字段行的记录器；靠手工拼表易错且无机检 |
| W4自身判死线/样本门槛 | **未核实（1665未给）** | 1665原文W4单独分层、不并入主判 | 判定层缺口：新预注册定线前W4只记录不判定，不借62的0.15%/30腿线 |

## 结论

W4滑点执行准备核查完成：竞价价有新浪spot（helper-02，12-11测试主板3191行、非09:25快照）与通达信收盘后回补（auction.py，16:30工作流）两条代码路线，但**未就绪**——实时09:25工作流未装入本地仓库副本、09:31首分钟抽取脚本缺失、W4逐腿记录器缺失、W4自身判死线/门槛1665未给（未核实）；12-14起按上表逐腿采集、按判停线停采/停判，补齐首分钟与记录器前W4腿只能记missing_first_min、只记录不判定，不宣称过线。
