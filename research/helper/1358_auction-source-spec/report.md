# 1358 12-14竞价开盘价数据源与执行人规格（09:25快照来源/时点/失败处置/缺失登记；纸面only，不下单、不推仓库、不改TODO）

## P2 固定表（数字原样复制 output.txt；本项为可执行规格+字段校验，0新参数、0搜索、0回测、0联网）

| 项 | 值 |
|---|---|
| 样本数 | W4候选20只（1356 recorder_template，信号日2026-12-11→入场2026-12-14）；规格校验32/32 PASS；真纸面样本仍0日/0笔 |
| 区间 | 抓取窗口2026-12-14 09:25:10首抓、重试09:25:40/09:26:10、判定截止09:29:30、09:30:00硬停（Asia/Shanghai）；2026-12-14是否交易日未核实（1353） |
| 宇宙与 ST/退市口径 | 主板3446只含退市、PIT isST剔除、价≥3（1350/1353原样）；2026-12-09..11 isST占位未核实；本项只抓20只候选、1次批量请求 |
| 入场与离场时点 | W4开盘比[0.960,0.970]含端点落带才开盘买、次日收盘卖（1356原样，rng_seed=0已由1353冻结）；09:30后抓到的价只作审计、不判入场、不回填 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（规格项、0成交），未核实 |
| 终值中位 p10 p90（0.5%） | 不适用，未核实 |
| 最大回撤中位（0.5%） | 不适用，未核实 |
| 两段 2021–23/2024–26（0.5%） | 不适用，未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实 |
| 按周 t 中位（0.5%） | 不适用（0周），未核实 |
| 对照组及差值 t | 不适用，未核实 |
| 滚动样本外 | 真纸面2026-12-14起，当前0日；本规格为首日竞价抓取的执行前置 |
| 结论一句 | 规格定死：主源新浪hq批量1请求（本地brief.py已有解析）→备源腾讯qt批量1请求、push2因2026-12-11限流禁用为09:25主源，首抓09:25:10、最多3次、09:29:30截止、403/429停源不重试、缺失记no_open_price不冒充带外，唯一待父级填的是执行人/备份（09:20前），无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0617-1213/1358_auction-source-spec && python3 run.py > output.txt 2>&1`（校验规格字段覆盖+本地源证据串+1356记录器24列/20行/落带区间重算，不联网，实测<1秒，输出原样见output.txt）

交付文件：`report.md`、`run.py`（SPEC字典即规格本体）、`output.txt`。未推送仓库、未改HELPER_TODO、未做真实竞价抓取（周日无竞价）。

## 1. 数据源（本地已有优先，证据在output.txt CHECK1358 evidence_*行）

| 序 | 源 | 用法 | 本地证据 | 未核实点 |
|---|---|---|---|---|
| 主 | 新浪 `https://hq.sinajs.cn/list=<20只代码逗号连>`，带`Referer: https://finance.sina.com.cn`，**1次批量请求**拿全20只 | 字段：name[0]/open[1]/prev_close[2]/current[3]/volume_raw[8]/date[30]/time[31]（GBK，逗号分隔） | `ashare-data/research/all/brief.py` sina()已解析f[0]/f[2]/f[3]/f[30]/f[31]；`crawl_draft/realtime_local_test.py`降级链含hq.sinajs.cn批量3只样本 | **open[1]与volume[8]本地代码从未解析过**（run.py实测brief.py无f[1]），索引与量纲未核实→首抓必须与current[3]交叉核对（§2），对不上以open判带并在notes标mismatch、volume只记原值注`unit_unverified` |
| 备 | 腾讯 `https://qt.gtimg.cn/q=<20只代码>`，1次批量请求 | 只取current[3]/prev_close[4]/datetime[30]（`~`分隔）；09:30前current即竞价打印价（假设，未核实），故备源判定价=current并在source标`tencent_current_pre0930` | brief.py tencent()已解析f[1]/f[3]/f[4]/f[30]/f[32]，且brief.py本身就是新浪失败→腾讯降级 | 腾讯open字段索引本地未解析、不用；current=竞价价假设未核实 |
| 禁用（09:25） | AKShare/东财push2全市场截面 | 不作竞价源 | realtime_local_test.py明载2026-12-11 push2已触发Push2RateLimitError、等待期不碰push2；全市场截面也远超20只所需 | push2何时恢复未核实，不探活 |
| 审计（盘后） | 新浪`CN_MarketData.getKLineData` scale=240 | 收盘后核对日线open与09:25记录是否一致，只写审计notes，**不得据此追认入场** | `data-3y/collect_3y.py`+manifest：2026-12-09..11补数3446/3446成功、带Referer、403/429停手先例 | 日线open与竞价打印是否恒等未核实 |

## 2. 抓取时点与判定（2026-12-14，Asia/Shanghai；执行人照表走，不临场发挥）

1. **09:20前**：执行人确认在岗（§4占位须已填实）、载入1356 `recorder_template.csv` 20行（code/prev_close/band区间已预填，run.py重算band=prev_close×[0.960,0.970]全对）、时钟以本机Asia/Shanghai为准。
2. **09:25:10首抓**主源1请求（竞价09:25结束、留10秒打印落定，此10秒为假设、未核实）。逐行校验：date字段=2026-12-14且time≥09:25:00，否则视为陈旧数据（stale）；open>0且prev_close与模板prev_close一致（不一致标notes、不改模板值，ratio仍以模板prev_close为分母照1356）；09:30前预期open≈current（|差|≤0.005），超差标`open_current_mismatch`但仍以open判带。
3. **重试**：首抓整批失败/陈旧/空响应→09:25:40、09:26:10各重试1次，**主源最多3次**、间隔≥10秒（本地先例：realtime脚本sleep≥2.0s、collect_3y间隔0.55–1.0s，本规格更保守）；单只缺行不整批重试，该只走缺失登记（§3）。
4. **备源**：主源3次仍失败，或主源403/429（§3）→腾讯备源**只试1次**；备源也失败→全部缺失登记，不再试任何源。
5. **判定截止09:29:30**：此后到09:30:00只许落账不许新抓；**09:30后抓到的任何价只作审计、不判落带、不回填入场**（连续竞价价≠竞价价）。落带判定照1356：原始价算ratio=auction_price/prev_close，[0.960,0.970]含端点；≥2只落带用rng_seed=0抽签（1353已冻结，1356的阻塞已解除）；f=0（价>100元）照记占槽不跳过（1356）。
6. **落账字段**（1356模板24列已全覆盖，run.py校验missing=[]）：auction_time=源time字段、auction_price=open（备源=current）、auction_volume=原值+`unit_unverified`、open_ratio/pass_open_band/reject_reason/selected、source_snapshot=`<源>_20261214_auction_<HHMM>`（1353格式，如`sina_hq_20261214_auction_0925`）、fetched_at=实际抓取时刻（带时区）、data_status、notes。原始响应全文另存快照文件备查（路径由执行人写进notes），不推仓库。

## 3. 失败处置与缺失登记（不绕限）

- **403/429**：主源出现即**停主源、不重试、不换代理/UA绕过**，记录状态码与时刻，转备源试1次（备源是预登记的另一源、非绕同一限流）；备源也403/429→**全停**，20只全记缺失。先例：collect_3y.py 403/429即STOP、realtime_akshare_test.py 403/429记FAIL跳过。
- **超时/空/陈旧**：在3次上限内重试（§2.3），超限转备源1次，再失败记缺失；不加试、不缩间隔。
- **单只缺失**（缺行/open≤0/停牌分不清，1356缺口5）：该只`reject_reason=no_open_price`、`data_status=missing_auction`、auction字段留空，**不判带外、不前填、不以昨收或日线open冒充**；其余只照常判定，selected只在已判定落带者中产生，notes标`partial_missing_<n>/20`。
- **全缺失**：20只全记no_open_price；daily `w4_band_events_today`**留空（不是0）**+notes=`auction_missing_all`，`w4_signal_day`留空——0表示「判了且无落带」，与「没判成」必须可分（解1350空值歧义的同类问题）。
- **部分判定0落带**：`w4_band_events_today=0`+notes标已判定只数，如`judged_17/20_missing_3`。
- 事后补数（盘后K线open）只进审计notes/correction行，不改原行、不追认selected（1353更正纪律）。

## 4. 执行人规格（占位，待父级填实——本项不编人名/任务号）

| 字段 | 值 |
|---|---|
| executor | `UNASSIGNED_PARENT_TO_FILL` |
| executor_backup | `UNASSIGNED_PARENT_TO_FILL` |
| 填实截止 | 2026-12-14 09:20 Asia/Shanghai前（09:20预检、09:25:10首抓，迟填=首日只能记缺失） |
| 触发建议 | 一次性09:24预备触发（载模板+待命至09:25:10）；现有09:32每日选股对竞价太晚、不能兼任。是否建cron由父级定，本项未建 |
| 执行人动作清单 | 09:20预检（模板20行/时钟）→09:25:10首抓→按§2重试/备源→09:29:30前判定落账→09:35前回报：落带只数/selected代码或全缺失原因+source_snapshot名；只报过线候选、无落带只写文件（HELPER总则） |
| 备份触发 | 09:26:30执行人无任何回报→备份接手（仍守09:29:30截止与3次上限，已抓次数计入总数不重置） |

## 未核实清单

新浪open[1]/volume[8]字段索引与量纲、腾讯current=竞价价假设、09:25:10打印落定假设、2026-12-14是否交易日、真实isST、竞价窄带可成交性/排队、停牌与抓取失败的区分、执行人/备份人选与触发方式——均未核实，已逐项登记，未编。试次：0新参数、0搜索、0回测、0联网，仅规格定稿+本地证据/字段校验32项。纸面only；未推送仓库、未改HELPER_TODO。
