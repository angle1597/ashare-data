# 4403 62冷门池按行业拆分

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4403 | 62冷门池按行业拆分 | 2026-12-15 | 0 | 本地fin_bs/meta/daily_bs三源均无申万一级行业字段，入场候选6258行业标注0/6258（0.00%），行业贡献与剔最大行业终值未核实，不用当前行业回填（前视/幸存者偏差）也不用代码前缀冒充，formal_pass=0 | `cd ~/workspace/helper-work/4403_topic && python3 run.py > output.txt` |

## 机制/口径
- 62冻结口径（4222/4364）：主板、上市≥120日、价≥3、PIT isST剔除、近60日无|单日收益|>25%，候选=20日涨幅分位>0.6∩20日均成交额分位≤0.2∩相对60日高回撤分位≤0.2；T信号T+1收盘买（封涨停不买）、8槽等权持10日、封跌停/停牌顺延、爆发日候选>20不进槽、每笔往返扣0.5%、30种子终值中位。面板1500日×3446股（含退市）、窗口2021-01-04..2026-11-30、trial_count=1。SHA cache d302e4b91669f91b/bs 9da1f1817e67ccd2/fin a53db26c2335563c/meta 92e4c9d3c00ed180。
- 锚点：BASE62_ALL终值中位2.7307（p10 2.1614/p90 3.7849、交易中位911、两段1.5217/1.7945、周t+2.085、最大回撤-26.10%），与4222差+0.0000；对照等权PIT毛终值1.3400（4235口径，未扣成本）。漏斗：信号日1430、候选8425、零候选203日、爆发日42日、入场日1182、入场候选6258。
- 本项为拆分审计、in-sample、组合非单票，不做五线/过线判定，formal_pass=0；子池终值是「只从该子池进槽」的8槽引擎结果，子池候选越少空槽越多，不可与全池终值直接相加分解。


## 结果表（数字复制自output.txt）
- fin_bs列：code/pubDate/statDate/roeAvg/npMargin/gpMargin/netProfit/epsTTM/MBRevenue/totalShare/liqaShare，无行业列。
- meta列：code/name/ipoDate/outDate/type/status，无行业列。
- daily_bs列：date/code/open/high/low/close/preclose/volume/amount/turn/tradestatus/isST/pctChg，无行业列。
- INDUSTRY_AUDIT：industry_columns_found=[]、entry_cand_total=6258、industry_labelled=0、coverage=0.00%；INDUSTRY_SPLIT终值/周t/两段=未核实。
读数：本项卡在PIT申万一级映射缺失；补齐带生效日期的行业映射后按同一冻结引擎重跑，在此之前不报行业结论。

## 未核实
- 子池拆分是in-sample描述，未做样本外/纸面验证；滑点超出0.5%往返假设的影响未核实；62纸面0/30不变，不报过线、不改主线。
