# 4173 premLT20 台账 12-16 首日入账准备：回购公告扫描入口与漏斗对账干跑

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4173 | premLT20台账12-16首日入账准备：回购公告扫描入口与漏斗对账干跑（无新样本标0行不造数） | 2026-12-15 | formal_pass=0 | 扫描入口与漏斗对账干跑通过（合成6行全对账、字段与4168模板38字段对齐），真实台账0行待2026-12-16首日入账，只排除非买入。 | `cd 4173_topic && python3 run.py > output.txt` |

## 方法

- 规格沿 4168 冻结不改：`premium = cap_yuan / ref_close − 1`（ref_close=公告日含前最近收盘），Decimal 精确比较 `premium < 0.20` 标 premLT20（恰 =0.20 不标记），排雷排除、非买入信号；判据 n≥60/周≥40、最后一笔 H60 走完后一次性判定，本项不调参、不测收益。
- 扫描入口 `run.py`：无 `--input` 时只做合成干跑、真实行记 0；2026-12-16 起以 `--input <公告CSV>` 喂真实公告行（列：announce_date,code,art_code,title,cap_yuan,amt_high_wan,amt_low_wan,ref_close,ref_close_date,hard_anomaly,source_ref），同一漏斗出计数与 38 字段台账行。本地回购公告源探查：`ann_202612.parquet`（2026-12-14 落盘）为 12-16 前数据、且本机无 parquet 引擎，未核实，不作为首日扫描源冒充。
- 漏斗顺序（每步断言进=出+淘汰）：公告总数 → announce_date≥2026-12-16 → title_group=keep（4031 标题规则顺序首命中）→ 同 code 同日去重留 art_code 首篇 → 双字段齐全（cap_yuan 与 amt_high_wan 均 >0）→ 剔 hard_anomaly → prem 可算（ref_close>0 且 ref_close_date≤announce_date）→ premLT20/premGE20/NA 三分；缺字段 fail-closed 标 NA 并记 exclude_reason，不插补。
- 合成干跑 6 行（非真实事件、不入台账）覆盖：12-16 前旧样本淘汰、标题污染（补充公告）淘汰、同 code 同日去重、缺 cap 标 NA、恰 20% 边界不标记、LT20 标记。

## 漏斗计数（复制自 output.txt）

```
DRYRUN_FUNNEL input_total=6 before_start=1 in_window(>=2026-12-16)=5 title_not_keep=1 title_keep=4 dup_same_code_day=1 dedup_keep=3 dual_field_missing=1 dual_field_ok=2 hard_anomaly=0 prem_not_calculable=0 prem_calculable=2 premLT20=1 premGE20=1 premNA=1 ledger_rows=3 funnel_reconciled=True
REAL_FUNNEL input_total=0 before_start=0 in_window(>=2026-12-16)=0 title_not_keep=0 title_keep=0 dup_same_code_day=0 dedup_keep=0 dual_field_missing=0 dual_field_ok=0 hard_anomaly=0 prem_not_calculable=0 prem_calculable=0 premLT20=0 premGE20=0 premNA=0 ledger_rows=0 funnel_reconciled=True
REAL_LEDGER rows=0 (as_of=2026-12-15 < start 2026-12-16; no new sample yet, zero rows recorded, nothing fabricated)
```

## 结果表（合成干跑行，复制自 output.txt）

| code | premium | prem_lt20_flag | exclude_reason | h20_status | fields |
|---|---|---|---|---|---|
| 000001 | 0.200000 | 0 | none | pending | 38 |
| 002001 | NA | NA | dual_field_missing | excluded | 38 |
| 600000 | 0.100000 | 1 | none | pending | 38 |

干跑校验（output.txt）：`DRYRUN_CHECKS lt20_flagged=True eq20_boundary_not_flagged=True missing_cap_na_fail_closed=True title_pollution_excluded=True dup_deduped=True before_start_excluded=True ledger_fields_38_aligned=True all_pass=True`；模板 `TEMPLATE fields=38 source=4168_ledger_template frozen=True`，台账行键序与 4168 模板逐列一致。

## 未核实

- 真实公告全量扫描完整性、真实交易日历、公告披露时戳逐篇、解析值与原文逐字一致：未核实，12-16 首日入账前须先核实扫描源与日历再记第一行。
- entry 侧字段（entry_date/entry_eligible/entry_sealed_lu/entry_close/entry_week/entry_mktcap_yuan）本干跑留空 pending，未核实；严禁用工作日冒充交易日。
- 本项新测收益 0 次；premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4173_topic && python3 run.py > output.txt`（确定性、无外部数据依赖；真实扫描：`python3 run.py --input <公告CSV>`）
