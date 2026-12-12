# 1390 prev_close_source 上游产出方核实（只核实，不改模板）

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 不适用（核实项，非回测）；日线全量实测 2,313,238 行（output.txt `DAILY total=2313238`），真纸面 0 笔/0 周 |
| 区间 | 不适用（核实项）；日线文件 2023-12-12–2026-12-11（manifest 口径，文件内最近日逐日计数见 output.txt RECENT 行） |
| 宇宙与ST/退市口径 | 不适用（核实项）；日线为主板 3446 只 v2 宇宙含退市（manifest），本项未改口径、未按 ST 过滤 |
| 入场与离场时点 | 不适用（核实项）；仅核实盘前可用性：两来源均为信号日收盘后可得、次日竞价判定前供给（见 §2，时点细节部分未核实） |
| 成本0.25%/0.5%/1%三列 | 不适用（核实项） |
| 终值中位p10p90 | 不适用（核实项） |
| 最大回撤 | 不适用（核实项） |
| 两段2021–23/2024–26 | 不适用（核实项） |
| 逐年 | 不适用（核实项） |
| 按周等权t | 不适用（核实项） |
| 对照组及差值t | 不适用（核实项）；一致性对照：prev_close 与同股上一行 close 差≤0.005 共 2,309,257/2,309,257（output.txt CONSISTENCY 行） |
| 滚动样本外 | 不适用（核实项） |
| 结论一句 | daily_prev_close 上游实存（data-3y 日线 prev_close 列，缺失率 0.0343%、与前行 close 一致率 100%），template_prev 无独立产出脚本、只是调用方传入的候选名单前收参数；枚举 4 值建议保留签核、仅注释改名澄清，竞价源继续排除，无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0707-1213/1390_prevclose-upstream && python3 run.py > output.txt 2>&1`（退出码 0；纯本地读 data-3y 日线 + 本地脚本 grep 计数，0 联网；仓库 1378/1384/1345/1350/1368 原文经 PAT get-file 拉取核对，未在 run.py 内重拉）

## 1. 前提（仓库原文，PAT get-file 核对）

- 1378（`research/helper/1378_signals-prevclose-patch/`）：1345 signals 30 列已含 prev_close（第 24 列），补丁改加 prev_close_source（30→31），枚举提议 template_prev/daily_prev_close/missing/留空，当时标注未核实、上游产出方未核实。
- 1384（`research/helper/1384_prevclose-source-freeze/`）：冻结 4 值枚举与优先级 template_prev > daily_prev_close > missing，新 W4 行禁留空，竞价源自带 prev_close 明确排除；遗留「template_prev 上游产出方/时点、daily_prev_close 上游字段接线时再核实」——本项即核实这两处。
- 1345（`research/helper/1345_paper-ledger-spec/`）：template_signals.csv 仅表头 30 列、0 数据行（PAT 拉取原文确认），模板本身不产出任何 prev_close 值。
- 1368（`research/helper/1368_auction-fetch-draft/`）：`fetch_auction(codes, template_prev, ...)`，`_judge` 直接 `template_prev[code]` 取分母（本地 run.py grep：template_prev 出现 6 次、字典索引 1 次，output.txt CHECK 行）；竞价源自带 prev_close（新浪[2]/腾讯[4]）与模板不一致只打 mismatch 标签、保留模板值。
- 1350（`research/helper/1350_paper-day1-dryrun/`）：W4 候选名单逐只列「代码/前收/rp60/落带区间」，前收即信号日收盘价——这是 template_prev 的实际取值来源形态（候选生成环节产出、人工/调用方装载），但无独立脚本把名单前收组装成 template_prev 字典（本地 1368/1371/1373/1377 目录核查：1371 仅表头含 prev_close 1 次、1373 映射器以标量参数接收 template_prev 3 次，均非产出方；1377 待办明列「装载真实 W4 代码+prev_close 模板」为执行时待填项）。

## 2. 两来源核实

### template_prev

- 产出方：**无独立产出脚本**。不是模板自带（1345 模板 0 数据行），也不是 1368/1373 产出（二者只接收参数）；实际来源是候选生成环节（1350 式名单前收=信号日 close）由调用方在竞价判定前组装传入。组装这一步目前无代码、靠执行时装载（1377 待办），是链路缺口而非枚举问题。
- 时点：信号日收盘后即可得，次日 09:25 竞价判定前供给——盘前可用，前提是装载步骤在判定前完成（1368 缺键即崩，无回退路径，1384 已登记）。
- 缺失率：**未核实**（无产出脚本、无落盘字典可测；1350 名单形态下逐只列前收，但那是单日预演报告、非可复跑数据源，不据此编缺失率）。

### daily_prev_close

- 产出方：**实存**。本地 `~/workspace/data-3y/collect_3y.py` 产出日线 csv.gz，prev_close 为第 10 列（output.txt HEADER/HAS_PREV_CLOSE 行）。两段口径不同（脚本原文 grep 计数见 output.txt CHECK 行）：local_v2_cache 段 `prev = C[i-1, j]`（上一缓存日 close，停牌日为 NaN→留空）；sina_kline 段 `prev_of` 链（新浪返回序列中上一根 bar 的 close）。manifest 明示：prev_close 是上一交易日 close 推导、**不是官方 preclose**，除权除息日与官方 preclose 差异未核实。
- 时点：日线为收盘后落盘（本地段至 2026-12-08、新浪补段 2026-12-09–11），信号日行落盘后，次日盘前取信号日 close（或次日行 prev_close，须等次日行生成、盘前不存在）——**盘前可用形态是读信号日 close**，不是读当日行 prev_close 列；接线时须按此取数，否则盘前取不到。日线增量脚本的每日落盘时点未核实（本地未定位到 16:30 增量产出脚本原文，仅 collect_3y.py 一次性收集脚本）。
- 缺失率实测（output.txt）：全量 2,313,238 行缺失 793 行、缺失率 0.0343%；local_v2_cache 段 2,303,663 行缺失 793（0.0344%），sina_kline 段 9,575 行缺失 0；2026-12-11 行 3,191 行缺失 0；2026-12-01–11 逐日缺失仅 12-03/12-04 各 1 行。缺失主因是停牌/首行无前收（口径推断，未逐行核实原因）。
- 一致率实测：prev_close 非空且同股有上一行者 2,309,257 行，与上一行 close 差≤0.005 全部一致（100.0000%），0 例不一致。注意两段口径下非空 prev_close 本就等于上一行 close，此一致率验证的是落盘无错位、非独立数据源交叉验证。
- 精度：有效小数位 >2 位者 118,858 行（float repr 落盘形态），≤2 位 2,193,587 行——1384「上游输入是否恒 2 位」答案为否，写入台账时 2 位舍入+标签规则必要（1384 已有 prev_close_rounded_2dp）。

## 3. 枚举 4 值签核建议（只建议，不改模板）

| 值 | 建议 | 理由 |
|---|---|---|
| （留空） | 保留 | 旧行迁移/非 W4 不适用语义清晰，新 W4 行禁留空（1384 收紧）与上游核实无冲突 |
| `template_prev` | 保留值名，注释澄清（不改名） | 值名已入 1378/1384 稿与校验器，改名收益低；但语义须注释为「候选名单前收（信号日 close），调用方判定前装载」，因其并非模板自带、且与 daily 来源同为信号日 close 时二者本应相等——优先级 template>daily 的实际作用是锁定判定实际用分母，而非数据源优劣 |
| `daily_prev_close` | 保留 | 上游实存、缺失率 0.0343% 实测、盘前以信号日 close 形态可用；接线须注明取数形态（信号日 close）与非官方 preclose、除权日差异未核实 |
| `missing` | 保留 | template 装载缺口真实存在（无组装脚本），双缺失路径必须有登记值，留空不填 0 规则不变 |

- 竞价源（新浪[2]/腾讯[4] 自带 prev_close）继续排除，理由不变且经本项加强：它与 template/daily 同为前收的另一副本，纳入只会多一个冲突源；其价值仅作 mismatch 审计标签（1368 现行做法）。且竞价源值在判定当刻才到、无法在判定前供给分母，作来源会破坏「分母判定前锁定」。
- 签核前置缺口（不阻枚举签核、阻接线）：template_prev 组装脚本缺失——建议接线项把 1350 式候选名单前收自动组装为 dict 并与 daily 信号日 close 逐只对账，不一致打标签；在此之前 template_prev 缺失率未核实。

## 未核实清单

template_prev 缺失率（无落盘字典可测）、日线增量脚本每日落盘时点、prev_close 与官方 preclose 在除权除息日的差异、793 行缺失逐行原因、按位置取列的旧读者是否存在——均未核实，已标注未编。试次：0 新参数、0 搜索、0 回测；联网仅 PAT get-file 拉 1378/1384/1345/1350/1368 原文（无 403/429）。纸面 only，不下单；只写本目录三文件，未推仓库、未改 HELPER_TODO、未改任何模板。
