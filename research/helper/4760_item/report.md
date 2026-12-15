# HELPER 4760 公告催化补字段渠道盘点（续4754）

## 先写机制：为何可能10日涨50%（买方与强制流，假设未验证）

买方真实存在：增持买方是控股股东/实控人/董监高自有资金，回购买方是上市公司自有资金。若公告为真信号，强制流三层：①承接流——内部人/公司持续二级市场买入吸收抛压，低位冷票流通盘轻时边际买盘价格弹性大；②筹码锁定/注销——增持锁定、回购注销缩股本，流通筹码变轻；③信号锚与注意力——内部人买入价成低估锚，冷票进入公告复盘视野增量资金集中定价。叠加低位冷票机制上可想象10日涨50%。

反机制：增持多为「计划」可少实施长摊薄，回购实施以月计、每日买量受规则与价格上限约束，10日窗口无被迫集中买入的强制流；且常为跌后护盘、弱势确认。信号强弱全在金额/占股本比例/实施进度/注销与否——正是4754缺的字段。本项只盘补字段渠道，不全量爬、不测收益、不扫参。脚本 `run.py` 实跑（纯本地、零联网），数字只抄 `output.txt`，未核实处标注。

## 盘点范围

本地公告文件（04-ann 的 ann_raw/ann_classified）、`ashare-data/crawl`+`research/crawl_draft`+04-ann+fetch 类脚本共42个（output `[scripts] scanned=42`）、`research/data` 文件清单与 pkl 列名类字符串（opcode 扫描，不 load）。parquet 直读 schema 未核实（本机无 pyarrow，output `[env] pyarrow=unavailable`），列名据写入脚本 row_fields 与 classified CSV 列名。

## 渠道盘点结果（抄 output.txt）

### 1. 披露时刻：本地可得（4754的短板本地已有解，但口径须重定）
- 本地已有东财源全量公告回填：ann_raw_parquet=71个（ann_raw_202101..ann_raw_202611），coverage months=71、raw_rows_sum=2235859、classified_sum=45598；另有 crawl_tmp ann_202612.parquet 1个（schema未核实）。
- classified CSV 17列含 disclose_ts/time_quality/bucket/signal_date/stage/art_code；buyback+increase rows=9050（buyback=4838、increase=4212）。
- 时刻质量：两类 time_quality 全为 ei_time（4838/4838、4212/4212），disclose_ts_non_midnight=100.0000%（两类皆然），art_code 与 signal_date 非空率100%。bucket 以 post 为主：buyback post=4779/intra=38/pre=21，increase post=4134/intra=51/pre=27。
- 渠道脚本：东财 np-anotice 公告接口在9个脚本、巨潮 cninfo 接口在7个脚本；写入字段 row_fields=[art_code, code, display_time, ei_time, name, notice_date, source, title, type_code, type_name]（crawl/ann.py 与 04-ann/backfill.py 一致）。ann.py 脚本说明：东财+巨潮双源、盘后公告 notice_date 记次日、日常抓前4天~后1天、START/END 可回填。
- 保留：①ei_time 的源站语义（披露时刻 vs 东财入库时刻）未核实，classify.py 假设其为披露时刻并据此分 pre/intra/post 与 signal_date；②classified 口径与4754不同——2023-01-03..2026-12-07 classified buyback+increase rows=6924/code_dates=6618，4754 cache_events5 同窗5370代码-日，不可直接拼接，须按统一定义重分类；③新鲜度只到 announce_range 至2026-11-28、raw 至202611，2026年12月仅 crawl_tmp 单文件未核实；④巨潮 announcementTime 渠道在4754实测98.8603%零点（前序数字），时刻补齐应以东财 ei_time 为主、巨潮为辅。

### 2. 实施阶段：粗粒度本地可得，量化进度不可得
- stage 已有：buyback plan=2646/progress=121/done=130/other=1941；increase plan=1736/progress=1257/done=1219。type_name 亦可分层：buyback 顶部为回购报告书1755、回购预案1417、回购进展情况275；increase 顶部为股东/实际控制人股份增持3350。
- 偏差：buyback stage=other 的1941行中回购报告书1694+回购报告书|其它243——报告书阶段未被 stage_of 归类；且 buyback progress 仅121，classify 的 buyback 匹配要求标题含方案/预案/报告书/提议/计划，纯进展公告多被漏检（脚本规则所致），阶段池不完整、不可直接当窄门分层。
- 量化进度（累计已回购/已增持金额、股数、占计划比例、注销与否）：本地不可得。42个脚本中 progress_field 仅2个文件命中（classify.py 标题词 stage 与 today_ev.py 排除词），无任何脚本抓取累计实施量。

### 3. 金额：本地不可得，无现成渠道脚本
- 标题抽取无望：title_has_amount_yuan buyback=0/4838=0.0000%、increase=0/4212=0.0000%，title_has_shares 两类皆0。
- 写入字段10个无金额；script_kw amount_field 命中6个文件（zt/bigorder/board/fflow/lhb 类行情脚本，脚本说明为成交额/龙虎榜金额，与公告金额无关）。
- 全文渠道缺失：adjunct_or_pdf_url 命中0个文件——本地没有任何脚本按 art_code/announcementId 拉公告全文/PDF。art_code 本身在 classified 中100%保留，是补全文的钥匙，但钥匙之后无锁匠。
- akshare 渠道未核实：本机 akshare=unavailable；既有 fetch_events/fetch5y 用 stock_notice_report 只落代码/公告标题/公告类型/公告日期4列（脚本说明），不含金额。

### 4. 占股本比例：本地不可得，分母亦未核实
- 标题百分比不可用：buyback title_has_percent=7/4838=0.1447%；increase=423/4212=10.0427%，但其中 contains_持股5%以上=232（持股门槛表述）、contains_比例达到/变动达到=37（事后变动提示），非计划增持比例。
- ratio_field 脚本命中仅1个文件（hot.py，与公告无关）；share_capital 命中0个文件。
- 分母线索未核实：gdhs_bt2.py 引用总股本列（cols 含总股本/股东户数-本次/公告日期），但 cache_gdhs_res.pkl、cache_float.pkl 的 opcode 列名类字符串扫描为空（col_like_strings=[]），本地股本分母的存在与点时口径未核实；即便金额补到，比例仍须点时总股本对齐。

### 5. 潜在补齐渠道（只审可行性，未验证、未爬）
- 东财数据中心通用分页 emdc.py 已在本地（em_datacenter 命中5个文件），但 holders.py 本地只配置3张报表 RPT_HOLDERNUM_DET/RPT_PUBLIC_OP_NEWPREDICT/RPT_FCI_PERFORMANCEE（股东户数/业绩预告/业绩快报），回购/增减持专项报表名本地无记录、未核实——须先小样本探报表名与字段（金额/比例/进度/披露日），探通前不算渠道。
- 全文解析渠道：art_code（东财）/announcementId（巨潮）100%保留，理论上可逐条拉全文抽金额/比例/进度/注销，但本地零脚本、抽取规则与覆盖率全未核实，且9050行量级须限速分片（403/429停）。
- 研究日志提及的外部增减持/回购端点（前序记录）本地未接入，未核实，不计入渠道。

## 每字段结论与补齐前提

| 字段 | 本地可得性 | 证据（output） | 补齐前提 |
|---|---|---|---|
| 披露时刻 | 可得 | ei_time 9050/9050、非零点100.0000%、raw 71月至202611 | 核实 ei_time 语义；与4754口径统一重分类；补2026-12新鲜度 |
| 实施阶段（粗） | 可得但有偏 | stage/type_name 已有；buyback other=1941多为报告书、progress仅121 | 修 classify 漏检纯进展公告、报告书归阶段；重跑分类 |
| 实施进度（量化） | 不可得 | progress_field 仅标题词2文件，无累计量字段 | 全文解析或数据中心专项报表（未核实） |
| 金额 | 不可得 | 标题0.0000%、写入10字段无金额、全文脚本0 | 新建 art_code→全文抽取，或探东财回购/增减持报表（未核实） |
| 占股本比例 | 不可得 | 标题百分比多为5%门槛232/423；分母总股本未核实 | 金额/股数补齐 + 点时总股本分母核实对齐 |

## 决定：HOLD，不预注册

披露时刻与粗阶段本地可补（4754三短板中时点一项有解），但窄门定义性的金额/占股本比例/量化进度本地全缺且无现成渠道脚本，补齐须新建全文抽取或先探数据中心专项报表，两者均未核实。在此之前预注册仍等于宽口公告追买换标签，不做。重审条件：ei_time 语义核实+口径统一重分类完成，且金额/比例/量化进度至少一渠道小样本探通并报覆盖率；届时仍按统一标准（主板、含退市、点时isST缺失fail-closed、T+1、涨跌停成交限制、0.25/0.5/1%成本、按周等权t、两段、对照组），过线先代码末位奇偶分半、两半各五线，否则 formal_pass=0。

## P2 固定表
| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| classified buyback+increase 9050行（4838+4212）；raw 2235859行/71月 | announce 2021-01-04~2026-11-28，raw 202101~202611 | 主板（ann.py 脚本说明），isST/退市未核实fail-closed | 未测/HOLD（ei_time时刻可得、语义未核实） | 未测/HOLD | 未测/HOLD | 未测/HOLD | 未测/HOLD | buyback 583/591/698/1488/685/793，increase 432/520/549/1173/835/703（2021~2026） | 未测/HOLD | 未测/HOLD | 未测/HOLD | 时刻+粗阶段可得，金额/比例/量化进度不可得无渠道，HOLD |

formal_pass=0，trial=0（本轮零回测、零扫参、零联网，只盘渠道）。

打勾结论一句：披露时刻（ei_time全覆盖至2026-11）与粗阶段本地可得，金额/占股本比例/量化进度本地不可得且无全文/专项报表渠道脚本（报表名未核实），窄门继续HOLD、formal_pass=0。
