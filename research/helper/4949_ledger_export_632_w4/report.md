# 4949 632/W4 逐笔台账导出层落地（续4944）

机制一句：牛熊震荡三段重算的最小输入是逐笔台账（入场日定状态、逐笔净收益做段内统计），本项按 4944 定版 9 字段把 632/W4 冻结规则的逐笔全量导出并与既有汇总对账，不跑三段、不调参、不造数。

台账字段：`candidate_id,code,signal_date,entry_date,entry_price,exit_date,exit_price,net_ret,status_label`；文件 `632_ledger.csv`（35 行）、`w4_ledger.csv`（111 行）、合并 `ledger_632_w4.csv`（146 行），9 字段全非空（output.txt 核）。

| P2 固定表 | 内容 |
|---|---|
| 样本 | 632：信号 49（42 信号日）→可买 35 行台账（30 入场日、31 代码），跳过 14（st_en 6、lowprice 8，其余跳过类 0），49=35+14 对平；W4：漏斗 2319620→44035→33580→31315→6386→128→122→111，台账 111 行（86 入场日、108 代码），drops 0。合并 146 行 |
| 区间 | 632 入场 2021-08-04..2026-11-24（面板窗 2021-01-04..2026-11-30，T=1500、N=3446）；W4 入场 2024-04-19..2026-12-04（数据 2023-12-12..2026-12-15，2319620 行、3282 代码） |
| 宇宙/ST/退市 | 632 入场 isST 剔除（st_en 6）、前收<3 剔除（lowprice 8）、封板近似剔除 sealed 0；W4 入场 isST==0 缺失 fail-closed（isST_missing 15957）、open>=3。两边退市完整性未核实/HOLD；4944 附加字段 isST_entry/sealed_entry 本次 9 字段未带（缺口，见下） |
| 入离场 | 632：signal_date=entry_date（信号日开盘买，hold5，exit=入场+4 交易日收盘、跌停近似顺延；本批 35 行全 closed、无顺延）；W4：signal_date=t-1 涨停日、entry=t 开盘（跳空 -4%~-3%）、exit=t+1 收盘（跌停近似顺延≤5 日；closed 109、deferred_exit 2、顺延共 3 日） |
| 成本 0.25/0.5/1% | 台账 net_ret 只落 0.5% 一档且两边口径不同，须注意：632 为加法 `r-0.005`（原脚本 event 口径），W4 为乘法 `(1+gross)*(1-0.005)-1`（4943 口径）。0.25/1% 两档未导出/HOLD：可由 entry/exit 价格反推 gross 后重算，但 632 篮子原口径含整手仓位分数 f（slot_weight），9 字段未带，篮子终值不可由本台账精确复现 |
| 终值中位 p10 p90 | 不适用：导出项无篮子终值。逐笔 net_ret@0.5%：632 mean +0.0408、median +0.0083、p10 -0.0365、p90 +0.2067、win 0.6000；W4 mean +0.0016、median -0.0027、p10 -0.0807、p90 +0.0818、win 0.4865 |
| 回撤 | 不适用，未核实（无篮子净值序列） |
| 两段 | 不适用/HOLD：待三段重算项按预注册跑（入场前 r60 分牛/熊/震荡）；本台账已备 entry_date+net_ret 输入 |
| 逐年 | 不适用（未算；台账可按 entry_date 分年） |
| 周 t | 不适用（未算） |
| 对照差 t | 不适用（对照组待三段项构造） |
| 滚动 OOS | 不适用：无拟合对象，冻结规则导出 |
| 结论一句 | 632 35 笔与 W4 111 笔逐笔台账已按 9 字段全量导出且与既有汇总逐项对平（见对账），三段重算备料就绪但附加 5 字段仍缺；formal_pass=0 |

## 对账（数字只抄 output.txt）

- **632 vs 原 JSON**（只读比对，未覆盖原文件）：funnel 全等（inc_plan_raw 1707、sequence 98、dedup 85、mapped 85、lowcold_drop 36、signal 49、signal_days 42）；A_hold5 event n 35=台账 35；skips 全等（st_en 6、lowprice 8、余 0）；mean_net 0.0408、med_net 0.0083、hit 0.6 四舍五入全等。原脚本 SHA 双门通过后才导出。
- **W4 vs 4943**：FINAL 111=台账 111，signal_days 86、distinct_codes 108、entry_range 2024-04-19..2026-12-04、deferral_days 3、deferred_trades 2、drops 0 全同；逐笔 net@0.5% mean +0.0016、median -0.0027、p10 -0.0807、p90 +0.0818、win 0.4865 与 4943 FULL anchor 同。数据 sha256 与 4943 output 同（64e1b169…caa1，见 output.txt 全值）。

## 缺口/HOLD

1. 4944 附加 5 字段（gross_ret/cost_rate/slot_weight/isST_entry/sealed_entry）未带：三段重算若需 0.25/1% 成本档或篮子仓位复现，须再扩列；gross 可由两价反推，632 的 f 不可。
2. 被跳过信号不入台账（632 的 st/lowprice 14 笔仅计数）；status_label 本批只出现 closed/deferred_exit，sealed_unfilled/suspended/paper_open 无样本。
3. W4 涨停/跌停为 9.8% 近似、真封板未核实；两边退市完整性未核实；632 价格为缓存面板价（复权口径未核实）。
4. 试验数：新参数 0（冻结规则导出）；未核实项如上。

## 可复跑命令

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-0957-1216/4949_ledger_export_632_w4 && python3 run.py > output.txt 2>&1
```

（run.py 内含锚点断言：W4 FINAL=111、632 funnel/event/skips/mean/med/hit 与原 JSON 对平，不对平即报错停。）
