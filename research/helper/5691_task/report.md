# 5691 632 pre 五项可本地预核实证：5686 pre 闸 G0/E01/E11/IN/RB 本地实核 26/26、执行时 pending 11 子项，立即 dispatch 仍 NO-GO（只预核不 dispatch 不回填）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 预核项，无新样本。pre 五项（G0/E01/E11/IN/RB）本地实核 26 项（G0 5/E01 6/E11 4/IN 5/RB 6）全过 26/26；执行时 pending 子项 11（E01 4/E11 2/IN 2/RB 3，G0 0）；状态 GO 1（G0）、NO-GO 1（E01）、PENDING 3（E11/IN/RB）；纸面 0/30，独立周 n/a |
| 区间 | 基准时点沿 5671 线上快照 updated_at 2026-12-16T04:58:07Z（16,389 行）、5676 改版、5681 机检、5686 闸门表；核查日 2026-12-17；未 dispatch、未回填、未推仓库、未改 HELPER_TODO/DAILY |
| 宇宙与 ST/退市口径 | 沿 632 冻结口径，不筛股、不改定义；PIT isST/amount 缺失沿 5640、fail-closed，本项未重查，HOLD 不因预核解除 |
| 入场与离场时点 | n/a（只本地预核，不执行回填、不 dispatch workflow、不写源表） |
| 成本 0.25%/0.5%/1% | n/a（预核项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面 0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（新旧基准对照见 5676/5681；本项只拆本地可核与执行时 pending） |
| 滚动样本外 | 无真 OOS；632 纸面 HOLD 0/30 不变 |
| 结论一句 | 5686 pre 五项中能本地预核的 26 项实核全过（判据版本 GO、时点快照件身份/结构、并发规则、inputs 定版四元组、回滚程序/禁令均本地成立），但 11 个子项本质须执行时核（E01 新鲜快照重下重算、E11 在跑状态、IN 实际录入、RB 批准路径与新鲜回滚源），故立即 dispatch 仍 NO-GO、pre 五项执行时全核过后才 conditional GO；只预核未执行，formal_pass=0 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0747-1217/5691_task && python3 run.py > output.txt`（本地实跑 exit=0，复跑 output 逐字一致已验；纯本地只读，源文件 11 件 SHA 前后不变 `source_sha_unchanged=True`，不联网、不 dispatch、不回填）。

formal_pass=0（预核项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30、HOLD 维持）。

## 逐项：本地实核 vs 执行时 pending（output.txt）

### G0 判据版本 — GO（本地全核，5/5，pending 0）

- 本地实核：5686 output 中 pre 闸恰 5 项（G0/E01/E11/IN/RB）；5681 机检残留 `old_residual_hits=0`、自洽 18/18；5676 干跑 21/21 且 executed/dispatch/backfill 全 False；5661 原表确含旧闸「E10 upsert日志最终行数≥16,643」、5686 明示原表旧判据禁用（禁用理由本地成立）；现行基准三处同值（E06/E10 下限 16,389，键集 hash `1571a50a…b8bb5` 在 5671/5676 逐字一致）。
- pending：无。G0 是五项中唯一可本地闭合的一项。

### E01 快照 — NO-GO（pending 刷新；本地 6/6，pending 4）

- 本地实核：5671 线上快照件身份未漂移（524,200 B，文件 sha256=`350fe047…e143`=5671 记录的线上 digest）；parquet 魔数 PAR1 头尾齐、footer_len=5,431（结构核，非内容重读）；时点元数据留档齐（Release id 477163625、asset id 888739684、updated_at 2026-12-16T04:58:07Z）；算术闭合 16,643−254=16,389、线上双源 8,210+8,179=16,389；schema 期望 10 列列名/顺序在 5661 定版、5671 实核线上与本地全等（时点）；本机 parquet 引擎全缺（pyarrow/fastparquet/duckdb/polars 均无）——快照内容本地不可重读，只能 SHA+魔数身份核，内容口径沿 5671 实核、本地未核实。
- pending（执行时）：① dispatch 前重下线上 `ann_202612` 并记新 asset_id/updated_at；② 重算行数/逐日/双源/schema/键集 hash（须有引擎环境或沿 5671 法）；③ 基准若已变先更新 E06/E08/E10 基准再 dispatch；④ 资产表重核（`ann_202611` 是否已出现）。

### E11 并发/时机 — PENDING（本地 4/4，pending 2）

- 本地实核：日常窗定版（crawl-ann schedule UTC11:00 周一至五=北京 19:00）；并发结构定版（crawl-ann 有 concurrency 组 cancel-in-progress=false，backfill-ann 无组可竞态同一资产）；判据文本 5661/5686 一致（无并发+避 19:00 日常窗）；载体约束在文（timeout120、contents:write）。
- pending（执行时）：① 执行窗查 backfill-ann/日常 crawl-ann 在跑与排队状态（本地无从证明无人跑）；② 实际执行时刻避开北京 19:00 日常窗。

### IN inputs 录入 — PENDING（本地 5/5，pending 2）

- 本地实核：载体定版 crawl-ann workflow_dispatch、禁 backfill-ann（仅 years 整年）；inputs 四元组 start=2026-12-01/end=2026-12-07/date=''/force='0' 在 5661/5666/5676 三文逐字一致；env 映射 START/END 对齐，date/force 回填分支被忽略但仍须按定版录入留痕；窗长闭区间 7 自然日（12-01 周二~12-07 周一，含周末两日，与 E04 判据对齐）；录入记录锚定版（增记基准行数+键集 hash）。
- pending（执行时）：① UI 实际录入四元组逐字复核（定版值已核≠已录入）；② 录入时记录新鲜基准行数+键集 hash（非 5671 时点值）。

### RB 回滚就绪 — PENDING（本地 6/6，pending 3）

- 本地实核：回滚源唯一性 5666/5686 一致（dispatch 前线上快照件）；本地 16,643 副本身份未漂移（532,819 B、PAR1）且明文禁止作回滚源、与线上件 sha/字节均异不可混用；回滚动作须批准在文（5666 须另行批准、5686 `upload --clobber` 须批准），本地无批准记录；回滚复验期望三 hash（文件/键集/全行）定版在文；`ann_202611` 线上时点无资产/无快照可恢复、新建处置未核实另行批准、本地 15,914 行禁冒充；回滚后禁直接重试、先查 fetch_asset 失败因。
- pending（执行时）：① 回滚批准路径/批准人预先明确（未核实）；② 以 dispatch 前新鲜线上快照件为实际回滚源（5671 件仅时点记录）；③ `ann_202611` 若新建的处置批准。

## 未核实与边界

- 线上资产当前状态（5671 后是否被日常爬取更新）、当前 workflow 在跑情况、实际 inputs 录入、回滚批准路径、快照内容本地重读（本机无 parquet 引擎）、254 键逐行成因、`ann_202611` 处置：**未核实**，即上述 11 个 pending 子项，本预核不冒充 GO。
- 本地预核只证判据/定版值/时点件身份就绪，不证线上当前状态、无并发、已录入、已批准；本地 26/26 不改变 5686 的立即 dispatch NO-GO 判定。
- 本项只交付本地三文件（report.md+run.py+output.txt）：未推仓库、未改 HELPER_TODO/DAILY、未 dispatch、未回填、未改源清单、未下单；源文件 11 件 SHA 前后不变。

## 结论

5691 完成：5686 pre 五项本地可核部分实核 26/26（G0 本地闭合 GO，E01 时点件身份/结构、E11 规则、IN 定版四元组、RB 程序/禁令均成立），执行时 pending 11 子项逐项标明（E01 刷新 4/E11 在跑 2/IN 录入 2/RB 批准与新鲜源 3），立即 dispatch 仍 NO-GO、pre 执行时全核后才 conditional GO；只预核未执行，632 HOLD 0/30，formal_pass=0，不报过线。
