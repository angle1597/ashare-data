# HELPER_TODO 4823：公告raw 12月14682条分类补齐（续4820）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| raw 14682条，窄门六类372条（双源去重审计189条） | notice_date 2026-12-07..2026-12-16；12-01..12-06缺口0行未核实 | raw为爬虫主板口径（未在本项复核ST/退市，未核实） | 未核实/HOLD（只分类计数，不测收益；classify日历止2026-12-08，signal_date为空294/372） | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 六类增量已按原classify口径补齐计数，formal_pass=0 |

## 机制：为何可能10日涨50%（买方与强制流，先于计数）

- 窄门六类共同点是公告制造了**可预见的买方或强制流**，而非单纯利好叙事：回购方案/增持计划是公司或大股东的真金买盘（金额与期限在正文，本项只有标题，未核实）；控股权变更/资产重组引入新实控人或注入资产预期，游资与机构抢筹低流通盘可形成连续涨停的强制追价；重大合同/中标改变收入预期、业绩预增扭亏改变估值锚，触发机构调仓买入。
- 10日+50%需要买盘相对流通盘足够大且卖方惜售：低位冷票+小流通+事件金额大才可能；标题计数本身不含金额/比例/流通盘，不能据此选股。历史证据亦不支持无条件买入（公告窄口两格0/5、0/5，见 topic-ann-narrow），本项只补齐增量计数供后续预注册检验，不产生买入信号。

## 口径与数据

- raw：`~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`，14682行，notice_date 2026-12-07..2026-12-16，双源 em 7367 + cninfo 7315。
- classify：原样 import `~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py` 的 `match/stage_of/parse_ts/bucket`（标题关键词+优先级 ctrl_change>restructure>earn_up>buyback>increase>contract，去重 art_code+code），未改规则、未扫参。
- 既有 classified 最新月 2026-11：661行，announce_max 2026-11-30、signal_max 2026-12-01；下表即相对该时点的12月增量。
- **缺口**：2026-12-01..2026-12-06 raw 中 0 行，该段窄门增量**未核实**，不得当作0事件。
- **双源重复**：同一公告 em/cninfo 各一行且 em 标题带「简称:」前缀，原 classify 去重（art_code+code）不合并双源，故372条约双计；规范化标题审计去重（code+去前缀标题+notice_date）为189条。两口径并列，后续入池须先定去重口径。
- classify 交易日历止 2026-12-08，372条中 signal_date 为空 294 条；补日历前不可直接生成入场日。

## 六类增量计数（脚本输出）

| 类别 | classify口径 n | 双源去重审计 n | stage分布（classify口径） | 来源 em/cninfo |
|---|---:|---:|---|---|
| ctrl_change 控股权变更/实控人变更 | 38 | 19 | plan22/progress6/other8/done2 | 19/19 |
| earn_up 业绩预增/扭亏 | 0 | 0 | - | - |
| buyback 回购方案 | 92 | 46 | plan44/other48 | 46/46 |
| increase 增持计划 | 56 | 28 | plan28/done18/progress10 | 28/28 |
| contract 重大合同 | 60 | 30 | other52/progress8 | 30/30 |
| restructure 资产重组 | 126 | 66 | other80/plan30/progress14/done2 | 65/61 |
| 合计 | 372 | 189 | bucket: post333/pre39 | - |

多类命中（all_matches 含多类）0 条，即本批无优先级冲突。

## 复跑

```bash
PYTHONPATH=~/workspace/.pylibs python3 run.py
```

真实输出原样见 `output.txt`。

## 结论

一句：12月raw 14682条（12-07..12-16）按原classify口径窄门六类增量372条、双源去重审计189条（重组66/回购46/合同30/增持28/控股权19/业绩预增0），12-01..12-06缺口未核实，不测收益，formal_pass=0。
