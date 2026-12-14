# 2687 isST延段补数通道验证：原源baostock沙箱login被reset不可用，名称/公告通道可达但只给当前状态与事件，fail-closed暂不可解除（诊断非回测）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 通道探针6个（A baostock/B新浪hq名称/C东财push2/D腾讯qt名称/E新浪Market_Center/F巨潮公告）；样本13只（漏检ST 3+已知ST 3+非ST对照5+覆盖边缘2）；试验数=1个诊断配置，回测0、参数0、network_calls=15，串行间隔≥1.0s |
| 区间 | 延段2026-12-09/10/11/14（12-12/13周末）；已知对照日12-07/08；巨潮事件窗seDate=2026-12-08~14；探针时点2026-12-14收盘后 |
| 宇宙与 ST/退市口径 | 主板3446只含退市、point-in-time isST止2026-12-08（140只）；延段isST/amount/turnover覆盖0/3192、0/3192、0/3191、0/3191（本地复核与2671/2679一致）；未按当前名称删史 |
| 入场与离场时点 | 不适用（数据通道验证，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；分段对照：已知日12-08 isST_nonnull=3192/3192、isST1=140 vs 延段4日isST_nonnull全0 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；一致性对照：新浪/腾讯名称13/13全等，样本名称ST标记与面板12-08 isST有值12只全等（603778面板12-08无行、12-07 isST=0、现名ST国晟=延段新戴帽）；baostock已知日一致性0/0（login失败无数据，未核实） |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | 原isST源baostock在沙箱login两次均Connection reset（error_code=10002007）不可用、东财push2 http=502，新浪/腾讯名称与巨潮公告通道可达（http=200）但只给当前ST状态与戴帽/摘帽事件、非逐日point-in-time isST，且巨潮证实延段确有变更（603778于12-08公告实施其他风险警示、12-07 isST=0→现名ST国晟），故fail-closed整日门暂不可解除，解除须走baostock可达环境全量补拉或公告重构+全市场名称集交叉核对两条路之一并过漏斗门，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py`（同目录；前置pip install baostock，缺失时自动装/tmp/bs_pkg；读本地data-3y复核缺口+6通道串行探针，403/429立即停，写output.txt/results.json；不改面板）

## 本地已有源盘点

- isST/amount/turnover原源=baostock `query_history_k_data_plus`（`~/workspace/ashare-data/fetch_bs.py`字段`date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg`，adjustflag=3不复权），经daily_bs对齐成bs_aligned_v2/turn_aligned_v2，止2026-12-08。本机未装baostock包（本项pip装0.9.40到/tmp验证）。
- 延段OHLCV源=新浪K线接口，无amount/isST/turnover字段（manifest明示），补不了三字段。
- 本地无其他isST历史源（.crawl-tmp为ann/zt/hot/margin/fflow等，无全市场isST日线，承manifest盘点）。

## 通道探针结果（output.txt原样）

| 通道 | 可得性 | 字段/覆盖 | 能否补延段PIT isST |
|---|---|---|---|
| A baostock（原源） | login attempt1/2均`[Errno 104] Connection reset by peer`，error_code=10002007（另独立试1次同错，共3次）；TCP连public-api.baostock.com:10030可通、login阶段被reset，沙箱代理或服务端原因未核实 | 若可达：逐日isST/amount/turn/preclose/tradestatus全字段（fetch_bs.py既有口径），覆盖全主板含退市 | 字段上唯一可直接补PIT三字段的通道，但沙箱当前不可用；已知日一致性0/0未核实 |
| B 新浪hq.sinajs.cn名称 | http=200，13只批量1请求 | 名称ST/*ST前缀=当前状态；样本与面板12-08 isST有值12/12全等 | 否：只有当前时点，12-09~11逐日状态不可回溯；名称前缀与baostock isST语义等价性仅样本12只、未全市场核实 |
| C 东财push2 | http=502（前一轮RemoteDisconnected），停、不绕过 | 未取得 | 否（沙箱阻断，与既往push2/push2his记录一致） |
| D 腾讯qt.gtimg.cn名称 | http=200 | 名称与新浪13/13全等，当前状态 | 否，同B；可作B的独立交叉源 |
| E 新浪Market_Center.getHQNodeData | http=200 | 当前日快照字段含name/amount/turnoverratio/volume/ticktime（样本bj920000 ticktime=15:30:00）；分页全市场覆盖未核实 | 否：只有当前日，补不了12-09~11的amount/turnover；但可作今后每日收盘后amount/turn/name快照防再缺 |
| F 巨潮hisAnnouncement | http=200，4关键词×2 column共8请求（column=szse/sse结果全同，该参数实际未生效，完整性未核实） | 戴帽/摘帽事件枚举（公告日口径，生效日须读PDF、未核实） | 间接：可与12-08基线重构，但关键词标题变体漏检风险、生效日、停复牌时点均未核实，不能单独放行 |

## 延段isST确有变更（前值填充被证伪为精确口径）

巨潮窗2026-12-08~14事件（主板相关）：

- **603778国晟科技**：12-08公告「关于实施其他风险警示暨停牌」；面板12-07 isST=0、12-08无行（停牌）、12-09起有行，现名ST国晟。延段isST由0变1（生效日未核实，待PDF）。沿用12-08/最后已知值会把其误标非ST——2673「沿用仅作对账反事实」再添实证。
- **002305 *ST南置**：12-12公告「撤销退市风险警示及继续实施其他风险警示暨停复牌」；面板12-07/08 isST=1、12-14无行，现名仍*ST南置。撤销退市警示≠摘帽，isST大概率仍1（生效日/名称变更时点未核实）。
- 600735 ST新华锦（进展公告）、600818 ST中路（叠加实施）面板12-08 isST均=1，状态未变方向；688130（科创板）、300167（创业板）非主板宇宙，不入面板。

## fail-closed解除判据（何时可解除）

现状：**不解除**。12-09~14正式信号继续整日门拦（2677/2682口径不变），观察名单不升级。解除须满足下列任一路线全部条件：

**路线1（首选，baostock补拉）**：在baostock可达环境（沙箱外或代理放行后）按fetch_bs.py口径对3446只串行限速补拉2026-12-09起逐日isST/amount/turn/preclose；验收门：①延段逐日isST_nonnull=当日有行数（覆盖100%，漏斗打印）；②与面板已知日12-07/08重叠核isST逐值一致、close与新浪段一致（本项样本设计可直接复用扩至全量）；③tradestatus解释无行股（停牌/退市逐只原因）；④补后按2671口径复核prev_close链。三字段齐后bs/turn两件套才可延长、整日门才可开。

**路线2（公告重构，仅isST）**：12-08基线140只 + 巨潮事件逐条读PDF定生效日重构逐日isST集，并与全市场当前名称ST集（B/D双源）做差集、差集逐只以公告解释；关键词须扩标题变体（如「风险警示」宽词+人工筛）并核column参数失效下的覆盖完整性。任一差集解释不了或生效日定不了，整日门不开。此路线amount/turnover仍缺，依赖amt/turn的规则数据止日仍锁12-08。

**防再缺（前向）**：每日收盘后快照E通道amount/turnoverratio/name全市场分页落盘（覆盖率漏斗必印，分页完整性先验证），与次日名称集diff出戴帽/摘帽候选再走公告核生效日；名称快照语义与baostock isST等价性须在baostock恢复后回测核对，未核对前快照只作观察层。

## 边界

- 只验证可得性/字段/覆盖，不改面板、不补数、不改HELPER_TODO.md与已有文件；只新增research/helper/2687_topic/。
- 串行限速≥1.0s，403/429立即停规则内嵌run.py，本轮未触发403/429（东财502/断连即停）；不绕过验证、不自动注册。
- 未核实项：baostock reset成因、名称ST前缀与isST全市场等价性、巨潮关键词/column覆盖完整性、各事件生效日、E通道分页全市场覆盖、002305/603778延段逐日isST真值。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
