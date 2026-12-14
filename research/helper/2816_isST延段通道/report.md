# 2816 isST延段补数通道复核（2026-12-14 晚，只写本地、只核通道不伪造）

## 结论先行

**延段 2026-12-09/10/11/14 共 12766 行 isST/amount/turnover 非空全 0、Cf/valid 不可判，本地无任一字段的延段可得源（新浪 K 线只有不复权 OHLCV，爬虫落盘或空或 parquet 本机不可读且口径非全市场日线），fail-closed 维持、formal_pass=0；解除须六项验收全过（见末节）。**

口径纠正：任务书「Cf（复权因子）」与冻结代码不符——2742 冻结定义 `Cf=C.copy()` 后前向填充，即**前复权收盘价**（非复权因子）；`valid=finite(C)&~bad`，bad=|R|>0.25，R 由 Cf 链算。本项按冻结定义核。

## 现状覆盖实测（output.txt）

| 项 | 实测 |
|---|---|
| 主面板 | cache_full5_v2 2020-09-28..**2026-12-08**、T=1500、N=3446、keys 仅 O/H/L/C/V/days/syms |
| bs / turn | bs_aligned_v2 keys=amt/close_bs/isST、turn_aligned_v2 keys=turn，同止 2026-12-08 |
| 末日 12-08 | C_finite=3192、isST_true=140、amt_finite=3191、close_bs_finite=3194、turn_finite=3191（/3446） |
| C/close_bs 末日 | n=3192、median=1.000000、\|r−1\|<0.001 占比 1.0000、min=max=1.0000（前复权锚在面板末端） |
| 合并 csv 12-08 | rows=3192、isST_nn=3192（isST1=140）、amount_nn=3191、turnover_nn=3191、src=local_v2_cache |
| 合并 csv 延段 | 12-09/10 rows=3192/3192、12-11/14 rows=3191/3191；四日 isST_nn=**0**、amount_nn=**0**、turnover_nn=**0**，open/close/volume/prev_close 全非空，src=sina_kline |
| gap 原始文件 | gap_sina.csv 9575 行（12-09/10/11）、gap_20261214.csv 3191 行（12-14），均 8 列 date/symbol/open/high/low/close/volume_shares/prev_close，无 isST/amount/turnover |

## 逐字段通道

| 字段 | 历史源（止 12-08） | 延段可得源（本地盘点） | 缺什么 | 判定 |
|---|---|---|---|---|
| isST | baostock `daily_bs.parquet`（date/code/close/amount/isST，03_align_bs.py 对齐，No network）；该 parquet 194,997,967 字节在盘但本机无 pyarrow/fastparquet **不可读**，其最大日期未核实 | 无：新浪 K 线接口无此字段（collect_3y.py / daily_increment_20261214.py 均明示留空）；爬虫 draft 14 个脚本无一含 isST | 延段逐日 PIT isST + isST_source；未知不填 False（2814 门） | FAIL_CLOSED 维持 |
| amount（amt，元） | bs_aligned_v2.amt（baostock） | 无全市场源：新浪 K 线无 amount；zt.py/fflow.py/board.py draft 含 amount，但分别是涨停池/资金流/板块成分口径，落盘 zt_2026.parquet（34,737 字节）不可读、board/fflow data 为空（fflow 仅 meta.csv 36 字节） | 与 bs amt 同口径（元）全市场逐日 amount | FAIL_CLOSED 维持 |
| Cf（前复权 C 前填） | cache_full5_v2.C（qfq，锚点在 12-08：C/close_bs 全 3192 只 =1.0000） | 只有新浪**不复权** close。延段若无除权除息则 Cf=不复权 close，但延段除权事件本地不可核（ann_202612.parquet 365,928 字节不可读），用不复权 close 冒充 Cf **未核实**，不采 | qfq C 延段值，或复权因子链 + 除权事件清单以复算 Cf | FAIL_CLOSED 维持 |
| valid | 派生量：finite(C) & \|R\|≤0.25（2742 冻结） | 无独立源，依赖 Cf 链；用不复权 close 算 R 会在除权日误判 bad/valid，未核实 | Cf 延段链齐备后按冻结定义重算并打印剔除数 | FAIL_CLOSED 维持 |
| turnover | turn_aligned_v2.turn（单位未核实，manifest 记量级似 %） | 无全市场源：新浪 K 线无；zt.py hs / board.py f8 / hf_backfill.py 含 turnover，但口径为涨停池/板块/分钟聚合，落盘不可读或空 | 与 turn 原单位同口径全市场逐日 turnover | FAIL_CLOSED 维持 |
| 附：close_bs（CAP_new=close_bs[s−1]×liqaShare） | bs_aligned_v2.close_bs（baostock 不复权）；fin_bs liqaShare max_pubDate=2026-11-02，PIT 前填可延 | 新浪 close 本身即不复权价，口径与 close_bs 是否逐值一致延段未核实（12-08 锚点 C=close_bs 只证面板内）；CAP 分档还依赖合格宇宙（valid&非 ST&Cf≥3） | close_bs 延段同源值或与新浪 close 逐值对照抽检 | FAIL_CLOSED 维持（随宇宙） |

爬虫目录只读盘点（.crawl-tmp/run/*/data）：ann/zt/hot/holders/margin/hf_backfill/fflow_hist 有 parquet 落盘但本机全部不可读（无 pyarrow/fastparquet）；auction/bigorder/board/lhb/north data 为空；fflow 仅 meta.csv。draft 脚本字段命中仅 board.py（amount/turnover）、fflow.py（amount）、hf_backfill.py（turnover）、zt.py（amount/turnover），无 isST。本项未联网、未重试 403/429、未执行任何爬虫。

## 解除 fail-closed 验收条件（须同时全过，缺一维持 BLOCKED）

1. isST：延段每个交易日对全部有行股（12-09/10 各 3192、12-11/14 各 3191）给出 PIT isST + isST_source（来源与时点入账），覆盖率打印漏斗，未知不填 False；与 12-08 isST_true=140 的逐只变更有据（戴帽/摘帽事件）。
2. amount/turnover：同口径（amount 元、turn 原单位）全覆盖，缺失逐只计数，不用涨停池/资金流/板块口径冒充全市场日线。
3. Cf：qfq C 延段值，或复权因子链 + 除权除息清单可复算 Cf；与 12-08 锚点（C/close_bs=1.0000，n=3192）连续性抽检通过并打印。
4. valid：按冻结定义由 Cf 重算，|R|>0.25 剔除数打印（对照 2807：全期跳变 8 次/6 股）。
5. close_bs 延段齐备（供 CAP_new），或新浪 close 与 close_bs 同口径逐值对照抽检通过；合格宇宙（valid & 非 ST & Cf≥3 & CAP 有限>0）可构建且 ≥30 只（2743）。
6. 过程：漏斗逐阶段计数、来源/抓取时点入账、403/429 停手并记录、无新数据不提交；已 BLOCKED 行永不转正式，解除后自次一信号日起按冻结口径记候选（沿 2814）。

## P2 固定表（通道复核，无新回测）

| 项目 | 数值 |
|---|---|
| 样本数 | 延段 4 交易日、12766 行；trials=0 新回测 |
| 区间 | 面板/isST/amt/turn 止 2026-12-08；OHLCV 延段 12-09..12-14 |
| 宇宙与 ST 口径 | 主板 3446、PIT isST 止 12-08，未知不填 False；退市覆盖未核实 |
| 入场/离场/成本/终值/回撤/两段/逐年/t/对照/滚动 OOS | 不适用（通道复核）；formal_pass=0 |
| 结论一句（供 TODO 打勾） | 2816 ✅ 延段12766行isST/amount/turnover全0、Cf/valid不可判、本地无可得源，fail-closed维持，六项验收全过才解除，formal_pass=0 |

可复跑：`cd ~/workspace/helper2816_2820/2816_isST延段通道 && python3 run.py > output.txt 2>&1`（约 38 秒，csv.gz 全扫）。

未核实：daily_bs.parquet 最大日期与延段内容（本机 parquet 不可读）、延段除权除息事件、turnover 单位、新浪 close 与 close_bs 延段逐值一致性、255 只无行股逐只原因。只写本地，未推仓库、未改 HELPER_TODO；纸面 only，不动真钱、不下单、不联网。
