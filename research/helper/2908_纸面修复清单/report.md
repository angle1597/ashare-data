# 2908 纸面48错修复执行清单（2026-12-15，只清单不改历史行）

## 结论先行

**2902裁定48错按实质/字段缺口分三级：P0=3（归属冲突：POOL_CONFLICT 2026-12-09、SIGNAL_DATE_MISMATCH sz002942、ENTRY_PRICE_CONFLICT sz001234差-1.40%，未决前相关行冻结不入统计）、P1=13（ENTRY_PRICE_TYPE，2685全部13行次日开盘入场 vs v2次一交易日收盘，append-only追加修正行、开盘价降ref_open）、P2=32（MISSING_FIELD，16行全缺pool_snapshot_id+data_asof，能重建则补、不可重建明示legacy_unrecoverable排除v2统计、禁止编造id）；实质16=P0+P1、字段缺口32=P2，逐行48项动作+验收见output.txt，补充检查75项附带分组（不计48）。只清单、未改任何历史行/纸面文件，formal_pass=0，降级观察、纸面only、不报过线。**

## 范围与口径

- 输入：`~/workspace/helper2901_2905/2902_纸面校验全量/output.txt`的ADJUDICATED段48行+SUPPLEMENTARY段75行，run.py实跑解析计数（CHECKS全True）；修正方式沿2896 v2 append-only（修正行带supersedes_id/reason/corrected_at/caliber_version=v2-2896，旧行仅status改superseded，数值永不原地改）。
- 分级定义（本项定）：P0归属不可判、冻结统计；P1系统性口径偏离、污染入场价/浮动收益；P2旧行遗留字段缺口、非数值错误。预期拒绝2（eps过滤行、双来源DUPLICATE_ROW）非错误、不入清单，DUPLICATE_ROW按2902裁定入对账表即可。
- 本清单不给任何新数值：13行入场日raw收盘价、池快照id、data_asof、planned_exit_date均须执行时注来源取数，未核实，不编。

## P0逐行动作（3，执行序最先）

| # | 错误 | 动作 | 验收 |
|---|---|---|---|
| 01 | POOL_CONFLICT 2026-12-09：63池=[]（elig2814）vs 2685池=[sh603900/sz001234/sz002999] | 冻结当日全部相关行统计；信号引擎+冻结面板/data_asof重演当日池判孰对，证据落盘后追加裁定行（pool_snapshot_id+status）；判不了status=disputed整日排除，禁止猜测二选一；须在当日3行P1/P2定稿前完成 | 最新视图重跑2896校验器POOL_CONFLICT=0，或disputed排除+证据留存 |
| 02 | SIGNAL_DATE_MISMATCH 2685 2026-12-03 sz002942不在12-03池、恰在12-02池 | 查生成日志定真信号日（真因未核实前冻结该行）；追加修正行改signal_date并连带entry/planned_exit，或status=void作废；禁止原地改日期 | SIGNAL_DATE_MISMATCH=0，或void排除 |
| 03 | ENTRY_PRICE_CONFLICT 2026-12-08 sz001234：63收盘19.72 vs 2685开盘20.00，差-1.40% | 定版19.72为entry_price（close）、20.00降ref_open；追加对账/修正行，旧浮动标v2685-open不回改；与该行P1合并只追加一行 | ENTRY_PRICE_CONFLICT=0 |

## P1逐行动作（13，ENTRY_PRICE_TYPE）

统一动作：append-only追加修正行——entry_price_type=close、entry_price=入场日raw收盘价（注price_source+data_asof，本清单不给数值）、原开盘价移ref_open、caliber_version=v2-2896、supersedes_id指旧行；收盘价取不到status=pending，不得以开盘价冒充；浮动收益只在新口径行重算。验收：最新视图ENTRY_PRICE_TYPE=0且13行ref_open与下表原开盘价逐一相等。

| 信号日→入场日 | 代码 | 原开盘价（→ref_open） |
|---|---|---|
| 2026-12-03→12-04 | sz001234 / sz002942 | 20.23 / 14.15（sz002942待P0-02信号日裁定后定稿） |
| 2026-12-08→12-09 | sz001234 | 20.00（与P0-03合并，收盘19.72已有63行） |
| 2026-12-09→12-10 | sh603900 / sz001234 / sz002999 | 4.86 / 19.75 / 5.13（待P0-01池裁定后定稿） |
| 2026-12-10→12-11 | sh603378 / sz002743 / sz002816 | 3.60 / 3.53 / 14.65 |
| 2026-12-11→12-14 | sh603378 / sz001234 / sz002743 / sz002816 | 3.58 / 20.53 / 3.60 / 14.82 |

## P2逐行动作（32，MISSING_FIELD=16行×2字段）

统一动作：append-only追加补字段行——pool_snapshot_id=信号日池快照id、data_asof=数据截止时点，须从生成日志/快照文件重建并注来源；不可重建则明示legacy_unrecoverable+caliber_version=legacy-pre-v2并排除出v2统计，禁止编造id/时间凑齐校验。验收：最新视图MISSING_FIELD=0，或剩余每项均legacy_unrecoverable明示排除；无来源id即验收失败。

16行清单（每行缺pool_snapshot_id+data_asof两项）：63/340 2026-12-08 sz001234、sz002999；340 2026-12-08 sh603900（eps过滤行，同补）；2685 2026-12-03 sz001234、sz002942；2026-12-08 sz001234；2026-12-09 sh603900、sz001234、sz002999；2026-12-10 sh603378、sz002743、sz002816；2026-12-11 sh603378、sz001234、sz002743、sz002816。

## 附带：补充检查75项（不计48，同属P2类，执行序与P2同批）

| 类型 | n | 动作 |
|---|---|---|
| SLOT_SEED_MISSING | 16 | 旧行不可补seed（补造即造假）：标legacy槽位不可对账、排除K=1单票统计；新行生成端seed必入账 |
| CALIBER_VERSION_MISSING | 16 | 追加标注旧口径版本（按来源v63/v2685-open等），新旧分开统计 |
| EPS_VERSION_MISSING | 16 | 能查当时eps_value/asof则补并注来源，查不到标未核实；sh603900于12-09纳入与否待P0-01连带判定 |
| PLANNED_EXIT_MISSING | 13 | 追加修正行planned_exit_date=入场+10交易日（交易日历注来源，本清单不算日期） |
| UNVERIFIED_POOL | 7 | 补池快照证据或维持未核实排除V1判定；禁止扩展面板冒充冻结面板 |
| ENTRY_PRICE_NULL_IN_JSON | 3 | 报告给值/行情源核对后追加修正行统一两处，注price_source；核不实标未核实 |
| HEARTBEAT_MISSING | 4 | 补心跳行status=missing/disputed如实标，缺页不得补写成空池 |

## 执行序与验收重跑命令

执行序：P0（池→信号日→价差）→P1（13行批量追加）→P2+补充（字段/标注/心跳）→生成端按v2落盘防新增。P0未决行冻结不入任何纸面统计。

```bash
# A 本清单复跑（应P0=3 P1=13 P2=32 total=48）
cd ~/workspace/helper2906_2910/2908_纸面修复清单 && python3 run.py > output.txt 2>&1; grep -E '^COUNTS|formal_pass' output.txt
# B 修复前基线复跑（历史行未改，应仍ADJUDICATED errors=48 SUPPLEMENTARY n=75）
cd ~/workspace/helper2901_2905/2902_纸面校验全量 && python3 run.py > /tmp/2902_rerun.txt 2>&1; grep -E 'ADJUDICATED|SUPPLEMENTARY|formal_pass' /tmp/2902_rerun.txt
# C 修复后验收：修正视图校验脚本待建（未核实）；建成后对supersedes链末行视图跑2896 validate()，
#    期望P0三类=0、ENTRY_PRICE_TYPE=0、MISSING_FIELD=0或全legacy_unrecoverable明示排除；
#    未建成前不得宣称修复完成
python3 <修正视图校验脚本:待建未核实> --view latest --validator 2896
```

## P2固定表（参照2899/2902格式；本项为修复清单、无回测，基线数字未重跑）

| 项目 | 2908 |
|---|---|
| 样本数 | 2902裁定48错（冷门62纸面16行）+补充75项附带；已平仓0笔（沿2902） |
| 区间 | 信号2026-12-03..2026-12-11，入场2026-12-04..2026-12-14（沿2902） |
| 宇宙与ST/退市口径 | 冷门62主板口径沿2896/2902，本项未重算mask/elig/isST；退市覆盖未核实 |
| 入场与离场时点 | 期望信号次一交易日收盘买、入场+10交易日收盘卖；实际13行开盘入场（P1）、计划出场13行未记（补充项） |
| 事件层（0.5%） | 不适用（修复清单不算收益） |
| 成本0.25%/0.5%/1%三列（中位） | 未跑（不重跑引擎；基线锚点沿2902，未核实本项复现） |
| 终值中位p10 p90（0.5%） | 未跑（同上） |
| 最大回撤（0.5%） | 未跑（同上） |
| 两段（0.5%） | 未跑（同上） |
| 逐年（0.5%） | 未跑（同上） |
| 按周等权t | 未跑（同上） |
| 对照组及差值 | 分级对照：P0=3/P1=13/P2=32，实质16 vs 字段缺口32，与2902裁定逐项对账一致（run.py CHECKS全True） |
| 滚动样本外 | 纸面即样本外；真OOS收益未核实（已平仓0笔） |
| 五线/分半 | 不适用（无策略结论）；292门槛下不报过线 |
| 结论一句 | 48错分P0=3/P1=13/P2=32逐行出append-only修复动作与验收命令，只清单不改历史行，formal_pass=0 |

可复跑命令：`cd ~/workspace/helper2906_2910/2908_纸面修复清单 && python3 run.py > output.txt 2>&1`（秒级；只读2902 output.txt，不联网、不改历史行）

## 未核实清单

- 12-09池孰对、sz002942信号日错位真因、13行入场日raw收盘价、16行pool_snapshot_id/data_asof可否重建、12-10/12-11池快照、sh603900于12-09的eps、修正视图校验脚本（待建）、全部出场与实现收益（已平仓0笔）、累计试验精确数。
- 纸面only，不动真钱、不下单；只清单，未执行任何修复写入，未改HELPER_TODO。

## 漏斗

2902裁定48错（实质16+字段32）+补充75 → run.py解析计数 → P0=3（冲突冻结）/P1=13（开盘入场）/P2=32（字段缺口）逐行动作+验收 → 执行序P0→P1→P2、append-only不改历史行 → formal_pass=0。
