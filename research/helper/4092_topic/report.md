# 4092 回购金额占市值分档×后续收益单调性检验（无市值字段，实际测金额/成交额代理，非市值未核实）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合格事件954笔/243个入场周，三分位各318笔；T3档8槽组合成交中位245笔（30种子） | 公告2021-03-30~2026-11-07（合格事件）；组合窗2021-01-04~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，上市≥120日，PIT isST<0.5，价≥3，含面板内退市股（面板3446股） | 公告日后首交易日收盘入场（T+1），持20个交易日收盘离场，封跌停/停牌顺延（事件顺延2笔） | T3终值中位1.7386/1.6211/1.4131 | T3为1.6211，p10=1.5521，p90=1.6824（0.5%） | T3中位-0.2050 | T3组合1.1521／1.4160；事件单调性2021–23成立、2024–26不成立（见下） | T3组合2021:0.9455 2022:1.2249 2023:0.9908 2024:1.3332 2025:1.1396 2026:0.9255 | T3组合t=1.7500（n=286周）；事件周均值t=2.0983（243周，持仓重叠仅描述） | elig等权终值1.3527，周差t=0.5286；同期随机中位1.3116，增量+0.3095 | 不适用（单一配置无定参；三分位切点为全样本事后分档，降级） | 代理三分位后续20日收益均值T1=0.0418、T2=0.0360、T3=0.0368不单调、Spearman=0.0423，单调性不成立，formal_pass=0。 |

可复跑命令：`cd 4092_task && python3 run.py > output.txt`（只读依赖 `../4087_task/merged_fields.csv` 与本地面板 `~/workspace/18w-work/data/cache_full5_v2.npz`+`~/workspace/18w-work/bs_aligned_v2.npz`；另落 events_detail.csv；表内数字从 output.txt 复制；已实跑）

## 机制（先行）

回购金额相对公司规模越大，后续真实买盘对流通盘的吸收占比越高，管理层低估信号越可信（真金白银而非象征性回购），价格支撑与信号强度应随金额占比单调增强；小额回购多为姿态、无支撑。预注册方向：高档后续收益>中档>低档。但回购实施期数月、每日买量受限，10日多为公告噪声，故持20日（10/20二选一写死20）；慢变量驱动20日+50%概率低，本项只测单调性、不预设翻倍——结果与此一致：T3事件 hit50=0.0000。

## 口径（事前写死，试验计数=1）

- **无市值字段**：面板字段 cache=['O','C','H','L','V','days','syms']、bs=['isST','amt','close_bs','days','syms']，market_cap_field=NONE。按4032/4038口径用代理 proxy_amt20=amt_high_yuan/amt20，amt20=公告日前最后交易日（含）往前20交易日成交额均值（有效≥10日），单位为相当于多少个交易日平均成交额。**非市值、未核实**，不得当金额占市值比引用；结论只对该代理成立，真金额占市值比的单调性未核实。
- 样本：4087合并1200篇中 title_group=keep、amt_high_wan非空、hard_anomaly=1剔除（600577一篇）、同code同公告日只取首篇；入场合格口径沿用4071（封涨停跳过不替补）。
- 分档：合格事件 proxy 全样本三分位（q33=0.6688、q67=1.7245），切点由样本分布定属事后分档，即便五线+分半全过也降级。
- 收益：T+1收盘入场、持20日收盘离场（封跌停/停牌顺延），往返成本0.5%主列；事件级要求入场+20在面板内。五线/分半仅对预注册方向的T3档做8槽组合（4071引擎），不挑表现最好的档。

漏斗（output.txt原样）：

```
FUNNEL merged1200=1200
FUNNEL keep=1161
FUNNEL amt_high_nonempty=1137
FUNNEL hard_anomaly_excluded=1 remain=1136
FUNNEL dedup_same_code_day=1131
FUNNEL proxy_fail=0 nocode=0 no_entry=0 ineligible_at_entry=117 sealed_lu_at_entry=23 horizon_beyond_panel=37
FUNNEL entry_eligible_events=954 entry_days=504 delayed_exits=2
TERTILE_CUTS q33=0.6688 q67=1.7245 proxy_med=1.1300 proxy_p10=0.2293 proxy_p90=3.6243 (in-sample cuts, downgrade)
```

## 单调性（output.txt原样）

```
ALL T1 n=318 net_mean=0.0418 net_med=0.0192 win=0.5660 hit50=0.0126 proxy_med=0.3363
ALL T2 n=318 net_mean=0.0360 net_med=0.0166 win=0.5786 hit50=0.0157 proxy_med=1.1300
ALL T3 n=318 net_mean=0.0368 net_med=0.0278 win=0.6384 hit50=0.0000 proxy_med=2.9070
ALL MONO mean_T1<T2<T3=False med_T1<T2<T3=False spearman_proxy_net=0.0423 n=954 T3minusT1_mean=-0.0050
SEG2021-23 MONO mean_T1<T2<T3=True med_T1<T2<T3=True spearman_proxy_net=0.1792 n=357 T3minusT1_mean=0.0380
SEG2024-26 MONO mean_T1<T2<T3=False med_T1<T2<T3=False spearman_proxy_net=0.0125 n=597 T3minusT1_mean=-0.0164
HALF_odd MONO mean_T1<T2<T3=False med_T1<T2<T3=True spearman_proxy_net=0.0553 n=470 T3minusT1_mean=-0.0017
HALF_even MONO mean_T1<T2<T3=False med_T1<T2<T3=False spearman_proxy_net=0.0350 n=484 T3minusT1_mean=-0.0067
```

全样本均值序T1最高、T3−T1=-0.0050，中位序T2最低，均不单调；Spearman=0.0423近零。2021–23段单调成立（Spearman=0.1792、T3−T1=+0.0380），2024–26段反转（Spearman=0.0125、T3−T1=-0.0164），逐年Spearman符号翻转（2022年0.3206、2023年0.1805为正，2021年-0.1751、2025年-0.1242、2026年-0.1401为负，2024年0.0121近零）。T3胜率0.6384最高但hit50=0.0000（T1为0.0126、T2为0.0157）：高代理档赢得更稳、尾部更薄，不支持「金额越大涨得越猛」。单调性不成立，不得按代理分档选股；不换分档数/持有期重跑救活。

## T3档五线与分半（output.txt原样，降级观察）

```
T3_FULL med=1.6211 p10=1.5521 p90=1.6824 dd_med=-0.2050 trades_med=245 delayed_exits_seed0=0
T3_FULL seg2021-23=1.1521 seg2024-26=1.4160 random_med=1.3116 incr=0.3095 boot_p10=1.2955 seed0_trades=245
T3_FULL FIVE lines=[True, True, True, True, True] score=5/5
T3_HALF_odd med=1.2929 p10=1.2929 p90=1.2929 dd_med=-0.1405 trades_med=147 delayed_exits_seed0=0
T3_HALF_odd seg2021-23=1.0141 seg2024-26=1.3086 random_med=1.2478 incr=0.0451 boot_p10=1.1446 seed0_trades=147
T3_HALF_odd FIVE lines=[False, True, True, False, True] score=3/5
T3_HALF_even med=1.6017 p10=1.5853 p90=1.6614 dd_med=-0.1482 trades_med=134 delayed_exits_seed0=0
T3_HALF_even seg2021-23=1.1973 seg2024-26=1.3723 random_med=1.2278 incr=0.3739 boot_p10=1.3579 seed0_trades=134
T3_HALF_even FIVE lines=[True, True, True, True, True] score=5/5
FIVE_SUMMARY full=5/5 odd=3/5 even=5/5
formal_pass=0 (tertile cuts in-sample ex-post + proxy non-mktcap unverified + 1200/2101 parsed sample; downgrade regardless)
```

T3组合全样本五线5/5，但奇半仅3/5（L1、L4不过，相对随机增量仅+0.0451），按报告门槛不报过线、降级观察；且三分位切点事后、代理非市值、样本为已解析1200/2101篇，三重降级，formal_pass=0。组合终值高含持20日多笔复利与行情段成分（同期随机1.3116、elig等权1.3527、周差t=0.5286），且事件级T3均值并不高于T1，不得把组合终值读成金额代理的选股边际。

## 未核实与边界

- 真金额占市值比未核实（本地无股本/市值字段）；代理刻画的是金额相对流动性，与市值占比相关性未核实。
- 已解析1200篇为四格抽样、非全量2101篇；全量结论未核实。解析值与公告原文逐字一致性未核实（沿用4087边界）；公告披露时戳无字段，T+1入场为保守假设、逐篇未核实。
- 面板收益用日收益连乘（|日收益|>25%置0，沿用既有引擎），精确复权/分红处理未核实；封涨/跌停为涨跌幅≥9.5%且收于高/低点近似，真封单未核实。
- 事件收益持仓期重叠，周t与Spearman未做重叠/聚类调整，仅描述；显著性未核实。
- 试验计数=1（1代理×三分位×持20日）；任何分档数/持有期/代理改动须另行预注册并计数，不扫阈值救活。
- formal_pass=0，未过线只写文件、降级观察，不报过线候选。
