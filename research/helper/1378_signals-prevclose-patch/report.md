# 1378 signals 模板 prev_close 专列补丁稿（只交补丁稿，不改已冻结模板原件）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（规格/补丁稿，非回测）；合成校验旧行3例+新行2例+负例5例，16/16 PASS（output.txt `SUMMARY1378 checks=16/16 PASS old_fields=30 new_fields=31`），真纸面0笔/0周 |
| 区间 | 不适用（规格/补丁稿，非回测）；合成日2026-12-14 |
| 宇宙与ST/退市口径 | 不适用（规格/补丁稿，非回测）；合成代码sh600000/sh600001/sz000001，非真实行情 |
| 入场与离场时点 | 不适用（规格/补丁稿，非回测）；仅校验 open_ratio=open_price/prev_close 与落带[0.960,0.970]一致性 |
| 成本0.25%/0.5%/1%三列 | 不适用（规格/补丁稿，非回测） |
| 终值中位p10p90 | 不适用（规格/补丁稿，非回测） |
| 最大回撤 | 不适用（规格/补丁稿，非回测） |
| 两段2021–23/2024–26 | 不适用（规格/补丁稿，非回测） |
| 逐年 | 不适用（规格/补丁稿，非回测） |
| 按周等权t | 不适用（规格/补丁稿，非回测） |
| 对照组及差值t | 不适用（规格/补丁稿，非回测） |
| 滚动样本外 | 不适用（规格/补丁稿，非回测） |
| 结论一句 | 1345 signals 30列已含 prev_close 专列（第24列），1373缺口是1368行不带该值须另收 template_prev；补丁不重复加列，改为其后加来源专列 prev_close_source（30→31列），旧行兼容迁移16/16 PASS，无过线候选。 |

可复跑命令：`cd research/helper/1378_signals-prevclose-patch && python3 run.py > output.txt 2>&1`

## 1. 前提核实与矛盾（PAT get-file 已核）

- `research/helper/1345_paper-ledger-spec/run.py` 的 signals 表头30字段逐字含 `...,open_price,prev_close,open_ratio,pass_open_band,...`，prev_close 在第24列、恰出现1次；1345 report §3.3 W4专用字段亦明列 prev_close。
- `research/helper/1373_auction-ledger-field-map/report.md` 折叠登记①原文：「1368行不带 prev_close，映射器须另收 template_prev」——缺的是**来源行不带值**，不是 signals 缺列；1373 合成例中缺失行 prev_close 仍登记模板10.00。
- 故「给 signals 再加一列 prev_close（30→31）」会造成重名列、列名不唯一（run.py `duplicate_prev_close_31_rejected` 已验），否决。真正未登记的是 prev_close 的**来源**（模板另收值 vs 日线前收 vs 缺失），补丁加来源专列承接1373登记①。

## 2. 补丁方案（草案，未改冻结原件）

- 新表31列：在 prev_close（第24列）之后插入 `prev_close_source`（第25列），其余30列列序逐字不变（旧列序是新列序的子序列，旧读者按名取列不受影响；按位置取列的读者须改按名，未核实有无此类读者）。
- `prev_close_source` 枚举：`template_prev`（映射器另收的模板前收，1373口径）/ `daily_prev_close`（日线表前收）/ `missing`（应有而缺失）/ 留空（旧行未登记、或非W4行不适用）。枚举为本稿提议，未核实，须父级冻结后才可入正式模板。
- 类型与校验规则（run.py `validate`）：prev_close/open_price 留空或正数（0/负数/非数拒绝，缺失只能留空不填0）；prev_close 留空时 open_ratio/pass_open_band 必须留空（无分母不得判定）；两者有值时 open_ratio 须等于 open_price/prev_close（容差5e-7）、pass_open_band 须与[0.960,0.970]含端点一致；来源与值不得矛盾（source=missing 而有值、或声称来源而值为空，均拒绝）。

## 3. 旧表兼容校验（output.txt，16/16 PASS）

- 迁移 `migrate`：旧30列值逐字保留，新列 prev_close_source 一律留空（不填0、不猜来源）；旧行 prev_close 原为空（eps行合成例）迁移后仍留空不填0；W4缺失竞价行 prev_close=10.00 保留、open_price/open_ratio/pass_open_band 留空、reject_reason=no_open_price 不变。
- 新行：prev_close_source=template_prev 落带例、=missing 且值留空例，均校验通过。
- 负例5例全被拒绝：prev_close填0、open_ratio与价格不一致、无prev_close却有ratio、来源枚举外、source=missing却有值。
- CSV回读：31列表头逐字一致，空值不丢、不变0。

## 4. 落地步骤（待父级批准，本稿未执行）

1. 父级确认 prev_close_source 枚举与插入位置后，在新版模板（非1345冻结原件）启用31列；1345原件与已生成台账不回改。
2. 1368→signals 映射器另收 template_prev 时同步写 prev_close_source=template_prev；取不到写 missing 且 prev_close 留空（不得填0、不得用当日价冒充）。
3. 历史旧行如需并入新表，用 run.py `migrate` 迁移，来源留空表示未登记，不得事后猜填。

## 未核实清单

prev_close_source 枚举、按位置取列的旧读者是否存在、template_prev 的上游产出方与时点、daily_prev_close 与 template_prev 不一致时的优先级——均未核实，已标注未编。试次：0新参数、0搜索、0回测、0联网（仅PAT拉1345/1373原文）。纸面only，不下单；只新增 research/helper/1378_signals-prevclose-patch/ 三文件，未改 HELPER_TODO.md、未改1345冻结模板与 research/ 已有文件。
