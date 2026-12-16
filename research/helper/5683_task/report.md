# 5683 armed 补丁与 5648 接线合并副本集成干跑：5678 merge_ready 下两补丁同副本合入＋5641 彩排复跑（只副本不合入源不武装不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 合并副本集成干跑项，无新样本。checks=31/31（A 同副本合入 6、B 接线行→收紧写入口集成 10、C 5641 彩排镜像复跑 15，含 S4/S5 形状子核 2）；mock/模拟行计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 模拟当日 2026-12-17 09:31–09:32（Asia/Shanghai，mock 时钟 09:32:01/窗外 06:30）；源只读 20 文件（5678/5673/5663/5648/5641 各三文件＋5638 run.py＋5611 纸面账本 7 行、5630 滑点模板 5 行 EXAMPLE、5631 548/632 账本各 1 行 HOLD），SHA 干跑前后全等；封网 mock、未真抓、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5631/5641/5648/5663/5673/5678：主板、PIT isST、含退市；isST/amount 缺口本项未重查、状态未核实，纸面当日行仍 HOLD、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场，只验合并副本链路：补丁版 5638 窗内打印 37 列行→dict→补丁版 5663 `append_0932(...,armed=True)` 落副本；登记源路径副本仅字面 True 解除安全闩，窗外不抓不落账 |
| 成本 0.25%/0.5%/1% | n/a（合并副本集成干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；mock slip_exec=0.000477 为合成值不判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（分支对照见下：armed=True ACCEPT vs armed=1/省略 REJECT，B02–B04） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 两补丁同副本合入＋集成＋5641 彩排复跑 31/31：armed 收紧补丁落 5663 副本恰 1 行（SHA `2b93824d…5c5` 与 5678 记录一致）、5648 接线补丁落 5638 副本 2 hunk（+26/−2，副本 SHA `c8487454…c367`），反序合入 SHA 全等、双反向 patch 精确回滚至源 SHA，接线 mock 行经收紧写入口仅字面 True 落滑点副本（5→6）、armed=1/省略/重复全 REJECT、超时 fail-closed 行留痕计 0、窗外不抓不落，5641 镜像彩排 S0–S9 全过（纸面副本 7→8 HOLD、滑点副本 5→7 计 0、548/632 HOLD 不变），20 源 SHA 全等、补丁未合入源、未武装、arm_ready 仍 False，formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1217/5683_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；全部写入临时 merged_copy/ 与账本副本，真实源账本只以 armed=False/省略调用收紧版、从不传 True 或任一真值，socket 守卫封网，不下单）。

## A 同副本合入（6/6，数字原样出自 output.txt CHECK 行）

- 补丁常量不重写：armed `OLD_LINE/NEW_LINE` AST 抽取自 5678 run.py，5648 `OLD_IMPORT/NEW_IMPORT/OLD_STUB/NEW_WIRING/MOCK_OK` AST 抽取自 5648 run.py；合入前断言各锚点恰 1 处，否则停。
- **A01 armed 补丁**：5663 副本 diff 恰 1 行（`not armed`→`armed is not True`），副本 SHA `2b93824dc70bc30364f00a14c426be377ccdddd5405c43bf32f0109f273d85c5`，与 5678 合入后预期记录一致；源 SHA `63b1dc32…7b9e` 未动。
- **A02 5648 接线补丁**：5638 副本 2 hunk、+26/−2 行，副本 SHA `c848745450aaabd34e2478cd2a869a0c313fdbfdb31b455cab3e5e82e302c367`（本项新算值，5648 未记录副本 SHA，未核实其与别处记录的一致性——无别处记录）；`main()` 合入前不调用 fetch、合入后调用，stub 文本消失。
- **A03** 两副本均可编译，`append_0932` 签名（含 `armed=False` 默认）不变，`SNAP_RECORD_TYPE` 只在接线副本、收紧副本 0 处。
- **A04 顺序无关**：反序（先接线后 armed）合入第二 merged_copy，两副本 SHA 与正序全等——目标文件不重叠（5678 A10/C 组结论在合并副本上实证）。
- **A05 双回滚**：两副本反向 patch 后文本与源全等，SHA 分别回到 `63b1dc32…7b9e`（5663）与 `56e14a6b…cf82`（5638）。
- **A06 前置**：5678 output `merge_ready=True arm_ready=False`、5648 output `patch_merged_to_source=False`、5641 output `checks=13 passed=13/13`（复跑基准）均在位。

## B 集成端到端（10/10：ACCEPT 2、REJECT 5、形状/窗外 3）

- **B01** 补丁版 5638 mock_ok（600000 买，snap 09:32:02）exit=0、fetch_calls=1，37 列头与 slip37 逐字一致，`EXAMPLE_NOT_MEASURED`、count=0、bid1/ask1=10.4700/10.4800。
- **B02** 该行 dict→补丁版 `append_0932`（滑点副本登记为源路径）armed=True ACCEPT 5→6、旧字节精确前缀；**B03** armed=1、**B04** armed 省略均 REJECT `source_write_not_armed`、副本 SHA 不变——合并后真值放行风险已消除（对照 5673 O 组原函数 armed=1 ACCEPT）。
- **B05** 同行重复 armed=True REJECT `duplicate_leg_id_replay_forbidden`（6→6），收紧不绕重复守卫。
- **B06/B06b** mock 超时行 exit=3、`MISSING_TIMEOUT`、价格留空、count=0，经收紧写入口 armed=True 留痕落副本 5→6 不计腿（fail-closed 行可落账留痕，沿 5641 S5/5663 S7 口径）。
- **B07** 窗外 06:30 exit=2、fetch_calls=0、无行产生、不调用 append。
- **B08/B09** 真源（5630 模板/5611 账本）仅未武装调用收紧版，均 REJECT、源字节不变；真源从未以 True 或任一真值调用。

## C 5641 彩排复跑（15/15，镜像 S0–S9；纸面/滑点改经补丁版写入口，armed=True 仅对副本）

- **C01 S0** 表头 9/37/20/20、源行数 7/5/1/1、滑点计入 0、max_date=2026-12-16，与 5641 S0 一致。
- **C02 S1** 09:31 提前写 REJECT `today_before_0932_not_due`（7→7）；**C03 S2** 09:32 当日 HOLD 行 ACCEPT 7→8、精确前缀；**C04 S3a** 重复、**C05 S3b** 缺口日 2026-12-09 填码均 REJECT `date_already_in_ledger_no_backfill_no_rewrite`；**C06 S3c** 未来日 REJECT；**C07** 终态 8 行、末行 HOLD、代码空、计入 0——与 5641 S1–S3 判定逐项一致，唯执行入口由 5633 语义复刻换为合并副本的补丁版 `append_0932`。
- **C08/C08b S4** 滑点 EXAMPLE 填行改由接线补丁 mock 行产生（非 5641 的 EXAMPLE-01 抄值）：armed=True ACCEPT 5→6，slip_exec=0.000477 公式复算 formula_ok=True，counted_sum=0。
- **C09/C09b S5** 缺字段（snap_time,last_px,bid1,ask1,bench_mid,sim_fill）INVALID 留痕行 ACCEPT 6→7、counted_sum=0；与 5641 的一处构造差异：side=sell 以避开写入口 `(entry_date,code,side)` 重复守卫（5641 为直 append 无此守卫），缺字段集合与判定不变。
- **C10 S6** EXAMPLE 行 count=1（code 改 002415 以隔离计数守卫，沿 5663 S6）REJECT `example_or_invalid_row_must_not_count_in_30leg`（7→7 不变）。
- **C11 S7 / C12 S8** 548/632 各 HOLD 1 行核验＋缺字段信号行 REJECT `missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price`，副本 1→1 不变（沿 5641 逻辑，无写入口可接）。
- **C13 S9** 20 源文件 SHA 干跑前后全等（全长见 output.txt SOURCE_UNTOUCHED 行）。
- 彩排终态漏斗：`paper_copy_rows=8 slip_copy_rows=7 slip_counted=0 ledger548_copy_rows=1 ledger632_copy_rows=1`，与 5641 终态一致。

## 判定与未核实边界

- **merged_copy_integration_ok=True**：两补丁在同一副本目录合入后链路通（接线产行→收紧写入口落账、守卫与彩排判定不漂移）；**merge_applied_to_source=False、arm_ready=False** 不变——合入源与武装仍须父级另行批准，本项未执行。
- open 项沿 5678 未清：正式滑点账本路径未定、`strict_one_per_date` 未定、SNAP_RECORD_TYPE 真抓纪律待父级核对（本干跑设 EXAMPLE 强制计 0）、新浪单票 hq 接口可达性/字段序/09:32 耗时**未核实**（封网 mock）、isST/amount 缺口 HOLD 未重查、bid1_vol/ask1_vol/open_vol 本地不可得。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源文件、未联网抓行情、未下单、不动真钱。

formal_pass=0
