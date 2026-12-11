# 第307项：数据复核——退市股最后交易日与退市日对齐抽查30只

## P2 固定表（数字从 output.txt 原样复制）

| 项目 | 内容 |
|---|---|
| 样本数 | 抽查30只（固定种子307无放回）；全eligible总体203只作对照 |
| 区间 | daily_bs 2018-01-02..2026-12-09（6648798行、3397只、cal_days=2168）；eligible outDate 2018-07-13..2026-11-13 |
| 宇宙与ST/退市口径 | meta.csv status=0且outDate非空→203，主板前缀600/601/603/605/000/001/002/003→203，outDate≤daily最大日→203，有daily行→203（FUNNEL逐级打印）；抽样30只last_isST1=12/30 |
| 入场/离场时点 | 不适用（数据复核，无交易） |
| 成本0.25%/0.5%/1%终值 | 不适用（无回测） |
| 最大回撤/两段/逐年/按周t/对照组/滚动样本外 | 不适用（无回测）；对照为203只总体分布，见下 |
| 对齐定义 | 退市日参照=本地meta.csv的outDate（Baostock口径，未经公告独立核实）；最后交易日=daily_bs中tradestatus=1最大date；gap_tdays=全局交易日历中(last_trade,outDate]天数；停牌尾巴=last_trade之后的行数 |
| 抽样30只gap | gap_cal min=1 p25=1.5 median=12.5 p75=30.0 max=81 mean=22.03；gap_tdays min=1 median=7.0 max=57，counts={1:9, 4:1, 5:5, 9:1, 11:1, 16:1, 17:1, 19:1, 20:1, 21:2, 28:2, 35:1, 40:1, 45:1, 49:1, 57:1}；gap_tdays∈[0,5] 15/30，>20 9/30，<0 0/30 |
| 抽样30只尾巴 | tail_rows median=7.0 max=57 nonzero=30/30，尾巴行全部tradestatus=0（tail_all_suspended=30）；rows_after_outDate total=0（0/30）；sample_last_row_eq_outDate=29/30；last_trade_eq_last_vol=30/30 |
| 总体203只 | last_trade_missing=0，last_row_after_outDate=0，last_trade_after_outDate=0，last_trade_eq_outDate=0；last_row_eq_outDate=169、before=34；gap_cal mean=26.108374 median=7.0 p90=56.0 max=407.0；gap_tdays>20共63只、<0共0只，gap_tdays=1共55只、=5共40只 |
| 最长尾巴（抽样） | 002503 *ST搜特 outDate 2023-08-11 last_trade 2023-05-22 gap_tdays=57；000616 *ST海投 49；000961 ST中南 45；601028 玉龙股份 40；000413 ST旭电 35 |
| 结论一句 | v2数据与本地退市日对齐干净：抽样30只无一只有退市日之后的行、最后交易日从不晚于outDate，最后实际交易到摘牌间隔中位7个交易日（15/30≤5日、9/30>20日长停牌尾巴），且尾巴行全部是tradestatus=0停牌占位行、29/30最后一行恰为outDate——用tradestatus=1判最后交易日可靠，但若只看行存在会把停牌尾巴误当可交易；实际退市日仅以meta.outDate为参照、未经公告独立核实。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-307 && PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1`（约19秒；数据`~/workspace/18w-work/data/daily_bs.parquet`＋`meta.csv`，fin_bs仅记SHA256未用；输入SHA256见output.txt）。

## 解读与限制

- **双峰间隔**：gap_tdays=1（抽样9/30、总体55/203）是退市整理期走完次日摘牌；=5（5/30、40/203）多为沪市退市整理后间隔；>20（9/30、63/203）是面值/财务退市决定前的长停牌（如002503停57个交易日）或吸收合并停牌（002013中航机电28、601028玉龙股份40、000022深赤湾A 4）。间隔长不等于数据错位，是制度性停牌尾巴。
- **占位行风险**：daily_bs在停牌尾巴保留tradestatus=0行直至outDate（总体169/203最后一行=outDate，34只早于outDate、0只晚于）。任何以「有行/收盘价非空」判可交易的回测都会在尾巴上虚构成交；必须用tradestatus=1（且volume>0与之30/30一致）判最后可交易日。这与LESSONS的退市最后暴跌段口径直接相关：真实最后成交价中位0.540元（min=0.260 max=16.460），离场顺延到尾巴等于按停牌价假成交。
- **未核实**：outDate本身来自meta.csv（Baostock），本项未用交易所公告独立核对实际摘牌日，本地无公告级退市日参照表；未爬新源。抽样为单一种子30只，总体203只分布已全报，抽样中位gap_tdays=7.0与总体gap_cal median=7.0方向一致。
- 无回测、无过线候选，不打扰用户（仅文件）。
