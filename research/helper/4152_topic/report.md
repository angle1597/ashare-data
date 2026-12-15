# 4152 62规则参数邻域（价格门槛3元±0.5 × 财报门槛，各格扣0.5%终值中位）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 9格候选3947~6426例、入场/种子中位810~920笔、30种子/格；独立周数未核实（本项未算周t） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08；财报pubDate 2018-04-04..2026-11-02 | 主板前缀600/601/603/605/000/001/002/003，上市≥120日，PIT isST<0.5，bad60=0，含面板内退市股（3446股）；价格门槛2.5/3.0/3.5进入elig并重算分位宇宙 | 信号t-1、入场t收盘、持10日T+1、8槽、爆发日候选>20不进槽；财报门pubDate对齐（信号日t-1时pubDate≤t-1最新报告）只过滤入场候选 | 仅0.5%档（任务预定）；0.25%/1%未核实（本项未算） | 九格中位2.2271~3.4029，基线格(3.0,无门)2.7307 p10 2.1614 p90 3.7849（assert复现） | 九格回撤中位-0.2848~-0.1991 | 未核实（本项未算分段） | 未核实（本项未算逐年） | 未核实（本项未算） | 不适用（邻域格互为描述对照，无随机/等权对照重跑，差值t未核实） | 不适用（同一样本启发规则，无真样本外；邻域为预定描述网格） | 邻域不平坦：无门列随价格门槛2.5→3.0→3.5中位2.8979→2.7307→2.3297单调下降，财报门效应随价格门槛翻转（2.5元档加门升至3.3970/3.4029、3.0元档2.6516/2.7502、3.5元档2.3238/2.2271），九格全报不挑优、最高格不报过线，formal_pass=0。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261215-1117/4152_topic && python3 run.py > output.txt`（只读本地 `~/workspace/18w-work/data/cache_full5_v2.npz`+`~/workspace/18w-work/bs_aligned_v2.npz`+`~/workspace/18w-work/data/fin_bs.parquet`；62引擎沿4136/4103、财报门沿4102/4049口径；表内数字从 output.txt 复制；已实跑）

## 规格（写死，不扫阈值选优）

- 预定邻域网格：价格门槛 {2.5, 3.0, 3.5}（3元±0.5）× 财报门 {无门, netProfit≥0, epsTTM≥0} = 9格，全报。价格门槛进入 elig（Cf≥门槛），分位宇宙与冷门三过滤随门槛重算；其余冻结（冷门三过滤：20日涨幅分位>0.6＋20日均成交额分位≤0.2＋相对60日高回撤分位≤0.2）。
- 财报门沿4102/4049：fin_bs（110761行、3397/3446股），pubDate对齐、无已知值剔除；无扣非字段。基线格(3.0,无门)复现2.7307、(3.0,netProfit≥0)候选4158/中位2.6516与4102逐字一致，口径无漂移。
- 试验计数：9格预定邻域描述。最高格是9格中事后最高者，挑它等于新增一次选优试验且未经多重校正/分半验证，本项明确不挑、不报过线；formal_pass=0写死。

## 结果（output.txt原样节选，扣0.5%）

```
FUNNEL price_floor=2.5 cand_raw_total=8779 cand/day_median=4.0 burst_days_gt20=46/1430 elig/day_median=2934
CELL price_floor=2.5 fin_gate=none candidates=6426 entries_per_seed_median=920 term_median_cost005=2.8979 p10=2.2131 p90=3.6780 dd_median=-0.2561
CELL price_floor=2.5 fin_gate=netProfit>=0 candidates=4256 entries_per_seed_median=833 term_median_cost005=3.3970 p10=2.8000 p90=4.0732 dd_median=-0.2004
CELL price_floor=2.5 fin_gate=epsTTM>=0 candidates=4115 entries_per_seed_median=810 term_median_cost005=3.4029 p10=2.5889 p90=4.5346 dd_median=-0.2106
FUNNEL price_floor=3.0 cand_raw_total=8425 cand/day_median=4.0 burst_days_gt20=42/1430 elig/day_median=2856
CELL price_floor=3.0 fin_gate=none candidates=6258 entries_per_seed_median=914 term_median_cost005=2.7307 p10=2.1614 p90=3.7849 dd_median=-0.2797
REPLICA_OK 62 baseline cell (3.0,none)=2.7307
CELL price_floor=3.0 fin_gate=netProfit>=0 candidates=4158 entries_per_seed_median=825 term_median_cost005=2.6516 p10=2.2371 p90=3.3301 dd_median=-0.2198
CELL price_floor=3.0 fin_gate=epsTTM>=0 candidates=4055 entries_per_seed_median=811 term_median_cost005=2.7502 p10=2.2239 p90=3.9080 dd_median=-0.1991
FUNNEL price_floor=3.5 cand_raw_total=8082 cand/day_median=4.0 burst_days_gt20=39/1430 elig/day_median=2764
CELL price_floor=3.5 fin_gate=none candidates=6020 entries_per_seed_median=913 term_median_cost005=2.3297 p10=2.0829 p90=3.0614 dd_median=-0.2848
CELL price_floor=3.5 fin_gate=netProfit>=0 candidates=4033 entries_per_seed_median=823 term_median_cost005=2.3238 p10=1.9757 p90=2.6403 dd_median=-0.2161
CELL price_floor=3.5 fin_gate=epsTTM>=0 candidates=3947 entries_per_seed_median=812 term_median_cost005=2.2271 p10=1.8023 p90=2.8652 dd_median=-0.2111
formal_pass=0 (parameter-neighborhood descriptive audit only; no threshold scan for selection, downgrade observation)
```

读法：①价格门槛方向单调且幅度不小——无门列2.8979（2.5元）→2.7307（3.0元）→2.3297（3.5元），±0.5元邻域内终值中位摆动约±0.17~-0.40，基线3元不是邻域平台中心、更像斜坡上一点，参数稳健性弱；这同时意味着「放宽到2.5元更好」是事后读数，不得据此改门槛（2.5元档含更多低价股，*ST/退市与滑点风险未核实，且未经分半/五线）。②财报门效应不稳定、随价格门槛翻转：2.5元档加门大幅升（2.8979→3.3970/3.4029），3.0元档近乎中性（2.7307→2.6516/2.7502，与4102「不亏门终值低于基线」一致），3.5元档加门降（2.3297→2.3238/2.2271）；交互翻转说明财报门不是可迁移的稳健增益，最高格(2.5,epsTTM≥0)=3.4029只作邻域描述、不作候选。③回撤中位加财报门后普遍变浅（无门-0.2561/-0.2797/-0.2848 → 加门-0.1991~-0.2198），但终值方向不一致，回撤改善不单独构成采用理由。④候选数随门槛收紧单调减少（无门6426→6258→6020；加门后3947~4256），爆发日46/42/39天，漏斗无异常断裂。

## 未核实与边界

- 沿用4102/4136边界：财报为当前快照、重述回写泄露未核实；pubDate无盘中时刻；无扣非字段；面板日收益连乘（|日收益|>25%置0）、精确复权/分红未核实；封涨/跌停近似、真封单未核实；真实滑点未核实（纸面0/30）。
- 本项未算两段/逐年/周t/对照/样本外（表中标未核实），邻域格间差值无显著性检验；九格为同一样本描述，最高格未经代码末位奇偶分半与五线判定，按报告门槛不得报过线。
- 不换网格、不加密价格步长、不扫财报阈值救活；formal_pass=0，未过线只写文件、降级观察。

formal_pass=0
