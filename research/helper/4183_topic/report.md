# 4183 premLT20 台账 12-16 首日入账演练：首日扫描清单与对账表模板干跑

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4183 | premLT20台账12-16首日入账演练：4178漏斗口径下首日扫描清单与对账表模板干跑，不造数 | 2026-12-15 | formal_pass=0 | 首日扫描清单 14 项覆盖 4178 漏斗 16/16 阶段、真实首日干跑台账 0 行不造数、最近真实公告日单日代理演练对账表 7/7 等式平，但面板只到 2026-12-08，12-16 入账前必须先更新面板否则 HOLD，只排除非买入。 | `cd 4183_topic && python3 run.py > output.txt` |

## 方法

- 口径沿 4178/4173/4168 冻结不改：漏斗顺序（入窗→标题 keep→同 code 同日去重留 art_code 首篇→双字段>0→剔 hard_anomaly→prem 可算→premLT20/GE20/NA 三分）、4031 标题首命中、`premium=cap_yuan/ref_close−1`、Decimal 精确比较 `<0.20`（恰 =0.20 不标记）、38 字段台账、缺字段 fail-closed 标 NA 不插补。本项不调参、不测收益（新测收益 0 次）。
- 首日扫描清单模板（`run.py` 内 CHECKLIST，C01–C14）：逐项写明覆盖的漏斗阶段、检查内容与不过时动作（整批 HOLD / 计数淘汰 / 标 NA 留痕 / 对账不平不入账等）；脚本断言清单覆盖 4178 全部 16 个漏斗阶段、输入 11 列齐全、38 字段逐一归类首日填写 20 / 下游 pending 18（entry 6＋H20 非状态 6＋H60 非状态 6，h20/h60_status 首日置 pending/excluded）。
- 对账表模板：7 行（入窗/标题 keep/同日去重/双字段/hard+prem 可算/prem 三分/台账行），每行 进=出+淘汰 逐行验平，另核 `ledger_rows=dedup_keep`、`premLT20+premGE20+premNA=dedup_keep`。
- 两遍干跑均用真实数据、不造数：①真实首日——as_of=2026-12-15、start≥2026-12-16，对已有合并表 2101 篇（`~/workspace/4117_task/merged_fields.csv`，公告日 2021-01-04~2026-11-28，ref_close 由面板 `cache_full5_v2.npz` 按 4178 口径回填 2101/2101）跑漏斗，真实台账应 0 行；②单日代理演练——取合并表最近真实公告日 2026-11-28 的 6 篇真实公告作「首日形状」逐行出扫描清单并填对账表，演练行明确不入真实台账、不是 12-16 样本。
- 就绪门实测数据新鲜度：合并表最大公告日与面板最大日距 2026-12-16 的日历日间隔由脚本实测，不满足则标 HOLD，不冒充可入账。

## 关键计数（复制自 output.txt）

```
CHECKLIST items=14 stages_covered=16/16 missing_stages=[]
FIELD_TIMING day1_fill=20 downstream_pending=18 total=38
READINESS merged_max_announce=2026-11-28 gap_days_to_start=18 has_start_day_samples=False
READINESS panel_max_day=2026-12-08 gap_days_to_start=8 panel_fresh_enough_for_ref_close=False
REAL_FIRSTDAY input_total=2101 before_start=2101 in_window=0 ledger_rows=0
RECON[REAL] premLT20=0 premGE20=0 premNA=0 prem_eq20_boundary=0 all_equations_balanced=True
REAL_LEDGER rows=0 fabricated=0
REHEARSAL day=2026-11-28 input_rows=6 written_to_real_ledger=False
RECON[REHEARSAL] premLT20=1 premGE20=5 premNA=0 prem_eq20_boundary=0 all_equations_balanced=True
REHEARSAL_LEDGER_SHAPE rows=6 fields=38 event_id_unique=True premLT20=1 premGE20=5 premNA=0
CHECKS checklist_covers_all_stages=True field_timing_sums_38=True real_ledger_zero_no_fabrication=True real_recon_balanced=True rehearsal_recon_balanced=True rehearsal_fields_38_unique_id=True matches_4178_literal=True all_pass=True
```

## 演练扫描清单（2026-11-28 真实 6 篇，复制自 output.txt，非 12-16 样本、不入台账）

| code | cap_yuan | ref_close | ref_close_date | premium | prem_lt20_flag | exclude_reason |
|---|---|---|---|---|---|---|
| 001313 | 9.9 | 5.96 | 2026-11-27 | 0.661074 | 0 | none |
| 001326 | 113.33 | 56.55 | 2026-11-27 | 1.004067 | 0 | none |
| 002997 | 35.38 | 21.01 | 2026-11-27 | 0.683960 | 0 | none |
| 600170 | 3.18 | 2.06 | 2026-11-27 | 0.543689 | 0 | none |
| 601002 | 5.0 | 4.38 | 2026-11-27 | 0.141553 | 1 | none |
| 603499 | 12.08 | 9.09 | 2026-11-27 | 0.328933 | 0 | none |

## 对账读法

- 真实首日：2101 篇全部 `before_start`、入窗 0、台账 0 行，与 4178 原样入口计数一致（脚本 `matches_4178_literal=True`）；对账表 7 行等式全平，旧样本不会误入 12-16 台账，无样本不造数。
- 单日代理演练：6 篇全 keep、全双字段齐全、无 hard、prem 全可算，premLT20=1（601002，premium 0.141553）、premGE20=5、premNA=0，台账形状 6 行×38 字段、event_id 唯一，对账表 7/7 等式平——首日扫描清单与对账表模板在真实单日形状下可填可平。局限：该日太干净，标题淘汰/去重/NA/恰 20% 边界分支本演练未触发，这些分支的真实计数已由 4178 全历史漏斗覆盖（title_not_keep=54、dup=13、premNA=78、边界 0），清单 C04–C09 对应动作不改规格照执行。
- 就绪门（12-16 首日真入账前必过）：合并表最大公告日 2026-11-28（距首日 18 日历日，as_of 12-15 本就无首日样本，属预期）；**面板最大日 2026-12-08（距首日 8 日历日），`panel_fresh_enough_for_ref_close=False`**——若 12-16 前面板不更新，ref_close 只能取到 12-08 或更早的陈旧收盘，按清单 C08 必须 HOLD 或标 NA，严禁用陈旧收盘冒充公告日含前最近收盘入账。这是本演练发现的首日入账前置阻塞项，未核实其更新计划。
- 4178 顺序差提醒已写入清单 C05：同 code 同日首篇 hard_anomaly 时按现规格标 NA 留痕（如 2022-11-19 600577），不改顺序、不救活。

## 未核实

- 12-16 公告扫描源完整性与拉取时点、真实交易日历（严禁用工作日冒充交易日）、公告披露时戳逐篇、解析值与原文逐字一致、面板在 12-16 前是否更新、entry 侧字段（下游 pending）：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件；判定门槛冻结 n≥60/周≥40、最后一笔 H60 走完后一次性判定。

## 可复跑命令

`cd 4183_topic && python3 run.py > output.txt`（只读依赖 `~/workspace/4117_task/merged_fields.csv` 与 `~/workspace/18w-work/data/cache_full5_v2.npz`；确定性，已实跑 exit=0）
