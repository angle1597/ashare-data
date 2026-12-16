# 5635 滑点 09:32 实采字段可得性实证：本地/仓库快照源逐字段核查

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 字段可得性核查项，不新增实测样本。目标字段 9（bid1/ask1/snap_time/cum_vol/bid1_vol/ask1_vol/last_px/cum_amt/open_vol），5630 模板 5 行示例该 9 字段全留空（各 5/5 blank，output.txt 实数）；纸面 0/30 不变 |
| 区间 | 本地源存量时点：日线 2023-12-12~2026-12-16（manifest）；2697 快照 2026-12-14 18:14 抓取（ticktime 15:00~15:36 收盘快照）；helper-02 竞价测试 2026-12-11 13:29（test 模式）；名称快照 2026-12-15 多时点。无任何 09:32 时点存量 |
| 宇宙与 ST/退市口径 | 沿 5630/5625：主板、PIT isST、含退市。名称快照（4033/4072/4113 等）仅 date/symbol/name/name_has_ST/fetch_ts/source，无价量字段，对本项 9 字段供数 0 |
| 入场与离场时点 | 沿 5625 冻结：09:32:00±5s 影子快照。本项只核字段可得性，不改时点；关键约束：helper-02 实测新浪全市场 spot 约 77s（5582 行→主板 3191），远超 ±5s 窗口，09:32 实采只能单票/候选集小批抓，不能全市场扫 |
| 成本 0.25%/0.5%/1% | n/a（可得性核查，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 9 字段现存量直接可填 0/9；改采集脚本保留新浪买入/卖出列＋09:32 定时单票抓后条件可得 6/9（bid1/ask1/snap_time/cum_vol/last_px/cum_amt，均未实测）；bid1_vol/ask1_vol/open_vol 本地三源皆无、不可得（替代见下），formal_pass=0 |

可复跑命令：`cd research/helper/5635_task && python3 run.py > output.txt`（本地实跑 exit=0；只读本地表头/脚本，不联网、不抓盘口）。

formal_pass=0（可得性核查项，不过线、不下单、不动真钱、不改冻结规则、纸面 0/30 不变）。

## 核查源（实读表头/脚本，数字出自 output.txt）

- **日线** `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`：表头 13 列 `date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source`。只有全天 volume/amount，无任何盘口/时点字段，9 字段供数 0；gap_*.csv 同为日线 OHLCV。
- **2697 快照** `~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz`：22 列，含 `trade,volume,amount,ticktime,buy,sell,fetch_time_cst`，5222 行 buy/sell 全非空——证明新浪系快照源本身带买一/卖一价（buy/sell）与累计量额、时点戳；但抓取时点 2026-12-14 18:14、ticktime 为收盘后，时点不对，不能填 09:32。
- **helper-02 竞价采集** `~/workspace/helper-02-auction/collect_auction_0930.py`：源为新浪 `stock_zh_a_spot_sina`，脚本注释列明源列含「买入/卖出/最新价/成交量/成交额/时间戳」，但 keep 清单只保留 10 列（date/snapshot_time/code/name/open/preclose/auction_gap_pct/volume_at_snapshot/amount_at_snapshot/last_at_snapshot），**bid1/ask1 被主动丢弃**，且源本身无 bid1_vol/ask1_vol。测试落盘 2026-12-11 13:29、主板 3191 行，非 09:30/09:32 真快照。
- **TDX 竞价** `~/workspace/ashare-data/crawl/auction.py`：设计字段 auc_price/auc_vol_lots/auc_orders/auc_amt_est＋竞价过程 series（time/price/matched_vol/unmatched_vol/unmatched_dir），理论可供 open_vol（09:25 撮合量）；但本地 `.crawl-tmp/run/auction.log` 实跑为 eltdx 7709 TCP ConnectionClosedError（reset by peer），本地无 auc parquet 落盘，仓库 release 快照本项未核实（未联网）。
- **名称快照**（4033/4072/4083/4113/4119/4123/4133/4138_task）：仅名称/ST 标记，9 字段供数 0。

## 逐字段判定

| 字段 | 判定 | 依据/替代方案 |
|---|---|---|
| bid1 | 条件可得（未实测） | 新浪 spot「买入」列/2697 buy 列即买一价；须改 helper-02 类脚本保留该列＋09:32:00±5s 单票抓。存量快照时点全错，不可回填 |
| ask1 | 条件可得（未实测） | 同 bid1（「卖出」/sell 列） |
| snap_time | 可得（须小批抓） | 新浪时间戳/ticktime＋fetch_time_cst 均有先例；全市场扫约 77s 超窗，只抓候选单票时戳才落在 ±5s 内（单票耗时未核实） |
| cum_vol | 条件可得（未实测） | 新浪成交量为快照时累计量（volume_at_snapshot 先例）；09:32 值须当时抓，日线全天 volume 不可替代回填 |
| bid1_vol | 不可得（本地） | 日线/新浪 spot/2697/TDX 竞价四源均无一档挂单量。替代：留空 missing，深度/可成交判断改用 participation_rate=notional/cum_amt 代理（5630 已有列）；其他源（东财五档等）未核实、东财 push2 沙箱限流有先例 |
| ask1_vol | 不可得（本地） | 同 bid1_vol |
| last_px | 条件可得（未实测） | 新浪最新价/trade 列（last_at_snapshot 先例）；须 09:32 当时抓 |
| cum_amt | 条件可得（未实测） | 新浪成交额/amount 累计量；须 09:32 当时抓 |
| open_vol | 不可得（本地存量） | 日线无竞价量；TDX auc_vol_lots 设计可取但本地 TCP reset 无落盘、仓库快照未核实。替代：09:30 volume_at_snapshot 近似（helper-02 注明含数秒连续竞价量，非纯竞价量，须标注近似）或留空 missing |

## 落地建议（不改冻结，仅供父级排期）

1. 09:32 实采脚本以单票/候选集为单位（非全市场），保留买入/卖出/最新价/成交量/成交额/时间戳六列，即可填 6/9；bid1_vol/ask1_vol/open_vol 按 5625 fail-closed 留空标 missing，不补不前填，判读不依赖这两列（kill 线只用 slip_exec 中位）。
2. 首次实采须先小闭环验证：单票请求耗时、时间戳精度、09:32 买一/卖一是否非空（停牌/封板时可能为 0 或缺失），验证前 6 字段只算「条件可得」不算已通。

## 未核实清单

- 09:32 单票抓取耗时与时间戳精度未核实（本项未联网抓盘口）；bid1/ask1 在 09:32 的非空率、封板/停牌时取值未核实。
- TDX auction 仓库 release 快照是否已有 auc_vol_lots 落盘未核实；东财五档盘口（bid1_vol/ask1_vol 潜在源）沙箱可得性未核实（push2 限流先例在案，未重试）。
- isST/amount 缺口 HOLD 是否已解未在本项重查（沿既有记录纸面 0/30）。
- 本项未推仓库、未改 HELPER_TODO、未联网；只核可得性不下单、不动真钱。
