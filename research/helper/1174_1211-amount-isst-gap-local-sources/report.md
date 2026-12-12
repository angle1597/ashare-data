# 第1174项：12-11日线amount/isST缺口本地补源核对

| P2 固定表 | 值 |
|---|---|
| 类型 | 数据缺口本地补源只读核对（非回测，不联网抓取、不改规则、不下单、不改TODO） |
| 样本数（笔数／独立周数） | 不适用（核对项，无回测）；1169基线12-11行3,191、amount/isST/turnover全空 |
| 区间 | 核对日2026-12-11；对照日2026-12-08（本地三字段最后有值日，见证据） |
| 宇宙与 ST/退市口径 | 3446主板v2宇宙（未改）；12-11点时isST本地无真值（占位False不算，见证据） |
| 入场与离场时点 | 不适用（核对项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（核对项）；对照为12-08同源有值行（amt/turn非空3,191、isST true=140）证明探针能读到真值 |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | 0组（未调参、未改规则、未凑数） |
| 结论一句 | 本地其他源均无2026-12-11 amount/isST/turnover真值：helper942延段为NaN/占位False、v2上限2026-12-08、gap_sina无三字段、克隆research/data无12-11文件、63记录器最新2026-12-09——缺口未补，写证据不凑数。 |

可复跑命令：`python3 run.py > output.txt`（本目录；只读本地文件，stdout原样存output.txt）

## 证据（output.txt原样数字）

- data-3y gap_sina.csv：header=date,symbol,open,high,low,close,volume_shares,prev_close，无amount/isST/turnover列；per_day 12-09=3192/12-10=3192/12-11=3191。此为1169缺口的源头，非补源。
- helper942缓存npz（日期上限表面到12-11，实为占位）：bs_aligned_v3_ext/turn_aligned_v3_ext/cache_full5_v3_ext 均1503日、max_date=2026-12-11；但12-09/10/11 amt nonnan=0/3446、turn nonnan=0/3446、isST true=0/false=3446（全占位False），对照12-08 amt/turn nonnan=3191、isST true=140。cache的C/V在12-11有值（3191）仅为OHLCV延段，不含三字段。942 report亦自述延段三字段未核实、isST占位False。
- 18w-work v2源：bs_aligned_v2/turn_aligned_v2 均1500日、max_date=2026-12-08，12-11不在面板内；12-08 amt/turn nonnan=3191、isST true=140为最后真值日，不得前填冒充12-11。
- 本地克隆 research/data：29个文件，无文件名含20261211/2026-12-11者；最新日期文件为zt_pool_20261210.parquet（涨停池子集、非全市场日线三字段）；parquet本地无pyarrow/fastparquet不可读，内容未核实、不猜——此为证据边界，非「已证无值」，但无任何12-11全市场日线文件可作补源。
- 63记录器：helper-63/paper仅cold_2026-12-09.json，signal_date=2026-12-09、data_latest=2026-12-09，data_gaps明载12-10/12-11收盘不在本地数据；无12-11三字段。

## 判定

`summary amount_1211_local_value_found=False isST_1211_local_value_found=False turnover_1211_local_value_found=False`
`verdict item1174 gap1211=NO_LOCAL_SOURCE_EVIDENCED helper942_ext=placeholder_nan_false v2_max=2026-12-08 gap_sina=no_3fields clone=no_1211_file(parquet_unreadable,not_guessed) recorder63=latest_2026-12-09 no_network_fetch=True no_fill=True no_rule_change=True`

无过线候选（核对项不产生候选）；未联网抓取冒充、未用12-08旧值/close×volume派生值凑数、未改HELPER_TODO，不下单不动真钱。补源须等含三字段的真实数据源落地（如bs源更新至12-11），在此之前12-11信号的amt/isST口径保持未核实。
