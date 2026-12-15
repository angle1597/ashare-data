# 4178 premLT20 扫描入口真实历史样本漏斗实跑

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4178 | premLT20扫描入口真实历史样本漏斗实跑：用已有回购公告数据跑4173入口对账各阶段计数，不改规格 | 2026-12-15 | formal_pass=0 | 4173 入口在 4117 合并表 2101 篇真实历史样本上逐级对账全过（原样 start 门 2101 篇全淘汰、历史回放 premLT20=186/premGE20=1770/premNA=78），只排除非买入。 | `cd 4178_topic && python3 run.py > output.txt` |

## 方法

- 数据：已有回购公告合并表 `~/workspace/4117_task/merged_fields.csv`（七格合并 2101 篇，公告日 2021-01-04~2026-11-28）；合并表无 `ref_close` 列，用本地面板 `~/workspace/18w-work/data/cache_full5_v2.npz`（T=1500，N=3446，2020-09-28~2026-12-08）回填公告日含前最近有限收盘及日期（与 4121 前向填充取值一致），2101 篇全部回填成功（nocode=0、no_prev_close=0）。
- 规格沿 4173/4168 冻结不改：标题 4031 规则顺序首命中 `title_group=keep` → 同 code 同日去重留 art_code 首篇 → 双字段齐全（`cap_yuan` 与 `amt_high_wan` 均 >0）→ 剔 `hard_anomaly` → prem 可算（`ref_close>0` 且 `ref_close_date≤announce_date`）→ `premium=cap_yuan/ref_close−1`，Decimal 精确比较 `premium<0.20` 标 premLT20（恰 =0.20 不标记）；缺字段 fail-closed 标 NA 记 `exclude_reason`，不插补；每步断言进=出+淘汰；台账行 38 字段与 4168 模板对齐。本项不调参、不测收益（新测收益 0 次）。
- 两遍实跑：①原样 4173 入口 `start≥2026-12-16`——历史样本应全部 `before_start` 淘汰、真实台账 0 行；②历史回放——仅把 start 放宽到历史窗首日 2021-01-04 以实跑下游各阶段，其余规格不变，历史行不入 12-16 台账。另以 4121 顺序（keep→双字段→剔 hard→去重）做对账诊断，解释漏斗顺序差异。

## 漏斗计数（复制自 output.txt）

```
LITERAL_4173_FUNNEL start>=2026-12-16 input_total=2101 before_start=2101 in_window=0 title_not_keep=0 title_keep=0 dup_same_code_day=0 dedup_keep=0 dual_field_missing=0 dual_field_ok=0 hard_anomaly=0 prem_not_calculable=0 prem_calculable=0 premLT20=0 premGE20=0 premNA=0 prem_eq20_boundary=0 ledger_rows=0 funnel_reconciled=True
HIST_REPLAY_FUNNEL start>=2021-01-04 input_total=2101 before_start=0 in_window=2101 title_not_keep=54 title_keep=2047 dup_same_code_day=13 dedup_keep=2034 dual_field_missing=77 dual_field_ok=1957 hard_anomaly=1 prem_not_calculable=0 prem_calculable=1956 premLT20=186 premGE20=1770 premNA=78 prem_eq20_boundary=0 ledger_rows=2034 funnel_reconciled=True
HIST_PREM lt20_share_of_calculable=0.0951 lt20_by_announce_year={'2021': 27, '2022': 18, '2023': 30, '2024': 52, '2025': 27, '2026': 32} na_reasons={'dual_field_missing': 77, 'hard_anomaly': 1}
ORDER_4121_DIAG keep=2047 both_fields=1969 excl_hard=1968 dedup=1957 premLT20_in_dedup=186
CROSSCHECK_4121 published keep=2047 both_fields=1969 excl_hard=1968 dedup=1957 entry_eligible=1705 match_keep=True match_both=True match_excl_hard=True match_dedup=True
ORDER_DIFF_LOST_CLEAN_DUP n=1 cases=['2022-11-19_600577_first_hard=1'] prem_calculable_4173=1956 prem_calculable_4121order=1957 diff=1 lt20_both=186
CHECKS literal_all_before_start=True hist_funnel_reconciled=True title_keep_set_identical=True crosscheck_4121_counts=True ledger_fields_38=True all_pass=True
```

## 对账读法

- 原样入口：2101 篇历史样本全部 `before_start`、台账 0 行——12-16 前旧样本不会误入真实台账，fail-closed 成立。
- 历史回放逐级：2101 → title_keep 2047（淘汰 54：限制性股票 24、首次回购 11、更正 10、补充 5、替代分红 3、业绩补偿 1；标题重算 keep 集合与合并表 `title_group` 列完全一致，非 keep 命名口径不同、集合相同）→ 去重后 2034（同 code 同日重复 13）→ 双字段齐全 1957（缺失 77）→ 剔 hard_anomaly 1 → prem 可算 1956（不可算 0，ref_close 全回填）→ premLT20 186（占可算 9.51%，逐年 27/18/30/52/27/32）、premGE20 1770、premNA 78（双字段缺失 77＋hard 1）；恰 =20% 边界真实样本 0 篇。台账形状 2034 行×38 字段（回放行不写入真实台账）。
- 与 4121 已发布计数对账：4121 顺序 keep=2047、both_fields=1969、excl_hard=1968、dedup=1957，本项同顺序诊断四数全中。4173 顺序（去重在双字段/hard 之前）prem_calculable=1956，比 4121 顺序少 1：定位为 2022-11-19 600577 同日两篇，art_code 首篇为 hard_anomaly=1、次篇干净，4173 去重先留首篇后标 NA、次篇已去重丢弃，4121 先剔 hard 再去重则保留次篇；两顺序 premLT20 均为 186（差的 1 篇属 GE20）。此为冻结规格的已知顺序代价，本项不改规格，12-16 入账时同类情形按现规格记 NA 并留痕；若要改顺序须另行预注册。
- 4121 的 entry_eligible=1705 及 premLT20 完整事件 n=164（H20）是漏斗下游（入场合格＋持有期完整）口径，不在本入口漏斗内，不直接与 186 对比。

## 未核实

- 合并表在 4117 七格子集之外的回购公告完整性、公告披露时戳逐篇、解析值与原文逐字一致、面板收盘精确复权/分红、真封单：未核实（沿 4117/4121 边界）。
- entry 侧字段（entry_date/entry_eligible 等）为漏斗下游，本项未跑、未核实；严禁用工作日冒充交易日。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4178_topic && python3 run.py > output.txt`（只读依赖 `~/workspace/4117_task/merged_fields.csv` 与 `~/workspace/18w-work/data/cache_full5_v2.npz`；确定性，已实跑 exit=0）
