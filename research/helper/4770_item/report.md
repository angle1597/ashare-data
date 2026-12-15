# HELPER 4770 公告 classified 新鲜度与刷新渠道核对（续4765）

## 先写机制：为何可能10日涨50%（买方与强制流，假设未验证）

买方真实存在：增持买方是控股股东/实控人/董监高自有资金，回购买方是上市公司自有资金。若公告为真信号，强制流三层：①承接流——内部人/公司持续二级市场买入吸收抛压，低位冷票流通盘轻时边际买盘价格弹性大；②筹码锁定/注销——增持锁定、回购注销缩股本，流通筹码变轻；③信号锚与注意力——内部人买入价成低估锚，冷票进入公告复盘视野增量资金集中定价。叠加低位冷票机制上可想象10日涨50%。

反机制：增持多为「计划」可少实施长摊薄，回购实施以月计、每日买量受规则与价格上限约束，10日窗口无被迫集中买入的强制流；且常为跌后护盘、弱势确认。4765已核时点一闸（次日入场条件性可得）；本项核第二道闸——数据新鲜度：若 classified 断档，任何「最新公告选股/paper 跟踪」用的都是旧信号，窄门即便将来预注册也无法前向运行。本项只核对断档天数与既有刷新脚本，不联网、不全量爬取、不测收益、不扫参。脚本 `run.py` 实跑（纯本地 classified CSV＋data-3y 日线日期集合），数字只抄 `output.txt`，未核实处标注。

## 新鲜度核对（抄 output.txt）

数据路径（复用4765读法）：`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2021..2026.csv`，字段含 code/announce_date/disclose_ts（time_quality=ei_time 时即 ei_time）/bucket/signal_date/category/art_code/source。

- 全量45598行（buyback=4838、increase=4212、contract=7703、ctrl_change=4029、earn_up=2734、restructure=22082），source 全 em、time_quality 全 ei_time。
- **全类**新鲜度：disclose_ts 最大 2026-11-30 22:00:01，announce_date 最大 2026-11-30，signal_date 最大 2026-12-01；announce 在2026-11-28之后仅5行（即11-30的5行，日尾：11-27=40、11-28=41、11-30=5，11-29无行）。
- **buyback+increase 子集**（4765口径）新鲜度更旧：disclose_ts 最大 2026-11-27 19:18:05，announce_date 最大 2026-11-28，signal_date 最大 2026-11-30；announce/disclose 在2026-11-28之后皆0行，signal 在2026-11-30之后0行。题目所指「至2026-11-28」即此子集 announce_max，与4765一致，本轮复算无变化。
- 按月行数尾部（announce月，全类/子集）：2026-08=466/116、09=530/98、10=450/153、11=661/320；**2026-12月=0行**（月尾止于2026-11，disclose月口径相同）。11月子集320行不低，断档是整月缺失而非渐进衰减——形态符合「回填窗口到2026-11-30为止」而非源站停供（源站12月是否有数据未核实，本项不联网）。
- 原始分片尾部同样止于11月：data_raw_2026_h2 仅 ann_raw_202609/10/11.parquet，classified 月分片止于 ann_classified_202611.parquet——断档在 raw 层已存在，不是 classify 漏跑。

## 断档天数（交易日历=data-3y 本地日线日期集合）

日历来源：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 全部 date 去重，729个交易日，2023-12-12..2026-12-15（文件名止于1211但内容已增量至12-15，与 manifest 一致）。

- 以子集 announce_max=2026-11-28 为锚：至最后交易日2026-12-15 自然日17天、至今日2026-12-16 自然日18天；其间交易日12个（2026-11-30、12-01/02/03/04、12-07/08/09/10/11、12-14/15）。
- 以子集 signal_max=2026-11-30 为锚：至2026-12-15 自然日15天、至今日16天；其后交易日11个（12-01起至12-15）。即最新一条可交易信号已是11个交易日前生成的。
- 以子集 disclose 日期2026-11-27 为锚：至2026-12-15 自然日18天、至今日19天，其后交易日12个。
- 今日2026-12-16 不在本地日历内（日历止于12-15），其交易日属性未核实；断档交易日数以12-15为界，未把今日计入。

## 既有刷新/爬取脚本盘点（只读，抄 output.txt＋读脚本核实）

04-ann 本地管线（`helper-run-20261211-1427/04-ann/`）：

| 脚本 | 用途 | 联网 | 403/429停机口径 |
|---|---|---|---|
| backfill.py / backfill2.py | 东财公告回填2021-01-01..2026-11-30，主板，raw月分片，checkpoint断点续跑（backfill2仅加请求异常重试、间隔0.05s，读diff核实） | 是 | **有**：docstring明示「403/429 -> stop immediately, record, exit 2」，代码含 status_code in (403,429) 分支 |
| fill_missing.py | 补所有checkpoint缺失日（2021-01-01..2026-11-30），写data_raw_fill/ | 经backfill2.em_day | **有**（docstring明示，继承em_day停机） |
| merge.py | 合并各年raw分片→data_raw月分片（art_code+code去重） | 否 | 不适用（mentions=0） |
| classify.py | raw→6类classified，ei_time定bucket/signal_date | 否 | 不适用（mentions=0） |
| finalize.py | 年度classified分片（parquet+csv）＋缺口清单 | 否 | 不适用 |
| stats.py | classified覆盖统计 | 否 | 不适用 |
| cninfo_spotcheck.py | 巨潮抽查日覆盖对照 | 是 | **无**（mentions=0） |
| run_years.sh / run2.sh | 并行启动各年/半年回填，2026年END写死2026-11-30 | 启动器 | 继承backfill |
| probe.py..probe5.py | 一次性API探针，非刷新管线 | 是 | 未逐一核实 |

仓库日常爬虫渠道（`~/workspace/ashare-data/`，三份 ann.py md5_8 同为795b8119，内容一致）：

| 脚本 | 用途 | 联网 | 403/429停机口径 |
|---|---|---|---|
| crawl/ann.py（=research/crawl_draft/ann.py=.crawl-tmp/fixes/draft/ann.py） | 每日公告双源（东财+巨潮），默认抓今天前4天~后1天，按notice_date月累积到Release ann的ann_YYYYMM.parquet；START/END可回填 | 是 | **无显式口径**（mentions_403_429=0）；common.py 的 retry 对所有异常重试4次，403时实际行为未核实 |
| crawl/common.py | 爬虫公共工具（日期/交易日/主板过滤/Release读写/去重） | 否（requests=0） | 无（mentions=0） |

刷新渠道判定：

1. **本地 classified 无自动刷新**：04-ann 管线是一次性回填，窗口写死至2026-11-30（backfill docstring、run_years.sh/run2.sh 的2026 END、fill_missing 上限皆然，读脚本核实），无 cron/增量入口指向 classified；12月断档是窗口设计结果，不是故障。续刷需改 END 重新跑 backfill（增量段）→merge→classify→finalize，本项按题面不执行。
2. **classify 日历上限是续刷前置阻塞**：classify.py 交易日历取自 v2 cache（2020-09-28..2026-12-08，读脚本核实），next_tday 超出日历返回 None——12-08之后披露的公告 signal_date 会为 None。续刷前必须先把日历换成本地 data-3y 日期集合（已至2026-12-15）或更新 v2，否则新数据 signal_date 缺失、fail-closed 下整批不可用。
3. **仓库 ann.py 是另一条渠道、不产出 classified**：它抓 raw 双源入 Release ann（notice_date月分片），字段含 ei_time/display_time，但无分类/bucket/signal_date，且本地 classified 不读它；其本地副本是否在每日运行、Release 最新月份为何，本项未核实（不联网、不查仓库）。且该渠道无403/429显式停机口径，与 AGENTS.md「403/429停机记录」边界不一致，启用前应先补停机口径（仅盘点指出，未改）。
4. backfill 渠道停机口径合规（403/429立即停、exit 2、checkpoint续跑），是续刷 classified 的现成合规渠道；cninfo_spotcheck 与 probe 类无停机口径，只宜抽查不宜全量。

## 结论与保留项

classified 新鲜度判定：**断档确认**。子集最新信号2026-11-30，其后11个交易日（至2026-12-15）无新公告入表，12月全类0行；当前 classified 只能做历史回测，不能做前向 paper 跟踪或「最新公告」选股。4765的时点结论不受影响（历史段 PIT 不变），金额/比例/量化进度仍本地不可得，窄门整体继续 HOLD，不预注册。

未核实项：①东财源站2026-12月公告是否可抓（不联网未探）；②仓库 ann.py 每日运行状态与 Release ann 最新月份；③ann.py/common.py 在403/429下的实际行为；④今日2026-12-16交易日属性（本地日历未覆盖）；⑤ei_time源站语义（4765保留项不变）。重审/续刷条件：改 END 跑 backfill 增量（403/429停机口径已有）＋classify日历换 data-3y 后重跑 merge/classify/finalize，并报12月覆盖行数；金额/比例/进度渠道探通后再按统一标准（主板、含退市、点时isST缺失fail-closed、T+1、涨跌停成交限制、0.25/0.5/1%成本、按周等权t、两段、对照组）预注册，过线先代码末位奇偶分半、两半各五线，否则 formal_pass=0。

## P2 固定表
| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| classified全量45598行，buyback+increase 9050行（4838+4212） | 子集disclose 2020-12-31 16:11:18~2026-11-27 19:18:05，announce_max 2026-11-28，signal_max 2026-11-30；全类announce_max 2026-11-30 | 主板（backfill/ann.py脚本说明），isST/退市未核实fail-closed | 未测/HOLD（最新信号后11个交易日至2026-12-15无新行，前向不可用） | 未测/HOLD | 未测/HOLD | 未测/HOLD | 未测/HOLD | 月尾announce全类/子集：2026-09=530/98、10=450/153、11=661/320、12=0/0 | 未测/HOLD | 刷新渠道：backfill有403/429停机口径，仓库ann.py无显式口径（mentions=0）且不产classified | 未测/HOLD | classified断档确认（锚2026-11-28后12个交易日至12-15），窗口写死11-30无自动刷新，classify日历止12-08为续刷前置阻塞，窄门HOLD |

formal_pass=0，trial=0（本轮零回测、零扫参、零联网、零爬取，只核新鲜度与脚本盘点）。

打勾结论一句：classified子集announce_max=2026-11-28、signal_max=2026-11-30、12月0行，锚后12个交易日（至2026-12-15）断档确认，根因是04-ann回填窗口写死2026-11-30且无自动刷新（backfill有403/429停机口径可续刷，但classify日历止2026-12-08须先换data-3y），窄门继续HOLD、formal_pass=0。
