# 第1253项：crawl common publish/fetch 最小修复 diff 草案＋本地模拟（不改代码路径、不 dispatch）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫最小修复 diff 草案＋本地 mock 模拟（非回测；不改 `crawl/` 代码路径、不 dispatch、不下单） |
| 样本数（笔数／独立周数） | 不适用（修复草案项）；50 项 checks（静态不变性 11＋fetch 14＋publish 19＋upsert 覆盖链 6，源于 output.txt） |
| 区间 | 2026-12-13 CST 只读拉取 angle1597/ashare-data：1248 报告 status 200、blob `0b7ff7bd000d6e352759781793986a9612120a3b`；`crawl/common.py` HEAD status 200、blob `567d2bd600fde9917efecb575691056c38f1cdb4`（109 行，sha256 `3a03de8544ee34622772bb5e5959965ec356099b580f872cee67eaac4db70830`，与 1248 记录一致），无 403/429 |
| 宇宙与 ST/退市口径 | 不适用（修复草案项） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（草案项） |
| 逐年 | 不适用（草案项） |
| 按周等权 t 值 | 不适用（草案项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（确定性模拟非抽样；对照基线=1248 实测的旧行为：publish 403 共 5 次 gh、fetch 失败与不存在同为 None） |
| 滚动样本外（前3年定参测下一年） | 不适用（草案项；无参数） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 1248 设计已落成可应用的最小 diff（89 行，+52/−10，151 行补丁后全文 sha256 `077c328362ee2081feff36e1210e3e74ca868bed4f32b75e0797fa38dcc997a2`），本地模拟 checks=50/fails=0：403/429 在 view/create/upload/fetch 四处均立即停零重试、fetch 失败不再装不存在故 upsert 不写不发不覆盖、正常路径与未触碰函数逐字不变；未改代码、未 dispatch，无过线候选。 |

可复跑命令：`python3 run.py > output.txt`（本目录；离线，内嵌 HEAD 快照与补丁后全文，mock gh/sleep 不联网，须同目录有 `common_publish_fetch_fix.diff`；数字源于 output.txt）

交付文件：`report.md`＋`run.py`＋`output.txt`＋`common_publish_fetch_fix.diff`（对 `crawl/common.py` 的 unified diff，本地 `git apply --check` 通过且应用结果与模拟所用补丁全文逐字节一致）。

## 1. diff 内容（只动 common.py 三处）

1. `import` 加 `re`；新增三个 helper：`_gh_err`（stderr+stdout 合并，修 1248 P8 错误只在 stdout 被丢）、`_is_rate`（`\b(403|429)\b` 或 `rate limit`，与 1248/1238 同口径）、`_is_not_found`（`404|not found|no assets? (match|found)|could not find`，措辞未核实，见 §4）。
2. `fetch_asset`：接住下载返回值。rc=0 且文件在→路径；rc=0 文件不在→`LOUD_FAIL_FETCH`（修 F6）；403/429→`RATE_LIMIT_STOP` 立即停，本地有旧文件也不返回（修 F4/F5）；明确不存在→本地有基底返回基底、否则 None（首次建仓正道；「不存在＋本地有基底」1248 未展开，本草案取保留基底，与旧行为一致、防覆盖）；其余失败→`LOUD_FAIL_FETCH` 响亮停，不猜不存在。本地 `ON_GH=False` 路径不变。
3. `publish`：view 403/429→1 次 gh 立即停（旧 5 次，修 P5）；create 限流→停，create 非限流失败→复查一次 view、成功才 upload（保留 P10 already-exists 兜底）、仍失败→`LOUD_FAIL_CREATE` 带 stderr+stdout 且不 upload；upload 限流→零重试零 sleep 立即停（修 P6），非限流保留 3 次重试、sleep 只在尝试之间（5/10，删末次后 15s），最终失败带 stderr+stdout。空文件/本地跳过/20 文件分批/`--clobber` 不变。

未动：`upsert`、`retry` 及其余 6 个函数逐字不变（output.txt 静态段 8 项 unchanged 全 OK）；调用方签名不变。残余不修（同 1248）：分批部分发布（P9）需 manifest/两阶段；通用 `retry()` 不分异常类型；fetch 下载到临时目录再 `os.replace` 的二期项。

## 2. 本地模拟结果（output.txt，checks=50/fails=0）

- 403/429 立即停：fetch 403/429（含 stdout-only、纯 `rate limit` 文本）各 1 次 gh 抛 `RATE_LIMIT_STOP`；publish view 403 只打 1 次（旧 5 次）、create 429 打 2 次不 upload、upload 429/403 零重试零 sleep。词界校验：`4030` 不误判限流（走 `LOUD_FAIL_FETCH`）。
- fetch 失败不覆盖：fetch 500/rc=0 无文件均响亮停不再返回 None；upsert 链上 fetch 403/429/500 时不写文件、旧文件字节不变、不进 publish（6 项全 OK）；明确不存在仍返回 None 供首次建仓。
- 正常路径不变：本地无/有文件、下载成功、publish 空/本地跳过/view+upload、view 不存在→create→upload、create already-exists 复查 view 兜底、upload 500×2 后成功（sleep=[5,10]）、500×3 耗尽（sleep 仍 [5,10]、错误含 stdout 尾）、21 文件分批 [20,1]，全 OK。

## 3. 落地前置（父级定，本项不落地）

同 1248 §3–4：① gh 下载缺失资产/缺失 Release 与限流的真实 stderr 措辞未联网实测（未核实），`_is_not_found` 上线前须以真实样本校准，或改 `gh release view --json assets` 预查；校准前误判方向为响亮失败（可人工处置），优于静默覆盖。② 其他 crawl 脚本对 `fetch_asset`/`upsert`/`publish` 的调用面未扫（未核实），严格化会让「靠下载失败当不存在」的调用方变响亮失败。③ 落地后首个 schedule 运行与新月首次建仓（真不存在走 None）须人工盯。

## 4. 未核实／边界

- gh 真实 stderr 措辞、调用方面、生产是否已发生覆盖丢失：均未核实（同 1248）。
- mock 模拟证明补丁代码路径行为，不证明真实 gh 在限流时的输出格式与构造样本一致。
- 复核时点之后 HEAD 是否有新提交未核实；diff 只对 blob `567d2bd6` 保证可应用，HEAD 变动后须重新生成。

无过线候选（修复草案项不产生候选）。
