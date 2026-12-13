# 2115 竞价滑点记录器补齐：09:31首分钟抽取+W4逐腿20字段记录器（2026-12-14）

## P2固定表（口径：按2110缺口补脚本、1665预注册字段/公式原样、模拟快照干跑验收；只交付脚本，不装工作流、不真抓取、不联网、不下单；W4单独分层、不并入62主判）

| 格 | 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周t | 对照组差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 本项记录器干跑（W4层） | 真实纸面样本0笔；模拟构造腿10条（有效5/缺失5，代码600000为构造示例、非真实行情） | 模拟leg_date=2026-12-14（构造） | 不适用（无真实样本、无回测）；记录器本身不做ST/退市过滤，判定层剔除沿1665口径、未核实 | 逐腿四价：signal_price前收/auction_price09:25/first_min_price09:31首分钟/close_price收盘，沿1665 | 不适用（无回测、无成交） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无回测） | 不适用（无对照组；不借62的0.15%判死线判W4） | 不适用（模拟干跑非样本外；真实滑点未核实） | 2110两缺口已补脚本并干跑验收通过（机检35/35），但实时09:25工作流仍未装、未真抓取、W4自身判死线1665未给（未核实），只记录不判定、不宣称过线 |

可复跑命令：`cd research/helper/2115_任务 && python3 run.py > output.txt 2>&1`（模拟快照干跑：20字段齐全性/滑点手算/缺失处理/首分钟抽取定义/CSV防重/汇总手算/无网络import机检；不联网、不抓取）

机检结果（output.txt原样）：`SUMMARY checks=35 pass=35 fail=0`；`READINESS first_min_extractor=YES(bar_close_end/start+last_trade) w4_leg_recorder_20fields=YES live_workflow_installed=NO real_fetch=NO w4_own_kill_line_in_1665=NO_unverified`。

## 交付物

| 文件 | 内容 |
|---|---|
| `recorder.py` | 记录器本体（仅标准库argparse/csv/json/math/os/sys，无网络import，机检`recorder_no_network_imports`）：`extract_first_min()`首分钟抽取、`build_leg()`逐腿20字段行、`summarize()`1665汇总全报、`write_csv()`追加写CSV（表头校验+leg_id防重）、CLI `--input snapshot.json --output legs.csv`（本地文件进出） |
| `run.py` | 干跑验收：10条模拟构造腿→20字段CSV打印+35项checks（期望值手算独立写死） |
| `output.txt` | run.py真实输出原样 |

## 口径（沿1665/2110，不新设阈值）

- 20字段表头原样：`trade_id,leg_id,strategy_id,signal_date,leg_date,side,code,signal_price,auction_price,auction_source,first_min_price,first_min_source,close_price,price_source,dev_auction_signal_pct,dev_close_first_pct,slippage_pct,valid_flag,missing_reason,notes`（机检`fields_20_exact_order`+每行20键同序）。
- 首分钟价定义二选一、逐腿标注于`first_min_source`、不混用：`bar_close`=09:31首根1分钟bar收盘价（bar以结束时刻09:31标记，1665口径，默认`bar_label=end`）；源以起始时刻标记时须显式声明`bar_label=start`才取09:30标记bar，不声明时09:30标记bar不被误当首分钟价（机检`bar_label_end_default_rejects_0930_only`）——这是防HF历史线`hm=="09:30"`口径与1665口径静默混用的硬闸。`last_trade`=09:30:00≤t<09:31:00最后一笔（09:31:00整的逐笔不取，机检`last_trade_at_093100_excluded`）。无目标bar/无逐笔→缺失，不拿相邻分钟冒充（机检`missing_first_min_price_blank_not_adjacent_bar`）。
- 滑点公式沿1665：买`(first_min-auction)/auction*100`、卖`(auction-first_min)/auction*100`，带符号不截断（有利偏差记负，机检`favorable_negative_not_truncated`=-0.2000%）、全精度存CSV。`dev_auction_signal_pct=auction/signal-1`、`dev_close_first_pct=close/first_min-1`按1665原式（比值形式、非×100，记录用不判死）。
- 缺失处理沿1665，优先级：`sealed_limit/suspended/not_executed`（status显式传入）> `missing_auction` > `missing_first_min` > `anomaly_price`（任一价≤0/非有限）；一律`valid_flag=0`、`slippage_pct`留空、不插补、不用日线open/close冒充（5类各一模拟腿机检全过）。`signal_price/close_price`缺失只使对应dev留空+notes留痕，不使滑点腿失效（1665只规定竞价/首分钟缺失失效）。
- 输入校验：side非buy/sell、code非6位、status未知→抛ValueError拒绝记录（不静默吸收）。
- 汇总`summarize()`沿1665全报：有效/买/卖/缺失腿数、缺失率、滑点中位/p75/p90（线性插值分位数）/均值、>0.10%与>0.20%占比、买/卖中位、绝对值中位；**不输出判定**——W4自身判死线/样本门槛1665未给（未核实），verdict固定`record_only_no_w4_kill_line_in_1665_unverified`，不借62的0.15%/30腿线（机检`summarize_no_verdict_no_62_kill_line`）。

## 干跑验收结果（模拟构造数，非真实行情）

- 10条模拟腿：有效5（买4卖1，滑点0.5181/0.5000/-0.2000/0.4145/0.3109%，手算逐项吻合）、缺失5（missing_auction/missing_first_min/sealed_limit/suspended/anomaly_price各1）；汇总中位0.4145%、p75=0.5000%、p90=0.5109%、缺失率0.5，手算吻合。以上数字仅验脚本算术，不代表任何真实滑点水平（未核实）。
- CSV往返表头/行数、重复leg_id追加拒绝、CLI JSON→CSV均机检通过。

## 仍未就绪（本项范围外，不冒充完成）

- 实时09:25竞价快照工作流未装（2110缺口，本项按任务要求不装工作流、不真抓取）；记录器只吃调用方已取得的快照JSON，采集层403/429停采逻辑不在本脚本内、由采集方按1665判停线执行。
- 真实数据源的首分钟bar标记方式（end/start）与可达性未核实：接入时须先用真实快照核对bar时间戳口径再显式选`bar_label`，同一样本内不换。
- W4自身判死线/样本门槛仍未核实（1665未给）：定线须新编号预注册、在看到W4滑点数据前固定；此前W4腿只记录不判定。

## 结论

2110指出的首分钟抽取与W4逐腿记录器两缺口已补齐为可复跑脚本（`recorder.py`+干跑`run.py`，机检35/35），字段/公式/缺失处理与1665预注册一致；未装工作流、未真抓取、真实滑点与W4判死线仍未核实，只记录不判定、不宣称过线。
