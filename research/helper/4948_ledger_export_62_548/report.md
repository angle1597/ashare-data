# 4948 62/548 逐笔台账导出层落地（续4944）

机制一句：逐笔台账是三段重算与纸面跟踪的最小输入，本项不改冻结规则、只把本地可得源映射为定版 9 字段 CSV 并与既有汇总对账，缺字段留空不造数。

| P2 固定表 | 内容 |
|---|---|
| 样本 | 导出 ledger_all.csv 155 行 = 62:2 行 + 548:153 行（output.txt） |
| 区间 | 62 入场 2026-12-09（信号 2026-12-08）；548 入场日 2021-05-06..2026-11-02 |
| 宇宙/ST/退市 | 不适用/HOLD：本项只映射既有源，不重筛；点时 isST/sealed 附加字段源中无、未补（4944 缺口仍在） |
| 入离场 | 62：entry_price 直抄、exit_date=sell_date 2026-12-23（计划）、exit_price/net_ret 留空、status=paper_open；548：entry_date=date、entry_price=open、net_ret=r−0.005（r 为毛收益，脚本 COST=0.005）、signal_date/exit_date/exit_price 源无列留空、status=closed（defer_days 全 0） |
| 成本 0.25/0.5/1% | 548 事件 mean_net 0.0322/0.0297/0.0247、med_net 0.015/0.0125/0.0075（毛 r 重算，非篮子终值）；62 无 net_ret 不适用 |
| 终值中位 p10 p90 | 不适用：导出项不跑回测，不复述既有终值；formal_pass=0 |
| 回撤 | 不适用，未核实 |
| 两段 | 不适用：待台账补齐 signal/exit 后按 4932 预注册跑 |
| 逐年 | 不适用 |
| 周 t | 不适用：无逐周收益构造 |
| 对照差 t | 不适用 |
| 滚动 OOS | 不适用：无拟合对象 |
| 结论一句 | 548 导出 153 行与 funnel/grids/audit/奇偶分半五项对账全对上，62 仅导出纸面首批 2 行、历史 675 笔无逐笔文件 HOLD；formal_pass=0 |

## 对账明细（数字出自 output.txt）

- **62**：candidates.csv 2 数据行 = candidates.json 2 条 = 导出 2 行（001234 入场 19.72、002999 入场 5.11，信号 2026-12-08、入场 2026-12-09、计划卖出 2026-12-23）；candidates_pool.csv 3 行是池非入选、不入台账。字段非空：除 exit_price/net_ret 为 0 外其余 7 字段均 2/2。
- **62 缺口**：selected_version.json 历史回测 ntr=675（0.5% 成本），本地无历史逐笔文件，2 行只是纸面首批；历史全期台账 HOLD，须给原脚本加导出层重跑——本项不复跑（原 run.py 会覆写 candidates/report 且面板止于 2026-12-09，防污染冻结产物）。
- **548 对账1 funnel**：signal 183 − skips 合计 30（st_en 12、sealed 1、lowprice 17、其余 0）= 153 = 导出行数。
- **548 对账2 grids**：A_hold5.event.n=153 = 导出行数；B_hold10_diag.event.n 同为 153（同事件集不同持有期，本台账只导 A_hold5，B 档逐笔未导）。
- **548 对账3 audit**：548b audit.events=153、signal=183、skips 合计 30，均对上。
- **548 对账4 net 口径**：net_ret=r−0.005 重算 mean_net 0.0297、med_net 0.0125、hit 0.634，与 json A_hold5.event 三项全相等——证 r 为毛收益、0.5% 成本口径无误（解 4944「r 口径未核实」）。
- **548 对账5 奇偶分半**：代码末位奇 90 / 偶 63，与 json split_half odd.n=90、even.n=63 相等。
- **548 完整性**：重复 (code,entry_date)=0；defer_days 分布 {0:153}；字段非空 candidate_id/code/entry_date/entry_price/net_ret/status_label 均 153/153，signal_date/exit_date/exit_price 均 0/153。

## 缺口（不造数）

1. 548 signal_date（季报 pubDate）、exit_date（t+4 交易日）、exit_price 源 CSV 无列，留空；exit_price=open×(1+r) 可推导但非源值、不填，须原脚本导出层补齐后三段重算才可跑。
2. 62 历史 675 笔逐笔缺失（见上），纸面 2 行 exit_price/net_ret 待 2026-12-23 卖出后回填。
3. 附加五字段（gross_ret/cost_rate/slot_weight/isST_entry/sealed_entry）本项未导：548 gross 可由 net+0.005 还原但未单列，isST/sealed 点时值源中无、fail-closed 不填假值。
4. 试验数：新策略参数 0、映射规则 2 套（62/548 各一）、对账 7 项（62 两项、548 五项）全过。

## 交付与复跑

- 文件：`run.py`、`output.txt`、`ledger_62.csv`（2 行）、`ledger_548.csv`（153 行）、`ledger_all.csv`（155 行），9 字段 `candidate_id,code,signal_date,entry_date,entry_price,exit_date,exit_price,net_ret,status_label`。
- 复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-0957-1216/4948_ledger_export_62_548 && python3 run.py | tee output.txt`（只读本地源、只写本目录三份 ledger CSV）。
