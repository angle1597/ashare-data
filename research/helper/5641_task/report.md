# 5641 09:32 全流程彩排实证：62 账本守卫追加＋滑点模板填行＋548/632 HOLD 副本串联干跑，源文件 SHA 不动

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 彩排实证项，不新增回测/实测样本。串联检查 checks=13，passed=13/13；副本终态：62 账本 8 行（7→8）、滑点 7 行（5 示例＋1 EXAMPLE 彩排＋1 INVALID 缺字段）、548/632 各 1 行 HOLD；纸面 62/548/632 各 0/30，滑点计入腿数 0 |
| 区间 | 模拟当日 2026-12-17 09:31–09:32（Asia/Shanghai）；62 源账本 2026-12-08..2026-12-16（max_date=2026-12-16），滑点示例沿 5630（2026-12-07→12-08 等），548/632 HOLD 沿 5631 |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5631：主板、PIT isST、含退市；isST/amount 缺口本项未复核、状态未核实，故 62 当日行 HOLD_isST_amount缺口、代码/名称/入场价留空、计入 0；548/632 代码/信号日留空 |
| 入场与离场时点 | 本项不产生入场/离场，只彩排 09:32 追加顺序：09:31 提前写 REJECT→09:32 经 5633 `daily_append()->append_with_guard()` 追加当日 HOLD 行 ACCEPT→重复/回填/未来 REJECT→滑点 EXAMPLE 填行与缺字段分支→548/632 HOLD 核验与缺字段信号行 REJECT→源 SHA 复核 |
| 成本 0.25%/0.5%/1% | n/a（彩排项，不跑回测、不产生收益数字） |
| 终值中位 p10 p90 | n/a（纸面各 0/30、滑点计入 0 腿，无可计终值；EXAMPLE 占位 slip_exec=0.000954 非实测不判读） |
| 最大回撤 | n/a（同上） |
| 两段 2021–23/2024–26 | n/a（账本/示例仅 2026 年） |
| 逐年 | n/a（同上） |
| 按周等权 t | n/a（无收益序列） |
| 对照组及差值 t | n/a（无对照组收益序列；失败分支对照见下：REJECT 7、缺字段 INVALID 1、HOLD 3） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 HOLD 0/30） |
| 结论一句 | 09:32 全流程副本串联彩排 13/13：唯一 ACCEPT 为 09:32 追加 62 当日 HOLD 行（7→8、旧字节精确前缀），提前写/重复/回填/未来/示例冒充计数/548·632 缺字段信号行共 7 处 REJECT 且副本字节不变，滑点缺字段行 INVALID 留痕不计、EXAMPLE 填行不计 30 腿，5 个源文件 SHA 干跑前后全等，formal_pass=0 不报过线 |

可复跑命令：`cd ~/workspace/5641_task && python3 run.py > output.txt`（exit=0，复跑 output 逐字一致已验；全部写入临时副本，源文件只读）。

formal_pass=0（彩排实证，不涉及过线候选，不跑五线/分半；不推仓库、不改 HELPER_TODO、不动真钱/不下单）。

## 实跑顺序（数字原样出自 output.txt）

- **S0 预检**：源 5 文件 SHA/字节落 output（62 账本 1201B、滑点模板 2624B、548 账本 802B、632 账本 839B、5633 run.py 6995B）；表头字段 9/37/20/20（548/632 同构=True）；源行数 7/5/1/1，滑点示例 5、计入 0；AST 核 5633 `daily_append/append_with_guard/guard` 三函数存在（5633 为顶层脚本不可 import，本项逐字复刻其 guard 语义于副本执行，guard 只判日期与时点）。
- **S1 09:31 提前写**（新鲜副本）：REJECT `today_before_0932_not_due`，appended=0，副本 7→7、SHA 不变。
- **S2 09:32 追加当日 HOLD 行**（主副本）：ACCEPT `append_today_at_or_after_0932`，appended=1，副本 7→8、prefix_ok=True，末行 2026-12-17/HOLD_isST_amount缺口/代码留空/计入 0。
- **S3 守卫失败分支**：S3a 重复当日、S3b 回填缺口日 2026-12-09 填码 sz001234 均 REJECT `date_already_in_ledger_no_backfill_no_rewrite`；S3c 未来日 2026-12-18 REJECT `future_date_early_write_forbidden`；三者 appended=0、副本 8→8、SHA 不变。
- **S4 滑点 EXAMPLE 填行**：照 5630 表头与 EXAMPLE-01 数值填 `EXAMPLE-REHEARSAL-01`（600000 buy、slip_exec=0.000954、公式复算 formula_ok=True），record_type=EXAMPLE_NOT_MEASURED、note 标 EXAMPLE、count_in_30leg=0，副本 5→6、旧字节精确前缀、counted_sum=0。
- **S5 滑点缺字段分支**：必填缺 `snap_time,last_px,bid1,ask1,bench_mid,sim_fill`（09:32 快照未取得）→ `INVALID_MISSING_FIELDS` 留痕行 append（副本 6→7）、count_in_30leg=0，不以开盘/收盘价冒充 09:32 价，counted_sum 仍 0。
- **S6 EXAMPLE 冒充实测计数**：EXAMPLE 行 count_in_30leg=1 → REJECT `example_row_must_not_count_in_30leg`，副本 7→7、SHA 不变。
- **S7 548 / S8 632**：各核 HOLD 行 1（status=HOLD、counted=0、代码/信号日空、纸面 0/30，不追加重复 HOLD）；缺字段信号行（缺 code/signal_date/disclosure_time/entry_date/entry_price）尝试 append → REJECT `missing_fields_hold_fail_closed:...`，副本各 1→1、SHA 不变。
- **S9 源 SHA 复核**：5 源文件 sha_before=sha_after 全等（62 `119bcbc0…082e4c`、滑点 `1a7b42bd…8a453`、548 `d6b98f25…75903a`、632 `eb495441…4c97c`、5633 run.py `0c3b81f8…950b3c`，全长见 output.txt）。

## 失败分支汇总

`FAILURE_BRANCHES REJECT=7（S1 提前写、S3a 重复、S3b 回填、S3c 未来、S6 示例计数、S7/S8 缺字段信号行） 缺字段=1类（S5 滑点 INVALID 留痕不计；S7/S8 同因 REJECT） HOLD=3（62 当日行、548、632） ACCEPT=1（S2） EXAMPLE填行=1（S4 不计）`；漏斗 `FUNNEL sources=4 copies=4 ledger62_copy_rows=8 slip_copy_rows=7 slip_counted=0 ledger548_copy_rows=1 ledger632_copy_rows=1`。

## 未核实与边界

- isST/amount 缺口是否已解、548 新鲜披露源、632 当日新信号与披露时点、09:32 真实盘口快照：本项均未核实，故全程 HOLD/EXAMPLE/INVALID，无一计入纸面或 30 腿。
- 彩排只证顺序与分支语义，不证实盘可执行性/滑点量级；真实 09:32 运行须先解数据门、取真实快照，EXAMPLE/INVALID 行不得带入判读（靠 record_type/count_in_30leg 过滤）。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO、未改任何源文件。
