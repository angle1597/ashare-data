# 454 EXACT+A95记录器与418/437原文对齐复核

## P2 固定表（历史背景沿用449/442，来源449 report/output、442 report/output，其源为438；本项无新回测，只做字段对齐）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 历史EXACT信号220、signal_days=169、成交中位140笔、303周；纸面主判读EXACT满50笔成交 |
| 区间 | 历史入场2021-01-04..2026-11-27，面板2020-09-28..2026-12-08；纸面自预注册日后首个交易日起，两臂起点净值均=1.0000 |
| 宇宙与ST/退市口径 | 主板3446口径；PIT非ST（t-1判定）；前收≥3元；退市股保留面板，退出无价/跌停顺延 |
| 入场与离场时点 | t-1精确涨停（EXACT）/R≥9.5%（A95）、t-2无同定义涨停、rp60≤0.5；t开盘∈[0.96,0.97]×前收买入；en+1收盘卖（T+1可执行），无价/跌停R≤-9.5%顺延；1万、100股整手、顺序free=exit+1 |
| 成本0.25%/0.5%/1%终值中位（历史EXACT） | 0.25%：3.8403（p10 2.9044/p90 5.1266）；0.5%：2.7787（2.1006/3.7106）；1%：1.4513（1.0965/1.9423） |
| 最大回撤（中位，0.25%/0.5%/1%） | -0.2839/-0.3045/-0.3821 |
| 事件均值（历史EXACT） | n=220，毛+0.0135、净0.5% +0.0085，中位+0.007，胜率0.555，sd=0.0651 |
| 两段2021-23/2024-26（独立起跑，0.5%） | 2021-23：信号86、成交中位57、终值2.1554、事件净+0.0197；2024-26：信号134、成交中位83、终值1.2944、事件净+0.0013 |
| 逐年 | 未核实（438/442未报逐年） |
| 按周等权t | 历史EXACT周t中位0.99、A95中位1.31（303周） |
| 对照组（主板等权+同期随机）及差值t | 主板等权终值1.338、MDD -0.3055；同期随机对照终值/差值t未核实，纸面期同期记录 |
| 滚动样本外 | 无真滚动样本外；满50笔判读才是EXACT样本外判据 |
| 判别标准（满50笔，442为准） | 维持：净均值（0.5%）≥+0.40%且周t≥1.00→扩至100笔复判；退役：净均值≤0.00%或周t≤0.00；其余延长至100笔，100笔仍未达维持线则退役；不沿用A95终值3.6591 |
| 结论一句 | 449与418/437共20项冲突/缺口/改名（硬冲突12），按442判据与下述合并规则可对齐，418/437历史行一律不进满50判别。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261212-0707/454_ledger_align && python3 run.py > output.txt 2>&1`

表内数字由 run.py 输出原样复制，见同目录 output.txt。原文来源：418 `helper-loop/stage/418_w4_paper_log/`（report/run.py/w4_paper_log.csv 720行）、437 `helper-loop/stage/437_oos_paper/`（report/run.py/oos_cumulative.csv 7行）、442 `helper-0647/442_exact_prereg/`、449 `helper-20261212-0657/449_exact_ledger/`（含3个csv模板）；run.py 程序化读取四者表头/行/状态枚举/判据关键词并输出冲突计数，非手抄比对。

## 字段映射（程序化比对结果，output.txt MAP行）

字段数实测：418=14、437=14、449逐笔=**28**（449自称29，见C01）、449周账=10、449判别=16。

- 418→449：AGREE 6（前收→prev_close、开盘→entry_price、开盘/前收→open_ratio、rp60、退出日→exit_date、扣0.5%净收益→net_ret_05）；RENAME 3（代码→code、次日收盘→exit_price、备注→skip_reason）；GAP 2（涨停日、名称在449无列）；HARD 3（信号日、是否入带、成交可行性，语义见冲突表）。
- 437→449：AGREE 5（entry_date、entry_price、exit_date_actual→exit_date、exit_price、gross_ret）；RENAME 2（sym→code、net05_ret→net_ret_05）；GAP 2（name、exit_date_planned在449无列）；HARD 5（strategy、signal_date、signal_ref_price、status、detail）。
- 449独有15字段（418/437无对应、历史行不可回填）：trade_id, signal_id, is_st_tminus1, lu_def, seed, n_candidates, selected, shared_signal, a95_only, exact_only, shares, notional, exit_deferred_days, net_ret_025, net_ret_1。另449周账10字段与判别16字段在418/437整表缺失。
- 状态枚举实测：418={closed,not_in_band,pending_entry,pending_exit,unfilled}；437={closed,pending_entry,pending_exit,unfilled}；449={candidate,selected,open,closed,skipped_busy,not_selected}。仅closed三方同名。

## 冲突清单与合并规则（20项：HARD 12 / GAP 3 / RENAME 4 / AGREE 1）

| 编号 | 冲突 | 合并规则 |
|---|---|---|
| C01 HARD | 449自称逐笔29字段，模板实测28字段 | 以模板实测28为准，29作废；新增字段须升版号 |
| C02 HARD | strategy/arm：418/437的W4=A95口径（R≥9.5%）非EXACT；COLD62不在442两臂内 | W4行只能映射arm=A95且仅作历史对照；COLD62独立账，永不进442判别 |
| C03 HARD | 日期语义：418信号日=入场日t；437 signal_date W4=t、冷门=t而入场t+1；449只有entry_date | 合并键一律entry_date；signal_date/lu_date另存扩展列，禁直接等同 |
| C04 HARD | 计数/选股：418/437事件层全入带计数（同日多笔）；449单仓顺序free=exit+1+种子抽1+忙跳过 | 判别n只数449 selected且closed的EXACT；418/437行数禁当成交笔数 |
| C05 HARD | 起点：418回填2026-11-11起、437 OOS自2026-12-01；442/449自预注册后首个交易日、双臂净值=1.0000、种子未登记不起跑 | 418/437历史行不计入满50、不带入净值；437的12-01起点只管其自身OOS表 |
| C06 HARD | status枚举三方不一致 | 按下表映射，原状态保留raw_status；映射后状态决定是否进判别 |
| C07 HARD | 449 validate_trade对每行查开盘带/rp60/整手/股数>0，418的not_in_band预候选（707/720）无法入449账 | 预候选漏斗单独成表；449校验只对selected/open/closed强制，候选行豁免带宽与股数 |
| C08 HARD | signal_ref_price一词两义：W4=前收，冷门=信号日收盘 | W4映射prev_close；冷门映射signal_close扩展列，禁混入prev_close |
| C09 HARD | 437 detail键值串埋rp60/open/prev/lu_day与冷门特征；449为结构化列 | W4行解析detail入结构化列；冷门特征留detail；解析失败标未核实不猜 |
| C10 HARD | 是否入带（418）无449对应：入带≠selected（忙/未抽中仍入带） | 扩展列in_band保留；selected/skip_reason另判，两者禁互相推导 |
| C11 HARD | 退出顺延：418/437无交易/封跌停顺延，442无价/R≤-9.5%顺延；449只有exit_deferred_days | 以442为准；planned_exit扩展列保留，顺延天数=实际-计划交易日差 |
| C12 HARD | 判别字段：418/437无周账/净值/判据，449判别16字段 | 判别只用442（满50净均值≥+0.40%且周t≥1.00维持、任一≤0退役、其余延100）；418/437数字禁作判据，A95终值3.6591不沿用 |
| G01 GAP | 449缺涨停日lu_date、名称name、计划退出日、in_band、raw_status/detail | 合并视图加扩展列（不改449判别列）；名称418未核实/437取meta，永不作键 |
| G02 GAP | 418/437缺arm/lu_def、signal_id、is_st_tminus1、seed/n_candidates/selected、shared/only、shares/notional、0.25%/1%净收益、周账与判别表 | 历史行这些列记未核实/空，禁事后补造种子与抽选；新记录起按449全字段记 |
| G03 GAP | 整手可行性418/437只在状态/备注记lot不足，未记shares/notional | 新记录必填shares/notional；历史unfilled原因进skip_reason |
| R01 RENAME | 代码格式：418/437带sh/sz前缀，449示例无前缀（000001） | canonical=带前缀代码，signal_id=entry_date_带前缀代码；去前缀仅展示 |
| R02 RENAME | 空值占位：418混用—/未核实，437未核实/—/next_trading_day_未核实写进日期列 | 合并后数值/日期列空=NULL+status说明；未核实只留备注列 |
| R03 RENAME | 精度：418/437收益与比值4位小数，449公式全精度 | 判别均值由entry/exit价重算，禁对4位小数净收益再平均 |
| R04 RENAME | 中英表头与「次日收盘」（顺延时非次日）等命名 | 合并视图用449英文名；原表头保留在raw层不改 |
| A01 AGREE | 净收益公式三方一致net05=gross-0.005、gross=exit/entry-1；开盘带[0.96,0.97]、rp60≤0.5、前收≥3、PIT非ST(t-1)、en+1收盘卖T+1 | 直接沿用；0.25%/1%子账为449新增附报，主判仍0.5%（442） |

状态映射：closed→closed（仅449 selected的EXACT closed计n）；pending_exit→open（平仓后才计）；pending_entry→candidate；not_in_band→candidate（漏斗表）；unfilled→candidate+skip_reason记原因；449的skipped_busy/not_selected在418/437无对应（事件层不占仓）。

## 合并总规则（优先级与分层）

1. 优先级：判别字段442 > 449字段定版 > 437（其OOS起点/参数指纹只管437自身表）> 418（成交可行性细节）。冲突时高优先级胜，低优先级原值保留raw层可审计。
2. 三层不混：raw层418/437原表只读不改；合并视图按上表映射+扩展列（lu_date/name/planned_exit/in_band/raw_status/signal_close）；判别账只收442起点后、种子登记后、449规则selected的EXACT/A95双臂行。
3. 去重键：canonical=(arm, entry_date, 带前缀code)，signal_id=entry_date_code；同日同码双臂为配对记录不翻倍计数（449）；418与437同键行是同一事件两处记录，合并只留一行（见自测）。
4. 判别字段仍以442为准：449判别16字段与442阈值（+0.40%/1.00/3.6591不沿用）经run.py关键词核对一致；418/437无判据，不得用其事件均值（如437 W4净均值-8.16%、418近20日-0.54%）替代或提前触发判读。

## 合并自测（实际行，output.txt MERGE_TEST）

- 418共720行（not_in_band 707、closed 13，入带13）；437共7行（W4 closed 3、COLD62 pending 4）。
- 418入带与437 W4按(entry_date,code)重叠3行：(2026-12-02,sz001318)、(2026-12-04,sz002809)、(2026-12-04,sz002915)，net05逐笔一致；合并去重后唯一入带13行（朴素相加16，去重省3）——证明418/437同源同口径、合并键可用。
- 历史行判别资格=0：442起点前+事件层计数+W4为A95定义+无种子抽选记录；not_in_band 707行只进漏斗表，COLD62 4行排除出判别。
- ALL_CHECKS PASS（paper_only=1、no_orders=1、no_repo_push=1）。

## 未核实与边界

1. 抽选种子尚未登记（442/449），登记前不起跑；本项未登记、未起跑。
2. 竞价开盘带内真实成交价/滑点、09:25指示价未核实（418/437/442一致标注，日线开盘代理）；EXACT官方涨停价未核实。
3. 449模板28字段与自称29的差额字段未核实（原文未指明缺哪一字段），本项按28定版、扩展列走合并视图，不擅自补字段进判别账。
4. 逐年、同期随机对照终值/差值t未核实（沿用449/442）。

试验计数：本项0新回测、0参数搜索；程序化比对28+14+14字段、20项冲突登记、实际行合并自测1组。未推仓库、未改HELPER_TODO。纸面研究，不构成投资建议。
