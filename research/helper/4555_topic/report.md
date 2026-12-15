# 4555 财报不亏口径换用扣非净利后的结果变化（HOLD：本地无扣非字段）

机制一句：事前写死1个口径对照点——把4543财报不亏过滤换成扣非净利润（扣除非经常性损益后净利润）>0，PIT口径为最新已披露pubDate≤信号日t-1、elig层过滤、无财报fail-closed，其余全冻结（主板/含退市/点时isST/价≥3/分位/爆发日弃权/8槽/t收盘入场→t+10收盘封涨停不入跌停顺延）；只判定不采纳，计试验数1（尝试点），formal_pass=0。关键事实（4543已确认）：冻结62引擎本无财报过滤，本项是口径对照审计、非既有参数扰动；本地财报数据无扣非字段，按事前规则字段缺则HOLD、不造数、不用netProfit/epsTTM等代理，故回测未执行。

| 样本数笔数/独立周数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组主板等权+同期随机及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 扣非点未执行（字段缺）；参照4543基准候选6258（1182日）、周收益302周；试验数=1尝试点、执行回测0 | 拟用2021-01-04~2026-11-30（同4543）；fin_bs pubDate 2018-04-04~2026-11-02、statDate至2026-09-30 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（同4543，未重跑） | 拟用62信号t-1收盘、t收盘入场→(t+10)收盘（跌停顺延、封涨停不入），8槽爆发日raw>20弃权（未执行） | 未核实（HOLD未跑）；参照4543基准终值中位3.5975/2.7307/1.5725、netProfit点0.5%档2.5235 | 未核实（HOLD）；参照基准0.5%档2.7307、epsTTM2.6975/netProfit2.5235/roeAvg2.2879 | 未核实（HOLD）；参照基准0.5%档-0.2797、财报三点-0.1995~-0.2357 | 未核实（HOLD）；参照基准段终值1.5217/1.7811 | 未核实（HOLD未跑） | 未核实（HOLD）；参照基准0.5%档周t1.819、netProfit点1.846 | 未核实（HOLD）；参照对照PIT主板等权0.5%档终值1.2434、基准超额t1.713 | 不适用（同一样本口径对照审计，无真样本外，未核实） | HOLD：本地fin_bs（110761行/3397股，列code/pubDate/statDate/roeAvg/npMargin/gpMargin/netProfit/epsTTM/MBRevenue/totalShare/liqaShare）及fin_bs.parquet/daily_bs.parquet、抓取脚本fetch_fin.py（baostock query_profit_data）均无扣非净利润字段，无法按PIT pubDate口径构造扣非>0过滤；不用netProfit代理造数，扣非口径结果变化未核实，冻结62不变、纸面0/30，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-2137/4555_topic && python3 run.py > output.txt`（已实跑 exit=0；只读本地18w-work/data/fin_bs.csv.gz、两parquet footer、ashare-data/fetch_fin.py）

## 字段核查（output.txt原样要点）

- FIN_BS rows=110761 codes=3397 pubDate 2018-04-04~2026-11-02 statDate_max=2026-09-30；列共11个，无扣非类列（别名deduct/koufei/nonrecurr/扣非/扣除非经常等全查，hits=NONE）。
- fin_bs.parquet footer财报类列=MBRevenue,epsTTM,gpMargin,liqaShare,netProfit,npMargin,roeAvg,totalShare，deducted_hits=NONE；daily_bs.parquet仅roE，deducted_hits=NONE。
- fetch_fin.py为baostock query_profit_data（季度利润表：净利润/营收/EPS/ROE+pubDate），源码无扣非字段——数据源头即未抓扣非，非本地丢列。23_earnings_filter.py此前亦断言fin_bs无扣非字段、不代理，与本项一致。
- 既有口径符号分布（仅说明量级、非代理）：netProfit正占比0.8117（n=110680）、epsTTM 0.7988、roeAvg 0.8212；扣非与netProfit的符号不一致率本地不可算（未核实）——通常扣非≤netProfit，扣非>0过滤只会比netProfit>0更严、候选≤5498，但此为方向推断、非实测，不作结论。

## 判定与解锁条件

1. 本项HOLD，不产生新数字：扣非口径下终值/周t/两段/回撤/对照差值全部未核实；4543结论（财报不亏过滤不增终值、只降回撤）不能外推到扣非口径。
2. 解锁需新增带pubDate的扣非净利润数据源（如交易所/巨潮财报附注或东财扣非字段），按PIT pubDate≤t-1、elig fail-closed、其余冻结原样补跑1点；补数前不采纳任何代理口径。抓取属新数据源接入，未在本项擅自联网抓取（403/429纪律与口径未核实）。
3. 只判定不采纳：冻结62不变、纸面0/30；本项不涉及过线候选报告，formal_pass=0。试验计数：尝试1点、执行0，计入累计试验。

## 全结果（output.txt原样）

```
PREREGISTERED point=fin_deductedNetProfit>0 PIT(pubDate<=signal_t-1) elig fail-closed; rest frozen as 4543 base; costs=0.25/0.5/1% weekly_t two_segments bench=PIT_mainboard_EW; audit only, no adoption; trials=1_attempted_point
REFERENCE_4543 base_nofin term_med_cost05=2.7307 cand=6258/1182 week_t=1.819
REFERENCE_4543 fin_epsTTM term_med_cost05=2.6975 cand=5347 week_t=1.970
REFERENCE_4543 fin_netProfit term_med_cost05=2.5235 cand=5498 week_t=1.846
REFERENCE_4543 fin_roeAvg term_med_cost05=2.2879 cand=5530 week_t=1.631
FIN_BS path=18w-work/data/fin_bs.csv.gz rows=110761 codes=3397 pubDate_min=2018-04-04 pubDate_max=2026-11-02 statDate_max=2026-09-30
FIN_BS columns=code,pubDate,statDate,roeAvg,npMargin,gpMargin,netProfit,epsTTM,MBRevenue,totalShare,liqaShare
FIN_BS col=roeAvg finite_share=0.9802
FIN_BS col=npMargin finite_share=0.9989
FIN_BS col=gpMargin finite_share=0.9675
FIN_BS col=netProfit finite_share=0.9993
FIN_BS col=epsTTM finite_share=0.9983
FIN_BS col=MBRevenue finite_share=0.4545
FIN_BS col=totalShare finite_share=0.9983
FIN_BS col=liqaShare finite_share=0.9801
DEDUCTED_FIELD_IN_FIN_BS_CSV hits=NONE
PARQUET fin_bs.parquet bytes=4296161 fin_like_columns=MBRevenue,epsTTM,gpMargin,liqaShare,netProfit,npMargin,roeAvg,totalShare deducted_hits=NONE
PARQUET daily_bs.parquet bytes=194997967 fin_like_columns=roE deducted_hits=NONE
FETCH_FIN path=ashare-data/fetch_fin.py fin_like_fields= deducted_hits=NONE
SIGN_SHARE col=netProfit n=110680 pos_share=0.8117 neg_share=0.1883
SIGN_SHARE col=epsTTM n=110574 pos_share=0.7988 neg_share=0.2012
SIGN_SHARE col=roeAvg n=108565 pos_share=0.8212 neg_share=0.1788
VERDICT deducted_field_found=False
HOLD 扣非净利润字段在本地财报数据(fin_bs.csv.gz/fin_bs.parquet/daily_bs.parquet)与抓取脚本中均不存在; 按事前规则字段缺则HOLD、不造数、不用netProfit等代理; 本项回测未执行, 终值/周t/两段/对照差值均为未核实
TRIALS attempted_points=1 (fin_deducted>0) executed_backtests=0 (field missing); reference anchors from 4543 not re-run; no threshold scan, no adoption
formal_pass=0 (HOLD: deducted-profit field absent locally; frozen 62 unchanged, paper 0/30)
```
