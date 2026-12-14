# 2498 增量索引 2489–2493（续 2493 格式）

**结论：2489–2493 共5项增量索引已生成、21项关键数字与 TODO ✅结论核对一致，正式过线0——2492 门开低amt两半五线5/5只称带选择偏差注记（看过2487后挑出非独立确认、周t不显著、1%奇低于等权），2491 只amt+W4滚动拼接奇1.3767/偶1.2125周t不显著证据弱，2489 袖内成本+0.61pp奇1.3354已低于等权，2490 监控roll20恒最早但噪声型，2493 为索引本身，均不升级。** 未改 HELPER_TODO，未推送，未动真钱、不下单。

可复跑命令：`cd ~/workspace/helper2498 && python3 run.py`（读 HELPER_TODO_new.md 与 ~/workspace/helper2489..2493/results.json，生成 report.md+output.txt+results.json；断言5行均已打勾、关键数字与TODO结论一致）

## P2固定表 — 2498 索引项（非策略回测，成本列不适用）

| 项目 | 0.25% | 0.5% | 1% | 说明 |
|---|---|---|---|---|
| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2489–2493），本地 results.json 5个 |
| 区间 | — | — | — | TODO /home/hatch/workspace/goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_new.md（1072633字节）；各行区间见其原报告，未核实不重算 |
| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项）；各行口径见其原报告 |
| 入场与离场时点 | — | — | — | 不适用（索引项） |
| 终值中位（p10/p90） | — | — | — | 不适用；各行关键数字见下表（results.json路径标注） |
| 最大回撤中位（最差） | — | — | — | 不适用 |
| 两段2021-23/2024-26 | — | — | — | 不适用 |
| 逐年 | — | — | — | 不适用 |
| 按周t（vs0） | — | — | — | 不适用 |
| 对照：等权及差值t | — | — | — | 不适用 |
| 对照：随机及差值t | — | — | — | 不适用 |
| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0（2492两半5/5只称带选择偏差注记） |
| 滚动样本外 | — | — | — | 未核实（本项未做） |
| 结论一句 | — | 2489–2493增量索引5行已生成、21项核对一致，正式过线0 | — | — |

## 增量索引表（续2493：编号/主题/一句结论/是否过线＋关键数字核对列）

| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |
|---|---|---|---|---|
| 2489 | 确定性合并袖内换手成本压力奇偶：2486袖内换手约10%/日，袖内往返成本在0.5%档上加0.2/0.4/0.61/0.8pp两半终值vs等权，只压力不改规则 | 袖内成本+0.4pp两半仍高于等权、+0.61pp奇1.3354已低于等权偶1.3702贴线，2486约0.61pp平衡量级成立但奇跨点更早，真实袖内成本未核实不升级正式过线0（2489_task）。 | odd merged.0.009(+0.4pp).med=1.5699>eqw=1.3569 merged.0.0111(+0.61pp).med=1.3354 eqw=1.3569 above_eqw_med=False；even merged.0.009(+0.4pp).med=1.5761>eqw=1.3691 merged.0.0111(+0.61pp).med=1.3702 eqw=1.3691 above_eqw_med=True；real_internal_cost=未核实 | 否（成本压力，真实袖内成本未核实不升级；正式过线0） |
| 2490 | W4袖纸面单袖监控指标回放：单袖回撤/滚动净均触发时点与合并层对照，只给监控读数不改判停不立新规则 | W4单袖监控roll20≤0恒最早但噪声型、roll50与回撤越线同窗或滞后无领先，合并层dd-0.30恒不触，只给读数不改判停正式过线0（2490_task）。 | full mon_lead.which_first.roll20=30/30 roll50=0 roll50_vs_w4dd30.lead_med=0.0 mon_dd.primary.0.3.crossed=0；odd mon_lead.which_first.roll20=30/30 roll50=0 roll50_vs_w4dd30.lead_med=-611.5 mon_dd.primary.0.3.crossed=0；even mon_lead.which_first.roll20=30/30 roll50=0 roll50_vs_w4dd30.lead_med=-37.0 mon_dd.primary.0.3.crossed=0 | 否（只给监控读数不改判停不立新规则；正式过线0） |
| 2491 | 只amt+W4合并滚动样本外奇偶：2480版2404口径拼接终值与周t vs等权，判年代依赖下滚动是否成立 | 只amt+W4合并滚动拼接奇1.3767/偶1.2125高于等权但周t不显著、偶2026<1且低于确定性合并滚动，年代依赖滚动证据弱不升级正式过线0（2491_task）。 | odd rolling.splice.0.005.merged.med_prod=1.3767>eqw_prod=1.1152 weekly.merged.t_vsEQW=0.4329 prior_constants.det_merge_2474=1.4728；even rolling.splice.0.005.merged.med_prod=1.2125>eqw_prod=1.1252 weekly.merged.t_vsEQW=0.0604 prior_constants.det_merge_2474=1.2318；even years[2026].costs.0.005.merged.med=0.8264<1 | 否（滚动周t不显著、年代依赖证据弱不升级；正式过线0） |
| 2492 | 门开低amt八槽终值五线奇偶：2487 open_low两半逐线判定，任一半不过只诊断降级，两半过也只称带选择偏差注记 | 门开低amt八槽奇偶两半五线5/5（1.8033/2.2007@0.5%）只称带选择偏差注记：看过2487后挑出非独立确认、周t不显著、1%奇低于等权，正式过线0（2492_task）。 | odd variants.open_low.five_pass=5/5 costs.0.005.med=1.8033 wk_t_vsEQW_med=0.7150；even variants.open_low.five_pass=5/5 costs.0.005.med=2.2007 wk_t_vsEQW_med=0.8106；odd costs.0.01.med=1.2971<eqw.odd.terminal=1.3569 formal_pass=0 | 否（两半五线5/5只称带选择偏差注记，非独立确认；正式过线0） |
| 2493 | 增量索引2484-2488与DAILY预备片：续2488格式5行+2026-12-14当日已交编号区间清单供22:00汇总，只清单不建DAILY终版 | 增量索引2484-2488共5行、17项数字核对全过，当日已交444项编号2045-2488连续供22:00汇总，正式过线0（2493_task）。 | stats.index_rows=5 number_checks_passed=17 range=2484-2488 formal_passing=0 daily_prep.checked_count=444 min_num=2045 max_num=2488 contiguous=True | 否（索引项；正式过线0） |

## 方法与缺口

- 数据源：/home/hatch/workspace/goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_new.md 中2489–2493结论行；本地 ~/workspace/helper2489..2493/results.json（5个）。
- 解析：编号2489–2493行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；5行均已打勾，断言通过。
- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），断言四舍五入值出现在 TODO 结论原文中；内部断言含2489 +0.4pp两半>等权且+0.61pp奇<等权偶贴线、2490 三宇宙roll20首触发30/30且合并dd-0.30触发0、2491 拼接>等权但周t不显著且偶2026<1、2492 两半5/5且1%奇<等权；明细见 output.txt。
- 是否过线：正式过线0；2492两半五线5/5因选择偏差只称注记，不报过线候选。
- 交付：本地 ~/workspace/helper2498/（report.md、run.py、output.txt、results.json）。未推送 GitHub，未改其他文件，未动真钱。
