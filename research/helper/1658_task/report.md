# 1658 12-14数据补齐清单复核：isST/amount/preclose来源与时点（2026-12-13）

只记录，不判定策略、不生成名单。依据本地1638/1648/1653与`~/workspace/data-3y/manifest.md`，run.py实读data-3y csv.gz全量2313238行及18w-work三个npz字段。数字源于output.txt，未核实明标。

## P2固定表（本项无回测）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（数据复核，新增试次0） | 复核日2026-12-01~12-11（12-05无行）；面板2020-09-28~2026-12-08 | 主板3446 v2；isST逐日真实值至12-08、12-09~11全空白，退市覆盖未核实 | 不适用（只记录，12-14开盘前补齐清单见下） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实 | isST/amount/turnover在12-09~11三日100%空白、官方preclose全程无字段，12-14开盘前须补此四项（及name/竞价/首分钟源）否则只记录不判定 |

可复跑命令：`cd ~/workspace/1658_task && python3 run.py > output.txt 2>&1`（stdlib+numpy，约15秒）

## 实测覆盖（output.txt）

| 日期 | 行数 | source | isST空白 | amount空白 | turnover空白 | prev_close空白 | isST=1只数 |
|---|---|---|---|---|---|---|---|
| 2026-12-01 | 3193 | local_v2_cache 3193 | 0 | 2 | 2 | 0 | 140 |
| 2026-12-02 | 3192 | local_v2_cache 3192 | 0 | 2 | 2 | 0 | 139 |
| 2026-12-03 | 3193 | local_v2_cache 3193 | 0 | 3 | 3 | 1 | 139 |
| 2026-12-04 | 3193 | local_v2_cache 3193 | 0 | 1 | 1 | 1 | 140 |
| 2026-12-08 | 3192 | local_v2_cache 3192 | 0 | 1 | 1 | 0 | 140 |
| 2026-12-09 | 3192 | sina_kline 3192 | 3192 (100%) | 3192 (100%) | 3192 (100%) | 0 | 未核实（全空白） |
| 2026-12-10 | 3192 | sina_kline 3192 | 3192 (100%) | 3192 (100%) | 3192 (100%) | 0 | 未核实 |
| 2026-12-11 | 3191 | sina_kline 3191 | 3191 (100%) | 3191 (100%) | 3191 (100%) | 0 | 未核实 |

- OHLC三日（12-09~11）空白0、volume空白0、prev_close空白0；prev_close与上一行close逐只比对：12-01~12-11各日checked约3191~3193、mismatch=0（脚本实测）——证明prev_close=上一交易日close的推导口径，**不是官方preclose**。
- csv表头13列：date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source；无官方preclose字段、无name字段（脚本HAS_OFFICIAL_PRECLOSE_FIELD=False、HAS_NAME_FIELD=False）。
- npz面板：`cache_full5_v2.npz` O/H/L/C/V (1500,3446)、days 2020-09-28~2026-12-08、末行NaN 254~255/3446；`bs_aligned_v2.npz` isST bool/amt/close_bs同形同区间、amt末行NaN 255；`turn_aligned_v2.npz` turn同形同区间、末行NaN 255。**面板无12-09~11行**，与1638一致。

## 来源与时点（manifest+1638/1648/1653，只记录）

- 本地段至2026-12-08：cache_full5_v2（OHLCV）+bs_aligned_v2（isST/amt）+turn_aligned_v2（turn），manifest注收集2026-12-12、本地段未重爬；原始上游与复权口径沿v2既有结论，本项未复核（未核实）。
- 新浪段2026-12-09~11：新浪日线K线接口（scale=240，带Referer，限速约0.55~1.0s/请求），2026-12-12补齐9575行；接口无amount/isST/turnover故留空、未用旧值冒充（manifest）。
- prev_close：上一交易日close推导（本地/新浪序列），除权除息日与官方preclose差异未核实；12-14的prev_close若用12-11不复权close，须标注非官方preclose（1648）。
- 时点风险：isST状态在12-09~11是否变化未核实，沿用12-08仅1638敏感性演示、正式口径禁用；amount缺3日使amt20类窗口系统性低估（1638：实有14~17天），补齐前分位口径受污染。

## 12-14开盘前需补清单（只记录，不判定）

1. isST 12-09~11逐日真实值（及12-14盘前ST名单时点）——缺则候选不可冻结（1638/1648）。
2. amount 12-09~11（turnover同）——缺则amt20分位不可判定。
3. 官方preclose（至少12-14当日）——现prev_close为推导值，除权股涨跌停/开盘比口径未核实。
4. name源（两数据源均无）、竞价快照源状态、首分钟价源——沿1638/1653未落实/未核实，09:25/09:32字段无源记missing不编价。
5. 面板npz补12-09~11行（gate精确口径复核，1638近似above=True待复核）。
补不齐：candidate_frozen记PROVISIONAL、data_status记缺失因，只记录不判定（1648）；403/429停采记录不绕过。

## 未核实

官方preclose与prev_close除权日差异、isST在12-09~11的变化、turnover单位、本地缓存原始上游/复权口径、255只无12-11行逐只原因、竞价/首分钟源12-14可用性——均未核实，本项未新增外部证据。

## 结论

复核完成：12-08及以前isST齐全（ST约139~140只）、amount仅1~3行空白；12-09~11新浪段isST/amount/turnover三日100%空白（3192/3192/3191行），官方preclose全程无字段、prev_close实测等于上一交易日close（mismatch=0），面板止于12-08；12-14开盘前须补isST/amount/官方preclose/name/竞价/首分钟六源，补不齐只记录不判定。
