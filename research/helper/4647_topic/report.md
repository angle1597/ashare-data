# 4647 评分板<60台账12-16首采执行

## P2 固定表

| 项 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 42行/0周（不测收益） |
| 区间 | 2026-12-16盘前版（T=2026-12-15） |
| 宇宙与ST/退市口径 | 主板、含退市、剔真实ST（点时isST，缺失fail-closed） |
| 入场与离场时点 | HOLD（只采集/计数，不交易） |
| 成本0.25%/0.5%/1% | HOLD/HOLD/HOLD（不测收益） |
| 终值中位p10p90 | HOLD（不测收益） |
| 最大回撤 | HOLD |
| 两段 | HOLD |
| 逐年 | HOLD |
| 按周等权t值 | HOLD |
| 对照组及差值t | HOLD |
| 滚动样本外 | HOLD |
| 结论一句 | 4647首采完成：12-16盘前版42行全读、<60排除台账28行（主板26行），评分只作排除，formal_pass=0 |

可复跑命令：python research/helper/4647_topic/run.py

机制：评分只作排除（本地复刻已证<60档显著跑输、作买信号证伪），首采价值在逐日积累真封板/评分台账供日后排除验证，不产生买入信号。
采集：2026-12-16 09:08-09:09 CST 只读打开评分板，未登录/未提交/未购买；页眉为12-16盘前版（T=2026-12-15、T+1=2026-12-16、盘前增量截至08:37、尺子v3.11-live1、席位未覆盖），非过期版，完整排名42/42行全读。
台账：<60共28行（主板26行、非主板2行），逐行见output.txt；必须回避5只为*ST美丽/电子城/法尔胜/大连热电/春兰股份（均在<60内）。
未核实：未逐行展开五维/封单明细，页面分数真伪未以外部源核实；席位修正全榜记0（页面明示）。

## 脚本输出

```
source=https://ashare-limitup-board-75941.app.workbuddy.host/?sharecode=MIJLZYVWFW
board_title=2026-12-15 A股涨停复盘与次日排序 · 无名游资（12-16 盘前版） T=2026-12-15 T+1=2026-12-16 premarket_increment_to=2026-12-16 08:37 ruler=v3.11-live1 seat_module=not_covered
rows_total=42
rows_lt60=28 rows_lt60_mainboard=26 rows_ge60=14
rank=1 name=镇海股份 code=603637 score=75 label=重点关注 mainboard=1 excl_lt60=0
rank=2 name=利仁科技 code=001259 score=74 label=观察 mainboard=1 excl_lt60=0
rank=3 name=贵州燃气 code=600903 score=73 label=重点关注 mainboard=1 excl_lt60=0
rank=4 name=新筑股份 code=002480 score=71.5 label=重点关注 mainboard=1 excl_lt60=0
rank=5 name=电科芯片 code=600877 score=70.5 label=重点关注 mainboard=1 excl_lt60=0
rank=6 name=大港股份 code=002077 score=70 label=重点关注 mainboard=1 excl_lt60=0
rank=7 name=德龙汇能 code=000593 score=69 label=观察 mainboard=1 excl_lt60=0
rank=8 name=福莱新材 code=605488 score=69 label=重点关注 mainboard=1 excl_lt60=0
rank=9 name=诚邦股份 code=603316 score=68 label=重点关注 mainboard=1 excl_lt60=0
rank=10 name=赛力斯 code=601127 score=67.5 label=重点关注 mainboard=1 excl_lt60=0
rank=11 name=浙江荣泰 code=603119 score=67 label=回避 mainboard=1 excl_lt60=0
rank=12 name=华昌达 code=300278 score=65.5 label=观察 mainboard=0 excl_lt60=0
rank=13 name=华之杰 code=603400 score=63 label=观察 mainboard=1 excl_lt60=0
rank=14 name=上海洗霸 code=603200 score=62.5 label=观察 mainboard=1 excl_lt60=0
rank=15 name=万向钱潮 code=000559 score=59 label=回避 mainboard=1 excl_lt60=1
rank=16 name=紫竹高科 code=002058 score=56 label=回避 mainboard=1 excl_lt60=1
rank=17 name=兆威机电 code=003021 score=56 label=回避 mainboard=1 excl_lt60=1
rank=18 name=汉马科技 code=600375 score=55 label=回避 mainboard=1 excl_lt60=1
rank=19 name=兴业科技 code=002674 score=53 label=回避 mainboard=1 excl_lt60=1
rank=20 name=上海贝岭 code=600171 score=53 label=回避 mainboard=1 excl_lt60=1
rank=21 name=巨轮智能 code=002031 score=52.5 label=回避 mainboard=1 excl_lt60=1
rank=22 name=通达动力 code=002576 score=52 label=回避 mainboard=1 excl_lt60=1
rank=23 name=铁流股份 code=603926 score=51 label=回避 mainboard=1 excl_lt60=1
rank=24 name=广宇集团 code=002133 score=50.5 label=回避 mainboard=1 excl_lt60=1
rank=25 name=首开股份 code=600376 score=50.5 label=观察 mainboard=1 excl_lt60=1
rank=26 name=先导基电 code=600641 score=50 label=回避 mainboard=1 excl_lt60=1
rank=27 name=华新精科 code=603370 score=50 label=回避 mainboard=1 excl_lt60=1
rank=28 name=中旗新材 code=001212 score=49.5 label=回避 mainboard=1 excl_lt60=1
rank=29 name=大有能源 code=600403 score=49.5 label=回避 mainboard=1 excl_lt60=1
rank=30 name=南宁百货 code=600712 score=48.5 label=观察 mainboard=1 excl_lt60=1
rank=31 name=中恒电气 code=002364 score=48 label=观察 mainboard=1 excl_lt60=1
rank=32 name=华阳智能 code=301502 score=48 label=回避 mainboard=0 excl_lt60=1
rank=33 name=尚水智能 code=301513 score=48 label=回避 mainboard=0 excl_lt60=1
rank=34 name=德昌股份 code=605555 score=48 label=回避 mainboard=1 excl_lt60=1
rank=35 name=中重科技 code=603135 score=47 label=回避 mainboard=1 excl_lt60=1
rank=36 name=海马汽车 code=000572 score=46.5 label=观察 mainboard=1 excl_lt60=1
rank=37 name=快克智能 code=603203 score=46 label=回避 mainboard=1 excl_lt60=1
rank=38 name=春兰股份 code=600854 score=45 label=回避 mainboard=1 excl_lt60=1
rank=39 name=大连热电 code=600719 score=42.5 label=回避 mainboard=1 excl_lt60=1
rank=40 name=法尔胜 code=000890 score=41.5 label=回避 mainboard=1 excl_lt60=1
rank=41 name=电子城 code=600658 score=39.5 label=回避 mainboard=1 excl_lt60=1
rank=42 name=*ST美丽 code=000010 score=31.5 label=回避 mainboard=1 excl_lt60=1
must_avoid_5=*ST美丽000010/电子城600658/法尔胜000890/大连热电600719/春兰股份600854
score_use=exclusion_only_not_buy_signal formal_pass=0
```
