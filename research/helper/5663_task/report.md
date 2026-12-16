# 5663 09:32 账本真写入口副本干跑：5658 写入口缺口的 append＋日期级守卫接线副本设计与干跑验收（只干跑不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 写入口干跑验收项，无新样本。副本干跑 cases=21，passed=21/21（ACCEPT=6、REJECT=15；paper9 用例 7、slip37 用例 12、源路径安全闩 2）；mock/模拟行计入判读腿数 0，纸面 0/30 不变 |
| 区间 | 模拟当日 2026-12-17 09:31–09:32（Asia/Shanghai）；源账本：5611 纸面账本 2026-12-08..2026-12-16（7 行、max_date=2026-12-16）、5630 滑点模板 5 行 EXAMPLE；未真抓行情、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 5611/5630/5658：主板、PIT isST、含退市；isST/amount 缺口本项未重查、状态未核实，故纸面当日行按 HOLD_isST_amount缺口、代码/价留空、计入 0 |
| 入场与离场时点 | 本项不产生入场/离场，只验写入口：当日且 ≥09:32 才许 append；09:31 提前写、回填过去日、重复、缺口日填码、未来日提前写均 REJECT 且副本字节不变 |
| 成本 0.25%/0.5%/1% | n/a（写入口干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列；S8 模拟行 slip 值沿 5638 mock，非实测不判读） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（失败分支对照见下：REJECT=15，含源路径未武装 2） |
| 滚动样本外 | n/a（无真 OOS；纸面仍 0/30） |
| 结论一句 | 5658 写入口缺口已落成统一真写入口 `append_0932()` 副本设计并干跑 21/21：正常当日追加 6 处 ACCEPT（旧字节精确前缀、行数恰+1），回填/重复/填码/提前写/示例冒充计数/过期快照/表头不符/源路径未武装共 15 处 REJECT 且字节零改动，三源文件 SHA 干跑前后全等，但入口未武装、未接源账本、接口可达性未核实，formal_pass=0 |

可复跑命令：`cd ~/workspace/5663_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；全部写入临时副本，源账本只读，`armed` 恒 False，不真抓、不下单）。

formal_pass=0（写入口干跑验收，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 接线设计（run.py `append_0932()` 本体）

```python
append_0932(target, schema, row, *, today, at_time, armed=False,
            strict_one_per_date=False) -> (verdict, reason, appended)
```

- **接线点（父级未来实装，本项未执行）**：滑点侧 5648 补丁打印的 37 列行解析为 dict → `append_0932(正式滑点账本, "slip37", row, armed=True)`；纸面侧每日 09:32 当日行 → `append_0932(5611 paper_ledger.csv, "paper9", row, armed=True)`。正式滑点账本路径未定（5630 建议以模板表头起新文件、示例行不带入；S12 已验 header-only 首行可落），归父级定。
- **安全闩**：target 解析为已登记源账本路径（5611 账本/5630 模板）且 `armed=False` → REJECT `source_write_not_armed`，干跑或误接线也写不进源账本（G1/G2 实测）；`armed=True` 只许父级真写时显式传，本脚本从不传。
- **paper9 守卫**：5628 日期级守卫原样——日期已在账本/过去日/未来日/当日未到 09:32 一律 REJECT，只判日期与时点、不看代码/状态，填码改状态绕不过，一日一行。
- **slip37 守卫**：日期级窗口守卫（`entry_date` 必须=当日且 ≥09:32，过去回填/未来提前写 REJECT）＋ `leg_id` 唯一 ＋ `(entry_date,code,side)` 唯一。默认不做一日一行：买/卖腿同日可能并存（是否真会出现同日双腿**未核实**，父级确认；S8 验同日第二腿可落）；若口径为一日一腿，`strict_one_per_date=True` 即切严格日期级（S9 已干跑该分支 REJECT）。
- **计数纪律**：`EXAMPLE_NOT_MEASURED` 或 `INVALID_*/MISSING_*` 行 `count_in_30leg=1` → REJECT；INVALID 留痕行计 0 可落账（沿 5641 S5）；`VALID_MEASURED` 行 `snap_time` 须为当日 09:32:00±5s，否则 REJECT（过期快照不得冒充有效实测落账）。
- **落账力学**：行字段集与表头逐字核对 → 守卫 → 单行 append（`ab`＋flush＋fsync，缺尾换行自动补）→ 复读自检旧字节精确前缀/行数恰+1/末行逐字一致；REJECT 不写一字节、不重试改日期改代码绕过、记录 reason 停当日追加。

## 干跑明细（数字原样出自 output.txt）

- **paper9（P1–P7）**：P1 当日 HOLD 行 ACCEPT（7→8、prefix_ok=True）；P2 重复当日、P4 缺口日 2026-12-09 填码 sz001234 均 REJECT `date_already_in_ledger_no_backfill_no_rewrite`；P3 回填 2026-12-07 REJECT `past_date_backfill_forbidden`；P5 未来日 2026-12-18 REJECT `future_date_early_write_forbidden`；P6 当日 09:31 REJECT `today_before_0932_not_due`；P7 无尾换行副本 ACCEPT（7→8）。REJECT 副本均 8→8/7→7、SHA 不变。
- **slip37（S1–S12）**：S1 当日 EXAMPLE 行 ACCEPT（5→6、计 0）；S2 重复 leg_id REJECT `duplicate_leg_id_replay_forbidden`；S3 回填 2026-12-16 填码 REJECT `past_date_backfill_forbidden`；S4 未来日 REJECT；S5 当日 09:31 REJECT；S6 EXAMPLE 行 count=1 REJECT `example_or_invalid_row_must_not_count_in_30leg`；S7 INVALID_MISSING_FIELDS 留痕行计 0 ACCEPT（6→7）；S8 模拟 VALID_MEASURED 形状同日第二腿 ACCEPT（7→8，leg_id/note 明标模拟、副本删除不计 30 腿）；S9 `strict_one_per_date=True` 变体 REJECT；S10 snap 09:32:15 的 VALID_MEASURED 行 REJECT `valid_measured_snap_outside_0932_window`；S11 表头不符 REJECT `header_mismatch_fail_closed`；S12 header-only 正式账本首行 ACCEPT（0→1）。主副本终态 8 行、counted_in_copy=1（仅 S8 模拟行）。
- **安全闩（G1–G2）**：入口直指 5611 源账本/5630 源模板且未武装，均 REJECT `source_write_not_armed`、源字节不变。
- **汇总**：`FUNNEL cases=21 passed=21/21 paper_cases=7 slip_cases=12 source_guard_cases=2`；ACCEPT=6（P1/P7/S1/S7/S8/S12）、REJECT=15。
- **源未动**：三源 SHA 干跑前后全等——5611 账本 `119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c`（1201B、7 行）、5630 模板 `1a7b42bd00353d3612b68875486f15b016932c053684c0c22461ee56d9e8a453`（2624B、5 行 EXAMPLE、counted=0）、5638 源 `56e14a6bb68582e695aecfb85032d64bd7a8cb74141441e557450125962acf82`（与 5658 记录一致）。

## 未核实与边界

- 新浪单票 hq 接口可达性、响应字段序、09:32 耗时：**未核实**（本项未真抓，沿 5638/5648/5658）；干跑通过只证明写入口守卫与落账力学，不证明真抓行能产生。
- 正式滑点账本路径、同日双腿是否真实出现（决定 `strict_one_per_date` 取值）、5648 补丁合入与 `armed=True` 武装时点：未定/未发生，归父级，未核实。
- isST/amount 缺口 HOLD、bid1_vol/ask1_vol/open_vol 本地不可得：沿既有记录，本项未重查、未关闭。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源文件、未联网抓行情、未下单。
