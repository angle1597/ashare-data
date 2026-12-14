# 2488 增量索引 2474–2483（续 2478 格式）

**结论：2474–2483 共10项增量索引已生成，正式过线0——2480 只amt+W4合并奇偶两半五线5/5只称候选带注记（非独立确认、日再平衡成本未核实、1%档两半低于等权），不报正式过线；其余为滚动/重叠/容量/尾部/成本压力/门环境/回撤持续期/判停回放等诊断与2478索引本身，均不升级。** 数字取各本地 results.json 显式路径并与 TODO ✅结论逐项核对（31项，见 output.txt），主题与一句结论取 TODO 原文。未改 HELPER_TODO，未动真钱、不下单。

可复跑命令：`cd ~/workspace/helper2488 && python3 run.py`（读本地 HELPER_TODO.md 快照与 ~/workspace/helper2474..2483/results.json，生成 report.md+output.txt；断言10行均已打勾、关键数字与TODO结论一致）

## P2固定表 — 2488 索引项（非策略回测，成本列不适用）

| 项目 | 0.25% | 0.5% | 1% | 说明 |
|---|---|---|---|---|
| 样本数（笔数/独立周数） | — | — | — | 非回测；索引10行（2474–2483），本地 results.json 10个 |
| 区间 | — | — | — | TODO 快照 2026-12-14 拉取（1068044字节，PAT get-file size核对+download_url raw带cache-bust；无cache-bust的raw为CDN旧版1065774字节、2479–2483未打勾，已弃用）；各行区间见其原报告，未核实不重算 |
| 宇宙与ST/退市口径 | — | — | — | 不适用（索引项）；各行口径见其原报告 |
| 入场与离场时点 | — | — | — | 不适用（索引项） |
| 终值中位（p10/p90） | — | — | — | 不适用；各行关键终值见下表关键数字列（results.json路径标注） |
| 最大回撤中位（最差） | — | — | — | 不适用 |
| 两段2021-23/2024-26 | — | — | — | 不适用 |
| 逐年 | — | — | — | 不适用 |
| 按周t（vs0） | — | — | — | 不适用 |
| 对照：等权及差值t | — | — | — | 不适用 |
| 对照：随机及差值t | — | — | — | 不适用 |
| 五线判定（0.5%主判） | — | — | — | 不适用；正式过线0（2480两半5/5只称候选带注记，见下表是否过线列） |
| 滚动样本外 | — | — | — | 未核实（本项未做；2474滚动结果见其行） |
| 结论一句 | — | 2474–2483增量索引10行已生成、31项关键数字与TODO结论核对一致，2480两半5/5只称候选带注记，正式过线0 | — | — |

## 增量索引表（续2478：编号/主题/一句结论/是否过线＋关键数字核对列）

| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |
|---|---|---|---|---|
| 2474 | 确定性合并滚动样本外奇偶：2462版2404口径前3年定参测下一年拼接终值与周t vs等权 | 确定性合并滚动拼接奇1.4728/偶1.2318均>等权但周t不显著（0.617/0.084），与随机版几乎无差，不升级正式过线0（2474_task）。 | odd rolling.splice.0.005.det.med_prod=1.4728 eqw_prod=1.1152 weekly.det.t_vsEQW=0.617；even rolling.splice.0.005.det.med_prod=1.2318 eqw_prod=1.1252 weekly.det.t_vsEQW=0.084 | 否（滚动周t不显著不升级；正式过线0） |
| 2475 | 只amt与确定性冷门袖重叠：候选同日重叠率/收益相关奇偶，判两袖是否同一赌注 | 只amt与确定性袖持仓重叠仅约2.3%但超额相关0.57/0.55，大体同一因子赌注不可互作独立确认（2475_task）。 | odd overlap_det_vs_onlyamt.ov_det_pooled.med=2.29% corr.0.005.daily_excess_corr_det_amt.med=0.5717；even overlap_det_vs_onlyamt.ov_det_pooled.med=2.32% corr.0.005.daily_excess_corr_det_amt.med=0.5507 | 否（同一因子赌注不可互作独立确认；正式过线0） |
| 2476 | 冷门单槽容量参与率：2466档单槽6250元/12500元对候选入场日成交额参与率分布与>1%占比奇偶 | 冷门单槽6250/12500参与率中位0.0199%/0.0398%、>1%为0，竞价量未核实只诊断（2476_task）。 | full capacity.6250.dist_pct.med=0.0199% 12500.med=0.0398%；gt.1.0.k全/奇/偶×两档=[0, 0, 0, 0, 0, 0]（均为0）；竞价量未核实（TODO结论） | 否（只诊断容量，竞价量未核实；正式过线0） |
| 2477 | 合并候选周收益尾部：确定性合并奇偶周收益分位/最差10周/周VaR与等权对照，只描述尾部 | 合并周VaR95奇0.0298/偶0.0258浅于等权约0.046，最差周-0.0618/-0.0578，负周占比0.4257，只描述不升级（2477_task）。 | odd merged.0.005.tail.var95.med=0.0298（eqw var95=0.0451）min.med=-0.0618 neg_share.med=0.4257；even merged.0.005.tail.var95.med=0.0258（eqw var95=0.0468）min.med=-0.0578 neg_share.med=0.4257 | 否（只描述尾部不升级；正式过线0） |
| 2478 | 增量索引2464-2473：续2442索引格式列编号/主题/一句结论/是否过线，数字取各results.json与TODO结论 | 增量索引2464-2473共10行生成、27项数字核对一致、2466 run.py 403缺口如实标，正式过线0（2478_task）。 | stats.index_rows=10 number_checks_passed=27 formal_passing=0 gap_2466_run_py=push 403 policy_denied, still not in repo (2469 audit GET404/PUT403) | 否（索引项，2466 run.py 403缺口如实标；正式过线0） |
| 2479 | 确定性合并成本滑点压力奇偶：三档成本+日再平衡摩擦0.025/0.05/0.1%/日两半终值vs等权找共同平衡，与2450随机版对照 | 确定性合并共同平衡摩擦0.25/0.5/1%成本为0.0402/0.0285/0.0048%/日略宽于2450随机版，0.05%/日起两半全低于等权，实际换手未核实不升级正式过线0（2479_task）。 | common_breakeven.0.0025.det.f_common_pct_per_day=0.0402%/日（grid_both_above_eqw f=0.0005:False）；common_breakeven.0.005.det.f_common_pct_per_day=0.0285%/日（grid_both_above_eqw f=0.0005:False）；common_breakeven.0.01.det.f_common_pct_per_day=0.0048%/日（grid_both_above_eqw f=0.0005:False）；实际换手未核实（TODO结论） | 否（成本压力只量化余量，实际换手未核实不升级；正式过线0） |
| 2480 | 只amt与W4合并50/50奇偶五线：只amt袖替代冷门袖与W4合并两半逐线，任一半不过只写文件降级观察 | 只amt+W4合并50/50奇偶两半五线5/5（1.9995/1.9144@0.5%）只称候选带注记：非独立确认、低于冷门合并、1%档低于等权，正式过线0（2480_task）。 | odd five_pass=5/5 merged.0.005.med=1.9995 merged.0.01.med=1.2781<eqw.terminal=1.3569；even five_pass=5/5 merged.0.005.med=1.9144 merged.0.01.med=1.2622<eqw.terminal=1.3691 | 否（两半五线5/5只称候选带注记：非独立确认、日再平衡成本未核实、1%档低于等权；正式过线0） |
| 2481 | 冷门候选门开日成交额环境：门开日候选amt水平与门关日对照奇偶，判amt边际是否门环境代理 | amt边际非门纯环境代理：相对量门开/关近似不变、低amt优势门关仍在（DiD≤+0.0017），只诊断正式过线0（2481_task）。 | full marginal.B_r20off60.did=+0.0017 closed.low_minus_high_net05=+0.0044 gate_ratios.cand_rel_med_diff=+0.0040；odd marginal.B_r20off60.did=+0.0003 closed.low_minus_high_net05=+0.0050 gate_ratios.cand_rel_med_diff=+0.0164；even marginal.B_r20off60.did=+0.0010 closed.low_minus_high_net05=+0.0057 gate_ratios.cand_rel_med_diff=-0.0038（DiD为B池r20/off60口径；A池elig did约+0.0048未入TODO结论） | 否（只诊断不改规则；正式过线0） |
| 2482 | 合并候选回撤持续期奇偶：确定性合并水下时长/恢复时长分布与等权对照，只描述 | 确定性合并最长水下奇211/偶254日约为等权一半，但段数更多且两半期末未恢复删失，只描述正式过线0（2482_task）。 | odd merged.0.005.dd.uw_max_all.med=211日（eqw uw_max_all=426）n_ep.med=56 censored.med=1；even merged.0.005.dd.uw_max_all.med=254日（eqw uw_max_all=429）n_ep.med=61 censored.med=1 | 否（只描述回撤持续期不升级；正式过线0） |
| 2483 | 纸面判停规则历史回放：2466判停三条在2021-2026确定性合并曲线上回放触发次数/时点，判判停是否过松过紧，只诊断不改规则 | 2466判停三条历史回放触发0次合并层偏松，W4单袖越-0.30达26/30为盲区、滑点停未核实，只诊断不改规则（2483_task）。 | mdd_trigger_curves合计全/奇/偶=0/0/0（三档成本×主/物理NAV）；data_gap_panel.gap_days=0；full by_cost.0.005.sleeve_dd.w4_curves_beyond_030=26/30；full slippage.evaluable_legs=0 trigger=未核实 | 否（只诊断判停不改规则，滑点停未核实；正式过线0） |

## 方法与缺口

- 数据源：PAT get-file 拉 research/HELPER_TODO.md 元数据（size=1068044、>1MB 故 Contents API content为空），download_url raw 带 cache-bust 拉取正文并与 API size 逐字节核对一致；无 cache-bust 的 raw 首拉为 CDN 旧版（1065774字节，2479–2483 未打勾）已弃用不入表。本地 ~/workspace/helper2474..2483/results.json（10个）。
- 解析：编号2474–2483行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；10行均已打勾，断言通过。
- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），并断言其四舍五入值出现在 TODO 结论原文中；另有内部断言（2476 >1%全为0、2479 f=0.05%/日起两半不高于等权、2480 1%档两半低于等权、2481 B池DiD≤+0.0017且门关低amt优势>0、2483 判停触发合计0与W4越-0.30为26/30）；核对明细见 output.txt。
- 口径注记：2481 TODO结论 DiD≤+0.0017 为 B池（r20/off60条件池）口径，A池（elig全池）did约+0.0048 未入 TODO 结论，表中已注明；2483 的26/30 为全宇宙0.5%成本档 W4袖越-0.30曲线数。
- 是否过线：按 TODO/各报告口径正式过线0；2480 两半五线5/5只称候选带注记（只amt看过消融后挑出非独立确认、日再平衡成本未核实），不报过线候选升级。
- 交付：research/helper/2488_task/（report.md、run.py、output.txt）。未改 HELPER_TODO，未动真钱。
