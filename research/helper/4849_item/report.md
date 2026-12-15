# HELPER_TODO 4849：公告121组已映射入场可执行性预检（续4843）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 复刻4843：D口径141组（W=188条、唯一代码127个）→已映射121组、HOLD 20组隔离、provisional 1条隔离；已映射中入场行存在117组、缺行4组；117组fail-closed预检通过仅3组 | signal 2026-12-07..2026-12-15；已核实入场日2026-12-08..2026-12-15；2026-12-16 provisional未核实（日线0行） | 沿4834 raw主板口径未复核、退市未核实/HOLD；117组isST原值0共3组、1共1组（002501 increase入场2026-12-08，判真实ST剔除）、空113组→fail-closed HOLD，不得当非ST | 入场=signal后下一已核实交易日（沿4843）；117组一字涨停代理0组、收盘涨停代理1组、零量停牌代理0组；入场日内时点（开盘/收盘）未冻结/HOLD，离场/T+1未测 | N/A/HOLD（不测收益） | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | N/A/HOLD | 117组封板/停牌代理近乎全过，但isST空113组fail-closed后仅3组通过预检，formal_pass=0 |

## 机制：为何可能10日涨50%（买方与强制流，先于预检）

- 沿4834/4838/4843：窄门五类（buyback/contract/ctrl_change/increase/restructure，earn_up已核实0组）的共同点是公告制造**可预见的买方或强制流**——回购/增持是公司或大股东真金买盘，控股权变更/资产重组引入新实控人或资产注入预期、游资机构抢筹低流通盘形成强制追价，重大合同改变收入与估值锚触发机构调仓。10日+50%需买盘相对流通盘足够大且卖方惜售；entry_list无标题/金额/比例/流通盘（未核实），本项不产生买入信号。
- 为何先做可执行性预检：公告后次日若一字封板或停牌，信号再强也买不进，事后用收盘价记账会把不可成交组记成收益（同日/封板前视）；若点时isST缺失而默认非ST，真实ST组会污染样本。故收益检验前必须逐组核封板/停牌代理并对isST缺失fail-closed，宁可样本缩到3组也不放行未核实组。

## 口径复刻与代理定义（预先固定）

- 复刻4843：4834 `entry_list.csv`（sha256见output.txt）status=verified 188条→D组（code+class+signal_date）141组；已核实交易日历=本地日线 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（脚本实扫2,319,620行）实际有行日期，最大已核实日2026-12-15，2026-12-16在日线中0行=provisional未核实。映射121组/HOLD 20组/入场行存在117组/缺行4组，脚本打印`match=True`与4843逐项一致。
- 封板代理（非真实封板核实）：理论涨停价代理=round(prev_close×1.10,2)；一字涨停代理=open=high=low=close且close≥理论涨停价−0.005；收盘涨停代理=close≥理论涨停价−0.005且非一字；开盘涨停打开代理=open≥理论涨停价−0.005且low<open；一字跌停代理同理×0.90。prev_close为上一交易日close推导、非官方preclose（data-3y manifest），除权除息日差异未核实；isST缺失时涨跌幅档位亦未核实；真实封单/首封/炸板无盘口数据，未核实/HOLD。
- 停牌代理：入场行缺失（121组中4组，117组之外单独计数）、volume缺失或≤0、无波动一字（open=high=low=close且未达涨跌停代理）。真实停牌原因未核实。
- fail-closed判定层级：缺行HOLD＞isST=1真实ST剔除＞isST空HOLD＞一字涨停代理不可买＞零量/OHLC或prev_close无效HOLD＞通过预检（isST=0且其余全过）。

## 预检结果（脚本输出）

- 漏斗：189行→verified 188/provisional 1隔离（603311 increase、signal 2026-12-16）→D组141→映射121/HOLD 20→入场行存在117/缺行4→fail-closed通过3组。缺行4组全为603213 restructure（signal 12-07/08/09/10→入场12-08/09/10/11），停牌/未上市等原因未核实，不得静默删除。
- 封板代理（117组）：一字涨停代理0组、开盘涨停打开代理0组、一字跌停代理0组；收盘涨停代理1组（000010 increase、signal 2026-12-14→入场2026-12-15，O=1.0/H=1.11/L=1.0/C=1.11、prev_close=1.01、理论涨停价代理1.11，isST空）。即无组呈开盘不可买的一字形态；该1组开盘价远离涨停价代理，若未来冻结为开盘入场则代理上可买、若收盘入场则封板代理不可买——入场日内时点未冻结/HOLD，且该组isST空本就fail-closed。
- 停牌/数据有效性代理（117组）：零量0组、无波动一字0组、OHLC缺失或非正0组、OHLC不一致0组、prev_close缺失或非正0组。amount缺失113组、turnover缺失113组，与source分布一致（sina_kline 113组、local_v2_cache 4组）：新浪补数段无此二字段（manifest），不影响本项封板/isST判定，但未来流动性/换手门未核实/HOLD。
- isST fail-closed（117组）：原值0共3组、1共1组、空113组（96.5812%）。按入场日：12-08共4组（0:3、1:1，local段），12-09共28组、12-10共14组、12-11共23组、12-14共15组、12-15共33组全部为空（sina段）。按类：buyback 41组全空、contract 20组全空、ctrl_change 13组全空、increase 23组（0:2、1:1、空20）、restructure 20组（0:1、空19）。
- verdict分布（已映射121组）：PASS_precheck_isST0 3组、HOLD_isST_fail_closed 113组、EXCLUDE_real_ST 1组（002501 increase、入场2026-12-08、isST=1）、ABSENT_ROW_HOLD 4组。通过3组全为signal 2026-12-07→入场2026-12-08：001365 increase、002146 increase、001239 restructure（逐组OHLC/volume见output.txt `[pass]`）。按类通过：increase 2组、restructure 1组，buyback/contract/ctrl_change各0组——类别构成被isST覆盖而非信号本身决定，补齐isST前不得据此比较类别。
- HOLD隔离20组：signal全为2026-12-15（buyback 5、contract 7、ctrl_change 2、increase 4、restructure 2，逐行见output.txt `[hold_isolated]`），下一日只能是provisional 2026-12-16，未查入场、未编入场日；12-16核实后如需纳入须在看收益前修订冻结重跑，不得直接并入。

## 未核实/HOLD与报告门槛

- 本项不测收益、不扫参、不产生买入信号：成本0.25/0.5/1%、终值中位p10p90、最大回撤、两段、逐年、按周等权t、对照组、滚动OOS全部N/A/HOLD；离场规则、T+1卖出可执行性、真实封板/停牌、退市处理、入场日内时点全部未核实/HOLD。
- 统一标准（未来检验）：主板、含退市、剔真实ST（点时isST缺失fail-closed）、T+1、涨跌停成交限制、0.25/0.5/1%成本、按周等权t、两段、对照组；过线须先代码末位奇偶分半、两半各五线全过，否则formal_pass=0只写文件不打扰；不换分半方式、不扫阈值救活。
- 下一步前置条件（未做）：补齐2026-12-09起入场日点时isST（113组）后重跑本预检；在此之前收益检验样本只有3组，不具检验意义，不得放宽fail-closed凑样本。

## 复跑

```bash
python3 run.py
```

脚本只读4834的entry_list.csv与本地日线（打印实际路径与entry_list sha256），纯标准库，打印全部漏斗/逐旗计数/verdict并写`executability.csv`（141行逐组flags与verdict）；真实输出原样见`output.txt`。

## 结论

一句：复刻4843的121组已映射中入场行存在117组逐组预检，一字涨停代理0组、零量停牌代理0组、收盘涨停代理仅1组（000010，isST空），但isST空113组fail-closed、真实ST剔除1组、缺行4组HOLD后仅3组通过预检，20组HOLD隔离，不测收益不扫参，formal_pass=0。
