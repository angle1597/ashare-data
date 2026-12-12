# 第1248项：crawl/common.py publish/fetch_asset 既有风险逐路径核对＋最小修复设计（只读，不改代码）

| P2 固定表 | 值 |
|---|---|
| 类型 | 爬虫既有风险只读核对＋最小修复设计草案（非回测；不推仓库、不 dispatch、不改代码、不下单） |
| 样本数（笔数／独立周数） | 不适用（风险核对项）；44 项 checks（静态 AST＋mock gh 逐路径 P1–P10/F1–F7/U1–U4＋分类器真值表 7 格） |
| 区间 | 2026-12-13 02:47 CST 只读复核 angle1597/ashare-data `crawl/common.py` HEAD：status 200、blob `567d2bd600fde9917efecb575691056c38f1cdb4`，与 1243 快照逐字节一致（109 行，sha256 `3a03de8544ee34622772bb5e5959965ec356099b580f872cee67eaac4db70830`），无 403/429 |
| 宇宙与 ST/退市口径 | 不适用（风险核对项） |
| 入场与离场时点 | 不适用（非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（确定性核对非抽样；对照基线=1243 两条 WARN 的原始描述＋「403/429 停不重试」纪律） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项；无参数） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 两条 WARN 均属实且比原描述更重：publish 在 403 下 view/create/upload 共打 5 次请求才停、fetch_asset 下载失败与资产不存在不可区分，经 upsert＋publish `--clobber` 可静默覆盖旧资产丢历史（aucseries 无预下载兜底、最暴露），checks=44/fails=0、WARN=7；最小修复只写设计草案，未改代码、未推仓库、未 dispatch，无过线候选。 |

可复跑命令：`python3 run.py > output.txt`（本目录；离线，读同目录快照 `head_common.py`＋`head_auction.py`＋`draft_patch_1238.diff`＋`head_meta.json`，mock gh/sleep 不联网，数字/行号源于 output.txt；`[OK]`=风险行为被实测复现，不代表行为正确）

交付文件：`report.md`＋`run.py`＋`output.txt`＋快照 `head_common.py`/`head_auction.py`/`draft_patch_1238.diff`（复制自 1243，已查无邮箱/令牌）＋`head_meta.json`（本次 HEAD 复核记录）。

## 1. publish（common.py:65–80）逐路径

静态：全文无 403/429 字面/分类；`view` 只分 rc==0/!=0（:71）；`create` 返回值未检查（:72）；upload 每批 20 文件（:73）、每批最多 3 次（:74）、失败 `sleep(5*(k+1))`（:77）、`--clobber`（:75）。

| 路径 | 实测（output.txt §1） | 判定 |
|---|---|---|
| P1 空/不存在文件、P2 本地 `ON_GH=False` | 直接返回/跳过，不调 gh | 安全 |
| P3 view 成功＋upload 成功 | 2 次 gh，`--clobber` | 正道 |
| P4 view 非零（Release 不存在）→create→upload | 3 次 gh 成功 | 正道 |
| **P5 view 403** | 被误判为「Release 不存在」→create（403 被忽略）→upload 再试 3 次，**共 5 次 gh＋sleep 5/10/15s** 才 `SystemExit` | **最重**：限流下连打 5 次，与「403/429 停不重试」正面冲突；原 WARN 只说了 upload 重试，view/create 两步是额外放大 |
| **P6 upload 429** | 重试满 3 次，sleep 5/10/15，含末次失败后无谓的 15s | 违规重试＋白等 |
| P7 upload 500×2 后成功 | 重试救回，sleep 5/10 | 重试对非限流瞬时失败有用，修复须保留 |
| P8 错误只在 stdout | `SystemExit("upload failed: ")` 信息为空尾，stdout 被丢 | 排障盲区 |
| P9 21 文件分 2 批 | 第 1 批 20 个已 `--clobber` 落 Release，第 2 批失败才抛 | 部分发布：Release 新旧混合态，最小修复不解决（残余） |
| P10 view 瞬时失败＋create「already exists」失败＋upload 成功 | 靠 create 失败被忽略而兜底成功 | 修复 create 检查时须保留此兜底（见 §3） |

## 2. fetch_asset（common.py:57–62）→ upsert（:83–100）→ publish 覆盖链

静态：`gh("release","download",...)` 返回值未赋值（:61），只看本地文件存在与否（:62）；全文无 403/429 分类。upsert 见 `fetch_asset` 返回 None 即按无旧数据、只写新 df（:85–90）。

| 路径 | 实测（output.txt §2–3） | 判定 |
|---|---|---|
| F1/F2 本地无/有文件＋`ON_GH=False` | None/本地路径，不调 gh；本地 publish 本就跳过 | 安全（风险只在 ON_GH） |
| F3 下载成功 | 返回路径 | 正道 |
| **F4 下载 403 / 429 / 资产不存在＋本地无文件** | **三者同为 None、零打印，调用方无法区分** | **主路**：限流被当成「首次建仓」 |
| **F5 下载 429＋本地有旧文件** | 静默返回旧文件，零警告 | 用过期基底合并，Release 独有更新行发布后丢失 |
| F6 下载 rc=0 但文件未落盘 | 同样 None | 与 F4 同路 |
| F7 gh 本体不存在 | `FileNotFoundError` 响亮上抛 | 安全 |
| **U1 下载 403＋本地无文件→upsert** | 不报错，只写新批 1 行；随后 publish `--clobber`（auction.py:96）即以新批覆盖 Release 旧资产 | **历史静默丢失，全程无报错/无警告** |
| U2 下载 429＋本地旧基底→upsert | 合并旧基底＋新批（实测 dates 2026-12-10＋2026-12-12） | 同 F5 |
| U3 本地文件损坏 | `read_parquet` 响亮上抛、发布前停 | 安全 |

暴露面（output.txt §4）：HEAD auction 两处 upsert——`auc_`（auction.py:92）与 `aucseries_`（:95）——共用同一 `publish(TAG,out)`（:96）。1238 草案 `_asset_dates` 只预下载 `auc_` 且已分 403/429 立即停，auc 基底先落本地，upsert 再下载失败也返回该基底（F5 路、基底是刚下的，不丢）；草案新增代码无 aucseries 预下载，GH 新 runner 本地必无 series 文件，下载一失败即走 U1 覆盖丢失路。**aucseries 是当前最暴露资产**，且与 1238 草案是否落地无关，HEAD 现行代码即如此。

相邻记录（范围外）：通用 `retry(fn,n=4,wait=2)`（:103）同样不分异常类型重试，本项未展开。

## 3. 最小修复设计草案（只写草案，未落地）

原则：只动 `crawl/common.py` 三个函数＋一个分类小 helper，不改调用方签名；403 一律按停处理（不区分限流/权限，与既有纪律及 1238 草案同口径）；非限流瞬时失败保留重试（P7）。

```python
def _gh_err(r): return ((r.stderr or "") + (r.stdout or "")).strip()
def _is_rate(r):  # 与 1238 草案同口径; 真值表 7 格已验 (output.txt §5)
    e = _gh_err(r).lower()
    return bool(re.search(r"\b(403|429)\b", e)) or "rate limit" in e
```

**publish**（改 :71–79）：
1. `view`：rc!=0 且 `_is_rate` → 立即 `SystemExit("RATE_LIMIT_STOP ...")`，不 create、不 upload（P5 的 5 次请求降为 1 次）；rc!=0 非限流 → create。
2. `create`：rc!=0 且限流 → 立即停；rc!=0 非限流 → **复查一次 view**，view 成功才继续 upload（保留 P10 兜底），仍失败 → 响亮 `SystemExit` 带 stderr+stdout，不再盲目 upload。
3. `upload`：失败先分类——限流立即停不重试不 sleep；非限流保留 3 次重试，但 sleep 只在两次尝试之间（5/10，删末次后 15s）；最终 `SystemExit` 带 stderr+stdout（修 P8）。
4. 残余不修：分批部分发布（P9）需 manifest/两阶段，超出最小修复，单列后续。

**fetch_asset**（改 :57–62，签名不变）：
1. 接住下载返回值：rc==0 且文件在 → 返回路径；rc==0 但文件不在 → 响亮 `SystemExit("LOUD_FAIL_FETCH ...")`（修 F6，不再装不存在）。
2. rc!=0 且限流 → 立即 `SystemExit("RATE_LIMIT_STOP ...")`，**本地有旧文件也不返回**（修 F4/F5，宁红勿用旧基底；auc 预下载基底场景下这会让整跑变红而非静默用基底——可接受，红了下跑自愈，静默覆盖不可逆）。
3. rc!=0 非限流：只有明确「资产/Release 不存在」才返回 None（首次建仓正道），其余一律 `LOUD_FAIL_FETCH` 响亮停，不猜不存在。**落地前置未核实项**：gh 下载缺失资产/缺失 Release 的真实 stderr 措辞本项未联网实测，须先以真实样本校准 not-found 判定（或改用 `gh release view --json assets` 预查资产清单做确定性存在判定，代价是每次 fetch 多一次 API 调用）；校准前不许只凭猜测的措辞上线，否则误判方向反转（真不存在被当失败→新月资产建不出来，响亮失败、可人工处置，仍优于静默覆盖）。
4. 可选二期：下载到临时目录再 `os.replace`，防 `--clobber` 中途失败损坏本地预下载基底；非最小必需。

**落地顺序建议**（父级定）：fetch_asset 严格化与 publish 分类同批改 common（同一文件、同一分类 helper）；aucseries 预下载可作为草案侧 belt-and-suspenders，但 common 修复后非必需。落地后首个 schedule 运行即实测点；新月首次建仓（资产真不存在走 None）是必须人工盯的第一例。

**落地时须带的 mock 测试**（即本项 run.py 的 P5/P6/F4/F5/U1 场景翻转断言）：403 view 只打 1 次 gh；429 upload 零重试零 sleep；500 重试仍救回；fetch 403 抛 RATE_LIMIT_STOP 且不返回旧文件；fetch 不存在返回 None；upsert 在 fetch 抛错时不写文件、不进 publish。

## 4. 未核实／边界

- gh 真实 stderr 措辞（限流/缺失资产/缺失 Release）未联网实测（未核实）；分类器真值表用的是构造样本，§3 已把校准列为落地前置。
- 其他 crawl 脚本对 `upsert`/`fetch_asset`/`publish` 的调用面本项未拉取核对（未核实）；fetch_asset 严格化对「靠下载失败当不存在」的其他调用方会变响亮失败，落地前须扫一遍调用方。
- 复核时点（2026-12-13 02:47 CST）之后 HEAD 是否有新提交未核实；结论只对 blob `567d2bd6` 成立。
- mock 复现证明代码路径行为，不证明生产已发生过覆盖丢失；是否已丢过历史资产未核实（需查 Release 资产行数/日期连续性，超出本项只读范围）。

无过线候选（风险核对项不产生候选）。
