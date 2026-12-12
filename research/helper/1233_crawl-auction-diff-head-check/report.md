# 第1233项：crawl-auction diff 对仓库 HEAD 只读核对（1228 草案逐 hunk 可应用性）

| P2 固定表 | 值 |
|---|---|
| 类型 | 补丁可应用性只读核对（非回测；只读拉取，不推代码、不 dispatch、不改 HELPER_TODO/SUMMARY、不下单） |
| 样本数（笔数／独立周数） | 不适用（核对项）；2 个 hunk、21 行旧侧（context+deleted）逐行比对＋3 组实测 apply（全 diff／hunk1 单独／hunk2 单独），checks=16 |
| 区间 | 证据时点 2026-12-13 02:14 CST 只读拉取仓库 HEAD `crawl/auction.py`（blob sha `bae85087ccc7dccc6057d9e3e1595472f4720fd1`） |
| 宇宙与 ST/退市口径 | 不适用（核对项） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（确定性文本比对非抽样；对照基线=1228 草案基线本地 91 行版，HEAD 为 97 行版） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 1228 草案对仓库 HEAD **不可直接应用**：hunk1 干净可应用（偏移 0），hunk2 冲突（旧侧 15 行中 5 行不匹配，`git apply --check`／`patch --dry-run`／`--fuzz=3` 全失败），须按下方清单对 HEAD 重生成 hunk2 后再落地；无过线，未推仓库、未 dispatch。 |

可复跑命令：`python3 run.py > output.txt`（本目录；离线，读同目录 `head_auction.py`＋`patch_draft.diff` 副本，不联网；数字源于 output.txt）

交付文件：`report.md`＋`run.py`＋`output.txt`＋`head_auction.py`（HEAD 只读拉取副本，97 行／4525 字节，sha256=`783ac71581e52e50fe635b9ebba67d4fb698173bfa9a80ebfb6886943d883281`，不含令牌）＋`patch_draft.diff`（1228 草案副本，109 行，sha256=`dc09f3d2af29901f60caf76e1ce6250f26619ea36069ed022ec4b618778951b2`）。

## 1. HEAD 与 1228 基线的分叉（已核实）

1228 基线为本地副本 91 行（sha256 `41a23389e350…`）；本轮 PAT helper 只读拉取（`gh_pat.py get-file angle1597 ashare-data crawl/auction.py`，status 200，无 403/429）得 HEAD 97 行版，两者仅尾段不同：

- HEAD:82 `if a.empty and s.empty: raise SystemExit("no auction rows")`（基线为 `if a.empty: raise …`）；
- HEAD:86–92 新增 series-only 分支：`if a.empty:`＋两行注释（9:30 主跑正式撮合未入库、2026-12-11 午间实测 recs=0、16:30 补跑补齐）＋`print("WARN no auction rows, series only")`，`else:` 下才是原 `a.groupby` upsert（缩进多一层，groupby 行在 HEAD:91）；
- series 分支随之 +5 行（基线 :88–89 → HEAD:93–94），文件末尾多一空行（HEAD:97）；净 +6 行。
- HEAD:1–81 与基线逐行一致（含单日分支 HEAD:78–79 `else: d = target_date(); exit_if_not_trading(d); days = [d]`，1228 草案要改的正是此处，上下文未变）。

即 1228 报告 §1 的担忧成真：本地副本落后于 HEAD，且 HEAD 已独立落地了与草案部分重叠的修复（series-only 空 a 守卫＋当日 pending 警告的雏形），草案尾段与之撞车。

## 2. 逐 hunk 判定（数字源于 output.txt）

| hunk | 旧侧 | 逐行匹配 | 实测 apply | 判定 |
|---|---|---|---|---|
| 1：`@@ -9,6 +9,64 @@`（MAX_GAP/_is_workday/_asset_dates/plan_days 新增） | 6 行 | 6/6 匹配，偏移 0（HEAD:9–14 与草案 context 逐字一致） | 单独 `git apply --check`／`patch --dry-run`／`--fuzz=3` 均 exit 0 | **可应用（干净，零偏移）** |
| 2：`@@ -75,15 +133,37 @@`（单日分支改缺口回补＋发布前校验＋groupby 守卫） | 15 行 | 10/15 匹配；前 7 行（HEAD:75–81，START 分支→`run()`）偏移 0 匹配，HEAD:82 起 5 行不匹配 | 单独三法均 exit 1；全 diff 三法均 exit 1（`patch` 报 Hunk #2 FAILED） | **冲突，不可应用** |

hunk2 五处不匹配明细（output.txt 逐行列明）：

1. 草案删除行 `if a.empty: raise SystemExit("no auction rows")` 在 HEAD 全文不存在（HEAD:82 已是 `a.empty and s.empty` 版）；
2. 草案删除行 4 空格缩进的 `for ym, g in a.groupby…` 在 HEAD 不存在（HEAD:91 为 8 空格缩进版，位于新增 `else:` 下）；
3. 草案 context `out.append(upsert(TAG, f"{pref}auc_{ym}.parquet"…` 名义位置 HEAD:87 实为注释行，该行实际在 HEAD:92；
4. 草案 context `if not s.empty:` 名义 HEAD:88 实为注释行，实际在 HEAD:93（偏移 +5）；
5. 草案 context series `for ym, g in s.groupby…` 名义 HEAD:89 实为 WARN print，实际在 HEAD:94（偏移 +5）。

不是单纯行号偏移：1、2 两处是删除行内容已被 HEAD 改写，`--fuzz=3` 也救不回（实测 exit 1），必须重生成。语义上草案与 HEAD 已落地部分重叠两处：草案 `a.empty and s.empty → LOUD_FAIL_EMPTY` 与 HEAD:82 同义（仅报错文案不同）；草案给 groupby 加的 `if not a.empty else []` 守卫与 HEAD:86–92 的 if/else 同义且更弱（丢了 HEAD 的 WARN 与注释）。草案其余新增逻辑（缺口回补 plan_days、SKIP_NO_GAP、403/429 停、历史空日发布前响亮失败、DATE 严格化、LIMIT/CODES_SHARD 拦截）在 HEAD 中均不存在、无冲突，HEAD 的 series-only 修复不解决静默丢日问题（HEAD:78–79 单日分支原样）。

附带核对：草案新增代码依赖的 `DATA`／`ON_GH`／`gh(` 在 HEAD `auction.py` 文本中不存在，只能来自 `from common import *`（HEAD:8）；本项只拉了 auction.py，common.py HEAD 版未核实（见 §4）。

## 3. 重生成清单（落地前照此做，本项未执行）

1. **换基线**：以 HEAD 97 行版（blob `bae85087…`）为新基线重生成 diff；hunk1 原样保留（偏移 0 已实测），只重做 hunk2，旧侧范围扩到 HEAD:75–96（原草案 :75–89），hunk 头行数随之更新。
2. **合并空数据语义，勿双写**：全空失败保留 HEAD:82 形式（或改文案为 `LOUD_FAIL_EMPTY`，二选一，不要两条）；当日 pending 警告统一为一条——草案 `WARN_TODAY_FORMAL_PENDING` 与 HEAD `WARN no auction rows, series only` 在 a 空、s 非空、days=[当日] 时指同一情形，合并并保留 HEAD:87–88 的实测注释。
3. **删草案 groupby 守卫行**：保留 HEAD:86–92 if/else 结构，草案 `(a.groupby… if not a.empty else [])` 一行不再需要。
4. **插入点重排**：草案发布前校验（err 列 403/429→`RATE_LIMIT_STOP`、valid/missing_hist→`LOUD_FAIL_EMPTY`）插在 HEAD:81 `run()` 之后、HEAD:93 series upsert 之前，且须在任何 upsert/publish 之前失败（保持 1228 设计的「发布前失败、max_date 不越缺口」）；注意 HEAD:83 的 errors print 与校验的先后。
5. **保留 HEAD 尾部**：series 分支（HEAD:93–95）、publish（HEAD:96）、末尾空行（HEAD:97）原样作 context。
6. **重生成后复验**：对 HEAD 副本 `git apply --check`＋`patch --dry-run` 双过、`py_compile` 过、重跑 1228 的 19 场景模拟（尤其 T14 当日 pending，因空守卫合并须复测）、diff 只动 `crawl/auction.py`。
7. **落地前另核两件**（承 1228 未核实）：common.py HEAD 版确有 `DATA`／`ON_GH`／`gh` 且签名与草案用法一致；现行 schedule 无 `LIMIT`／`CODES_SHARD` 依赖（草案新增 `LOUD_FAIL_PARTIAL` 拦截的兼容性）。

## 4. 未核实

- common.py／workflow 的 HEAD 现行版：本项未拉取，`DATA`／`ON_GH`／`gh` 可用性与 schedule 参数兼容性未核实。
- 拉取时点之后的 HEAD 是否又有新提交：未核实（结论只对 blob `bae85087…` 成立，落地时须重拉比对 sha）。
- 草案逻辑本身的正确性不在本项范围（1228 本地模拟 checks=51/fails=0 为其证据）；本项只判可应用性。

无过线候选（核对项不产生候选）；未推仓库、未 dispatch、未改 HELPER_TODO/SUMMARY，不下单不动真钱。checks=16，fails=0，trials=0。
