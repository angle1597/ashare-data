# 4583 公告催化窄门复核（续4573，无新已分类样本，HOLD）

为何可能10日涨50%（选题句，先写后测）：机制上须三者齐备——催化（控股权变更/业绩预增给出估值重定价理由）、买家（题材资金愿意在低位冷票上连续点火承接）、强制流（低位+小流通使追涨/回补被迫抬价形成连板空间）；缺任一环，公告多为一日脉冲。既有预注册窄门实测已否定该表达（见下），本项只按原窄门复核最新样本、不新增扫参。

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 新样本0笔；trial_count=0（本轮未测新格） | 已分类公告止202611月（classified_files=77，max_month=ann_classified_202611.parquet）；12月仅原始未分类 | 主板3446只（npz syms=3446）；点时isST止2026-12-08，缺失fail-closed；含退市口径沿用v2宇宙，本轮未核实 | 未入场（46号口径signal_date开盘买/第5日收盘卖、422号t+1开盘买，本轮无新信号可执行，T+1/涨跌停未触发） | 未核实/未核实/未核实（无新成交） | 未核实（无新样本）；既有46号ctrl_change中位0.0484 p10=0.0386、earn_up中位0.371 p10=0.2284，422号A_hold5中位0.2633、10日+50%命中0.0098、0/5 | 未核实（无新样本） | 既有46号ctrl_change 0.1431/0.3825、earn_up 0.5123/0.7511（旧样本，非本轮） | 未核实 | 未核实（无新样本不可算） | 未核实（无新样本，无对照差值） | 未核实（无真OOS新样本） | 无新已分类公告样本且10日窗未成熟，HOLD不造数，formal_pass=0。 |

可复跑命令：`cd ~/workspace/4583_task && python3 run.py > output.txt`（只读本地预注册/分类文件清单/npz/既有json，已实跑exit=0；表内数字复制自output.txt）

## 漏斗（复制自 output.txt）

- 预注册规格在位：46_ann_narrow_prereg.md exists=True bytes=2721（ctrl_change/earn_up两格）；422_anncatalyst_lowfirst_prereg.md exists=True bytes=2164（催化×低位首板）。
- 已分类公告 classified_files=77、max_month=ann_classified_202611.parquet，即最新已分类样本止2026-11月，已被46/422号测完（两格及叠加格均0/5）；与4573轮一致，无新增（new_classified_sample=0）。
- 12月原始公告 dec_raw_exists=True bytes=473173，但 classified_dec=False（未过既有classify分类），且 pyarrow_available=False 本地无法读/分类该parquet；其内容与类别构成未核实，不用原始标题自创分类口径（那等于新增扫参）。
- 行情/isST引擎 cache days=2020-09-28..2026-12-08 n_days=1500 syms=3446；bs_isST同止2026-12-08。12月信号的入场后10日窗尚未成熟、点时isST缺失fail-closed，10日+50%命中与终值均不可核实。
- 判定：new_classified_sample=0，trial_count=0，verdict=HOLD，formal_pass=0；未触发五线、未触发奇偶分半，不报过线候选。

## 解锁条件

12月公告按既有classify.py规则分类落盘（ann_classified_202612.parquet）＋isST/行情npz延至信号日后10个交易日后，按46/422原窄门原样复核（不扫阈值、不加格）；届时过线仍须代码末位奇偶分半两半各五线，否则formal_pass=0。

formal_pass=0
