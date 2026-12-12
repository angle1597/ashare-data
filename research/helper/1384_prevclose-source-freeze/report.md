# 1384 prev_close_source 枚举冻结与映射器补丁稿（只交稿，不改冻结模板原件）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（规格项）；合成9例+旧行迁移1例+负例4例，19/19 PASS（output.txt `SUMMARY1384 checks=19/19 PASS cases=9 neg=4 enum=4 old_fields=30 new_fields=31`），真纸面0笔/0周 |
| 区间 | 不适用（规格项）；合成日2026-12-14 |
| 宇宙与ST/退市口径 | 不适用（规格项）；合成代码600000/000001/600001/600002/000002/600003/600004/600005/600006，非真实行情 |
| 入场与离场时点 | 不适用（规格项）；仅校验 open_ratio=open_price/prev_close 与落带[0.960,0.970]一致性 |
| 成本0.25%/0.5%/1%三列 | 不适用（规格项） |
| 终值中位p10p90 | 不适用（规格项） |
| 最大回撤 | 不适用（规格项） |
| 两段2021–23/2024–26 | 不适用（规格项） |
| 逐年 | 不适用（规格项） |
| 按周等权t | 不适用（规格项） |
| 对照组及差值t | 不适用（规格项） |
| 滚动样本外 | 不适用（规格项） |
| 结论一句 | 按1378冻结 prev_close_source 4值枚举（留空/template_prev/daily_prev_close/missing）并补齐优先级与冲突规则，给1368→1345映射器打来源填充补丁稿 to_signal_v2，合成19/19 PASS，无过线候选。 |

可复跑命令：`cd research/helper/1384_prevclose-source-freeze && python3 run.py > output.txt 2>&1`（退出码0=PASS；纯本地合成，0联网0回测）

## 1. 前提核实（PAT get-file + 本地稿已核）

- 1345 signals 30列已含 prev_close 专列（第24列），1378 否决重复加列、改在其后加 prev_close_source（第25列，30→31），枚举当时为提议未核实；本项即冻结该枚举并补映射器填充。
- 1373 映射器 `to_signal(row, date, template_prev)` 只写 prev_close 值（标量 template_prev 全批共用）、不写来源；template_prev 缺失时无处理路径。1368 `_judge` 直接 `template_prev[code]` 取分母，缺键即崩——即判定前必须已有分母，daily 回退只能在判定前供给、不得判定后替换分母（否则 open_ratio 分母与登记值不一致）。
- 1368 竞价源自带 prev_close（新浪[2]/腾讯[4]）与模板不一致时只打 notes 标签 `prev_close_mismatch_template_kept`、保留模板值（1373 折叠登记①同口径）。

## 2. 枚举冻结稿（run.py `ENUM_FREEZE`，待父级签核后入正式模板）

| 值 | 语义 | prev_close | open_ratio/pass_open_band |
|---|---|---|---|
| （留空） | 仅旧行迁移（来源未登记）或非W4行不适用；**新 w4_auction 行禁止留空**（较1378收紧，校验器 `new_w4_row=True` 强制） | 旧值原样/留空 | 原样 |
| `template_prev` | 映射器另收的模板前收，且是1368判定实际用的分母（1373口径） | 必填>0，2位小数 | 由写入值重算 |
| `daily_prev_close` | 日线表前收；仅模板缺失/无效且在判定前作为分母供给时可用，notes 必打 `prev_close_fallback_daily` | 必填>0，2位小数 | 由写入值重算 |
| `missing` | 无可用分母 | 留空（不填0） | 全留空，selected 留空 |

- 优先级冻结：`template_prev > daily_prev_close > missing`。两者都在且差>0.005（1368 mismatch 阈值）时模板胜，notes 打 `prev_close_daily_mismatch_template_kept`；差≤0.005 不打标签。
- 无效输入（0/负/NaN/非数）视为不可用并打 `prev_close_template_invalid`/`prev_close_daily_invalid` 标签后按优先级回退，不写入台账、不填0。
- 明确排除：竞价源自带 prev_close 永不作来源值、永不写入 prev_close（负例 `sina_prev_close` 被枚举校验拒绝）；与模板不一致沿用1368标签。
- 写入精度：2位小数（1373先例 `f"{template_prev:.2f}"`）；输入精度超过2位打 `prev_close_rounded_2dp`，ratio 以写入（舍入后）值为准重算，保证台账内自洽。上游输入是否恒2位未核实。
- 分母 missing 且竞价价存在：open_price 照登记（事实），ratio/band/selected 留空，`reject_reason=no_prev_close`（**提议新值，未核实**，待父级冻结）；竞价亦缺失时 `no_open_price` 优先（1373先例），prev_close/来源照常登记（模板在则登记值+template_prev）。

## 3. 映射器补丁稿（run.py `to_signal_v2`，不改1373/1345原件）

- 签名：`to_signal_v2(row, date, template_prev=None, daily_prev=None)`，分母按码标量传入（调用方按码取，修1373全批共用一个标量的隐含假设）；输出31列（NEW31）。
- 来源填充：`resolve_prev_close()` 按冻结优先级解析，同步写 prev_close+prev_close_source+notes 标签。
- ratio/band 不盲信1368：由 open_price/写入prev_close 重算，与1368 ratio 差>5e-7 打 `ratio_denominator_mismatch` 标签留审计（合成例c9：1368 ratio 用错分母时台账以登记分母为准并留痕）。
- 校验器 `validate31(row, new_w4_row)`：1378 validate 收紧版——枚举、来源与值不得矛盾、缺失留空不填0、ratio/band 一致性、新W4行来源禁止留空；旧行迁移（1378 `migrate` 原样）来源留空按旧行标准合法、按新行标准被拒，两标准可区分。

## 4. 合成校验（output.txt，19/19 PASS）

- 9例：c1模板落带/c2模板带外/c3竞价缺失模板值与来源保留、空值保留/c4日线回退+标签/c5双缺失竞价在（missing+no_prev_close，空不填0）/c6双缺失竞价缺（no_open_price优先）/c7模板日线冲突模板胜+标签/c8模板填0无效→日线回退+双标签/c9 ratio分母不一致重算+标签；9例全过新W4行校验。
- 旧行迁移1例：来源留空，旧标准 PASS、新标准拒绝（`new_w4_source_blank_forbidden`）。
- 负例4例全拒绝：竞价源冒充来源（枚举外）、missing却有值、声称来源却无值、prev_close填0。
- CSV回读：31列表头逐字一致，来源列与空值不丢、不变0。

## 5. 落地步骤（待父级批准，本稿未执行）

1. 父级签核枚举冻结稿（含 `no_prev_close` 提议值）后，在新版模板（非1345冻结原件）启用31列；1345原件与已生成台账不回改，旧行并入用 `migrate`。
2. 映射器以 `to_signal_v2` 替换1373 `to_signal` 时，调用方须按码供给 template_prev（缺失码传 None 并可传 daily_prev）；daily 回退须在1368判定前把日线值作为分母供给，不得事后替换。
3. template_prev 上游产出方/时点、daily_prev_close 上游字段（日线表 prev_close 列）接线时再核实。

## 未核实清单

枚举冻结待父级签核、`reject_reason=no_prev_close` 提议值、template_prev 上游产出方与时点、daily_prev_close 上游字段与时点、输入精度是否恒2位、按位置取列的旧读者是否存在——均未核实，已标注未编。试次：0新参数、0搜索、0回测、0联网（仅PAT拉1345/1373原文+本地读1368/1378稿）。纸面only，不下单；只交稿，未改1345冻结模板、1373原件、HELPER_TODO.md，未推送仓库。
