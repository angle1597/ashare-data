# 4712 62 off60复权价缺口清单（续4707）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 清点文件：adj命名15个（maxdepth4）+引擎输入6个；npz轴T=1500 N=3446 | cache/bs 2020-09-28..2026-12-08；data-3y 2023-12-12..2026-12-15（manifest） | 主板3446码（含退市，manifest）；isST点时至2026-12-08，其后缺失fail-closed（4707） | 不适用（只读清点，HOLD纸面0/30） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 对照=4001所需字段 vs 本地字段（见下）；差值t不适用（无收益序列） | 不适用 | formal_pass=0，trial=0；HOLD影子候选不造数，纸面0/30 |

## 关键纠正：off60差异不是已证的复权缺失

- 4001引擎（`helper-0517-1215/4001_当日候选名单/run.py`）off60=`Cf/max60(Hf)-1`（60日最高价），4707本地复刻用的是`close/max60(close)-1`。本项在cache内双口径核对2026-12-08三码（数字复制自output.txt）：sh603900 maxH=-0.3841/maxC=-0.3221，sz001234 maxH=-0.4362/maxC=-0.4362，sz002999 maxH=-0.3531/maxC=-0.2957；maxH与4001报告三值逐一相等，maxC与4707本地值相等。**4707「缺复权价则off60不可复刻」的归因不成立**，差异源于maxH/maxC口径。
- 价格口径表述冲突未核实：data-3y manifest称「价格为不复权价」且cache为其来源之一，3076称信号用「cache粗复权」；两说冲突，本项未核实，不下结论。

## 本地复权价相关文件清点（只读，路径/大小/mtime复制自output.txt）

- adj/复权/qfq/hfq/factor命名共15个（workspace maxdepth4）：多为脚本/报告/目录名（如`ashare-data/research/all/fetch_qfq.py` 1041字节、`helper3076_3080/3076_爆发日精确复权`目录），无已核实的全市场复权价序列文件；是否含序列未逐个打开，未核实，不得当数据源。
- 4001引擎输入：`18w-work/data/cache_full5_v2.npz`（83061558字节，2026-12-10 23:36，keys=O/C/H/L/V/days/syms，T=1500 N=3446，2020-09-28..2026-12-08）；`18w-work/bs_aligned_v2.npz`（28960007字节，同mtime，keys=isST/amt/close_bs/days/syms，同轴同区间）。
- 精确复权收益源（3076口径）：`18w-work/data/daily_bs.parquet`（194997967字节，2026-12-10 20:01）；字段date/code/close/preclose/tradestatus/pctChg据3076 run.py引用，本机无pyarrow、表头与覆盖区间未核实。
- 本地替代：`data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（88038092字节，2026-12-15 09:29），表头`date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source`，无adj/复权字段；manifest明示不复权、prev_close非官方preclose、官方preclose字段缺失。

## 与4001引擎所需字段差（复制自output.txt field_gap）

| 所需 | 引擎源 | 本地替代 | 缺口 |
|---|---|---|---|
| days/syms轴 | cache+bs至2026-12-08 | data-3y至2026-12-15（manifest） | cache轴止2026-12-08，其后无4001同轴输入 |
| O/C/H/L/V（off60/r20/amt20） | cache齐 | data-3y OHLCV齐但不复权 | 字段可映射；价格口径表述冲突未核实 |
| isST（PIT） | bs至2026-12-08 | data-3y 12-09后缺（4707：其后5日各缺15957行） | 2026-12-08后fail-closed，影子候选不可入账 |
| amt | bs有（4001未用，amt20=Cf×V自算） | data-3y amount 12-09后缺 | 非必需，不构成缺口 |
| 官方preclose（精确复权收益） | daily_bs存在，表头/覆盖未核实 | prev_close非官方，官方字段缺失 | 2026-12-08后精确复权收益未核实/HOLD |
| 复权因子/qfq/hfq序列 | 无已核实全市场序列 | data-3y无adj字段 | 缺，不造数 |
| 财报不亏 | 4001无财报字段 | — | 未核实（沿用4001） |

## 结论

off60在cache内以maxH口径可逐值复刻4001（-0.3841/-0.4362/-0.3531），4707复权归因纠正；但4001同轴输入止2026-12-08，其后isST缺失fail-closed、官方preclose/复权序列缺、财报未核实，故影子候选仍HOLD不造数、纸面0/30，formal_pass=0，trial=0。统一标准（主板/含退市/点时isST/T+1/涨跌停/0.25/0.5/1%成本/周t/两段/对照）因无交易不适用，未做回测。
