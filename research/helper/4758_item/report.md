# 4758 62纸面isST缺口修复渠道核对（续4753，只核对不入账）

## 为何可能10日涨50%（先写机制，再核；本项不验证收益）

62冷门池的假设机制：主板低位、长期冷门（关注度与成交清淡）的非ST股，一旦出现资金回流/题材点火，筹码与关注度基数低、弹性大，连续大阳或涨停可在10个交易日内累积+50%量级；爆发日不入槽的变体意在避开候选拥挤日的同质化追高。此为待纸面验证的假设，未核实——且其成立前提正是信号日能点时剔除真实ST（ST股涨跌幅与退市风险口径不同，误纳会污染候选池），故isST缺口不补齐，纸面不得入账。

## P2固定表

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 无交易；本地数据源盘点（output.txt A–H段） | 缺口2026-12-09~12-15共5个交易日15957行 | 主板3446只含退市；点时isST止2026-12-08，缺失fail-closed | 未测（只核对） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 本地无可补齐5日的真实点时isST源，HOLD纸面0/30，formal_pass=0 |

## 盘点结果（数字抄output.txt）

| 数据源 | 存在/列 | 日期覆盖 | isST非空/真值 | 判定 |
|---|---|---|---|---|
| data-3y合并csv.gz（2319620行） | 有isST列 | 至2026-12-15 | 12-07/08各3193/3192行isST_nn全满、true=140；12-09~12-15共15957行isST_nn=0 | 缺口本体，不可自补 |
| gap_sina/gap_20261214/gap_20261215.csv | 8列OHLCV+prev_close，无isST列 | 12-09~11（9575行）/12-14（3191行）/12-15（3191行） | 无字段 | 新浪K线无此字段，不可补 |
| 18w-work/bs_aligned_v2.npz | isST/amt/close_bs | 2020-09-28~2026-12-08（1500×3446） | 末日true=140 | 真实点时源，但止于12-08 |
| helper942/bs_aligned_v3_ext.npz | isST/amt | 至2026-12-11（1503×3446） | 12-09/10/11 true=0/0/0 | 942明示占位False、未核实，禁用（误标非ST） |
| cache_full5_v2/v3_ext/helper2679延段面板、turn_aligned_v2 | OHLCV/turn，无isST键 | 至12-08/12-11/12-14 | 无字段 | 不可补 |
| daily_bs.parquet（194997967字节，mtime2026-12-10）等parquet | 本机pyarrow/fastparquet均不可用 | 内容最大日期未核实 | 未核实 | 不可读；.crawl-tmp另有47个parquet（6370890字节）同样不可读 |
| 18w-work/data/meta.csv | code/name/ipoDate/outDate/type/status，无日期列 | 快照时点未核实（mtime2026-12-10） | name含ST=213/3397行 | 无点时性，不可补逐日isST |
| fin_bs.csv.gz | 财务字段，无isST/name | — | 无字段 | 不可补 |
| 名称快照snapshot_2026-12-15*.csv×8 | date/symbol/name/name_has_ST/fetch_ts/source=sina_hq_name_snapshot | 仅2026-12-15（fetch_ts 06:37~11:10） | 每份3191行、name_has_ST=139，8份一致 | 部分可补线索，见下 |

## 可补路径与不可补结论

- **部分线索（仅12-15）**：8份名称快照同日多时点结果一致（3191行、name_has_ST=139、全部在面板宇宙内，panel_not_in_snap=255为无行股）；与12-08真实isST集合对照both_ST=138、snap_only=1、ref_only=2。差异说明12-09~15间确有戴帽/摘帽变化或name_has_ST与baostock isST定义不等价，二者何者未核实——因此既不能把12-15快照倒推12-09/10/11/14，也不能在定义等价性验证前直接当isST入账。
- **不可补（本地现状）**：12-09/10/11/14四日本地无任何名称快照或真实isST源；占位False（v3_ext）、前值填充、用meta现名删历史均违反点时/fail-closed口径，禁用。parquet源本机不可读，其内容是否含延段未核实，不计入可补。
- **向前修复路径（本项未执行、不联网）**：①每日盘前/盘后落名称快照（12-15的sina_hq_name_snapshot格式可沿用），与下一次baostock isST刷新在重叠日做逐只等价性验收（覆盖率漏斗、差异逐只解释、来源+时点入账、未知不填False，沿2816六项/2824验收器）；②或经既有爬虫链刷新baostock daily_bs延段（403/429停手记录）。验收全过前维持HOLD，解除后自次一信号日起记候选，已BLOCKED日不转正式。
- 本项只核对：未联网爬取、未改任何已有数据文件、未入账，纸面0/30；无策略过线结论，未跑奇偶分半，formal_pass=0。

## 结论一句（供打勾）

4758 ✅ 本地盘点：12-09~12-15共15957行isST_nn=0、v3_ext为占位False禁用、parquet不可读未核实，仅12-15有8份名称快照（name_has_ST=139，与12-08对照差snap_only=1/ref_only=2，定义等价未核实）不足以补齐5日，HOLD纸面0/30，formal_pass=0（4758_item）。

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-0407-1216/4758_item && python3 run.py > output.txt`（只读本地，不联网、不改数据）。
未核实：daily_bs等parquet内容与最大日期、name_has_ST与baostock isST定义等价性、snap_only/ref_only差异成因、meta.csv快照时点、255只无行股逐只原因。
