# 4841 62 canonical建置待批状态复核（续4788）

## 为何可能10日涨50%（先写机制，再核现状；假设未核实）
62冷票burst日变体：主板低位、长期冷门非ST股关注度与筹码/流通基数低，定价滞后；买方资金回流或题材点火时，增量买盘相对薄卖盘形成强制追价，连续大阳/涨停可在10个交易日内累积+50%量级，爆发日（候选>20）不入槽避开拥挤日同质化追高。此为待纸面验证假设，未核实。其前提是信号日09:25前点时剔除真实ST（点时isST、缺失fail-closed）：无canonical名称快照则纸面无法入账、无法验证，故4788冻结三项待批建置（S1目录/S2 08:30调度/S3失败告警，按序验收），本项只复核三项现状，不创建、不改cron、不测收益。

## P2固定表
| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0交易/0周，只核本地现状 | 核对日2026-12-16 | 主板含退市口径沿4773/4783，点时isST缺失fail-closed | 未测（只核对，T+1/涨跌停沿62冻结规格） | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 三项全未建0/3，HOLD纸面0/30，formal_pass=0 |

## 三项现状（数字抄output.txt；cron.list为只读工具核对）
| 项 | 4788待批规格/验收 | 现状 | 判定 |
|---|---|---|---|
| S1 canonical目录 | `~/workspace/data-3y/name-snapshot/`（4773冻结定名；4788原文称路径待批定名，以4773为准）存在且命名合规格 | exists=0、is_dir=0、file_count=0、canonical_csv_count=0；父目录data-3y exists=1、writable=1（可写但本项不创建） | 未建 |
| S2 08:30调度 | 每交易日08:30采集、09:25前落盘，连续3交易日验收 | 本地cron定义文件27份（cron.d+各goal crons，不含_archive）：文件名/内容含08:30、name-snapshot、snapshot命中均=0；另cron.list(include_disabled=true)只读核对共48项调度，schedule_key无08:30、无snapshot相关id（系统feed-pulse等在内） | 未挂 |
| S3 失败告警 | 采集失败/迟到/覆盖不足当日告警，合成失败例触发 | cron定义文件alert/告警命中=0；data-3y顶层16项中alert/告警、snapshot文件名命中均=0 | 无痕迹（已查范围外渠道未核实） |

- 汇总：S1_dir_ready=0、S2_0830_sched=0、S3_alert=0，approved_or_built=0/3，与4788预注册时approved=0/3一致，无变化；按4788判定仍HOLD（仅3/3且按序验收才BUILD_ALLOWED）。
- 纸面0/30；无过线候选，未跑代码末位奇偶分半，formal_pass=0，只写文件不打扰。
- 边界：只读核对，未创建目录、未创建/修改任何cron、未推送仓库、未改HELPER_TODO、未联网。
- 未核实：批准决策本身（待批状态无新批文证据）、已查目录外告警渠道、62机制本身、name_has_ST与baostock isST等价性。

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-0637-1216/4841_item && python3 run.py > output.txt`（只读本地，不联网、不改cron/数据；cron.list一项需只读工具另核）。

## 结论一句（供打勾）
4841 ✅ 62 canonical建置三项复核无变化：目录`~/workspace/data-3y/name-snapshot/`不存在（0文件）、08:30调度未挂（本地定义27份及cron.list 48项均无08:30/snapshot）、失败告警无痕迹（命中0），approved_or_built=0/3仍HOLD，不创建不改cron，纸面0/30，formal_pass=0（4841_item）。
