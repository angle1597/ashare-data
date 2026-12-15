# HELPER_TODO 4834：公告窄门189条去重池入场日清单冻结（续4829）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 去重池189条（已核实188＋provisional 1；已核实唯一代码127个）；上游窄门372条 | signal_date 2026-12-07..2026-12-15（已核实）＋2026-12-16 provisional；notice_date 2026-12-07..2026-12-16；12-01..12-06公告缺口0行未核实 | raw为爬虫主板口径；统一标准要求主板、含退市、剔真实ST（点时isST缺失fail-closed），本项未复核ST/退市，未核实/HOLD | 未核实/HOLD（只冻结signal_date清单，不测收益；provisional 1条不得作入场日；T+1/涨跌停/封板可买性未核实） | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 189去重池复刻与4829一致并冻结entry_list.csv（188已核实＋1 provisional隔离），formal_pass=0 |

## 机制：为何可能10日涨50%（买方与强制流，先于计数）

- 窄门六类共同点是公告制造了**可预见的买方或强制流**，而非单纯利好叙事：回购方案（buyback）/增持计划（increase）是公司或大股东的真金买盘，金额与期限在正文（本项只有标题，未核实），执行期买盘相对流通盘够大时可托住并推高价格；控股权变更（ctrl_change）/资产重组（restructure）引入新实控人或资产注入预期，游资与机构抢筹低流通盘可形成连续涨停的强制追价，卖方惜售放大涨幅；重大合同/中标（contract）改变收入预期、业绩预增扭亏（earn_up）改变估值锚，触发机构调仓买入。
- 10日+50%需要买盘相对流通盘足够大且卖方惜售：低位冷票＋小流通＋事件金额大才可能；标题与signal_date本身不含金额/比例/流通盘，不能据此选股。冻结入场日清单的意义只是把披露时点正确映射到可交易日（盘前披露当日、盘中/盘后及非交易日披露下一交易日）并固定去重口径，避免后续预注册检验用错位入场日或事后挑样本；历史证据亦不支持无条件买入（公告窄口两格0/5、0/5，见 topic-ann-narrow，沿4829），本项不产生买入信号、不测收益、不扫参。

## 口径（复刻4829，未改口径）

- raw：`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`，14682行，notice_date 2026-12-07..2026-12-16；2026-12-01..2026-12-06 raw中0行，该段窄门增量**未核实**，不得当作0事件（沿4829）。
- classify：原样 import `~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py` 的 `match/stage_of/parse_ts/bucket`，未改规则、未扫参；原日历止2026-12-08。
- 日历延长（沿4829）：本地日线已核实交易日至2026-12-15（新增12-09/10/11/14/15；日线2319620行、2023-12-12..2026-12-15，12月逐日行数见 output.txt）；2026-12-16为周三（周历推断），日线中无此日，是否交易日/节假日**未核实**，仅作provisional日历尾。
- bucket逻辑逐字复刻classify：披露<09:15为pre、09:30-15:00为intra、其余post，非交易日披露强制post；pre且为交易日signal=披露日，否则signal=下一交易日。仅把日历换成延长版。
- 去重池：双源规范化标题去重（4829审计口径逐字复刻：标题去「公司名：」前缀及空白/标点后，按 code＋规范化标题＋notice_date 去重，keep=first）。注意同代码同类同signal_date可保留多行（标题不同，如entry_list中603213 restructure 2026-12-15有3行），清单按条冻结、不按代码合并；后续入池若按代码计须另行预注册合并规则，不得事后挑。
- 统一标准注明：主板、含退市、剔真实ST（点时isST缺失fail-closed）、T+1、涨跌停、成本0.25/0.5/1%、按周t、两段、对照组、滚动OOS——本项只冻结清单不测收益，上述收益项全部未核实/HOLD，formal_pass=0，不报过线。

## 复刻4829核对（脚本输出）

- classified去重前372、去重（art_code+code）后372，与4829一致（match=True）；六类 ctrl_change 38 / earn_up 0 / buyback 92 / increase 56 / contract 60 / restructure 126，与4829一致。
- 原日历signal空294/372（calendar_last_orig=2026-12-08），与4829一致；延长日历后372条signal分布 12-07:12、12-08:66、12-09:50、12-10:57、12-11:27、12-14:94、12-15:64、12-16:2（provisional），已核实370＋provisional 2，与4829一致。
- 去重池189条（match=True），signal状态已核实188、provisional 1，分布12-07:6、12-08:33、12-09:26、12-10:29、12-11:15、12-14:47、12-15:32、12-16:1，与4829逐项一致，无差异。

## 冻结清单（脚本输出，entry_list.csv）

- 文件 `entry_list.csv`：189行＋表头，列 code/class/signal_date/status，按 signal_date、class、code 排序；回读校验189行、verified 188、provisional 1，signal分布与上一致。
- 已核实188条日期分布：2026-12-07:6、12-08:33、12-09:26、12-10:29、12-11:15、12-14:47、12-15:32；唯一代码127个（189池唯一代码128个）；bucket post187/pre1；stage other97/plan62/progress18/done11（stage仅描述，未作筛选）。
- 已核实188条按类：ctrl_change 19 / earn_up 0 / buyback 46 / increase 27 / contract 30 / restructure 66（189池含provisional后 increase 28，其余同）。
- 六类×signal_date矩阵（已核实188）：

| 类别 | 12-07 | 12-08 | 12-09 | 12-10 | 12-11 | 12-14 | 12-15 | 合计 |
|---|---|---|---|---|---|---|---|---|
| ctrl_change 控股权变更 | 0 | 1 | 1 | 3 | 0 | 12 | 2 | 19 |
| earn_up 业绩预增/扭亏 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| buyback 回购方案 | 0 | 14 | 5 | 6 | 6 | 10 | 5 | 46 |
| increase 增持计划 | 3 | 6 | 1 | 6 | 2 | 5 | 4 | 27 |
| contract 重大合同 | 0 | 4 | 4 | 2 | 3 | 8 | 9 | 30 |
| restructure 资产重组 | 3 | 8 | 15 | 12 | 4 | 12 | 12 | 66 |
| 合计 | 6 | 33 | 26 | 29 | 15 | 47 | 32 | 188 |

- provisional隔离1条：code 603311，class increase（增持计划），notice_date 2026-12-16，披露时刻2026-12-15 15:56:26（post），signal_date 2026-12-16，status=provisional。12-16是否交易日未核实前**不得作入场日**；若12-16实为休市，应顺延至其后首个已核实交易日（本项未核实）。清单中该行以 status=provisional 隔离标记，后续检验必须排除或待日历核实后另行冻结。

## 复跑

```bash
PYTHONPATH=~/workspace/.pylibs python3 run.py
```

真实输出原样见 `output.txt`，冻结清单见 `entry_list.csv`（脚本同目录生成）。

## 结论

一句：189条去重池复刻与4829逐项一致（372基线、188已核实＋1 provisional、日期分布全同），已核实188条按六类×signal_date计数并冻结entry_list.csv（ctrl19/earn0/buyback46/increase27/contract30/restructure66，唯一代码127），provisional 1条（603311增持计划、披露2026-12-15 15:56、signal 12-16未核实）隔离不得作入场日，不测收益不扫参，formal_pass=0。
