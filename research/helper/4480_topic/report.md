# 4480 市场状态（MA60上/下）分段后各候选表现（62爆发日变体＋548季报epsTTM负转正×低位冷票）

机制一句：若收益只在MA60上方出现且与等权市场同步，多半是beta暴露而非选股alpha；若MA60下方仍有正贡献且超同窗市场，才说明候选不纯靠顺风。本项只描述分段、不把状态做成买入信号、不改冻结规则，formal_pass=0。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 市场收益日1430（MA60上840/下590，上方占比0.5874）；62候选6258（上4099/下2159）、入场腿中位911/种子（上565/下346）、30种子；548事件153（上26/下127）、交易中位29/种子（上10/下19）、30种子；新试4格（2候选×2预定状态，不扫MA窗口） | 2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08 | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0 | 62：信号t-1、t收盘入场、持10日T+1、8槽、爆发日候选>20不进槽、封涨停不买/跌停顺延卖（近似）；548：pubDate后首交易日开盘买、持5日、单只1万整手顺序不重叠、开盘封死不买/跌停顺延卖；状态判定均用判定日收盘已知值（见下） | 基线62：0.25%/0.5%/1%=3.5975/2.7307/1.5725；548：2.0577/1.9259/1.6865；only-state反事实三档见下（62上2.9538/2.4222/1.6274、下1.6783/1.4865/1.1663；548上1.3101/1.2738/1.2039、下1.7781/1.6986/1.5495） | 62基线扣0.5% 2.7307 p10 2.1614 p90 3.7849（assert复现4471）；日历状态归属上2.2168/下1.2073。548基线1.9259 p10 1.7610 p90 2.4331（assert复现）；入场状态归属上1.1694/下1.6470。市场等权净值窗内终值1.3463（上日因子1.3919/下日0.9672） | 62基线回撤中位-0.2797；548基线-0.0730（分状态回撤未核实，only-state反事实未报回撤） | 62日历归属2021-23上1.2317/下1.2488，2024-26上1.8043/下0.9632；548入场归属2021-23上1.1857（10事件）/下1.1019（76），2024-26上0.9862（16）/下1.4635（51）；市场2021-23上1.0876/下1.1050，2024-26上1.2798/下0.8753 | 62上：1.0898,1.0646,1.0747,1.2825,1.3240,1.0859（逐年全>1）；62下：1.1002,1.1164,1.0211,0.8824,1.2585,0.8718。548上：1.2137,0.9491,1.0294,1.0000,0.9763,1.0101（2022/2023各1事件、2024零事件，薄格勿读）；548下：0.9741,1.1141,0.9818,1.1193,1.1365,1.1545 | 62全1.819（302周），上2.100（177周）、下0.329（125周），同期市场周t上0.717/下0.254；548全3.009（38周），上1.748（14周-状态组）、下2.657（25组） | 无随机对照，改报对等权市场超额t：62日超额t全1.793、上1.725、下0.839，beta全0.759（corr0.697）、上0.946、下0.614；548事件超额t全1.688、上0.035（均值超额0.0003）、下1.734（均值超额0.0100），事件beta上0.985/下1.316 | 不适用（同一样本描述分段，无真样本外；状态定义预定但分段结论本身是样本内观察，滚动样本外未核实） | 两候选状态画像相反且都不是纯beta、也不是状态无关：62收益集中在MA60上方日历日（尤其2024-26）且beta高，但下方腿单笔均值与上方接近；548事件八成在MA60下方、超额全在下方，上方事件超额≈0纯beta；且only-好状态反事实两候选都低于基线，事后挑状态作买入信号在本样本内就亏复利，不采纳，formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1927-1215/4480_topic && python3 run.py > output.txt`（已实跑exit=0，约12秒；只读本地18w-work面板+fin_bs） |

## 市场指数口径（写清，预定不扫）

- 无已核实的指数序列入面板，故用**面板主板等权净值**作同宇宙beta参照：日收益＝主板且当日成交股的Rc均值（Rc同4471：前收填充收益、|日收益|>25%置0），NAV连乘；MA60＝NAV近60日均值（含当日）。它不是上证/沪深300，日再平衡、无成本、不可投资、小盘倾斜、停牌股当日不入均值——只回答「相对同宇宙等权盘面」的问题，不冒充官方指数。
- 状态point-in-time：state[t]=above iff NAV[t]>MA60[t]，收盘后才知道。62信号t-1、t收盘入场，用state[t-1]；548入场t开盘，用state[t-1]；62日收益归属用state[t-1]；62周收益按上周末state分类。无未来函数，但MA60本身滞后（2021-23市场下方日因子1.1050反而高于上方1.0876，状态≠当日涨跌）。
- 窗口市场：终值1.3463，上方840日因子1.3919（日均+0.00046、t=1.172），下方590日因子0.9672（日均+0.00006、t=0.099，对数因子<1含波动拖累）。

## 分段口径（两类归属不混读）

- 62终值贡献＝**日历状态归属**：逐种子日对数收益按state[t-1]求和取exp，逐种子精确乘法分解、跨种子报中位（中位之间不可乘：2.2168×1.2073≠2.7307）。持仓可跨状态，入场在下方、赚钱在上方日的收益记上方。另报**入场状态腿统计**与only-above/only-below反事实（跳过另一状态入场，槽位占用与RNG抽选随之改变，非可加分解）。
- 548终值贡献＝**入场状态归属**：逐种子按入场state[t-1]把交易因子连乘，逐种子精确分解、空集=1、跨种子中位。另报only-state反事实（跳过后顺序不重叠的阻挡关系改变，非可加）。
- 周t：62＝中位权益曲线周对数收益按上周末状态分；548＝事件净收益（r-0.5%）按(ISO周,入场状态)等权均值t。beta：62日收益（中位曲线）对市场日收益回归；548事件净收益对同持有窗市场收益（NAV[exit]/NAV[entry-1]-1，入场开盘对前收近似对齐）回归。超额t未做聚类校正，事件/日收益相关会高估显著性，只作描述。

## 结果（output.txt节选，数字原样，note字段略）

```
MARKET ew_mainboard_nav MA60_at_window_start=1.0292 NAV_start_close=1.0249 NAV_end=1.3797 term_window=1.3463 ret_days=1430 above_days=840 below_days=590 above_share=0.5874
MARKET_STATE above days=840 mean_daily_ret=0.00046 factor_exp_sumlog=1.3919 daily_t=1.172
MARKET_STATE below days=590 mean_daily_ret=0.00006 factor_exp_sumlog=0.9672 daily_t=0.099
CAND62 total=6258 cand_days=1182 cand_above=4099 cand_below=2159 cand_days_above=750 cand_days_below=432
REPLICA_OK 62 baseline=2.7307 term_c025=3.5975 term_c10=1.5725
ONLY62 above term_c025=2.9538 term_c05=2.4222 term_c10=1.6274 p10_c05=2.0310 p90_c05=2.7446 legs_med=625
ONLY62 below term_c025=1.6783 term_c05=1.4865 term_c10=1.1663 p10_c05=1.3173 p90_c05=1.6218 legs_med=396
ATTRIB62 2021-2026 factor_med=2.7307 above_factor_med=2.2168 below_factor_med=1.2073 above_days=840 below_days=590
ATTRIB62 2021-2023 factor_med=1.5217 above_factor_med=1.2317 below_factor_med=1.2488 above_days=439 below_days=287
ATTRIB62 2024-2026 factor_med=1.7811 above_factor_med=1.8043 below_factor_med=0.9632 above_days=401 below_days=303
LEGS62 above legs_pooled30seeds=16948 legs_per_seed_med=565 leg_factor_mean=1.0111 leg_factor_med=0.9992 win_rate=0.4966 mean_net_ret=0.0111
LEGS62 below legs_pooled30seeds=10394 legs_per_seed_med=346 leg_factor_mean=1.0099 leg_factor_med=1.0040 win_rate=0.5284 mean_net_ret=0.0099
WEEK62 above week_t=2.100 nweeks=177 mean_wk_logret=0.00502 market_week_t=0.717 market_mean_wk_logret=0.00131
WEEK62 below week_t=0.329 nweeks=125 mean_wk_logret=0.00093 market_week_t=0.254 market_mean_wk_logret=0.00078
BETA62 all beta_vs_ew=0.759 corr=0.697 n_days=1430 strat_mean_daily=0.00081 mkt_mean_daily=0.00030
BETA62 above beta_vs_ew=0.946 corr=0.745 n_days=840 strat_mean_daily=0.00103 mkt_mean_daily=0.00046
BETA62 below beta_vs_ew=0.614 corr=0.664 n_days=590 strat_mean_daily=0.00049 mkt_mean_daily=0.00006
EXCESS62 all mean_daily_excess=0.00051 excess_t=1.793 n_days=1430
EXCESS62 above mean_daily_excess=0.00057 excess_t=1.725 n_days=840
EXCESS62 below mean_daily_excess=0.00042 excess_t=0.839 n_days=590
EVENTS548 total=153 days=69 events_above=26 events_below=127 days_above=22 days_below=47
REPLICA_OK 548 baseline=1.9259 term_c025=2.0577 term_c10=1.6865
ONLY548 above term_c025=1.3101 term_c05=1.2738 term_c10=1.2039 p10_c05=1.2738 p90_c05=1.2813 trades_med=12
ONLY548 below term_c025=1.7781 term_c05=1.6986 term_c10=1.5495 p10_c05=1.5284 p90_c05=2.2481 trades_med=20
ATTRIB548 2021-2026 factor_med=1.9259 above_factor_med=1.1694 below_factor_med=1.6470 events_above=26 events_below=127
ATTRIB548 2021-2023 factor_med=1.3065 above_factor_med=1.1857 below_factor_med=1.1019 events_above=10 events_below=76
ATTRIB548 2024-2026 factor_med=1.4433 above_factor_med=0.9862 below_factor_med=1.4635 events_above=16 events_below=51
EV548 above events=26 trades_per_seed_med=10 mean_net_ret=0.0131 med_net_ret=0.0103 win_rate=0.6538 mean_mkt_same_window=0.0129 mean_excess=0.0003 beta_vs_ew_window=0.985 corr=0.465
EV548 below events=127 trades_per_seed_med=19 mean_net_ret=0.0330 med_net_ret=0.0175 win_rate=0.6299 mean_mkt_same_window=0.0230 mean_excess=0.0100 beta_vs_ew_window=1.316 corr=0.508
WEEK548 above week_t=1.748 nweek_state_groups=14 mean_wk_net=0.0181
WEEK548 below week_t=2.657 nweek_state_groups=25 mean_wk_net=0.0422
EXCESS548 above mean_event_excess=0.0003 excess_t=0.035 n_events=26
EXCESS548 below mean_event_excess=0.0100 excess_t=1.734 n_events=127
formal_pass=0 (market-state MA60 segmentation descriptive audit only; frozen paper-only candidates unchanged, no state filter adopted)
```

读法：

1. **62：顺风放大、非纯beta，但近期靠上方日。** 日历归属上2.2168/下1.2073，上方日逐年全>1；beta全0.759、上方0.946（corr0.745），与等权盘面高度同步——把62当「与市场无关的选股」是错的。但入场腿单笔均值上1.0111/下1.0099接近、下方胜率0.5284还高于上方0.4966，日超额两状态都为正（上t=1.725/下0.839），说明下方入场本身不差，日历差距主要来自上方日更多（840对590）、候选更多（4099对2159）、市场漂移与复利。分段看结构在变：2021-23下1.2488≈上1.2317，2024-26上1.8043/下0.9632，近段收益几乎全在上方日、下方日拖累（2024下0.8824、2026下0.8718），与62在2026衰减的既有记录同向。周t上2.100/下0.329也指向同一集中。
2. **548：逆风入场、超额全在下方，上方事件是纯beta。** 事件127/153在MA60下方（低位冷票构造使然），入场归属下1.6470/上1.1694；下方事件均值净收益0.0330对同窗市场0.0230、超额0.0100（t=1.734），上方事件0.0131对0.0129、超额0.0003（t=0.035）——上方那26个事件赚的就是盘面的钱。但下方beta=1.316>1，下方超额里混着「弱市后反弹」的放大beta，不能全记alpha；且下方同窗市场均值本身+2.30%，548本质是弱状态里下注反弹。2024-26上方归属0.9862（16事件）已转负贡献，逐年上方格多为1~10事件的薄格，不可读成规律。
3. **不可事后挑状态作买入信号——本样本内直接证伪。** only-上方62终值2.4222<基线2.7307，only-下方548终值1.6986<基线1.9259：哪怕状态判定是point-in-time、且挑的是事后看更好的那一侧，跳过另一侧入场都因少交易/少复利而更差。状态过滤若要采纳，等于新增一条择时规则，须走预注册＋五线＋代码末位奇偶分半，且要计whipsaw反复穿越、现金闲置、换手成本——本项一概未测，不采纳、不报过线。

## 未核实与边界

- 等权净值是同宇宙构造参照，非官方指数；换成沪深300/中证全指状态划分会不同，未核实、不另扫指数与MA窗口（扫了就是新增选优试验）。
- 沿用4471边界：财报当前快照重述回写泄露未核实、pubDate无盘中时刻、面板日收益连乘（|日收益|>25%置0）精确复权/分红未核实、封涨/跌停近似真封单未核实、真实滑点未核实（两候选纸面均0样本推进中）。
- 分状态回撤、状态切换次数/whipsaw成本、现金利息均未核实；超额t未聚类校正；548上方格事件薄（26个、逐年0~10个），62日历归属与入场归属口径不同不可互相替代。
- 本项4格为预定描述分段，无多重校正；任一状态格未经五线＋代码末位奇偶分半，按报告门槛不得报过线。正式主线仍0，两候选paper-only冻结规则不变。

formal_pass=0
