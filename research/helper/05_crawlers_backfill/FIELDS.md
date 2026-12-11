# 字段说明（HELPER_TODO 第5项四源回填）

通用口径：
- 宇宙：主板（含风险警示板，即主板 ST 保留历史行，使用时按 point-in-time isST 过滤；
  不按当前 ST 删历史，避免幸存者偏差）。市场代码 `069001001001` 上交所主板 /
  `069001002001` 深交所主板 / `069001001003` 上交所风险警示板 / `069001002005` 深交所风险警示板，
  服务端 IN 过滤（席位表无市场列，客户端按代码前缀 600/601/603/605/000/001/002/003 过滤）。
- 区间：2021-01-01 起至抓取日；各源实际覆盖见 report.md（融资 T+1 发布、龙虎榜收盘后发布，
  末日可能滞后 1 个交易日）。
- 类型：日期/代码/名称为字符串；金额/数量/比例为源站数值原样（未做单位换算，见各表注）。
- 去重键见 report.md；同键保留最后一条。

## 1. holdernum_YYYY.parquet（股东户数，RPT_HOLDERNUM_DET，按 HOLD_NOTICE_DATE 分年）
按披露日 `HOLD_NOTICE_DATE >= 2021-01-01` 抓取（point-in-time 可用口径：披露后才可用；
`END_DATE` 为报告期截止日，可早于披露数周，回测禁用 END_DATE 当可用日）。

| 字段 | 含义 |
|---|---|
| SECURITY_CODE / SECUCODE / SECURITY_NAME_ABBR | 代码 / 带市场后缀代码 / 简称 |
| HOLDER_NUM / PRE_HOLDER_NUM | 本期 / 上期股东户数（户） |
| HOLDER_NUM_CHANGE / HOLDER_NUM_RATIO | 户数变化 / 变化比例（%） |
| INTERVAL_CHRATE | 区间涨跌幅（%） |
| END_DATE / PRE_END_DATE / PRE_E_DATE | 报告期截止日 / 上期截止日 / 上上期截止日 |
| AVG_MARKET_CAP / AVG_HOLD_NUM | 户均市值 / 户均持股数 |
| TOTAL_MARKET_CAP / TOTAL_A_SHARES | 总市值 / A股总股本 |
| HOLD_NOTICE_DATE / HOLD_N_DATE | 披露日（可用日） |
| CHANGE_SHARES / CHANGE_REASON | 变化股数 / 变化原因 |
| CLOSE_PRICE | 截止日收盘价 |
| TRADE_MARKET_CODE / ORG_CODE / REPORT | 市场代码 / 机构代码 / 报告期标识 |

## 2. lhb_YYYY.parquet（龙虎榜明细，RPT_DAILYBILLBOARD_DETAILSNEW）
一行 = 个股-上榜原因。已剔除源站 `D1/D2/D5/D10/D20/D30_CLOSE_ADJCHRATE`
（未来收益列，前视污染，禁用）及席位汇总文本列。

| 字段 | 含义 |
|---|---|
| TRADE_DATE / SECURITY_CODE / SECUCODE / SECURITY_NAME_ABBR | 交易日 / 代码 / 带后缀代码 / 简称 |
| EXPLANATION / EXPLAIN / CHANGE_TYPE | 上榜原因 / 原因说明 / 异动类型代码 |
| CLOSE_PRICE / CHANGE_RATE / TURNOVERRATE | 收盘价 / 涨跌幅% / 换手率% |
| BILLBOARD_BUY_AMT / BILLBOARD_SELL_AMT / BILLBOARD_NET_AMT / BILLBOARD_DEAL_AMT | 龙虎榜买入额 / 卖出额 / 净额 / 成交额（元） |
| DEAL_NET_RATIO / DEAL_AMOUNT_RATIO | 净额占总成交比 / 龙虎榜成交占总成交比 |
| ACCUM_AMOUNT / FREE_MARKET_CAP | 当日总成交额（元）/ 流通市值（元） |
| BUY_RATIO / SELL_RATIO | 买入 / 卖出占总成交比 |
| SUM_BUY_AMT / SUM_SELL_AMT / NET_BS_AMT | 买卖席位合计买 / 卖 / 净（元） |
| TRADE_ID / TRADE_MARKET_CODE | 源站交易标识 / 市场代码 |

## 3. lhbseat_YYYY.parquet（龙虎榜席位，RPT_BILLBOARD_DAILYDETAILSBUY/SELL）
一行 = 个股-原因-方向-席位；`side=buy` 买入前五、`side=sell` 卖出前五。

| 字段 | 含义 |
|---|---|
| TRADE_DATE / SECURITY_CODE / SECUCODE / EXPLANATION | 交易日 / 代码 / 带后缀代码 / 上榜原因 |
| side | buy / sell（本脚本添加） |
| OPERATEDEPT_CODE / OPERATEDEPT_NAME | 席位（营业部）代码 / 名称 |
| BUY / SELL / NET | 该席位买入额 / 卖出额 / 净额（元） |
| CHANGE_RATE / CLOSE_PRICE | 涨跌幅% / 收盘价 |
| ACCUM_AMOUNT / ACCUM_VOLUME | 当日总成交额 / 总成交量 |
| TRADE_ID | 源站交易标识 |

## 4. margin_YYYY.parquet（融资融券个股明细，RPTA_WEB_RZRQ_GGMX，交易所 T+1 早上发布）
已剔除 3/5/10 日滚动衍生列（RZMRE3D 等，可由日频重算）与源站冗余列。
注意时点：`DATE` 为交易日，数据次日早上才发布，回测可用日 = DATE 的下一交易日。

| 字段 | 含义 |
|---|---|
| DATE / SCODE / SECNAME / SECUCODE | 交易日 / 代码 / 简称 / 带后缀代码 |
| RZYE | 融资余额（元） |
| RZMRE / RZCHE / RZJME | 融资买入额 / 融资偿还额 / 融资净买入额（元） |
| RQYL / RQYE / RQMCL | 融券余量（股）/ 融券余额（元）/ 融券卖出量（股） |
| RZRQYE / RZRQYECZ | 融资融券余额合计 / 余额差额（元） |
| RZYEZB | 融资余额占流通市值比 |
| SPJ / ZDF | 收盘价 / 涨跌幅% |
| TRADE_MARKET_CODE | 市场代码 |

## 5. north（北向持股，RPT_MUTUAL_STOCK_NORTHSTA）——未回填，见 report.md 缺口
口径变化：2024-08-19 起港交所不再每日披露北向个股持股，之后只有季度披露；
2024-08-19 前为日度 `INTERVAL_TYPE=1`。本轮源站持续返回「服务器繁忙」，
未拿到任何行（未核实该报表是限流还是下线）。后续在 GitHub Actions 环境
按季度快照模式重试（lane-A 结论），不要按日硬跑。
