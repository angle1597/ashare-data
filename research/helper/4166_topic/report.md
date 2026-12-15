# 4166 报告

| 编号 | 主题 | 日期 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|
| 4166 | isST PIT补数渠道实测：baostock/交易所公告ST变更逐日重建可行性小闭环 | 2026-12-15 | baostock字段对但沙箱TCP被重置不可达；akshare无PIT isST（东财当前快照/曾用名无日期）；巨潮公告可达且增量重建可行（12-08 PIT 140只ST为基线＋窗口内风险警示公告增量，历史翻转约0.73次/日），未执行全量 | 0 | `python3 run.py`（离线；联网探针为2026-12-15手工实测记录，见下） |

## 本地证据（run.py 实测，output.txt）

- 系统未装 baostock/akshare/tushare（find_spec 全 False）；pandas 2.1.4。
- 本地 PIT isST 本就源自 baostock：`~/workspace/18w-work/03_align_bs.py` 注释 "daily_bs (baostock, unadjusted)"，读 `daily_bs.parquet` 的 isST 列；`bs_aligned_v2.npz` shape=(1500,3446)，2020-09-28..2026-12-08，isST=1 共 202897 格，末日 2026-12-08 ST=140 只。即 baostock 历史日线带逐日 isST 字段，口径与现有 PIT 一致（字段存在性已由本地数据证明，非推测）。
- data-3y：2026-12-08 isST 0=3052/1=140；12-09 后空白 3192+3192+3191+3191=12766 行（与 4161 一致）。
- isST 翻转计数（data-3y 2023-12-12 起）：2024=127、2025=145、2026（至12-08）=164 次，涉及 319 只；约 0.73 次/交易日（分母224为约数，未逐日核实）。→ ST 状态是低频事件，增量公告法工作量小。

## 联网极小探针（2026-12-15 手工实测，未写入 run.py 自动复跑）

1. baostock：pip 缓存轮子 baostock 0.9.4 可装（仅装 /tmp/bs_probe，未装系统）；`bs.login()` 返回 error_code=10002007「网络接收错误」，底层 Connection reset by peer / Broken pipe；随后 3 只样本（sh.600053 本地12-08为ST、sh.600000、sz.000001，2026-12-01..14，fields 含 isST）均同错、0 行。非 403/429，是沙箱 TCP 出口被重置（与既往 TDX TCP 阻断同类）。已停，未重试风暴。结论：渠道字段正确但当前沙箱不可达；若日后出口放行，逐只 query_history_k_data_plus(fields 含 isST) 即可直接补 PIT，无需公告重建。放行与否未核实。
2. akshare：1.20.78 轮子可下载（仅 /tmp/ak_probe，未导入执行，只读源码文本）。源码证据：`stock_zh_a_st_em()` 走 `40.push2.eastmoney.com` 风险警示板——当前快照且东财 push2 在沙箱已知阻断（未再探，避免重复撞墙）；`stock_info_change_name()` 走新浪曾用名页，返回只有 index+name、**无生效日期**，无法 PIT 逐日重建。全包源码无 isST 字段。结论：akshare 不能补 PIT isST。
3. 巨潮（交易所公告渠道代表）：`POST cninfo.com.cn/new/hisAnnouncement/query` 两次查询。第一次 stock=000001（无 orgId）HTTP 200 但 0 条；第二次 stock=000001,gssz0000001、2026-11-01..12-15，HTTP 200，返回 2 条公告（标题/时间/PDF adjunctUrl 齐全）。结论：公告渠道在沙箱可达（无 403/429），但需 orgId 映射。

## 逐日重建可行性判定

- **增量法（推荐，补 12-09 起缺口）**：以 2026-12-08 PIT（ST=140）为基线，只查窗口内全市场「实施/撤销风险警示」类公告（巨潮 sse+szse 两 column 按关键词/类别，页数预计个位数，未核实），逐条核生效日（通常停牌1日后次一交易日实施，须读 PDF 原文核实，不可按公告日直接落账），对 12766 空白行做增量翻转，其余沿用 12-08 值。预期窗口内翻转约 0.73×4≈3 次量级（估计，未核实），人工可逐条复核。风险：关键词漏检（标题变体）、*ST 与 ST 同属 isST=1 的口径须与 baostock 原口径对齐（未核实）、退市整理期标记口径未核实。
- **全历史重建（不推荐）**：3191 只逐只公告+PDF 解析，orgId 映射、标题变体、生效日规则全要处理，且本地已有 baostock PIT 至 12-08，无必要。
- **fail-closed 不变**：补数完成并逐条复核前，12-09 后 isST 仍按 4161 结论空白/fail-closed，不得用名称快照 139 只回填，不得默认沿用 12-08 值冒充已核实（增量法落地后沿用才成立）。

## 未核实

baostock 出口何时放行、巨潮关键词检索的漏检率、公告生效日规则个案、*ST/ST/退市整理与 baostock isST 口径对齐、orgId 全表可得性——均未核实。本轮未全量爬、未推 GitHub、未改 HELPER_TODO、formal_pass=0。
