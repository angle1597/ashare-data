# 第1219项：crawl-zt 迟到档绿灯退出影响面（其他 crawl workflow 同类路径只读核对）

| P2 固定表 | 值 |
|---|---|
| 类型 | 绿灯退出影响面只读核对（非回测，不 dispatch、不改 HELPER_TODO、不下单） |
| 样本数（笔数／独立周数） | 不适用（核对项）；`.github/workflows/` 共 11 个 workflow 全核（schedule 5／仅 dispatch 6），其调用脚本 14 个全拉取成功（GET_NON200=0） |
| 区间 | 核对时点 2026-12-13；基线 1194 报告 sha=0b496a15d895（SystemExit(0) 绿灯退出） |
| 宇宙与 ST/退市口径 | 不适用（核对项） |
| 入场与离场时点 | 不适用（核对项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（核对项） |
| 逐年 | 不适用（核对项） |
| 按周等权 t 值 | 不适用（核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（核对项） |
| 滚动样本外（前3年定参测下一年） | 不适用（核对项） |
| 试了多少组参数 | 0 组（未调参、未改规则） |
| 结论一句 | 同类绿灯退出不是 zt 独有：5 个 schedule workflow 中 crawl-auction 与 zt 同构（`exit_if_not_trading→SystemExit(0)`＋单日 `days=[d]` 无自愈，仅靠同日 16:30 补跑档兜底、双档同迟跨日即静默丢日），crawl-ann 同门但抓 d-4..d+1 六日窗口可自愈，auction-0930 无交易日门却有等价绿灯（过滤后 <1000 行 `return 0` 且日期取执行日，迟到快照丢失/错标），fetch-daily 无门无绿灯（全区间重抓、迟到只顺延）；11 个 workflow 的 verify/alert/notify/max_date 关键词全为 0，丢日一律无人报警。 |

可复跑命令：`python3 run.py > output.txt`（本目录；PAT 只读 get-file 拉 1194 报告＋workflows 目录清单＋逐个 yml 与其调用脚本＋两份 common.py，stdout 原样存 output.txt；403/429 即停不重试，本轮未触发；绝未 dispatch）

## 1. 共同门（证据）

`crawl/common.py`（sha=567d2bd600fd，与 1194 一致）：`target_date()` 空 DATE 取执行日 `today_cn()`（:20-22）；`exit_if_not_trading(d)` 仅 FORCE=1 绕过（:45-47），非交易日 `raise SystemExit(0)`（:48-50）——进程成功退出，workflow 绿灯、无发布、无告警。`research/crawl_draft/common.py` 是同内容副本（行号/计数全同，output.txt COMMON 两段），draft 脚本共用同一门。

## 2. schedule workflow 逐个判定（5 个）

| workflow | cron(UTC)/北京 | 脚本与门 | 迟到跨日后果 | 自愈 |
|---|---|---|---|---|
| crawl-zt.yml（基线 1194） | `0 8 * * 1-5`／16:00 | zt.py:39 同门，`days=[d]`（:41） | 绿灯退出丢日（已实发） | 无（BACKFILL 仅手动） |
| **crawl-auction.yml** | `30 1`＋`30 8 * * 1-5`／09:30＋16:30 | auction.py:79 同门，`days=[d]` 单日 | 09:30 档迟到由 16:30 补跑档同日兜底（upsert 去重）；**双档同迟跨北京午夜、或周五双档迟到周末→绿灯退出、该日竞价静默丢失** | 无自动；手动 backfill-auction-tdx（START/END 分支 auction.py:75-77 绕门）可补 |
| crawl-ann.yml | `0 11 * * 1-5`／19:00 | ann.py:73 同门，但窗口 s=d-4、e=d+1（:74）六日 | 当日绿灯退出不发布，但下一交易日窗口仍覆盖丢失日（周五丢→周一窗口周四..周二含周五） | **有**（窗口重抓＋upsert 去重）；连续丢 >4 日或长假后首日窗口够不着假前日时才真丢，未核实长假情形 |
| auction-0930.yml | `30 1 * * 1-5`／09:30 | 无交易日门；collect_auction_0930.py:50-53 过滤后 <1000 行打印 NOT_TRADING_DAY 后 `return 0` | 等价绿灯：非交易日/数据不可用静默成功；且快照日期取执行日（:55），迟到数小时的快照会以当日日期落盘但内容非 9:25 竞价（错标），迟到跨日则当日快照永久缺失（竞价不可回补） | 无第二档、无回补路径 |
| fetch-daily.yml | `30 10 * * 1-5`／18:30 | fetch_bs.py 无门；START 默认 2018-01-01（:6）、END=执行日（:7）全区间分片重抓 | 迟到只顺延 END，次日全量重抓覆盖；非交易日照跑但数据不变 | **有**（全量重抓）；代价是每跑全量，绿灯不掩盖丢日 |

要点：zt 的病（执行日定目标＋单日＋绿灯）完整复制在 crawl-auction，差别仅多一档同日补跑——1194 实发的约 17 小时迟到若发生在 auction 双档，同样丢日且绿灯。ann 的六日窗口是现成自愈范式，zt/auction 改缺口回补可参照其窗口思路（改代码不在本项授权内）。

## 3. 仅 dispatch workflow（6 个，无 schedule 迟到问题，但绿灯语义仍在）

- backfill-ann.yml／backfill-auction-tdx.yml：传 START/END 走绕门分支（ann.py:70-71／auction.py:75-76），是 zt/auction 丢日后的人工补救通道；若误不传 START 则回落同门绿灯退出——参数填错不报错、假成功。
- backfill-hf.yml（hf_backfill.py 无门）、fetch-fin.yml（fetch_fin.py 无门）：无绿灯退出路径。
- crawl-draft-test.yml：lhb.py 传 START/END 绕门（:28-31）；fflow.py:81、board.py:30 走同门，DATE 默认固定测试日 2026-12-10（yml:10）；绿灯退出会被记为 `=PASS`（yml 的 if/else 只看退出码）——测试结论可被绿灯污染，但仅测试用途、无生产数据丢失。holders.py/north.py 无门（窗口回看 120 天）。
- realtime-akshare-test.yml：脚本无门计数全 0，DATE 默认固定日；无绿灯路径。

## 4. 共同缺口

11 个 yml 的 verify/alert/notify/max_date 关键词计数全为 0（output.txt 每 WF 行 verify_kw）；无一有发布后校验或失败告警。schedule 5 个中 3 个（zt/auction/auction-0930）丢日静默、1 个（ann）靠窗口自愈、1 个（fetch-daily）靠全量重抓——防复发优先级：auction 与 zt 同级（缺口回补＋响亮失败），auction-0930 次之（<1000 行应红灯或至少与非交易日区分、快照加时效校验），ann/fetch-daily 无需改。

## 未核实（缺失写证据，不编）

- 各 workflow 历史运行是否已发生过绿灯丢日：未核实（本项只核代码路径，未拉运行历史逐条比对资产 max_date；1194 已证 zt 一例）。
- ann 长假（>4 日连续非交易）后窗口是否漏抓假前公告、auction 源站 TDX 历史竞价可回补期限：未核实（代码无注释说明）。
- auction-0930 迟到快照错标的实际发生记录：未核实（未查 research/data/auction 落盘时间戳）。
- schedule 迟到根因：未核实（承 1194）。

无过线候选（核对项不产生候选）；未 dispatch、未改 HELPER_TODO，不下单不动真钱。
