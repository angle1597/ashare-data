# 4955 台账附加5字段补齐（续4949）

机制一句：附加5字段是成本档重算与篮子仓位复现的最小输入，本项按原脚本口径逐候选补导 gross_ret/cost_rate/slot_weight/isST_entry/sealed_entry，可还原的写公式实际导出、本地源可补的点时join、不可得的 fail-closed 留空标 HOLD，不测收益不调参。

| P2 固定表 | 内容 |
|---|---|
| 样本 | 扩展台账 ledger_all_ext.csv 301 行 = 62:2 + 548:153 + 632:35 + W4:111（行数断言全过，output.txt），14 字段（9+5） |
| 区间 | 同 4948/4949 台账入场区间，本项不改行集 |
| 宇宙/ST/退市 | isST_entry 点时补：548/632 面板 bs_aligned_v2 isST[en,i] 188/188 全 0；W4 data-3y 日线 join 111/111 全 0、缺失 0；62 入场日 isST 缺失 fail-closed HOLD（见下）。退市完整性未核实 |
| 入离场 | 不变（只扩列）；sealed_entry 全近似全 0：548/632 `o>=1.095*Cf[t-1]`（原脚本跳过规则同式）、W4 `open/prev_close-1>=9.8%`（入场 gap 实测 [-0.0399,-0.0300]）、62 candidates.csv entry_limitup_sealed（luS 近似 R>=9.5% 且收≈高）；真封板未核实 |
| 成本 0.25/0.5/1% | cost_rate 统一填 0.005（301/301）但口径不同须注意：548/632/62 加法 net=gross−0.005（62 引擎 cap*=(1+r−cost)，纸面预定档），W4 乘法 net=(1+gross)*0.995−1。gross_ret 已还原 299/301（62 未平空），0.25/1% 两档可由 gross 按各自口径重算，本项未导出 |
| 终值中位 p10 p90 | 不适用：补导项不跑回测；formal_pass=0 |
| 回撤 | 不适用，未核实 |
| 两段 | 不适用 |
| 逐年 | 不适用 |
| 周 t | 不适用 |
| 对照差 t | 不适用 |
| 滚动 OOS | 不适用：无拟合对象 |
| 结论一句 | 548/632 五字段全补齐（153/153、35/35），W4 除 slot_weight 外全补齐（111/111），62 仅 cost_rate/sealed_entry 可得、gross/slot/isST 三项 HOLD；formal_pass=0 |

## 逐候选×5字段可得性（非空计数出 output.txt）

| 候选 | gross_ret | cost_rate | slot_weight | isST_entry | sealed_entry |
|---|---|---|---|---|---|
| 62（2行） | 0/2 HOLD：纸面未平，exit/net 空 | 2/2 =0.005 预定档（加法） | 0/2 HOLD：8槽引擎权重随槽净值漂移、纸面首批槽分配未记录，1/8 仅初始名义未核实不填 | 0/2 HOLD fail-closed：candidates.csv isST=False 是信号日（2026-12-08）值非入场日；data-3y 入场日 2026-12-09 行有但 isST 缺失（gap 期）；daily_bs.parquet 本地无 parquet 引擎未核实 | 2/2 =0，candidates entry_limitup_sealed 直抄（近似，未核实） |
| 548（153行） | 153/153 `net+0.005` | 153/153 =0.005（加法） | 153/153 `f=sh*o/10000, sh=int(10000//(o*100))*100`，面板 o 点时算，f∈[0.6770,1.0000] | 153/153 面板 isST[en,i] 全 0 | 153/153 近似全 0（未核实） |
| 632（35行） | 35/35 `net+0.005` | 35/35 =0.005（加法） | 35/35 同 f 公式，f∈[0.8396,0.9972]（原脚本有、台账未带，本项补回） | 35/35 面板全 0 | 35/35 近似全 0（未核实） |
| W4（111行） | 111/111 `(1+net)/0.995−1`，与 exit/entry−1 最大差 4.94e-07（舍入） | 111/111 =0.005（乘法） | 0/111 HOLD：4943 入场日等权篮子、无逐笔整手 f；1/当日信号数与 f 口径不同不混填 | 111/111 data-3y join 全 0、缺失 0 | 111/111 9.8% 近似全 0（未核实） |
| 合计（301行） | 299 | 301 | 188 | 299 | 301 |

## 口径与覆盖注记

- 面板 join（548/632）：cache_full5_v2（T=1500，2020-09-28..2026-12-08）+ bs_aligned_v2，匹配 153/153、35/35，entry_price 与面板 open 一致（<5e-5）全数；isST/sealed 为入场日点时值（sealed 用前收 Cf[t-1]）。注：两候选导出行本就是 isST/sealed 跳过规则的幸存者，全 0 与原 funnel skips（548 st_en 12/sealed 1；632 st_en 6/sealed 0）自洽，非新信息。
- W4 join：data-3y 按 code+entry_date，111/111 匹配、isST 缺失 0（入场日均在 2026-12-09 gap 期之前）；同为幸存者全 0。
- 62 isST HOLD 的解法：装 parquet 引擎读 daily_bs 2026-12-09 行，或等 data-3y gap 回填后 join；在此之前 fail-closed 不用信号日值冒充入场日值。
- slot_weight 缺口剩 W4（等权篮子口径）与 62（8槽漂移权重）：三段/篮子复现若需统一仓位口径，须先定版定义再补，本项不混填。
- 试验数：新参数 0、补导公式 5 类、断言行数 4 项全过；未核实项：真封板、62 入场 isST、退市完整性。

## 交付与复跑

- 文件：`run.py`、`output.txt`、`ledger_62_ext.csv`（2行）、`ledger_548_ext.csv`（153行）、`ledger_632_ext.csv`（35行）、`ledger_w4_ext.csv`（111行）、`ledger_all_ext.csv`（301行），14 字段，缺失留空不填假值。
- 复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-1007-1216/4955_ledger_extra_fields && python3 run.py | tee output.txt`（只读 4948/4949 台账+面板+data-3y+candidates.csv，只写本目录）。
