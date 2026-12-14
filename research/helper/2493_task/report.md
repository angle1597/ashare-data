# 2493 增量索引 2484–2488 与 DAILY 预备片（续 2488 格式）

**结论：2484–2488 共5项增量索引已生成、17项关键数字与 TODO ✅结论核对一致，正式过线0——2485 剔2025拼接奇5/5偶3/5使2480候选加年代依赖降级注记，其余为回撤盲区/换手估算/门关边际诊断与2488索引本身，均不升级；2026-12-14 当日已交（TODO快照内）共444项、编号2045–2488连续无缺口（打勾时间00:01–12:25），只作22:00 DAILY汇总预备清单，不建DAILY终版。** 2488 本地无 results.json，以其 output.txt 统计行核对并如实标缺口。未改 HELPER_TODO，未推送，未动真钱、不下单。

可复跑命令：`cd ~/workspace/helper2493 && python3 run.py`（读 HELPER_TODO_latest.md 快照与 ~/workspace/helper2484..2487/results.json＋helper2488/output.txt，生成 report.md+output.txt+results.json；断言5行均已打勾、关键数字与TODO结论一致、当日区间脚本实算）

## P2固定表 — 2493 索引项（非策略回测，成本列不适用）

| 项目 | 0.25% | 0.5% | 1% | 说明 |
|---|---|---|---|---|
| 样本数（笔数/独立周数） | — | — | — | 非回测；索引5行（2484–2488），本地 results.json 4个（2488缺失，见下）；当日已交444项 |
| 区间 | — | — | — | TODO快照 /home/hatch/workspace/goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_latest.md（1070226字节）；各行区间见其原报告，未核实不重算 |
| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项）；各行口径见其原报告 |
| 入场与离场时点 | — | — | — | 不适用（索引项） |
| 终值中位（p10/p90） | — | — | — | 不适用；各行关键数字见下表（results.json路径标注） |
| 最大回撤中位（最差） | — | — | — | 不适用 |
| 两段2021-23/2024-26 | — | — | — | 不适用 |
| 逐年 | — | — | — | 不适用 |
| 按周t（vs0） | — | — | — | 不适用 |
| 对照：等权及差值t | — | — | — | 不适用 |
| 对照：随机及差值t | — | — | — | 不适用 |
| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0（2485拼接偶3/5，2480候选降级注记） |
| 滚动样本外 | — | — | — | 未核实（本项未做） |
| 结论一句 | — | 2484–2488增量索引5行已生成、17项核对一致，当日已交444项编号2045–2488供22:00汇总，正式过线0 | — | — |

## 增量索引表（续2488：编号/主题/一句结论/是否过线＋关键数字核对列）

| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |
|---|---|---|---|---|
| 2484 | W4单袖回撤盲区诊断：2483单袖越-0.30达26/30，W4袖自身回撤/水下分布奇偶与合并层对照，只诊断不改判停 | 合并mdd恒为W4袖约0.52-0.54倍，W4越-0.30天数全/偶100%被合并层漏检，只诊断不改判停正式过线0（2484_task）。 | full by_cost.0.005.blind.ratio_prim.med=0.5359 w4_days_le30.med=20.5 blind_days_prim.med=20.5；odd by_cost.0.005.blind.ratio_prim.med=0.5320 w4_days_le30.med=0.0 blind_days_prim.med=0.0；even by_cost.0.005.blind.ratio_prim.med=0.5192 w4_days_le30.med=73.0 blind_days_prim.med=73.0 | 否（只诊断盲区不改判停；正式过线0） |
| 2485 | 只amt+W4合并剔2025拼接与留一年奇偶：2480版2423拼接法两半五线+逐年剔除，判年代依赖，任一半不过降级注记 | 只amt+W4合并剔2025拼接奇5/5偶3/5，2480候选加2025年代依赖降级注记，LOYO未触发单年撑起不抵消，正式过线0（2485_task）。 | odd five_pass_spliced=5/5 five_pass_baseline=5/5；even five_pass_spliced=3/5 five_pass_baseline=5/5；verdict_loyo.single_year_supported_label=False | 否（剔2025拼接偶3/5，2480候选加年代依赖降级注记；正式过线0） |
| 2486 | 确定性合并实际换手估算：由两袖持仓变化估日再平衡换手率分布奇偶，与2479平衡摩擦0.0285%/日对照，执行口径未核实如实标 | 日再平衡转移τ均值奇0.2642%/偶0.2298%/日，折摩擦仅平衡点4.65%/9.30%，但袖内换手约10%/日成本余量约0.61pp，执行未核实不升级（2486_task）。 | odd tau.0.005.mean=0.2642%/日 holdings.internal_scaled_mean=10.3573%/日 internal_delta_max_roundtrip_pct=0.6141pp；even tau.0.005.mean=0.2298%/日 holdings.internal_scaled_mean=9.3542%/日 internal_delta_max_roundtrip_pct=0.6094pp；max f_est.0.005.roundtrip.f_eq_med_pct/fbe_common_pct.0.005(0.0285)=4.65%；max f_est.0.005.oneside.f_eq_med_pct/fbe_common_pct.0.005(0.0285)=9.30%；执行未核实（TODO结论） | 否（换手估算，执行未核实不升级；正式过线0） |
| 2487 | 门关日低amt边际终值奇偶：2481门关低amt优势只取门关信号八槽终值与门开对照，只诊断不立门过滤 | 门关低amt终值全1.1255/奇1.0389/偶0.9009仍低于等权，门关优势撑不起交易，只诊断不立过滤正式过线0（2487_task）。 | full closed_low.costs.0.005.med=1.1255<eqw.terminal=1.3631；odd closed_low.costs.0.005.med=1.0389<eqw.terminal=1.3569；even closed_low.costs.0.005.med=0.9009<eqw.terminal=1.3691 | 否（只诊断不立门过滤；正式过线0） |
| 2488 | 增量索引2474-2483：续2478格式列编号/主题/一句结论/是否过线，数字取各results.json与TODO结论 | 增量索引2474-2483共10行、31项数字核对全过，正式过线0（2488_task）。 | helper2488/results.json缺失（本地仅report/run/output），以output.txt核对：index_rows=10 number_checks_passed=31 formal_passing=0 range=2474-2483 | 否（索引项；正式过线0） |

## DAILY 预备片：2026-12-14 当日已交编号区间清单（只清单，不建终版）

| 日期 | 已交项数 | 编号区间 | 是否连续 | 打勾时间范围 | 说明 |
|---|---|---|---|---|---|
| 2026-12-14 | 444 | 2045–2488 | 是，无缺口 | 00:01–12:25 | TODO快照脚本实算（✅ 2026-12-14 行）；快照后新增项未核实，22:00汇总须重拉TODO再算 |

## 方法与缺口

- 数据源：/home/hatch/workspace/goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_latest.md 中2484–2488结论行＋当日✅行；本地 ~/workspace/helper2484..2487/results.json（4个）。2488 本地无 results.json（仅 report.md/run.py/output.txt），以其 output.txt 统计行（index_rows=10、number_checks_passed=31、formal_passing=0）核对，缺口如实标。
- 解析：编号2484–2488行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；5行均已打勾，断言通过。
- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），断言四舍五入值出现在 TODO 结论原文中；内部断言含2484全/偶盲区天数=越线天数、2485拼接奇5偶3且LOYO单年撑起=False、2487门关低amt三宇宙终值<等权；明细见 output.txt。
- 当日区间：脚本扫描 TODO 全部「✅ 2026-12-14」行实算，444项、2045–2488、打勾00:01–12:25；仅为快照时点清单，22:00 DAILY 终版须重拉后重算，本项不建终版。
- 是否过线：正式过线0；2480候选经2485加年代依赖降级注记，不报过线。
- 交付：本地 ~/workspace/helper2493/（report.md、run.py、output.txt、results.json）。未推送 GitHub，未改其他文件，未动真钱。
