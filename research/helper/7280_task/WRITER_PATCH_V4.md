# 17:40 写者指令 V4（7280，取代 7277 DEPLOY_MANIFEST 与 7276 V3 命令；规则不变）

7277 清单已被 7278/7279 supersede 三处：62 入账无 v2 命令、548 候选
CSV 无产出器（只写 `<csv>`）、结算指向 settle_all_v2（无 548 入场门）。
照 7277 清单执行会漏 62 时点守卫、548 无候选源、548 封板/ST/低价腿
按可买计入正式 30。本版为唯一命令清单，全部绝对路径。

## 组件（sha256 前12，7280 run.py 核验）
| 组件 | 本机绝对路径 | sha256 |
|---|---|---|
| formal_append_v2.py (7278) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-0327-1223/7278_task/formal_append_v2.py | d48606dfa5d0 |
| funnel548_candidates.py (7279) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py | b0a0387388ee |
| formal_append_548_632_v3.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py | 4331029d5776 |
| settle_all_v3.py (7279) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/settle_all_v3.py | dd03f3986773 |
| runner632_schedule_v4.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py | 60a8a4538ef5 |
| funnel632_provisional.py (7271) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py | e23829f55a6f |
| trading_calendar.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/trading_calendar.py | 4321bd29b934 |

## 17:40 顺序（gap-fill/披露增量之后，影子账之前）
```text
# 1) 62 入账（日期=今日 Asia/Shanghai；REFUSE 退出码2 只记录、永不回填，
#    当日查 gap-fill 后重跑；REFUSE 不得跳过第 4 步结算）
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0327-1223/7278_task/formal_append_v2.py <今日上海日期> --apply
# 2) 548 先产当日候选（恒写 CSV，零行只表头；失败则跳过第 3 步，防陈旧 CSV）
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py --out /tmp/cand548.csv
# 3) 548 守卫追加（632 在 17:40 仍禁追加，只记漏斗计数）
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py --candidates /tmp/cand548.csv --apply
# 4) 结算无条件独立步（爆量/REFUSE 日不得跳过）+ 第二遍干跑验收
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/settle_all_v3.py --apply
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/settle_all_v3.py
```
验收：第二遍 changed_rows=0；2026-12-23 轮 12-21 信号 18 只
entry 填入 status=open、12-22 信号 15 只仍 pending_entry（T+1 未到）；
632 当晚候选不入账；HOLD/rejected 记日志不手工改账。

## 632 两条定时（Asia/Shanghai 20:30 / 09:10，仍待排）
```text
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py --funnel /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py --apply
```
未排上前 632 正式腿记 0 并注明「盘前入账链未调度」，不得 17:40 补记。
