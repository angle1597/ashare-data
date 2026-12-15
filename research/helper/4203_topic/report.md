# 4203 premLT20 面板增量追加器规格设计

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4203 | premLT20面板增量追加器规格设计：4198定位下追加器输入/网格延伸/对账判据预注册，只写规格不写面板不造数 | 2026-12-15 | 4198冻结：12面板写入器全定位、全量重建/对齐/拷贝、网格钉死2026-12-08、无增量追加器；4193冻结：HOLD四判据C1最大日≥2026-12-15等；本项只读复测＋规格预注册，不写面板不联网不测收益；premLT20只排除非买入 | 面板12/12最大日全2026-12-08→写入器7个追加逻辑0→输入7项全存在、gap缺amount/isST/turnover→规格R1-R7冻结 | 追加器规格已写死（输入/网格/字段/原子写/对账/回滚/HOLD解除），但追加器未建、面板未写、isST/amt/turn新日来源与复权口径仍未核实，HOLD不变 | formal_pass=0 | `cd 4203_topic && python3 run.py > output.txt` |

## 方法

- 先读 4198、4193 三件套；`run.py` 只读复测 4198 口径：12 面板清单（bytes/mtime/T/N/区间/字段 shape+dtype）、7 个写入器追加词计数、7 项候选输入存在性与 mtime、daily/gap/meta 表头、k5 目录；再打印冻结规格常量。未运行任何写入器、未写面板、未联网；新测收益 0 次。

## 关键计数（复制自 output.txt）

```
FUNNEL panels_total=12 panels_found=12 max_day_all=['2026-12-08']
PANEL cache_full5/cache_full5_v2 T=1500 N=3446 O/C/H/L/V float64 bytes=83061558 mtime=2026-12-10
PANEL cache_full5_9y T=2167 N=3446 range=2018-01-02..2026-12-08 bytes=122883988
PANEL cache_full5_stfiltered T=1500 N=3223 bytes=193544808
PANEL bs_aligned/bs_aligned_v2 isST bool,amt float32,close_bs float32 bytes=28960007
PANEL bs_aligned_9y T=2167 bytes=40545077; bs_aligned_stfiltered N=3223 bytes=27241751
PANEL turn_aligned/turn_aligned_v2 turn float32 bytes=16213104; turn_aligned_stfiltered turn float64 bytes=15583239
PANEL top30_panel T=1500 N=3223 周维度284（entry/exit/wret/rank等派生字段）bytes=38810016
FUNNEL writers_checked=7 incremental_appenders=0（27号concatenate=5为拼223列股票、非拼日，沿4198）
INPUT daily_bs.parquet exists=True bytes=194997967 mtime=2026-12-10; meta.csv exists=True mtime=2026-12-10
INPUT part00/part04 exists=True mtime=2026-12-10; k5_json_dirs_local=[]
INPUT daily csv.gz exists=True bytes=88059587 mtime=2026-12-14; gap_20261214.csv exists=True mtime=2026-12-14
HEADER daily_csv_gz=['date','code','symbol','open','high','low','close','volume','amount','prev_close','isST','turnover','source']
HEADER gap_csv=['date','symbol','open','high','low','close','volume_shares','prev_close']
FUNNEL gap_missing_fields=['amount','isST','turnover'] daily_has_amount_isST_turnover_cols=True（新日值沿4193留空、未核实）
CHECKS {'panels_12_found': True, 'max_day_all_2026_12_08': True, 'no_incremental_appender': True, 'gap_lacks_amount_isST_turnover': True} all_pass=True
```

## 规格（预注册，写死；实现须逐条对照，改规格须新编号）

### 1. 追加器输入

- 主输入（OHLCV）：`data-3y/ashare_mainboard_daily_*.csv.gz` 中 `date > 面板最大日` 的行，其上游为 16:30 新浪增量 gap 检查点（4193 已实证渠道）；gap 表头只有 `date,symbol,open,high,low,close,volume_shares,prev_close`。输入文件写入前记录 sha256＋行数＋逐日行数进 manifest，403/429 停爬规则沿 4193、不在本规格放宽。
- isST/amt/turn/close_bs 输入：历史源为 `daily_bs.parquet`（baostock 未复权，03/27 号脚本实证字段 `close/amount/isST/turn`），但其 mtime=2026-12-10、内部最大日未核实（29 号 docstring 转述至 2026-12-09）、本地更新入口未核实；daily csv.gz 虽有 `amount/isST/turnover` 列，新日行该三列沿 4193 为留空、未核实。**写死：三字段新日来源未核实前，bs/turn 面板不得追加**（尤其 isST 为 bool 无 NaN，缺源填 False＝冒充非 ST，禁止）；只许 cache_full5 系先行追加且须标注 bs/turn 滞后，HOLD 不因此解除（见 §7）。
- 复权口径：cache_full5 的 O/C/H/L 为 build5 粗后复权（29 号 docstring 实证）、bs 的 close_bs 未复权；新浪 gap 的复权状态**未核实**，V 与 `volume_shares` 单位关系**未核实**。写死：首次追加前必须用重叠日（源与面板共同最大日）逐 sym 算 `panel_C/源close` 与 `panel_V/源volume` 比值并打印分布；比值恒为 1（相对误差 <1e-6 的 sym 占比 ≥99%）才许原样追加，否则逐 sym 因子＝重叠日比值、且须在最近 5 个重叠日比值稳定（极差相对 <1e-6）才许乘因子追加，任一不满足即中止、不猜口径。
- syms 宇宙冻结：N 固定（3446/3223），新上市不入列、退市保留列填 NaN；源中不在 syms 的 symbol 只计数上报、不扩列。meta.csv 仅作退市核对参考，不作 isST 来源（其表头无 isST，实测）。

### 2. 日期网格延伸

- 只追加 `date > days[-1]` 的新交易日行，旧行永不改写；一次可追加 k≥1 日，但 k 日必须在源中逐日齐全且为面板最大日之后的连续交易日（以源逐日行数 >0 且日期递增判定；真实交易日历未核实，不以自然日推断）。
- 缺日处理：中间缺任一日 → 整批中止（不跳日、不前向填充造行、不插 NaN 日行），补齐源后重跑；源含面板已有日期的行 → 忽略该日并计数（不覆盖旧行）。
- 幂等：幂等键 `(panel, days[-1], target_day)`；target_day 已在 days 中 → 该面板 no-op 并校验文件 sha256 与 manifest 一致；11 块网格面板部分已追加时按面板逐个续跑，未追加的补齐、已追加的跳过，禁止重复拼行。
- 范围：只追加 11 块网格面板；`top30_panel` 为周维度派生面板（284 周 entry/exit 索引），**不追加**，网格延伸后用 `10_build_panel.py` 全量重建并单独对账。

### 3. 各面板字段对齐

| 面板族 | 字段（实测 dtype） | 新行来源 | 缺失填法 |
|---|---|---|---|
| cache_full5 / _v2 / _9y（N=3446） | O/C/H/L/V float64 | daily/gap OHLCV（过 §1 复权/单位关） | 源无该 sym 当日行 → NaN（停牌/退市同此，不前填） |
| cache_full5_stfiltered（N=3223） | 同上 | 不独立追加：由追加后 cache_full5 按其 syms 列表切列生成 | 同左 |
| bs_aligned / _v2 / _9y | isST bool、amt float32、close_bs float32 | daily_bs 增量（未核实，见 §1） | amt/close_bs→NaN；isST 无源→整族不追加 |
| bs_aligned_stfiltered | 同上 | 由 bs_aligned 切列 | 同左 |
| turn_aligned / _v2 | turn float32 | daily_bs.turn（未核实） | NaN |
| turn_aligned_stfiltered | turn float64（保持原 dtype，不降精度） | 由 turn_aligned 切列 | NaN |
| top30_panel | 周派生 37 字段 | 不追加，重建 | — |

- 顺序写死：先追加 3446 基座（cache_full5、bs_aligned、turn_aligned）与 9y 两块（同批新行），再拷贝生成 _v2、切列生成 _stfiltered；拷贝/切列产物须与源逐元素相等校验，禁止各面板独立拼行导致分叉。days/syms 数组 dtype（`<U10`/`<U8`）保持不变。

### 4. 写入前备份与原子写

- 写前：11 块面板逐个 sha256＋bytes 记 manifest（JSON，含输入文件 sha256、k、新增日期、逐字段覆盖计数），整组拷贝到同目录 `*.bak-YYYYMMDD-HHMM`；备份未完成或 sha256 不符 → 中止。
- 原子写：新面板先 `savez_compressed` 到同目录临时文件、fsync 后 `os.replace` 覆盖；禁止直接覆盖写原文件。临时文件残留视为失败证据、保留待查不自动删（回滚时除外，见 §6）。
- 备份保留至对账全过且下一批追加成功后才许清理；manifest 与备份路径随批归档，不推令牌/持仓等敏感信息。

### 5. 对账判据（量化，全过才算追加成功）

- R1 行列数：每块 `T' = T + k`、`N' = N`，字段集合与 dtype 与追加前逐一相同。
- R2 日期：days 严格递增、重复 0、`days[-1] = target_day`、新增段与源日期集合相等；11 块网格面板 days 数组逐元素相等（9y 仅前缀更长、尾段须与 1500 系一致）。
- R3 syms：与追加前列表逐元素相等（顺序亦同）。
- R4 旧段不变：每字段旧段 `[:T]` 与备份逐元素相等（NaN 位置亦同，`array_equal(equal_nan=True)` 或 tobytes 哈希相等）；任一旧值被改 → 失败。
- R5 新行覆盖：新行 valid_close（有限且 >0）计数与源当日映射行数之差 = 0，源 (date,symbol) 重复 = 0，未映射 symbol 数上报；valid_close 绝对数打印（参照 2026-12-08 面板 3192、4193 日线 3191~3192/日，明显低于 3000 须人工核因、不自动放行）。
- R6 与日线抽样比对：全映射 sym（非抽样上限）新行 C 与源 close×因子相对误差 <1e-6 的占比 = 100%（float64 系）；O/H/L 同口径、V 与源 volume×单位因子同判；bs 系 close_bs 与 daily_bs close 相对误差 <1e-5（float32）。
- R7 isST/amt/turn 覆盖：新行 isST=True 计数、amt/turn 有限占比逐日打印并与源计数相等；源缺失时该族未追加的状态须在 manifest 明示 `lagging`，禁止以 0/False 冒充覆盖。

### 6. 失败回滚

- R1–R7 任一失败或写入中断：11 块面板**整组**从本批备份恢复（全有全无，不留半新半旧网格），删除本批临时文件，manifest 记失败判据与原因，HOLD 维持；修复后从 §4 重新整批执行，不在失败产物上续拼、不扫阈值放宽判据。

### 7. HOLD 解除条件

- 本规格本身不解除 HOLD。解除须同时满足：①追加器按本规格真实运行且 R1–R7 全过；②4193 四判据 C1–C4 全过（面板最大日 ≥2026-12-15、ref_close 可得、近段重复 0、漏斗对账）；③bs/turn 滞后已消除或选源冻结决定明示接受滞后（沿 4193 未核实项，须先定源）；④12-16 首日入账在此之后。任一不满足继续 HOLD、缺失标 NA、不用陈旧收盘冒充 ref_close。

## 未核实

- daily_bs.parquet 内部最大日与本地更新入口、isST/amt/turn 新日来源、新浪 gap 复权状态与 volume 单位、真实交易日历、part 分片重组脚本、k5 数据新鲜度：未核实（规格已把前四项设为追加前置关卡）。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4203_topic && python3 run.py > output.txt`（只读复测 `~/workspace/18w-work/` 面板与写入器、`~/workspace/data-3y/` 表头等元数据；确定性，已实跑 exit=0，约 34 秒）
