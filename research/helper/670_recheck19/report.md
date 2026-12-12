# 670 数据落地复查十九（完整日线未落地＋公告106条按源em59/cninfo47拆可测性与字段完整度）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 复查仓库+4本地源；公告全表8503条实读，notice≤2026-12-07共106条（em59/cninfo47）/38只 | 面板2018-01-02..2026-12-08；daily_bs至2026-12-09；公告notice全为2026-12-07，display 2026-12-06..12-09 | 主板3446；12-09~11仅价格，amount/isST/turnover非空=0（实扫），ST过滤不可用 | 不适用（复查，未真复跑；公告时点须按display_time，见下） | 不适用/不适用/不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 12-10/11完整日线仍未落地、新增可回测0天不空跑；106条中类别可直接测的只有em59条，cninfo47条type_name/ei_time完整度0%、只能走type_code编码（映射未核实）。 |

可复跑命令: `cd ~/workspace/goals/goal-4/hidden_files/helper-1207/670_recheck19 && python3 run.py`（数字原样自 output.txt；公告parquet需pyarrow，脚本自动用 /tmp/pyarrow_pkg，缺失时该段打印未核实；含PAT查仓库+data-3y全扫，约28秒）

试验计数：复查1次（仓库+4本地源）+公告106条按源拆分1份，0参数扫描，**0新参数格**。纸面研究，无过线候选，不下单；未推送GitHub、未改HELPER_TODO（父级统一推）。

## 数据落地证据（原样自output.txt）
- 仓库 angle1597/ashare-data（PAT API）：pushed_at=2026-12-12T04:10:26Z（665时04:00:40Z，又有新推送），size_kb=701826与665相同；research/data/v2/README.md仍载cache_full5_v2 2020-09-28→2026-12-08（1500×3446）、cache_full5_9y 2018-01-02→2026-12-08（2167×3446）——新推送未带来越过12-08的面板。
- 本地面板cache_full5_9y 2167天止2026-12-08；daily_bs.parquet footer date_max=2026-12-09（7个row group）。12-10/11完整日线（含isST/amount）未落地，新增可回测0天，按任务原文不真复跑（复跑=空跑），改做公告106按源独立抽查。
- data-3y实扫与665零变化：12-08行3192、amount/isST/turnover非空3191/3192/3191；12-09/10各3192行、12-11 3191行，三天amount/isST/turnover非空均为0、仅close有值，PARTIAL_PRICE_ONLY。

## 公告106条按源拆分（增量：665只给合并完整性/类别，本次按em59/cninfo47拆）
- 全表8503行与665一致（逐日106/1996/2032/2074/1735/560；em4274/cninfo4229）；notice≤2026-12-07共106条、notice全为2026-12-07、38只。抓取后公告齐全性未核实。

### 字段完整度（10列逐源）
- em 59条：10列全部100%完整（art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source缺失均为0）。
- cninfo 47条：8列100%，但type_name缺失47/47（完整度0.0%）、ei_time缺失47/47（0.0%）——源口径不填（665已注cninfo不填type_name），非丢数；两源合并算完整度会被em稀释，必须分源看。
- 两源dup(art_code,code)=0、code非6位=0；art_code前缀em全为AN（59）、cninfo全为12（47），源可由前缀识别；display_time长度em全23字符（含毫秒）、cninfo全19字符，格式分源不同，解析须兼容两种。

### 类别可测性
- em：type_name全串44种、按`|`拆44种共77个标签、15条多标签；最大「其他」17，其次高管人员任职变动4、关联交易4、收购出售资产/股权3、股东/实际控制人股份增持3，其余见output.txt。type_code拆44种共77个token、空token 0，与type_name标签数77对齐。即可直接按类别测59条，但「其他」占17条、其余类别个位数，类别信号密度低（与665合并口径结论一致，现定位到em子集）。
- cninfo：type_name全空（1种即空、47个空标签）；只能走type_code：全串35种、拆token 43种共265个、其中空token 109个（`||`占位）、47条全为多code；高频token 010112共37、01010503共34、010113共10、01010501共9、012399共9。编码→类别名称映射本轮未做、映射表未核实，不臆测含义；映射补齐前cninfo47条不可按类别测，只能按code/日期测。
- 合并可测性：em_with_type_name=59/59，cninfo_with_type_name=0/47，cninfo_with_type_code=47/47，em_with_type_code=59/59。两源type_code编码体系不同（em如001002008、cninfo如010112），不可直接拼类别。

### 日期分布（时点口径分源不同）
- cninfo display_date全为2026-12-07（47），display_hour以00时37条为主（11时3、16时1、17时1、18时4、19时1）。
- em display_date为2026-12-06共36、12-07共22、12-09共1；display_hour以15时31条为主（11时3、16时5、17时5、18时7、19时7、22时1）；ei_time日期分布与display一致（36/22/1）。
- 即notice_date同为12-07，但display时点分源系统性不同：em过半在12-06已display、cninfo全记12-07且多为00时。事件入场时点必须按display_time逐条定，合并用notice_date会错位；那1条em display在12-09的更须单独处理。哪一源时点更接近真实披露时刻，未核实。

### 跨源重叠与去重风险
- 代码重叠：cninfo 31只全部在em 38只之内（both=31、only_cninfo=0、only_em=7）——cninfo子集不带来新股票。
- 标题配对：(code,title)精确重叠0对，去空白/冒号/逗号/句号/括号/连字符后仍0对（两源标题格式不同，如em带公司名前缀，见665清单样本）；(code,display_date)共61组、双源同组仅8组（display日期分源错位所致）。即精确标题/同日两条常规去重都配不上对，106条里同事件双源重复多少条未核实逐条配对；合并两源回测前必须先做事件级去重，否则双计风险未核实。稳妥口径是单源测（类别测用em59），或先补cninfo type_code映射+事件配对再合并。
- 标题长度：em min14/中位31/max79，cninfo min9/中位25/max74；distinct_names与distinct_codes两源各自相等（em38/38、cninfo31/31）。

## 结论
完整日线未落地（面板止12-08、daily_bs止12-09、12-09~11仅价格），不空跑；公告106条按源抽查完成——类别可直接测仅em59条且「其他」17条居首，cninfo47条type_name/ei_time完整度0%、类别只能走未核实映射的type_code，且两源display时点与标题格式分源不同、常规去重配不上对，合并测前须先去重。待12-10/11完整日线落地后再真复跑。
