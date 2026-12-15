# 4136 回购 premLT20 排雷与 62 候选重叠/误杀审计（±20交易日窗）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| premLT20入场合格168篇/142股；62候选实例6258例（爆发日跳过后入场合格）、62交易30种子pooled 27432笔/唯一(入场日,股)3126笔；重叠：候选命中5例、唯一交易命中3笔、premLT20事件被候选命中3/168篇、被交易命中2/168篇 | 62窗口2021-01-04~2026-11-30（信号日2021-01-04起1430日）；premLT20公告2021~2026（逐年15/17/30/48/26/32）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，上市≥120日，PIT isST<0.5，价≥3，含面板内退市股（面板3446股）；premLT20沿4131 elig、62沿4103 elig（含bad60=0等），两口径分别保留不混用 | 62冻结：信号t-1、入场t收盘、持10日T+1、8槽、爆发日候选>20不进槽、30种子0-29（复现中位终值2.7307）；premLT20公告交易日ai=公告日含前最近交易日；重叠窗写死为交易日窗：同股且\|62信号日−ai\|≤20 | 被排除唯一交易净收益均值三档：-0.0107/-0.0132/-0.0182（n=3）；未排除唯一交易0.0146/0.0121/0.0071（n=3120）；pooled被排除0.0238/0.0213/0.0163（n=37，跨种子重复加权，见下） | 不适用（本项只做重叠/误杀描述，不重跑叠加过滤组合；62基线中位终值2.7307为复现断言、非新结果） | 不适用（未重跑组合） | 被排除唯一交易全在2022（1笔）/2023（2笔），2024–26零重叠；分段收益样本过小不作推断，未核实 | 被排除唯一交易逐年：2022年1笔、2023年2笔、其余年份0笔；候选命中5例（prior可知4、future-only 1） | 不适用（重叠n=3唯一交易，周t无意义，未核实） | 对照为未排除62交易同口径收益分布（唯一口径均值差-0.0253、中位差-0.0344；pooled口径符号相反，系同笔跨种子重复加权）；主板等权/随机对照未重跑，差值t未核实 | 不适用（无定参、无阈值扫描；±20窗为任务预定描述窗，非样本外定参） | premLT20与62重叠近乎为零（候选5/6258=0.08%、唯一交易3/3126=0.10%），被排除唯一交易n=3均值-0.0132差于未排除0.0121但样本过小不可推断，叠加排雷既无可见误杀代价也无可见增益，formal_pass=0，只作排除描述、不作买入信号。 |

可复跑命令：`cd 4136_task && python3 run.py > output.txt`（只读依赖 `../4117_task/merged_fields.csv` 或 `~/workspace/4117_task/merged_fields.csv` 与本地面板 `~/workspace/18w-work/data/cache_full5_v2.npz`+`~/workspace/18w-work/bs_aligned_v2.npz`；premLT20口径沿4131、62口径沿4103冻结引擎；表内数字从 output.txt 复制；已实跑）

## 机制与误杀假设（先行）

premLT20（回购价格上限溢价 prem=cap_yuan/公告日含前最近收盘−1 <0.20，4066既有阈值、4121沿用、4126预注册排雷）已被4121/4131核实为负超额排雷证据（H20超额-0.0101、H60 -0.0254，去2024簇后仍负）。但排雷证据成立不等于叠加到现有候选上有用：排雷的代价取决于误杀——若把 premLT20 当排除过滤叠加到62冷门候选上，被排除的62交易若收益分布不差于未排除者，则排雷在误杀好交易、代价高；若被排除者本就差，排雷有增益；若重叠近乎为零，则叠加排雷既无代价也无增益、只是无操作。本项只量三件事：重叠计数（事件/候选/交易）、被排除62交易收益分布 vs 未排除对照、漏斗。不扫阈值、不改20%门槛、不改62冻结参数、不重跑叠加过滤后的组合五线、不作买入信号；补集 prem≥0.20 不排除≠买入/加分。

## 规格（写死，不扫阈值）

- premLT20事件（4131口径逐字）：2101篇 → keep 2047 → 双字段1969 → 剔hard_anomaly 1968 → 同code同日去重1957 → 入场合格1705（不合格208、入场封涨停44）→ premLT20 168篇/142股（premGE20 1537篇），与4131逐字一致（assert 168）。
- 62候选/交易（4103冻结引擎逐字）：冷门三过滤 mask（20日涨幅分位>0.6＋20日均成交额分位≤0.2＋相对60日高回撤分位≤0.2），信号t-1、入场t收盘、持10日、8槽、爆发日候选>20不进槽、30种子0-29、窗口2021-01-04~2026-11-30；先复现中位终值2.7307（assert通过，REPLICA_OK）。漏斗：原始候选8425例（候选/日中位4.0、零候选日203/1430、爆发日42/1430）→ 爆发日跳过后入场合格候选实例6258例/1182入场日/842股 → 交易pooled 27432笔（30种子逐笔，同一入场可跨种子重复）/唯一(入场日,股)3126笔。
- 重叠窗（写死）：交易日窗（非自然日），同股且 |62信号日下标 − premLT20公告交易日ai| ≤20，ai=公告日含前最近交易日。对称窗含公告在信号之后者（信号时点不可知），故另拆 prior（ai≤信号日，可知、可执行排除）/future-only（ai>信号日，不可知）描述；对称窗只作误杀上限审计，不是可执行过滤规格。
- 交易收益：入场收盘至到期后首可卖日（封跌停/停牌顺延、窗口末强平）粗复权价比−1−0.5%往返成本，另报0.25%/1%均值；未到期未平仓笔不入收益分布（pooled剔90笔、唯一剔3笔，命中均为0）。候选层另报假设收益（候选入场t收盘持10日同口径，未到期剔3例）。
- 试验计数：1个预定描述审计配置（±20交易日窗为任务预定），无阈值扫描、无选优。formal_pass=0写死：重叠/误杀描述非买入候选，不产生过线候选，不触发报告门槛的过线申报。

## 结果（output.txt原样节选，0.5%成本）

```
FUNNEL_BB premLT20_entry_eligible=168 premGE20=1537 premLT20_by_announce_year={'2021': 15, '2022': 17, '2023': 30, '2024': 48, '2025': 26, '2026': 32} premLT20_stocks=142
FUNNEL62 cand_raw_total=8425 cand/day_median=4.0 zero_days=203/1430 burst_days_gt20=42/1430 elig/day_median=2856
FUNNEL62 candidate_instances_post_burst_entry_eligible=6258 entry_days=1182 candidate_stocks=842
REPLICA62 median_term=2.7307 target=2.7307 entries_per_seed_median=914
OVERLAP candidate_instances=6258 hit=5 hit_share=0.0008 hit_prior_knowable=4 hit_future_only=1 premLT20_events=168 premLT20_events_with_candidate_hit=3 share=0.0179
DIST candidate_hypothetical_excluded_premLT20window n=5 mean=-0.0252 med=-0.0430 p10=-0.0432 p90=0.0084 win=0.2000 hit50=0.0000 sum=-0.1258
DIST candidate_hypothetical_kept n=6250 mean=0.0122 med=0.0022 p10=-0.0720 p90=0.0999 win=0.5165 hit50=0.0029 sum=76.1056
FUNNEL62 trades_pooled30seeds=27432 trades_unique_entry_stock=3126
OVERLAP trades_pooled n=27432 hit=37 hit_share=0.0013 hit_prior_knowable=37 hit_future_only=0 premLT20_events_with_trade_hit=2
DIST trades_pooled_excluded_premLT20window n=37 mean=0.0213 med=0.0352 p10=-0.0363 p90=0.0352 win=0.8108 hit50=0.0000 sum=0.7878 mean025=0.0238 mean100=0.0163
DIST trades_pooled_kept n=27305 mean=0.0107 med=0.0011 p10=-0.0793 p90=0.1034 win=0.5083 hit50=0.0032 sum=290.8685 mean025=0.0132 mean100=0.0057
COMPARE trades_pooled excluded_minus_kept_mean=0.0106 excluded_minus_kept_med=0.0341 excluded_share_of_closed=0.0014 excluded_share_of_net_sum=0.0027
OVERLAP trades_unique n=3126 hit=3 hit_share=0.0010 hit_prior_knowable=3 hit_future_only=0 premLT20_events_with_trade_hit=2
TRADES_unique closed=3123 unclosed_excluded=3 unclosed_hit=0 excluded_closed_by_entry_year={'2022': 1, '2023': 2}
DIST trades_unique_excluded_premLT20window n=3 mean=-0.0132 med=-0.0317 p10=-0.0409 p90=0.0218 win=0.3333 hit50=0.0000 sum=-0.0397 mean025=-0.0107 mean100=-0.0182
DIST trades_unique_kept n=3120 mean=0.0121 med=0.0027 p10=-0.0720 p90=0.0995 win=0.5215 hit50=0.0042 sum=37.7128 mean025=0.0146 mean100=0.0071
COMPARE trades_unique excluded_minus_kept_mean=-0.0253 excluded_minus_kept_med=-0.0344 excluded_share_of_closed=0.0010 excluded_share_of_net_sum=-0.0011
formal_pass=0 (overlap/mis-kill descriptive audit only; premLT20 exclusion not a buy signal, complement premGE20 not a buy signal, no threshold scan, no filtered-portfolio rerun, downgrade observation)
```

读法：①重叠近乎为零——候选命中5/6258（0.08%，prior可知4、future-only 1），唯一交易命中3/3126（0.10%，全部prior可知、future-only 0），168篇premLT20只有3篇（1.79%）与候选重叠、2篇与实际交易重叠。两池本就近乎不相交（62是低成交额冷门股、回购公告股多不在其候选窗内），把premLT20排雷叠加到62上在样本内几乎是无操作。②被排除收益不可推断——唯一口径被排除n=3（2022年1笔、2023年2笔）均值-0.0132/中位-0.0317/win 0.3333，差于未排除n=3120均值0.0121/中位0.0027/win 0.5215，均值差-0.0253；候选假设收益同向（被排除n=5均值-0.0252 vs 未排除n=6250均值0.0122）。方向与排雷假设一致，但n=3/5不构成分布证据，不作「排雷有增益」结论。③pooled口径符号相反（被排除n=37均值0.0213>未排除0.0107）是同一笔好交易被多颗种子重复入场的加权假象（37笔只来自3个唯一入场），正说明小样本下pooled计数不可读，主读数用唯一口径。④误杀代价上限可量化：被排除唯一交易占已平仓0.10%、占净收益和-0.11%，即便全误杀对62组合量级也可忽略；反之排雷增益上限同样可忽略。本项不据此建议叠加或不叠加过滤（未重跑组合、未来重叠率未核实）。

## 未核实与边界

- 沿用4131/4103边界：回购2101篇为标准方案/报告书子集，子集外回购公告类型未核实；公告时戳无字段，ai取公告日含前最近交易日、盘后可知为保守假设，逐篇未核实；解析值与原文逐字一致性未核实；面板日收益连乘（|日收益|>25%置0），精确复权/分红未核实；封涨/跌停为近似，真封单未核实；62真实滑点未核实（纸面0/30）。
- 对称±20窗含future-only命中（候选1例、交易0笔），该部分信号时点不可知、不可执行，只作误杀上限；prior-only子集与对称窗交易结果相同（唯一n=3、pooled n=37），因交易命中全部prior。
- 被排除样本极小（唯一交易n=3、候选n=5），均值/中位/win均为描述数字，无显著性、差值t未核实；不换窗宽、不扫阈值救活出更大样本。
- 本项为排雷误杀的描述性审计，不构成买入信号，补集prem≥0.20亦非买入信号；formal_pass=0，未过线只写文件、降级观察，不报过线候选。
