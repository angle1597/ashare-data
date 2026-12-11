# 449 EXACT+A95并行纸面记录器字段定版

## P2 固定表（历史背景沿用442，来源442 report/output，其源为438；本项无新回测，合成样本仅自测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周；纸面主判读EXACT满50笔成交 |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08；纸面自预注册日后首个交易日起，两臂起点净值均=1.0000 |
| 宇宙与ST/退市口径 | 主板3446口径；PIT非ST（t-1判定）；前收≥3元；退市股保留面板，退出无价/跌停顺延 |
| 入场与离场时点 | t-1精确涨停（EXACT）/R≥9.5%（A95）、t-2无同定义涨停、rp60≤0.5；t开盘∈[0.96,0.97]×前收买入；en+1收盘卖（T+1可执行），无价/跌停R≤-9.5%顺延；1万、100股整手、顺序free=exit+1 |
| 成本0.25%/0.5%/1%终值中位（历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423） |
| 最大回撤（中位，0.25%/0.5%/1%） | -0.2839/-0.3045/-0.3821 |
| 事件均值（历史EXACT） | n=220，毛+0.0135、净0.5% +0.0085，中位+0.007，胜率0.555，sd=0.0651 |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013 |
| 逐年 | 未核实（438/442未报逐年） |
| 按周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周） |
| 对照组（主板等权+同期随机）及差值t | 主板等权终值1.338、MDD -0.3055；同期随机对照终值/差值t未核实，纸面期同期记录 |
| 滚动样本外 | 无真滚动样本外；满50笔判读才是EXACT样本外判据 |
| 判别标准（满50笔） | 维持：净均值（0.5%）≥+0.40%且周t≥1.00→扩至100笔复判；退役：净均值≤0.00%或周t≤0.00；其余延长至100笔，100笔仍未达维持线则退役；不沿用A95终值3.6591 |
| 结论一句 | 记录器字段定版并自测通过（去重/双账/50笔判别13/13分支），纸面只记录不下单，种子未登记前不起跑。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261212-0657/449_exact_ledger && python3 run.py > output.txt 2>&1`

表内数字由 run.py 输出原样复制，见同目录 output.txt。

## 字段定版

- 逐笔账 `trades_template.csv`（29字段）：trade_id,arm,signal_id,entry_date,code,prev_close,open_ratio,entry_price,rp60,is_st_tminus1,lu_def,seed,n_candidates,selected,skip_reason,shared_signal,a95_only,exact_only,shares,notional,exit_date,exit_price,exit_deferred_days,gross_ret,net_ret_025,net_ret_05,net_ret_1,status。lu_def取EXACT精确涨停式/A95的R≥9.5%，逐笔写明禁混口径；status∈candidate/selected/open/closed/skipped_busy/not_selected，未成交候选也留行（漏斗可数）。
- 周账 `weekly_template.csv`（10字段）：week_end,arm,nav_025,nav_05,nav_1,weekly_ret_05,ew_weekly_ret,weekly_excess_05,n_closed_cum,n_open。两臂各一行/周，无成交周也写（收益0、净值不变），禁缺周。
- 判别快照 `judge_snapshot_template.csv`（16字段）：read_stage,read_date,n_exact_closed,n_a95_closed,exact_net_mean_05,exact_weekly_t_vs_ew,n_weeks,exact_nav_05,a95_nav_05,nav_ratio_exact_a95,net_mean_diff_exact_a95,weekly_excess_diff_t,a95_only_n,a95_only_net_mean_05,verdict,disadvantage_flag。只在满50/100笔各写一行判读，中途快照verdict只能RECORD_ONLY。

## 同日双信号去重规则

1. 信号身份 signal_id=entry_date_code。同日同码两臂都有=同一信号两条臂记录：shared_signal=1、a95_only=exact_only=0；两臂各计各的成交笔数，但两臂比较按配对处理，禁当独立样本翻倍计数。
2. 仅A95有→a95_only=1（单独成组报净均值，442）；仅EXACT有→exact_only=1（历史为0，字段保留，出现即查口径）。
3. 同臂同日同码重复行：保首行、其余丢弃并计数（自测dup_dropped=1）。
4. 同臂同日多候选且空仓：种子随机只选1笔，其余not_selected留行；种子须起跑前登记，seed为空记录器拒绝起跑（442）。两臂同一种子序列口径（seed|date|arm派生，逐笔记录seed与n_candidates可复现抽选）。
5. 臂忙（entry_date<free_from，free=exit+1）：当日该臂候选全记skipped_busy，不排队、不补买；同臂持仓重叠禁入账（校验exit>entry，T+1）。

## 净值双账与周超额

- 两臂独立净值，起点均1.0000，历史终值（尤其A95的3.6591）一律不带入；每臂内再分0.25%/0.5%/1%三本子账，主判0.5%。
- 净收益口径与438/442一致：net_ret_cost=gross_ret-cost，gross=exit_price/entry_price-1；平仓时净值乘(1+net_ret)，现金期收益0。
- 周收益=周末净值/上周末净值-1（以平仓入账周为准）；weekly_excess_05=臂周收益-主板等权周收益；周t=mean(excess)/(sd(excess,ddof=1)/sqrt(n_weeks))，周数<2或sd=0时t记未核实（None），禁填0冒充。
- 两臂比较：net_mean差、周超额差t（逐周配对差）、终值比nav_ratio、A95独有组净均值；EXACT净均值<A95且周超额差t<0只置disadvantage_flag=1记口径劣势，不单独触发退役（442）。

## 满50笔判别（与442逐项对齐，run.py judge()）

| 条件 | verdict |
|---|---|
| n_exact_closed<stage（50/100） | RECORD_ONLY（中途只记录不判，防可选停） |
| 满50且net_mean_05≥+0.40%且周t≥1.00 | MAINTAIN_TO_100 |
| 满100且同上 | MAINTAIN |
| net_mean_05≤0.00%或周t≤0.00 | RETIRE |
| 满50其余 | INCONCLUSIVE_EXTEND_100（不升格不退役） |
| 满100其余（未达维持线） | RETIRE |
| 净均值/周t缺失 | INSUFFICIENT_DATA_NO_READ（补齐周账再判，不算一次判读） |

边界含等号：net=+0.40%且t=1.00判维持，net=0或t=0判退役，自测已覆盖。

## 自测结果（合成小样本，output.txt原样）

- TEST dedup PASS dup_dropped=1 kept=5 shared_records=4 a95_only=000003 exact_only=0
- TEST select PASS seeded_pick=000003 reproducible=1 not_selected=2 busy_skipped=2 seed_gate=reject_empty
- TEST validate PASS good_errors=0 bad_errors=net_mismatch_net_ret_05,open_ratio_band,st_tminus1
- TEST dual_ledger PASS nav05_exact=1.024769 nav05_a95=0.978655 nav025_exact=1.032413 nav1_exact=1.009596 start=1.0000_each
- TEST weekly PASS excess=[0.01, -0.02, 0.03, 0.0] weekly_t=0.4804 n_weeks=4
- TEST compare PASS net_mean_diff=+0.013333 excess_diff_t=1.0000 nav_ratio=1.047120 a95_only_n=1 a95_only_net=-0.0450 disadvantage=0
- TEST judge PASS branches=13/13；ALL_TESTS PASS synthetic_only=1 paper_only=1 no_orders=1

合成数字仅验证函数，禁当市场结果引用。校验函数validate_trade另查：开盘带[0.96,0.97]、rp60≤0.5、前收≥3、t-1非ST、100股整手、notional≤1万、三成本净收益与毛收益一致、shared/only互斥。

## 未核实与边界

1. 抽选种子尚未登记（442要求起跑前登记），登记前不起跑；本项自测种子为占位符。
2. 竞价开盘带内真实成交价/滑点未核实，纸面成交价=开盘价假设须在判读时明示；EXACT为面板近似，官方涨停价未核实（442）。
3. 逐年、同期随机对照终值/差值t未核实，纸面期按本字段补记（随机影子组可复用trades字段、arm另标，判读时报）。
4. 418 W4台账/437真样本外累计表未拉取原文，本定版只对齐442冻结口径；若418/437字段与本表冲突，以442判据为准并在协调者推送时注明。

试验计数：本项0新回测、合成自测13判别分支+5组函数测试；预注册2臂、主判读1次（满50）+延长1次（满100）不变。未推仓库、未改HELPER_TODO。纸面研究，不构成投资建议。
