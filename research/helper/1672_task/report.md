# 1672 纸面滑点记录器骨架：逐腿记录CSV生成与校验脚本（2026-12-13）

**只做骨架、只记录不判定。** 按 1665 预注册的 20 字段写 CSV 模板生成、append 校验与汇总脚本，用 2 笔明确标 MOCK 的数据在临时文件 dry-run（用后删除，未写入任何真实记录文件）；真实纸面样本仍为 0 笔，12-14 起才开始逐腿记录。本项不跑回测、不下单、不动真钱、不判定降级与否；MOCK 数字（买腿滑点 +0.2000%、卖腿 +0.1000%、中位 0.1500%）是手选的算术验算值，与 1665 判死线 0.15% 数值重合纯属构造，不构成任何判定。

## P2固定表（口径：骨架交付、无新回测、样本=2笔MOCK dry-run、真实样本0笔；1665门槛原样引用）

| 格 | 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（同半flat终值中位） | 终值中位p10p90 | 最大回撤中位（最差种子） | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及增量 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 本项骨架（MOCK dry-run） | MOCK 2腿（买1/卖1，同一trade_id）；真实0腿 | dry-run 2026-12-13；真实记录2026-12-14起（1665） | 主判层=strategy_id 62纸面腿，W4单独分层不并入（1665）；MOCK代码000000非真实股票 | 逐腿记信号价（前收）/竞价价09:25/首分钟价09:31/收盘价；主判滑点=竞价→首分钟不利偏差 | 不适用（无新回测）/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 对照=1665判死线中位>0.15%降级、有效腿≥30且买卖各≥10且缺失率≤30%才判定；本脚本只报「未达门槛只记录/达到门槛待判定」状态，不判定 | 纸面样本即真OOS采集，未开始/未核实 | 骨架完成：20字段模板+append校验+汇总，checks 24/24 PASS，只记录不判定 |

可复跑命令：`cd ~/workspace/1672_task && python3 run.py > output.txt 2>&1`（MOCK dry-run + 校验 checks，不拉外部数据、不写真实记录）

## 脚本功能（run.py）

- `write_template(path)` / `python3 run.py template <csv>`：生成只有表头的 CSV，表头 = 1665 的 20 字段（顺序固定，见字段表）。
- `validate_record(rec)`：字段齐全性（未知字段拒绝、必填非空）、side∈{buy,sell}、code 6 位数字、日期 YYYY-MM-DD、价格为正（缺价允许但须与 valid_flag/missing_reason 一致：竞价价或首分钟价缺失 ⇒ valid_flag=0 且 missing_reason≠none；valid_flag=1 ⇒ missing_reason=none）、missing_reason 在 1665 枚举内；派生字段按 1665 公式计算填充，手填值与公式不一致直接拒绝。
- `append_record(path, rec)` / `python3 run.py append <csv> <json>`：校验后 append 一笔，文件不存在先写表头，表头不符或 leg_id 重复拒绝。
- `summarize(records)` / `python3 run.py summary <csv>`：主判层（strategy_id=62）汇总——尝试/有效/买/卖/缺失腿数、缺失率、滑点中位/p75/p90（线性插值，numpy 默认法）/均值、买腿中位、卖腿中位、绝对值中位、>0.10%/>0.20% 占比；状态只输出「未达门槛只记录（不判定）」或「达到判定门槛…待按1665判定；本脚本不判定」，**不输出降级/通过结论**。
- 滑点公式（1665 预先固定）：买 `slippage_pct=(first_min_price-auction_price)/auction_price*100`；卖反号 `(auction_price-first_min_price)/auction_price*100`；有利偏差记负、不取绝对值。竞价偏差（auction/signal-1）与收盘偏差（close/first_min-1）只记录，不作判死指标。

## 字段表（1665原样，20字段）

| 字段 | 定义（1665预先固定） |
|---|---|
| trade_id | 纸面交易编号，一笔往返一个 id，买/卖两腿共用 |
| leg_id | 腿编号，trade_id+side 唯一（脚本强制不重复） |
| strategy_id | 策略标识：62 为主判层；W4 单独分层；其它记录但不并入主判 |
| signal_date | 信号日（62 为入场日前一交易日 t-1；卖腿为计划离场日前一交易日） |
| leg_date | 该腿实际纸面执行日（顺延记实际日，计划日写 notes） |
| side | buy 或 sell |
| code | 6 位股票代码 |
| signal_price | 信号价 = leg_date 前一交易日收盘价（原始价、不复权，禁用前复权冒充） |
| auction_price | 竞价价 = leg_date 09:25 集合竞价成交价；无成交/无快照记空+missing_reason，不用日线 open 冒充 |
| auction_source | 竞价价来源与快照时刻（写明实际所用一条） |
| first_min_price | 首分钟价 = leg_date 09:31 首根 1 分钟 bar 收盘价（或逐笔口径 09:31:00 前最后一笔，两种定义不混用不标注） |
| first_min_source | 首分钟价来源、时间戳与定义（bar_close 或 last_trade） |
| close_price | 收盘价 = leg_date 日线收盘价（原始价、不复权） |
| price_source | signal_price/close_price 来源 |
| dev_auction_signal_pct | 竞价偏差 = auction_price/signal_price-1（隔夜跳空，只记录，不计入滑点） |
| dev_close_first_pct | 收盘偏差 = close_price/first_min_price-1（日内漂移，只记录，不作判死指标） |
| slippage_pct | 主判单边滑点（公式见上），单位 %，脚本全精度计算 |
| valid_flag | 是否计入主判中位：1=计入，0=不计入（原因填 missing_reason） |
| missing_reason | none / missing_auction / missing_first_min / sealed_limit / suspended / anomaly_price / not_executed |
| notes | 顺延、封死替补、来源异常等偏差说明，不许静默吸收 |

## 使用说明（2026-12-14起每日如何填）

1. **谁填：未核实。** 本项不指定执行人；由后续每日纸面选股/记录流程的执行方填写，填写人身份与真实记录文件存放路径均未核实，定下来后写进当期记录的 notes 或新编号文件，不在本骨架里编造。
2. 每条纸面腿一行：信号日收盘后先建行填 trade_id/leg_id/strategy_id/signal_date/leg_date/side/code/signal_price/price_source；leg_date 09:25 后填 auction_price+auction_source（无快照记空、missing_reason=missing_auction、valid_flag=0）；09:31 后填 first_min_price+first_min_source（无数据同理 missing_first_min）；收盘后填 close_price。派生三字段不用手填，append 时脚本自动计算；封死/停牌未成交腿 valid_flag=0、原因 sealed_limit/suspended，照样建行计入缺失率分母。
3. 填法：把一条记录写成 JSON 后 `python3 run.py append <真实记录csv> <json>`，校验不过会报错并拒绝写入，按报错修正来源数据、不改校验绕过；403/429 停采并记录（1665），对应腿记 missing 并注明。
4. 汇总：`python3 run.py summary <真实记录csv>` 随时可跑，只看状态；有效腿满 30 且买/卖各≥10 且缺失率≤30% 前一律「未达门槛只记录」，达到后按 1665 在当期报告判定（中位>0.15% 候选降级），本脚本不判定、不提前降级也不提前宣布通过。
5. MOCK 纪律：`python3 run.py`（无参）只跑 MOCK dry-run 到临时文件；MOCK 记录（trade_id 以 MOCK 开头、code 000000）不得 append 进真实记录文件。

## 校验结果（output.txt）

checks 24/24 PASS：20 字段与模板表头、MOCK 买/卖腿滑点公式与反号、竞价/收盘偏差公式、CSV 回读、重复 leg_id 拒绝、汇总中位/p75/p90/缺失率、未达门槛状态、MOCK 临时文件删除、有利偏差记负、side/价格/code/未知字段/手填滑点不一致等负例拒绝、缺价腿一致性、门槛状态函数三分支（达到/缺失率>30%/买腿<10）。

## 未核实清单

- 真实记录文件路径、每日填写人、09:25 竞价价与 09:31 首分钟价数据源 12-14 可达性：未核实（1663 记录两源均未就绪）；源未就绪时对应腿只记 missing、本项不判定。
- 真实单边滑点/冲击：未实测、未核实，本骨架只测 1665 定义的价格偏差代理（局限见 1665）。

## 结论

纸面滑点记录器骨架完成：按 1665 的 20 字段实现 CSV 模板生成、逐腿 append 校验（字段齐全/价格为正/方向合法/滑点公式）与汇总（中位/p75/p90/缺失率/门槛状态），2 笔 MOCK dry-run checks 24/24 PASS、MOCK 未混入真实记录；只记录不判定，真实记录 12-14 起、满 30 腿（买卖各≥10、缺失率≤30%）才按 1665 判定。
