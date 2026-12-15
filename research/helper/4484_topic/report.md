# 4484 行业中性化后候选是否仍成立（62爆发日变体＋548季报epsTTM负转正×低位冷票）——HOLD：本地无PIT行业字段

机制一句：若候选收益主要来自某几个行业的beta/景气周期，行业中性化（同行业内选股或行业去均值/等权对冲）后应大幅缩水；若中性化后仍成立，才说明是跨行业的个股层面效应而非行业押注。本项先审计字段，确无则如实HOLD、不伪造中性化，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 字段审计7处（见下）；62候选6258（唯一股842）、腿池27342/30种子（唯一767）；548事件153（唯一151）、交易中位29/种子；新试0格（中性化未跑、无新规则） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003（面板3446股全主板），点时isST<0.5剔真实ST，含面板内退市股；62另上市≥120日、bad60=0；**行业字段：无（HOLD）** | 62：信号t-1、t收盘入场、持10日T+1、8槽、爆发日候选>20不进槽、封涨停不买/跌停顺延卖（近似）；548：pubDate后首交易日开盘买、持5日、单只1万整手顺序不重叠、开盘封死不买/跌停顺延卖（同4480冻结规则，未改） | 基线62：0.25%/0.5%/1%=3.5975/2.7307/1.5725；548：2.0577/1.9259/1.6865；**行业中性化三档：未核实（HOLD，未跑）** | 62基线扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现4480）；548基线1.9259 p10 1.7610 p90 2.4331（assert复现）；中性化终值未核实 | 62基线回撤中位-0.2797；548基线-0.0730；中性化回撤未核实 | 代码段集中度（非行业）：62候选HHI 2021-23=0.2223（n=3271）/2024-26=0.2144（n=2987）；548事件HHI 0.2477（n=86）/0.1905（n=67）；宇宙HHI对照0.2007 | 62候选HHI逐年0.2385,0.2312,0.2388,0.2514,0.2104,0.1966；548事件HHI逐年0.2959,0.2249,0.2836,0.2037,0.1822,0.2059（548逐年n=14,26,46,18,15,34，薄格勿读） | 62全1.819（302周）；548全3.009（38周）；中性化周t未核实 | 无行业对照可算（HOLD）；替代对照=候选代码段份额vs宇宙份额（见下），差值t未核实、不冒充行业超额t | 不适用（中性化未跑；集中度为同一样本描述，无真样本外，滚动样本外未核实） | 本地三源确无PIT行业字段（复核4403成立），行业中性化HOLD/未核实——不能说两候选「中性化后仍成立」，也不能说不成立；代码段/交易所分布无极端集中（HHI仅略高于宇宙），但这不是行业证据，formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1937-1215/4484_topic && python3 run.py > output.txt`（已实跑exit=0，约17秒；只读本地18w-work面板+fin_bs+meta、data-3y表头） |

## 字段审计（复核4403，output.txt原样）

```
FIELD_AUDIT 18w-work/data/cache_full5_v2.npz keys=O,C,H,L,V,days,syms industry_like=NONE
FIELD_AUDIT 18w-work/bs_aligned_v2.npz keys=isST,amt,close_bs,days,syms industry_like=NONE
FIELD_AUDIT 18w-work/data/fin_bs.csv.gz header=code,pubDate,statDate,roeAvg,npMargin,gpMargin,netProfit,epsTTM,MBRevenue,totalShare,liqaShare industry_like=NONE
FIELD_AUDIT 18w-work/data/meta.csv header=code,name,ipoDate,outDate,type,status industry_like=NONE
FIELD_AUDIT 18w-work/data/daily_bs.parquet bytes=194997967 industry_keyword_in_file=NONE
FIELD_AUDIT 18w-work/data/fin_bs.parquet bytes=4296161 industry_keyword_in_file=NONE
FIELD_AUDIT data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz header=date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source industry_like=NONE
INDUSTRY_FIELD_VERDICT pit_industry_field=NONE
HOLD industry_neutralization=NOT_RUN reason=no_PIT_industry_field_local
```

- 4403结论复核成立：价格面板只有OHLCV、bs对齐只有isST/amt/close_bs、fin_bs只有财务字段、meta只有code/name/ipoDate/outDate/type/status、data-3y只有行情+isST。无申万一级（或任何）行业字段，更无带生效日的行业变更史、退市股行业标注。
- **为何不回填当前行业**：用今天的行业分类回填2021-2026历史，一是退市/被吸收股在当前分类表里缺失或口径不同（幸存者偏差），二是公司主营变更、申万定期调整会把未来信息写回过去（前视偏差）——这正是点时isST纪律要防的同类错误。中性化若建在回填分类上，结论无论正负都不可信，故拒绝、HOLD。
- 解锁条件：拿到带生效日的PIT行业史（含退市股，如申万一级变更记录），再以冻结规则原样重跑「行业内去均值收益」或「同行业等权对照」两口径之一（预先定死，不两口径挑好听的），并续跑代码末位奇偶分半，才可谈中性化后是否成立。

## 替代描述：代码段/交易所集中度（明确非行业中性化）

代码段只反映上市板块/批次，与行业弱相关（603/605多为较新上市、601多大盘蓝筹，但同一代码段内行业五花八门）。下表只能排除「候选全挤在一个代码段」这种极端情形，**不能**回答行业押注问题。

```
CONC 62_candidates n=6258 uniq_stocks=842 prefix_shares=000:0.0670(uni0.1410),001:0.0558(uni0.0357),002:0.2731(uni0.2824),003:0.0268(uni0.0122),600:0.1397(uni0.2472),601:0.0077(uni0.0673),603:0.3188(uni0.1814),605:0.1112(uni0.0328) HHI_prefix=0.2165 HHI_universe=0.2007 max_prefix_share=0.3188 sh_share=0.5773 sz_share=0.4227
CONC 62_legs_pooled30seeds n=27342 uniq_stocks=767 HHI_prefix=0.2128 max_prefix_share=0.3160 sh_share=0.5728 sz_share=0.4272
LEGS62 sh legs=15661 share=0.5728 leg_factor_mean=1.0096 leg_factor_med=1.0009 win_rate=0.5050 mean_net_ret=0.0096
LEGS62 sz legs=11681 share=0.4272 leg_factor_mean=1.0121 leg_factor_med=1.0018 win_rate=0.5136 mean_net_ret=0.0121
CONC 548_events n=153 uniq_stocks=151 prefix_shares=000:0.2026(uni0.1410),001:0.0196(uni0.0357),002:0.2418(uni0.2824),003:0.0131(uni0.0122),600:0.3072(uni0.2472),601:0.0327(uni0.0673),603:0.1438(uni0.1814),605:0.0392(uni0.0328) HHI_prefix=0.2177 HHI_universe=0.2007 max_prefix_share=0.3072 sh_share=0.5229 sz_share=0.4771
EV548 sh events=80 share=0.5229 mean_net_ret=0.0389 med_net_ret=0.0194 win_rate=0.6625
EV548 sz events=73 share=0.4771 mean_net_ret=0.0195 med_net_ret=0.0102 win_rate=0.6027
REPLICA_OK 62 baseline=2.7307 term_c025=3.5975 term_c10=1.5725
REPLICA_OK 548 baseline=1.9259 term_c025=2.0577 term_c10=1.6865
NEUTRALIZED_RESULT industry_neutralized_terminal=未核实(HOLD)
formal_pass=0
```

读法：

1. **62：偏向较新上市代码段、避开大盘蓝筹段，但无单段垄断。** 候选603占0.3188（宇宙0.1814）、605占0.1112（宇宙0.0328）、601仅0.0077（宇宙0.0673）、600仅0.1397（宇宙0.2472）——与「低位冷票+低成交」构造一致（大盘蓝筹难进冷池）。HHI 0.2165只略高于宇宙0.2007，两段（0.2223/0.2144）与逐年（0.1966~0.2514）都稳定，沪市腿占比0.5728、单腿均值沪1.0096/深1.0121接近。只能说不是单代码段/单交易所押注；603段内部完全可能集中在少数行业，未核实。
2. **548：分布更接近宇宙，沪市事件收益更高但样本薄。** HHI 0.2177 vs 宇宙0.2007，最大段600占0.3072；2021-23的HHI 0.2477高于2024-26的0.1905（n=86/67）。沪市80事件均值净收益0.0389 vs 深市73事件0.0195——差距不小，但这是交易所切分、非行业切分，且153事件切两半后均值对个别大赢家敏感，不作结论、不作过滤信号。
3. **对两候选的含义**：行业押注风险既未排除也未证实。62的冷池构造（低位、低成交、避开601蓝筹）天然可能偏向某些周期/小盘行业，548的eps负转正可能集中在景气反转行业——这些都停留在猜测层。两候选维持paper-only冻结，行业维度记为未核实风险项，等PIT行业史到位再验。

## 未核实与边界

- 行业中性化终值/回撤/周t/对照t/分半：全部未核实（HOLD，未跑），不得引用本项称候选已过行业检验。
- parquet两文件以全文件关键词扫描审计（industry/sector/申万/行业均无命中）；npz/csv为字段名全列审计。若行业以无关键词的编码列存在，未核实——但三源字段名均已全列、无不明编码列。
- 沿用4480边界：财报当前快照重述回写泄露未核实、pubDate无盘中时刻、面板日收益连乘（|日收益|>25%置0）精确复权/分红未核实、封涨/跌停近似真封单未核实、真实滑点未核实（两候选纸面均0样本推进中）。
- 本项新试0格，无多重校正问题；集中度描述未经五线＋代码末位奇偶分半，按报告门槛不得报过线。正式主线仍0，两候选paper-only冻结规则不变。

formal_pass=0
