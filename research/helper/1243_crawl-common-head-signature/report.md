# 第1243项：crawl/common.py HEAD 签名只读核对（1238 未核实项清账）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫补丁落地前只读兼容核对（非回测；不推仓库、不 dispatch、不改 workflow、不下单） |
| 样本数（笔数／独立周数） | 不适用（签名核对项）；只读拉取 4 文件＋86 项 checks（AST 签名、import* 实测、gh mock 调用、workflow 文本、6 格分支矩阵） |
| 区间 | 2026-12-13 02:37–02:38 CST 只读拉取 angle1597/ashare-data HEAD：`crawl/common.py` blob `567d2bd600fde9917efecb575691056c38f1cdb4`（109 行）、`crawl/auction.py` blob `bae85087ccc7dccc6057d9e3e1595472f4720fd1`（与 1238 基线逐字节一致）、`.github/workflows/crawl-auction.yml` blob `79f58e6e6cdad8a2d73d44ee1f47d0f2ae35c80f`、`auction-0930.yml` blob `d49530453a9301b7b3bb9e757d19c02f8bebf9c9`，全 status 200，无 403/429 |
| 宇宙与 ST/退市口径 | 不适用（签名核对项；`is_main` 主板口径实测未变：600/000 入、300/688 出） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（确定性核对非抽样；对照基线=1238 草案对 common 的全部假设＋common 既有 `fetch_asset` 调用形状） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项；无参数） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 1238 草案与 common.py HEAD 及现行 schedule 环境**兼容**：`DATA`/`ON_GH`/`gh`/`today_cn`/`target_date` 签名与调用形状逐项对上、schedule 下 `LIMIT` 空串不误触发拦截、`CODES_SHARD` workflow 未设，checks=86/fails=0（另 6 条残余 WARN，非签名不兼容）；无过线，未推仓库、未 dispatch。 |

可复跑命令：`python3 run.py > output.txt`（本目录；离线，读同目录快照 `head_common.py`＋`head_auction.py`＋`head_wf_*.yml`＋`draft_patch_1238.diff`＋`head_meta.json`，数字源于 output.txt）

交付文件：`report.md`＋`run.py`＋`output.txt`＋快照 `head_common.py`（109 行，sha256=`3a03de8544ee34622772bb5e5959965ec356099b580f872cee67eaac4db70830`）＋`head_auction.py`（sha256=`783ac71581e52e50fe635b9ebba67d4fb698173bfa9a80ebfb6886943d883281`）＋`head_wf_crawl-auction.yml`＋`head_wf_auction-0930.yml`＋`draft_patch_1238.diff`（1238 草案副本，sha256=`a41f9f6521f7a8be9c71be8623a01755495576a6bacc184c0c7c962b6eef1193`）＋`head_meta.json`（拉取时点/blob sha）。快照不含令牌。

## 1. common.py HEAD 签名逐项（兼容）

common.py 无 `__all__`，`from common import *` 导出全部非下划线名，草案新增代码引用的 5 个符号＋HEAD 保留调用的 5 个符号逐项存在（output.txt §3，import* 实测 §4）：

| 符号 | HEAD 定义（行） | 草案假设 | 判定 |
|---|---|---|---|
| `DATA` | `DATA = "data"`（:8），import 时 `os.makedirs(DATA, exist_ok=True)`（:10） | `os.path.join(DATA, name)`、`gh ... "-D", DATA` | 兼容：相对路径 str，与 common 自身 `fetch_asset`/`upsert` 同一用法；workflow `cd crawl && python auction.py`，故实际为 `crawl/data`，草案与 common 同进程同目录 |
| `ON_GH` | `ON_GH = bool(os.environ.get("GITHUB_ACTIONS"))`（:9） | `ok = not ON_GH; if ON_GH: gh download` | 兼容：本地 False（实测）、`GITHUB_ACTIONS=true` 时 True（子进程实测）；与 `fetch_asset` 的 `if ON_GH:` 语义一致 |
| `gh` | `def gh(*args, check=False)`（:53），`subprocess.run(["gh", *args], capture_output=True, text=True, check=check)` | `r = gh("release","download",TAG,"-p",name,"-D",DATA,"--clobber")` 后读 `r.returncode`/`r.stderr`/`r.stdout` | 兼容：mock 实测 argv 逐项透传、默认 `check=False` 非零不抛、`text=True` 使 stderr/stdout 为 str 可拼接查 403/429；调用形状与 common `fetch_asset` 内既有同名调用仅 `tag`/`TAG` 变量名差 |
| `today_cn` | `def today_cn()`（:16）→ `dt.datetime.now(CN).date()` | 无参调用取执行日/判当日 pending | 兼容：返回 `date`（实测） |
| `target_date` | `def target_date()`（:20），读 `DATE` 环境、去 `-`、`%Y%m%d` 解析，空则 `today_cn()` | DATE 分支 `d = target_date()` | 兼容：`20261211` 与 `2026-12-11` 均解析（实测）；畸形如 `2026/12/11` 响亮 `ValueError` 不静默（实测） |
| `is_main`/`retry`/`upsert`/`publish` | `is_main(code)` :12／`retry(fn, n=4, wait=2)` :103／`upsert(tag, name, df, keys)` :83／`publish(tag, files, note='auto data')` :65 | HEAD 保留调用，草案未改这些调用点 | 兼容：HEAD 调用参数个数与签名逐项对上（output.txt §5） |
| `exit_if_not_trading` | `def exit_if_not_trading(d)` :45 仍在 | 草案删除其调用（schedule/DATE 两分支替代） | 兼容：删调用不破 common，其他脚本不受影响 |

## 2. schedule LIMIT/CODES_SHARD 逐项（兼容，含两处行为变化）

`crawl-auction.yml` HEAD：schedule 北京 9:30＋16:30 周一至周五；job 级 env 对所有事件注入 `DATE=${{ inputs.date }}`、`FORCE=${{ inputs.force }}`、`LIMIT=${{ inputs.limit }}`；`CODES_SHARD`/`START`/`END`/`SERIES`/`OUT_PREFIX`/`MARKET`/`NCLI` 全未设（output.txt §6 逐项文本核对）；`timeout-minutes: 120`。`auction-0930.yml` 不跑 `crawl/auction.py`、无 `LIMIT`/`CODES_SHARD`，不受草案影响。

分支矩阵（条件与草案文本逐字绑定后镜像，output.txt §6）：

| 场景 | env | 草案落点 | 判定 |
|---|---|---|---|
| schedule 9:30/16:30 | `DATE="" FORCE="" LIMIT=""`（inputs 上下文为空） | schedule 缺口回补 | 兼容：空串为假，`LIMIT` 不误触发 `LOUD_FAIL_PARTIAL`，`CODES_SHARD` 未设 |
| dispatch date+limit | `DATE=20261211 LIMIT=50` | DATE 手动单日（limit 照常截断） | 兼容（测试正道） |
| dispatch 只填 date / 全空 | — | DATE 手动单日 / schedule 同路 | 兼容 |
| dispatch 只填 limit 不填 date | `DATE="" LIMIT=50` | `LOUD_FAIL_PARTIAL` | **行为变化（设计内）**：HEAD 旧行为是「今天限量跑」，草案后须带 date 才许限量；响亮失败不静默，落地说明须写明 |
| dispatch force=1 不填 date | `DATE="" FORCE=1` | schedule 缺口回补（FORCE 被忽略） | **行为变化（边角）**：HEAD `exit_if_not_trading` 认 FORCE，草案 schedule 路径不认；非交易日无缺口仍合法 SKIP。force 的正道是带 date，落地说明须写明 |

## 3. 残余风险（WARN 6 条，非签名不兼容，output.txt §7）

1. **publish 重试不分 403/429**：common `publish` 上传失败重试 3 次（sleep 5/10/15s），与「403/429 停不重试」纪律冲突；common 既有行为、草案未改（1238 已记），落地时是否顺带改由父级定。
2. **fetch_asset 忽略下载 returncode**：`upsert` 经 `fetch_asset` 合并，下载失败（含 403/429/资产不存在）一律按本地有无处理。auc 资产已被草案 `_asset_dates` 预下载到本地、合并基底在；但 **aucseries 未预下载**，下载失败且本地无文件时会以新批覆盖 Release 旧资产（历史静默丢失）。common 既有风险、非草案引入，但草案落地后 series 校验更严、此路更显眼，建议父级评估是否在草案里对 aucseries 也预下载或给 `fetch_asset` 加 returncode 校验。
3. `ON_GH=bool(env)`：`GITHUB_ACTIONS="false"` 非空串也为 True；GH 官方恒设 `"true"`，仅本地误设时草案会误走 gh 下载路径。
4. 草案新增代码 2 处调用 `today_cn()`、common 无缓存：跨午夜瞬间当日 pending 可能被误判历史日 → `LOUD_FAIL_EMPTY` 响亮失败（不静默，下跑自愈）。
5. gh CLI 本体在 ubuntu-latest 是否预装本项未实测（**未核实**）；既有 `fetch_asset`/`publish` 已依赖 gh，非草案新增依赖。
6. schedule 时 inputs 上下文为空串为 GitHub Actions 平台语义，本项未 dispatch 实测（**未核实**，不 dispatch 是本项约束）；按 env 模板＋平台语义推断，落地后首个 schedule 运行即是实测点。

## 4. 未核实／边界

- 拉取时点（2026-12-13 02:37–02:38 CST）之后 HEAD 是否有新提交未核实；结论只对上表 4 个 blob sha 成立，落地时须重拉比对，sha 变则重核。
- 未 dispatch、未推仓库、未改 workflow/common.py/auction.py；模拟与 mock 通过不等于生产已修复。
- 本项只核签名与环境兼容，不重验 1238 的 25 场景语义（checks=68/fails=0，见 1238 report）。

无过线候选（兼容核对项不产生候选）。
